def test_index_lists_items(client, make_item):
    make_item(name="Sprocket", sku="SP-1", price="3")
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Sprocket" in resp.data and b"3.00" in resp.data


def test_index_search_with_no_results(client, make_item):
    make_item()
    resp = client.get("/?q=nothing")
    assert b'No items matching "nothing"' in resp.data


def test_index_escapes_html(client, make_item):
    make_item(name="<script>alert(1)</script>")
    assert b"<script>alert(1)</script>" not in client.get("/").data


def test_add_item_via_form(client):
    resp = client.post("/items", data={"name": "Gear", "sku": "G-1", "quantity": "4", "price": "9.99"})
    assert resp.status_code == 302
    assert b"Gear" in client.get("/").data


def test_add_item_form_shows_errors(client):
    resp = client.post("/items", data={"name": "Gear", "sku": "", "quantity": "x", "price": "1"})
    assert resp.status_code == 400
    assert b"required" in resp.data and b"must be a whole number" in resp.data
    assert b'value="Gear"' in resp.data


def test_unknown_page_is_html_404(client):
    resp = client.get("/nope")
    assert resp.status_code == 404
    assert resp.mimetype == "text/html"
