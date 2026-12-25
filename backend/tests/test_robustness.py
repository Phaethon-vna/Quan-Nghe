import inspect

from app.db import SessionLocal
from app.models import Review, ScrapeJob
from app.routers import google_import, reviews
from app.services import apify
from conftest import auth_headers


def make_store(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Quán Thử", "slug": "quan-thu"}, headers=h).json()["id"]
    return h, sid


def test_control_characters_do_not_break_export(client):
    """Ký tự điều khiển (dán từ nơi khác) từng làm xuất Excel lỗi 500, và NUL thì PostgreSQL không lưu được."""
    h, sid = make_store(client)
    r = client.post("/public/stores/quan-thu/reviews", json={"content": "Phở\x00 nguội\x0b quá\nlần sau sửa nhé", "author": "An\x07"})
    assert r.status_code == 201
    saved = client.get(f"/stores/{sid}/reviews", headers=h).json()[0]
    assert (saved["content"], saved["author"]) == ("Phở nguội quá\nlần sau sửa nhé", "An")  # xuống dòng vẫn giữ
    with SessionLocal() as db:  # dữ liệu đã lưu từ trước khi có bước lọc
        db.add(Review(store_id=sid, source="qr", content="Bún\x0b mặn"))
        db.commit()
    assert client.get(f"/stores/{sid}/reviews/export.xlsx", headers=h).status_code == 200


def test_only_control_characters_is_empty(client):
    make_store(client)
    assert client.post("/public/stores/quan-thu/reviews", json={"content": "\x00\x01\x02"}).status_code == 422


def test_import_strips_control_characters(client):
    h, sid = make_store(client)
    r = client.post(f"/stores/{sid}/reviews/import", files={"file": ("a.csv", "content,author\nPhở\x0b ngon,B\x07\n".encode())}, headers=h)
    assert r.json() == {"imported": 1, "skipped": 0}
    saved = client.get(f"/stores/{sid}/reviews", headers=h).json()[0]
    assert (saved["content"], saved["author"]) == ("Phở ngon", "B")


def test_search_finds_quick_tags(client):
    """Tổng quan đếm cụm từ bị chê gồm cả ô "Chọn nhanh": bấm vào cụm phải ra đúng số đánh giá đó."""
    h, sid = make_store(client)
    tag = next(t for t in client.get("/public/stores/quan-thu").json()["quick_tags"] if t["sentiment"] == "negative" and t["aspect"] == "service")
    for body in ({"quick_tags": [tag["id"]]}, {"quick_tags": [tag["id"]]}, {"content": "Món ăn nguội"}):
        assert client.post("/public/stores/quan-thu/reviews", json=body).status_code == 201
    phrases = client.get(f"/stores/{sid}/dashboard", headers=h).json()["complaints"]
    assert phrases
    for p in phrases:
        found = client.get(f"/stores/{sid}/reviews", params={"q": p["phrase"], "complaint": True}, headers=h).json()
        assert len(found) == p["count"], p


def test_bad_paging_is_rejected(client):
    h, sid = make_store(client)
    for params in ({"limit": -1}, {"limit": 0}, {"offset": -1}):
        assert client.get(f"/stores/{sid}/reviews", params=params, headers=h).status_code == 422, params


def test_import_runs_off_the_event_loop():
    # đọc file và ghi DB đều chặn: để async thì cả server đứng trong lúc một quán nhập file lớn
    assert not inspect.iscoroutinefunction(reviews.import_reviews)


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
