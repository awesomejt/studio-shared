"""Tests for studio_core.observability."""

from __future__ import annotations

import logging

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from studio_core.observability import register_healthz, register_metrics, setup_json_logging


def test_healthz_ok():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    db = SQLAlchemy(app)
    register_healthz(app, db)
    with app.app_context():
        db.create_all()
    resp = app.test_client().get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_healthz_error_on_bad_db():
    """healthz returns 500 when db.session.execute raises."""
    from unittest.mock import patch

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    db = SQLAlchemy(app)
    register_healthz(app, db)

    with patch.object(db.session, "execute", side_effect=Exception("DB gone")):
        resp = app.test_client().get("/healthz")

    assert resp.status_code == 500
    assert resp.get_json()["status"] == "error"


def test_setup_json_logging_configures_root():
    logger = setup_json_logging("test-service")
    assert isinstance(logger, logging.Logger)
    # idempotent — calling again should not add a second handler
    n_handlers_before = len(logger.handlers)
    setup_json_logging("test-service")
    assert len(logger.handlers) == n_handlers_before


def test_register_metrics_graceful_without_prometheus():
    """register_metrics returns False (not an error) when prometheus_client is absent."""
    import sys

    app = Flask(__name__)
    # hide prometheus_client if it's installed so we test the fallback path
    pm = sys.modules.get("prometheus_client")
    sys.modules["prometheus_client"] = None  # type: ignore[assignment]
    try:
        result = register_metrics(app)
        assert result is False
    finally:
        if pm is not None:
            sys.modules["prometheus_client"] = pm
        else:
            del sys.modules["prometheus_client"]
