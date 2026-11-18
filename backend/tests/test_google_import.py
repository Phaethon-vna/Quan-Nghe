"""Nhập đánh giá bằng link Google Maps. Apify được giả lập hoàn toàn: test không gọi mạng và không tốn tiền."""

import json
from pathlib import Path

import httpx
import pytest
from conftest import auth_headers

from app.services import apify

TOKEN = "apify_test_token_khong_duoc_lo"
PLACE = "https://www.google.com/maps/place/Tram+247/@10.85,106.76,17z/data=!4m8"
ITEM = {"title": "Trạm 247", "placeId": "p1", "stars": 2, "publishedAtDate": "2026-11-01T03:00:00.000Z"}
ITEMS = [{**ITEM, "text": "Phục vụ chậm quá", "reviewId": "r1"}, {**ITEM, "text": "Món ăn ngon", "stars": 5, "reviewId": "r2"},
         {**ITEM, "text": None, "reviewId": "r3"}]  # chỉ chấm sao, không có chữ


class FakeApify:
    def __init__(self):
        self.state, self.items, self.started = "RUNNING", ITEMS, []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        assert req.headers["authorization"] == f"Bearer {TOKEN}"
        assert TOKEN not in str(req.url)  # token không được nằm trên URL (dễ lộ qua log)
        if req.method == "POST":
            self.started.append((json.loads(req.content), dict(req.url.params)))
            return httpx.Response(201, json={"data": {"id": f"run{len(self.started)}", "defaultDatasetId": "ds1"}})
        if "/actor-runs/" in req.url.path:
            return httpx.Response(200, json={"data": {"status": self.state}})
        return httpx.Response(200, json=self.items)


@pytest.fixture
def fake(monkeypatch):
    f = FakeApify()
    monkeypatch.setattr(apify, "TRANSPORT", httpx.MockTransport(f))
    monkeypatch.setattr(apify, "ENV_FILE", Path("khong-co-file.env"))
    monkeypatch.setenv("APIFY_TOKEN", TOKEN)
    return f


def setup(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Trạm 247", "slug": "tram-247"}, headers=h).json()["id"]
    return h, f"/stores/{sid}"


@pytest.mark.parametrize("url", [
    "https://www.google.com/maps/search/quan+cafe",  # tìm kiếm: có thể ra nhiều quán
    "https://www.google.com/maps/@10.8,106.7,15z",
    "https://evil.com/maps/place/x",
    "https://www.google.com@evil.com/maps/place/x",  # giả dạng google bằng phần userinfo
    "https://google.com.evil.com/maps/place/x",
    "https://www.google.com:8443/maps/place/x",
    "ftp://www.google.com/maps/place/x",
    "http://127.0.0.1:8000/health",
    "khong phai link",
])
def test_rejects_links_that_are_not_one_place(url):
    with pytest.raises(apify.ApifyError):
        apify.clean_url(url)


def test_short_link_only_follows_google(monkeypatch):
    hops = {"maps.app.goo.gl": "https://www.google.com/maps/place/Tram+247/@10,106", "goo.gl": "https://evil.com/maps/place/x"}
    monkeypatch.setattr(apify, "TRANSPORT", httpx.MockTransport(lambda r: httpx.Response(302, headers={"location": hops[r.url.host]})))
    assert apify.clean_url("https://maps.app.goo.gl/abc") == hops["maps.app.goo.gl"]
    with pytest.raises(apify.ApifyError):
        apify.clean_url("https://goo.gl/maps/abc")  # chuyển hướng ra ngoài Google thì dừng


def test_without_token_feature_is_off(client, monkeypatch):
    monkeypatch.setattr(apify, "ENV_FILE", Path("khong-co-file.env"))
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    h, base = setup(client)
    assert client.get(f"{base}/google-import", headers=h).json() == {"configured": False, "job": None}
    assert client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).status_code == 503


def test_token_read_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    env = tmp_path / ".env"
    env.write_text("# ghi chu\nSECRET_KEY=abc\nAPIFY_TOKEN=\"tu-file\"\n", encoding="utf-8")
    monkeypatch.setattr(apify, "ENV_FILE", env)
    assert apify.token() == "tu-file"


def test_limits_and_permissions(client, fake):
    h, base = setup(client)
    assert client.post(f"{base}/google-import", json={"url": PLACE, "max_reviews": 501}, headers=h).status_code == 422
    assert client.post(f"{base}/google-import", json={"url": "https://www.google.com/maps/search/pho"}, headers=h).status_code == 400
    assert fake.started == []  # link sai không được khởi chạy (không tốn tiền)
    other = auth_headers(client, "nguoi-la@test.vn")
    assert client.post(f"{base}/google-import", json={"url": PLACE}, headers=other).status_code in (403, 404)


def test_full_flow_confirm_then_reimport_skips_duplicates(client, fake):
    h, base = setup(client)
    job = client.post(f"{base}/google-import", json={"url": PLACE, "max_reviews": 100}, headers=h).json()
    assert job["status"] == "running" and TOKEN not in json.dumps(job)
    body, params = fake.started[0]
    assert (body["maxReviews"], body["personalData"], body["language"]) == (100, False, "vi")
    assert float(params["maxTotalChargeUsd"]) <= 0.07  # trần chi phí theo số đánh giá đã xin

    url = f"{base}/google-import/{job['id']}"
    assert client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).status_code == 409  # một quán một job
    assert client.post(f"{url}/confirm", headers=h).status_code == 409  # chưa xong thì chưa nhập được
    assert client.get(url, headers=h).json()["status"] == "running"

    fake.state = "SUCCEEDED"
    ready = client.get(url, headers=h).json()
    assert (ready["status"], ready["place_name"], ready["found"]) == ("ready", "Trạm 247", 2)
    assert client.get(f"{base}/reviews", headers=h).json() == []  # chưa xác nhận thì chưa lưu gì

    done = client.post(f"{url}/confirm", headers=h).json()
    assert (done["status"], done["imported"], done["skipped"]) == ("imported", 2, 0)
    assert client.post(f"{url}/confirm", headers=h).status_code == 409  # bấm hai lần không nhập hai lần
    saved = client.get(f"{base}/reviews", headers=h).json()
    assert {r["source"] for r in saved} == {"google"} and {r["author"] for r in saved} == {None}
    assert {r["rating"] for r in saved} == {2, 5}

    again = client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).json()
    assert client.get(f"{base}/google-import/{again['id']}", headers=h).json()["status"] == "ready"
    second = client.post(f"{base}/google-import/{again['id']}/confirm", headers=h).json()
    assert (second["imported"], second["skipped"]) == (0, 2)
    assert len(client.get(f"{base}/reviews", headers=h).json()) == 2


@pytest.mark.parametrize("state, items, message", [
    ("FAILED", [], "không lấy được"),
    ("SUCCEEDED", [], "Không tìm thấy"),
    ("SUCCEEDED", [{**ITEMS[0], "placeId": "p1"}, {**ITEMS[1], "placeId": "p2"}], "nhiều địa điểm"),
])
def test_failed_runs_explain_why_and_allow_retry(client, fake, state, items, message):
    h, base = setup(client)
    job = client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).json()
    fake.state, fake.items = state, items
    out = client.get(f"{base}/google-import/{job['id']}", headers=h).json()
    assert out["status"] == "failed" and message in out["error"]
    assert client.post(f"{base}/google-import/{job['id']}/confirm", headers=h).status_code == 409
    assert client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).status_code == 201


def test_discard_wrong_place(client, fake):
    h, base = setup(client)
    job = client.post(f"{base}/google-import", json={"url": PLACE}, headers=h).json()
    assert client.delete(f"{base}/google-import/{job['id']}", headers=h).status_code == 409  # đang chạy
    fake.state = "SUCCEEDED"
    client.get(f"{base}/google-import/{job['id']}", headers=h)
    assert client.delete(f"{base}/google-import/{job['id']}", headers=h).status_code == 204
    assert client.get(f"{base}/google-import", headers=h).json()["job"] is None
