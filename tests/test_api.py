from tests.conftest import API_KEY


def test_create_and_get_item(client, make_item):
    item = make_item(name="  Bolt ", sku="bolt-1", quantity=5, price="0.1")
    assert item == {"id": item["id"], "name": "Bolt", "sku": "BOLT-1", "quantity": 5, "price": "0.10"}
    assert client.get(f"/api/items/{item['id']}").get_json() == item


def test_list_and_search_items(client, make_item):
    make_item(name="Hex bolt", sku="A")
    make_item(name="Washer", sku="B")
    assert len(client.get("/api/items").get_json()) == 2
    found = client.get("/api/items?q=BOLT").get_json()
    assert [i["name"] for i in found] == ["Hex bolt"]


def test_search_is_not_sql_injectable(client, make_item):
    make_item()
    resp = client.get("/api/items", query_string={"q": "x'; DROP TABLE items; --"})
    assert resp.status_code == 200
    assert resp.get_json() == []
    assert len(client.get("/api/items").get_json()) == 1


def test_create_rejects_invalid_input(client):
    resp = client.post("/api/items", json={"name": "", "sku": "", "quantity": "lots", "price": "abc"})
    assert resp.status_code == 400
    assert set(resp.get_json()["fields"]) == {"name", "sku", "quantity", "price"}


def test_create_rejects_negative_and_oversized_values(client):
    resp = client.post("/api/items", json={"name": "x" * 201, "sku": "s" * 65, "quantity": -1, "price": "-1"})
    assert resp.status_code == 400
    assert resp.get_json()["fields"] == {
        "name": "max 200 characters",
        "sku": "max 64 characters",
        "quantity": "must be >= 0",
        "price": "must be >= 0",
    }


def test_create_with_no_body(client):
    assert client.post("/api/items", data="not json").status_code == 400


def test_duplicate_sku_conflicts(client, make_item):
    make_item(sku="DUP")
    resp = client.post("/api/items", json={"name": "Other", "sku": "dup", "quantity": 1, "price": 1})
    assert resp.status_code == 409


def test_missing_item_is_json_404(client):
    resp = client.get("/api/items/999")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


def test_adjust_stock(client, make_item):
    item = make_item(quantity=3)
    resp = client.post(f"/api/items/{item['id']}/adjust", json={"delta": -2})
    assert resp.status_code == 200
    assert resp.get_json()["quantity"] == 1


def test_adjust_cannot_go_negative(client, make_item):
    item = make_item(quantity=1)
    resp = client.post(f"/api/items/{item['id']}/adjust", json={"delta": -5})
    assert resp.status_code == 409
    assert client.get(f"/api/items/{item['id']}").get_json()["quantity"] == 1


def test_adjust_requires_integer_delta(client, make_item):
    item = make_item()
    for body in ({"delta": "1"}, {"delta": True}, {}, None):
        assert client.post(f"/api/items/{item['id']}/adjust", json=body).status_code == 400


def test_delete_requires_api_key(client, make_item):
    item = make_item()
    assert client.delete(f"/api/items/{item['id']}").status_code == 401
    assert client.delete(f"/api/items/{item['id']}", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(f"/api/items/{item['id']}").status_code == 200


def test_delete_item(client, make_item):
    item = make_item()
    resp = client.delete(f"/api/items/{item['id']}", headers={"X-API-Key": API_KEY})
    assert resp.status_code == 204
    assert client.get(f"/api/items/{item['id']}").status_code == 404
