from __future__ import annotations

import logging

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from .config import load_settings, validate
from .extensions import db
from .logging_config import configure_logging


def create_app(overrides: dict | None = None) -> Flask:
    settings = load_settings()
    if overrides:
        settings.update(overrides)
    validate(settings)  # fail fast on missing secrets instead of at first request

    app = Flask(__name__)
    app.config.update(settings)
    configure_logging(app)
    db.init_app(app)

    from . import models  # noqa: F401  (register models)
    from .routes import api, health, ui

    app.register_blueprint(ui)
    app.register_blueprint(api)
    app.register_blueprint(health)

    @app.errorhandler(Exception)
    def _unhandled(exc):
        if isinstance(exc, HTTPException):
            if request.path.startswith("/api/"):
                return jsonify(error=exc.description), exc.code
            return exc
        logging.getLogger("app").exception("unhandled error")
        return jsonify(error="internal server error"), 500

    with app.app_context():
        # Small schema, no migrations tool yet: create tables if missing.
        db.create_all()

    logging.getLogger("app").info(
        "app started", extra={"env": app.config["APP_ENV"], "version": app.config["APP_VERSION"]}
    )
    return app
