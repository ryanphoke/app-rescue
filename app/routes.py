from __future__ import annotations

import hmac
import logging

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, url_for
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .extensions import db
from .models import Item
from .validation import ValidationError, parse_delta, parse_item

log = logging.getLogger(__name__)

ui = Blueprint("ui", __name__)
api = Blueprint("api", __name__, url_prefix="/api")
health = Blueprint("health", __name__)


def _search(q: str):
    stmt = select(Item).order_by(Item.name)
    if q:
        # Bound parameter, not string formatting: fixes the SQL injection.
        stmt = stmt.where(Item.name.ilike(f"%{q}%"))
    return db.session.scalars(stmt).all()


def _create(values: dict) -> Item:
    item = Item(**values)
    db.session.add(item)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValidationError({"sku": "already exists"}) from None
    log.info("item created", extra={"item_id": item.id, "sku": item.sku})
    return item


# ---------------------------------------------------------------- UI


@ui.get("/")
def index():
    q = request.args.get("q", "").strip()
    return render_template("index.html", items=_search(q), q=q, errors={}, form={})


@ui.post("/items")
def add_item():
    try:
        _create(parse_item(request.form))
    except ValidationError as exc:
        return (
            render_template("index.html", items=_search(""), q="", errors=exc.errors, form=request.form),
            400,
        )
    return redirect(url_for("ui.index"))


# ---------------------------------------------------------------- API


def _require_api_key():
    supplied = request.headers.get("X-API-Key", "")
    expected = current_app.config["API_KEY"]
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        log.warning("rejected request with invalid API key")
        return jsonify(error="invalid or missing X-API-Key"), 401
    return None


@api.errorhandler(ValidationError)
def _validation_error(exc: ValidationError):
    status = 409 if exc.errors.get("sku") == "already exists" else 400
    return jsonify(error="validation failed", fields=exc.errors), status


@api.get("/items")
def list_items():
    return jsonify([item.to_dict() for item in _search(request.args.get("q", "").strip())])


@api.post("/items")
def create_item():
    item = _create(parse_item(request.get_json(silent=True) or {}))
    return jsonify(item.to_dict()), 201


@api.get("/items/<int:item_id>")
def get_item(item_id: int):
    return jsonify(db.get_or_404(Item, item_id).to_dict())


@api.post("/items/<int:item_id>/adjust")
def adjust_item(item_id: int):
    delta = parse_delta(request.get_json(silent=True))
    item = db.get_or_404(Item, item_id)
    if item.quantity + delta < 0:
        return jsonify(error="insufficient stock", quantity=item.quantity), 409
    item.quantity += delta
    db.session.commit()
    log.info("stock adjusted", extra={"item_id": item.id, "delta": delta, "quantity": item.quantity})
    return jsonify(item.to_dict())


@api.delete("/items/<int:item_id>")
def delete_item(item_id: int):
    if (denied := _require_api_key()) is not None:
        return denied
    item = db.get_or_404(Item, item_id)
    db.session.delete(item)
    db.session.commit()
    log.info("item deleted", extra={"item_id": item_id})
    return "", 204


# ---------------------------------------------------------------- health


@health.get("/healthz")
def healthz():
    """Used by the ALB target group and the container HEALTHCHECK."""
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "ok"
    except SQLAlchemyError:
        log.exception("health check: database unreachable")
        db.session.rollback()
        db_status = "unreachable"
    healthy = db_status == "ok"
    body = {
        "status": "ok" if healthy else "degraded",
        "database": db_status,
        "version": current_app.config["APP_VERSION"],
    }
    return jsonify(body), 200 if healthy else 503
