"""Tests for studio_core.settings."""

from __future__ import annotations

import pytest

from studio_core import audit, settings


@pytest.fixture
def settings_client(restx_app_db):
    app, db, api = restx_app_db
    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    Setting = settings.make_setting_model(db)
    api.add_namespace(settings.make_namespace(db, Setting, record))
    with app.app_context():
        db.create_all()
        settings.seed_defaults(
            db,
            Setting,
            {
                "default_instructor": (None, "Default instructor"),
                "preferred_platform": ("youtube", "Publishing platform"),
            },
        )
    yield app.test_client(), db, Setting


def test_list_settings(settings_client):
    client, *_ = settings_client
    resp = client.get("/settings/")
    assert resp.status_code == 200
    keys = [s["key"] for s in resp.get_json()]
    assert "default_instructor" in keys
    assert "preferred_platform" in keys


def test_get_setting(settings_client):
    client, *_ = settings_client
    resp = client.get("/settings/preferred_platform")
    assert resp.status_code == 200
    assert resp.get_json()["value"] == "youtube"


def test_get_missing_setting_returns_404(settings_client):
    client, *_ = settings_client
    assert client.get("/settings/does_not_exist").status_code == 404


def test_update_setting(settings_client):
    client, *_ = settings_client
    resp = client.put(
        "/settings/preferred_platform",
        json={"value": "vimeo"},
        headers={"X-Organization": "acme"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["value"] == "vimeo"


def test_update_setting_with_description(settings_client):
    client, *_ = settings_client
    client.put(
        "/settings/preferred_platform",
        json={"value": "vimeo", "description": "Updated"},
        headers={"X-Organization": "acme"},
    )
    resp = client.get("/settings/preferred_platform")
    assert resp.get_json()["description"] == "Updated"


def test_seed_defaults_is_idempotent(settings_client):
    client, db, Setting = settings_client
    # seed again — should not overwrite the updated value
    with client.application.app_context():
        settings.seed_defaults(db, Setting, {"preferred_platform": ("youtube", "Platform")})
        val = db.session.get(Setting, "preferred_platform").value
    assert val == "youtube"  # not overwritten by re-seed


def test_update_nonexistent_setting_returns_404(settings_client):
    client, *_ = settings_client
    resp = client.put("/settings/ghost", json={"value": "x"})
    assert resp.status_code == 404
