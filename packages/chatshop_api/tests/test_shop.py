from fastapi.testclient import TestClient
from chatshop.api.main import app


def _login_ok(client: TestClient, username: str, password: str) -> str:
    r = client.post("/v1/login", json={"username": username, "password": password})
    assert r.status_code == 200
    data = r.json()
    assert "session_id" in data and data.get("role") in ("user", "admin")
    return data["session_id"]


def test_welcome_endpoint():
    # Ensure lifespan runs (seeds demo data) by using context manager
    with TestClient(app) as client:
        r = client.get("/v1/welcome")
        assert r.status_code == 200
        assert r.json() == {"message": "Welcome to the Demo Marketplace"}


def test_login_success_and_invalid_admin_login():
    with TestClient(app) as client:
        # user login
        r = client.post("/v1/login", json={"username": "user", "password": "userpass"})
        assert r.status_code == 200
        data = r.json()
        assert data["role"] == "user" and isinstance(data["session_id"], str)
        # admin login
        r = client.post("/v1/login", json={"username": "admin", "password": "adminpass"})
        assert r.status_code == 200
        data = r.json()
        assert data["role"] == "admin" and isinstance(data["session_id"], str)
        # invalid admin creds
        r = client.post("/v1/login", json={"username": "admin", "password": "wrong"})
        assert r.status_code == 401


def test_catalog_listing_is_public():
    with TestClient(app) as client:
        r = client.get("/v1/catalog/categories")
        assert r.status_code == 200
        cats = r.json()
        ids = {c["id"] for c in cats}
        assert {"boots", "coats", "jackets", "caps"}.issubset(ids)

        r = client.get("/v1/catalog/products")
        assert r.status_code == 200
        prods = r.json()
        p1 = next((p for p in prods if p["id"] == "p1"), None)
        assert p1 is not None
        assert p1["name"] == "Trail Boots" and p1["category_id"] == "boots" and p1["price"] == 2000


def test_user_cart_crud_and_checkout_upi():
    with TestClient(app) as client:
        sid = _login_ok(client, "user", "userpass")
        # add p1 x2
        r = client.post("/v1/cart/items", headers={"X-Session-Id": sid}, json={"product_id": "p1", "quantity": 2})
        assert r.status_code == 200
        # get cart
        r = client.get("/v1/cart", headers={"X-Session-Id": sid})
        assert r.status_code == 200
        cart = r.json()
        assert cart["total"] == 4000
        assert cart["items"][0]["product_id"] == "p1" and cart["items"][0]["quantity"] == 2
        # remove p1
        r = client.delete("/v1/cart/items/p1", headers={"X-Session-Id": sid})
        assert r.status_code == 200 and r.json()["removed"] is True
        # cart empty
        r = client.get("/v1/cart", headers={"X-Session-Id": sid})
        assert r.status_code == 200 and r.json()["total"] == 0
        # add p2 x1 and checkout upi
        r = client.post("/v1/cart/items", headers={"X-Session-Id": sid}, json={"product_id": "p2", "quantity": 1})
        assert r.status_code == 200
        r = client.post("/v1/checkout", headers={"X-Session-Id": sid}, json={"payment_method": "upi"})
        assert r.status_code == 200
        msg = r.json()["message"]
        assert "Unified Payment Interface" in msg and "Rs. 2500" in msg
        # cart cleared
        r = client.get("/v1/cart", headers={"X-Session-Id": sid})
        assert r.status_code == 200 and r.json()["total"] == 0


def test_role_enforcement_user_vs_admin():
    with TestClient(app) as client:
        user_sid = _login_ok(client, "user", "userpass")
        admin_sid = _login_ok(client, "admin", "adminpass")
        # admin forbidden on user cart
        r = client.get("/v1/cart", headers={"X-Session-Id": admin_sid})
        assert r.status_code == 403
        r = client.post("/v1/cart/items", headers={"X-Session-Id": admin_sid}, json={"product_id": "p1", "quantity": 1})
        assert r.status_code == 403
        r = client.post("/v1/checkout", headers={"X-Session-Id": admin_sid}, json={"payment_method": "upi"})
        assert r.status_code == 403
        # user forbidden on admin endpoints
        r = client.post("/v1/admin/categories", headers={"X-Session-Id": user_sid}, json={"name": "Gloves"})
        assert r.status_code == 403
        r = client.delete("/v1/admin/categories/boots", headers={"X-Session-Id": user_sid})
        assert r.status_code == 403


def test_missing_session_rejected_for_user_cart():
    with TestClient(app) as client:
        r = client.get("/v1/cart")  # no header
        assert r.status_code == 401


def test_admin_add_and_delete_category_roundtrip():
    with TestClient(app) as client:
        admin_sid = _login_ok(client, "admin", "adminpass")
        # add
        r = client.post("/v1/admin/categories", headers={"X-Session-Id": admin_sid}, json={"name": "Gloves"})
        assert r.status_code == 200
        created = r.json()
        assert created["id"] == "gloves" and created["name"] == "Gloves"
        # list includes gloves
        r = client.get("/v1/catalog/categories")
        assert r.status_code == 200
        ids = {c["id"] for c in r.json()}
        assert "gloves" in ids
        # delete
        r = client.delete("/v1/admin/categories/gloves", headers={"X-Session-Id": admin_sid})
        assert r.status_code == 200 and r.json().get("deleted") is True
        # list not include gloves
        r = client.get("/v1/catalog/categories")
        assert r.status_code == 200
        ids = {c["id"] for c in r.json()}
        assert "gloves" not in ids