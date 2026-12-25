from conftest import auth_headers


def make_store(client):
    h = auth_headers(client)
    sid = client.post("/stores", json={"name": "Quán Thử", "slug": "quan-thu"}, headers=h).json()["id"]
    return h, sid


def test_bad_paging_is_rejected(client):
    h, sid = make_store(client)
    for params in ({"limit": -1}, {"limit": 0}, {"offset": -1}):
        assert client.get(f"/stores/{sid}/reviews", params=params, headers=h).status_code == 422, params
