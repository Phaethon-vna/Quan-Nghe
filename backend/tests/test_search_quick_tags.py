from conftest import auth_headers


def make_store(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Quán Thử", "slug": "quan-thu"}, headers=h).json()["id"]
    return h, sid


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
