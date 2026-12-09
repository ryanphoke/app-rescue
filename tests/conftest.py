import pytest

from app import create_app
from app.extensions import db

API_KEY = "test-api-key"


@pytest.fixture
def app():
    app = create_app(
        {
            "SECRET_KEY": "test-secret",
            "API_KEY": API_KEY,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_ENGINE_OPTIONS": {},
            "TESTING": True,
        }
    )
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the SQLite connection (Python 3.14 warns otherwise)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_item(client):
    def _make(**overrides):
        body = {"name": "Widget", "sku": "WID-1", "quantity": 10, "price": "2.50", **overrides}
        resp = client.post("/api/items", json=body)
        assert resp.status_code == 201, resp.get_json()
        return resp.get_json()

    return _make
