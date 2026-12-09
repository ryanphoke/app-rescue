import io
import json
import logging

import pytest
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.logging_config import JsonFormatter


@pytest.fixture
def json_logs(app):
    """Capture what the app's JSON formatter emits, one parsed dict per line."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.addHandler(handler)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    root.removeHandler(handler)


def test_healthz_ok(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "database": "ok", "version": "dev"}


def test_healthz_reports_database_outage(client, app, monkeypatch):
    def boom(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(db.session, "execute", boom)
    resp = client.get("/healthz")
    assert resp.status_code == 503
    assert resp.get_json()["database"] == "unreachable"


def test_request_id_is_propagated(client):
    resp = client.get("/api/items", headers={"X-Request-ID": "abc123"})
    assert resp.headers["X-Request-ID"] == "abc123"
    assert len(client.get("/api/items").headers["X-Request-ID"]) == 32


def test_access_log_is_structured_json(client, json_logs):
    client.get("/api/items?q=x", headers={"X-Request-ID": "req-1"})
    access = next(line for line in json_logs() if line["logger"] == "app.access")
    assert access["request_id"] == "req-1"
    assert access["method"] == "GET"
    assert access["path"] == "/api/items"
    assert access["status"] == 200
    assert access["duration_ms"] >= 0


def test_unhandled_errors_are_logged_and_hidden(app, json_logs):
    @app.get("/explode")
    def explode():
        raise RuntimeError("kaboom")

    resp = app.test_client().get("/explode")
    assert resp.status_code == 500
    assert resp.get_json() == {"error": "internal server error"}
    assert b"kaboom" not in resp.data
    error = next(line for line in json_logs() if line["level"] == "ERROR")
    assert "kaboom" in error["exception"]


def test_formatter_outside_request_context():
    record = logging.makeLogRecord(
        {"msg": "hello %s", "args": ("world",), "levelname": "INFO", "extra_field": 1}
    )
    entry = json.loads(JsonFormatter().format(record))
    assert entry["message"] == "hello world"
    assert entry["extra_field"] == 1
    assert "request_id" not in entry
