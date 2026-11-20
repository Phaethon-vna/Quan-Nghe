"""Form góp ý QR: chọn nhanh, số gọi lại của khách, số Zalo của quán."""

from conftest import auth_headers


def setup(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Phở Ngon", "slug": "pho-ngon"}, headers=h).json()["id"]
    return h, f"/stores/{sid}"


def send(client, **body):
    return client.post("/public/stores/pho-ngon/reviews", json=body)


def test_quick_tags_alone_are_enough_and_win_over_the_model(client):
    h, base = setup(client)
    catalog = client.get("/public/stores/pho-ngon").json()["quick_tags"]
    assert {"id": "service_bad", "aspect": "service", "sentiment": "negative", "label": "Chậm"} in catalog

    assert send(client, rating=2, quick_tags=["service_bad", "price_good"]).status_code == 201
    # khách viết khen phục vụ nhưng bấm "Chậm": ô khách tự bấm là nhãn chắc chắn
    assert send(client, content="Nhân viên nhiệt tình", rating=3, quick_tags=["service_bad"]).status_code == 201
    first, second = sorted(client.get(f"{base}/reviews", headers=h).json(), key=lambda r: r["id"])
    assert first["content"] == "" and first["quick_tag_labels"] == ["phục vụ chậm", "giá hợp lý"]
    assert {a["aspect"]: a["sentiment"] for a in first["aspects"]} == {"service": "negative", "price": "positive"}
    assert {a["aspect"]: a["sentiment"] for a in second["aspects"]}["service"] == "negative"
    assert first["spam_reasons"] is None  # không có chữ nhưng không phải rác


def test_rejects_empty_or_invalid_quick_feedback(client):
    setup(client)
    assert send(client, rating=5).status_code == 422  # không chữ, không chọn
    assert send(client, quick_tags=["wifi_good"]).status_code == 422
    assert send(client, quick_tags=["service_good", "service_bad"]).status_code == 422  # một khía cạnh một ô
    assert send(client, content="Ngon", contact_phone="12345").status_code == 422


def test_many_customers_picking_the_same_tags_are_not_spam(client):
    h, base = setup(client)
    for _ in range(4):
        client.post("/public/stores/pho-ngon/reviews", json={"rating": 4, "quick_tags": ["food_good", "service_good", "price_good"]},
                    headers={"X-Forwarded-For": "1.1.1.1"})
    reasons = [r["spam_reasons"] for r in client.get(f"{base}/reviews", headers=h).json()]
    assert all(not r or "duplicate" not in r for r in reasons)


def test_callback_phone_only_for_managers_and_removed_when_done(client):
    h, base = setup(client)
    assert send(client, content="Phở nguội, phục vụ chậm", rating=1, contact_phone="+84 912.345.678").status_code == 201
    review = client.get(f"{base}/reviews?callback=true", headers=h).json()[0]
    assert (review["contact_phone"], review["has_contact"]) == ("0912345678", True)
    assert client.get(f"{base}/dashboard", headers=h).json()["callbacks"] == 1

    staff = auth_headers(client, "nhanvien@test.vn")
    client.post(f"{base}/members", json={"email": "nhanvien@test.vn", "role": "staff"}, headers=h)
    seen = client.get(f"{base}/reviews", headers=staff).json()[0]
    assert (seen["contact_phone"], seen["has_contact"]) == (None, True)
    marked = client.put(f"{base}/reviews/{review['id']}/status", json={"status": "doing"}, headers=staff).json()
    assert marked["contact_phone"] is None  # cập nhật trạng thái cũng không trả số cho nhân viên

    done = client.put(f"{base}/reviews/{review['id']}/status", json={"status": "done"}, headers=h).json()
    assert (done["contact_phone"], done["has_contact"]) == (None, False)  # xử lý xong thì xóa số
    assert client.get(f"{base}/dashboard", headers=h).json()["callbacks"] == 0
    excel = client.get(f"{base}/reviews/export.xlsx", headers=h)
    assert excel.status_code == 200 and b"912345678" not in excel.content


def test_store_zalo_is_set_by_owner_and_shown_on_the_form(client):
    h, base = setup(client)
    assert client.get("/public/stores/pho-ngon").json()["zalo_phone"] is None
    assert client.put(f"{base}/contact", json={"zalo_phone": "0912 345 678"}, headers=h).json()["zalo_phone"] == "0912345678"
    assert client.get("/public/stores/pho-ngon").json()["zalo_phone"] == "0912345678"
    assert client.put(f"{base}/contact", json={"zalo_phone": "abc"}, headers=h).status_code == 422
    staff = auth_headers(client, "nv2@test.vn")
    client.post(f"{base}/members", json={"email": "nv2@test.vn", "role": "manager"}, headers=h)
    assert client.put(f"{base}/contact", json={"zalo_phone": None}, headers=staff).status_code == 403
