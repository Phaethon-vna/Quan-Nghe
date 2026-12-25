from app.db import SessionLocal
from app.models import Review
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
