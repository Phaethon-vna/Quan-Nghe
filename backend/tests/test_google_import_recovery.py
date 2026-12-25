from app.db import SessionLocal
from app.models import ScrapeJob
from app.routers import google_import
from app.services import apify
from conftest import auth_headers


def make_store(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Quán Thử", "slug": "quan-thu"}, headers=h).json()["id"]
    return h, sid


def _importing_job(sid, status):
    with SessionLocal() as db:
        job = ScrapeJob(store_id=sid, url="https://www.google.com/maps/place/x", max_reviews=10, run_id="r", dataset_id="d", status=status)
        db.add(job)
        db.commit()
        return job.id


def test_interrupted_import_can_be_retried(client):
    """Backend tắt giữa lúc nhập thì job kẹt ở "importing" và trang Nhập dữ liệu khóa luôn; khởi động lại phải mở ra."""
    h, sid = make_store(client)
    jid = _importing_job(sid, "importing")
    google_import.release_interrupted()
    assert client.get(f"/stores/{sid}/google-import/{jid}", headers=h).json()["status"] == "ready"


def test_failed_import_goes_back_to_ready(client, monkeypatch):
    h, sid = make_store(client)
    jid = _importing_job(sid, "ready")
    monkeypatch.setattr(apify, "reviews", lambda _: [])

    def boom(*_):
        raise RuntimeError("mất DB giữa chừng")

    monkeypatch.setattr(google_import, "import_rows", boom)
    client._transport.raise_server_exceptions = False
    assert client.post(f"/stores/{sid}/google-import/{jid}/confirm", headers=h).status_code == 500
    assert client.get(f"/stores/{sid}/google-import/{jid}", headers=h).json()["status"] == "ready"
