"""Hai request giống nhau đến cùng lúc: bên đến sau phải nhận 409, không phải lỗi 500."""

from sqlalchemy import event, insert
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Store, StoreMember, User
from conftest import auth_headers


def win_race(model, **values):
    """Chèn sẵn dòng của "request kia" đúng lúc request đang test đã kiểm tra xong và sắp lưu."""

    def other_request(*_):
        with engine.begin() as c:
            c.execute(insert(model).values(**values))

    event.listen(Session, "before_flush", other_request, once=True)


def test_register_twice_at_once(client):
    win_race(User, email="a@test.vn", password_hash="x")
    r = client.post("/auth/register", json={"email": "a@test.vn", "password": "12345678"})
    assert (r.status_code, r.json()["detail"]) == (409, "Email đã được đăng ký")


def test_create_store_twice_at_once(client):
    h = auth_headers(client)
    win_race(Store, name="Quán", slug="quan-thu", weekly_report=False)
    assert client.post("/stores", json={"name": "Quán", "slug": "quan-thu"}, headers=h).status_code == 409


def test_add_member_twice_at_once(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Quán", "slug": "quan-thu"}, headers=h).json()["id"]
    staff = auth_headers(client, "nv@test.vn")
    assert client.get("/stores", headers=staff).json() == []
    with Session(engine) as db:
        uid = db.query(User.id).filter_by(email="nv@test.vn").scalar()
    win_race(StoreMember, store_id=sid, user_id=uid, role="staff")
    assert client.post(f"/stores/{sid}/members", json={"email": "nv@test.vn", "role": "staff"}, headers=h).status_code == 409
