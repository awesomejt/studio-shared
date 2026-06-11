"""Tests for studio_core.app_factory."""

from __future__ import annotations

import pytest
from flask_sqlalchemy import SQLAlchemy

from studio_core.app_factory import create_studio_app, read_config


def test_read_config_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        read_config()


def test_read_config_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.delenv("SERVICE_NAME", raising=False)
    cfg = read_config()
    assert cfg["DATABASE_URL"] == "sqlite:///:memory:"
    assert cfg["SERVICE_NAME"] == "studio-api"
    assert cfg["TODOIST_RECONCILE_ENABLED"] is False
    assert cfg["TODOIST_SYNC_ENV"] == "test"


def test_read_config_bad_sync_env_falls_back_to_test(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("TODOIST_SYNC_ENV", "garbage")
    assert read_config()["TODOIST_SYNC_ENV"] == "test"


def test_create_studio_app_returns_flask_app():
    db = SQLAlchemy()
    app = create_studio_app(
        db,
        config={"DATABASE_URL": "sqlite:///:memory:", "SERVICE_NAME": "test-svc"},
    )
    from flask import Flask
    assert isinstance(app, Flask)
    assert app.config["SERVICE_NAME"] == "test-svc"


def test_create_studio_app_healthz_is_wired():
    db = SQLAlchemy()
    app = create_studio_app(db, config={"DATABASE_URL": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
    resp = app.test_client().get("/healthz")
    assert resp.status_code == 200


def test_create_studio_app_mounts_extra_namespace():
    from flask_restx import Namespace, Resource

    db = SQLAlchemy()
    ns = Namespace("widgets", description="Test namespace", path="/widgets")

    # A namespace only gets URL rules when it has at least one route.
    @ns.route("/")
    class WidgetList(Resource):
        def get(self):
            return []

    app = create_studio_app(
        db,
        config={"DATABASE_URL": "sqlite:///:memory:"},
        extra_namespaces=[ns],
    )
    rules = [str(r) for r in app.url_map.iter_rules()]
    assert any("/widgets" in r for r in rules)
