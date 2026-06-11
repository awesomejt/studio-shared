"""Tests for studio_core.audit."""

from __future__ import annotations

import pytest

from studio_core import audit

# ── model factory ────────────────────────────────────────────────────────────


def test_make_audit_model_creates_table(app_db):
    app, db = app_db
    AuditEvent = audit.make_audit_model(db)
    with app.app_context():
        db.create_all()
        db.session.add(
            AuditEvent(
                organization="acme",
                entity_type="video",
                entity_id="42",
                action="created",
                actor="jason",
                changes={"before": None, "after": {"title": "Hello"}},
            )
        )
        db.session.commit()
        row = AuditEvent.query.first()
        assert row.entity_type == "video"
        assert row.entity_id == "42"
        assert row.changes["after"]["title"] == "Hello"
        assert row.created_at is not None


# ── current_actor ────────────────────────────────────────────────────────────


def test_current_actor_prefers_header(app_db):
    app, _ = app_db
    with app.test_request_context("/", headers={"X-Actor": "jason"}):
        assert audit.current_actor() == "jason"


def test_current_actor_falls_back_to_query(app_db):
    app, _ = app_db
    with app.test_request_context("/?actor=ci-bot"):
        assert audit.current_actor() == "ci-bot"


def test_current_actor_defaults_to_system(app_db):
    app, _ = app_db
    with app.test_request_context("/"):
        assert audit.current_actor() == "system"


def test_current_actor_blank_header_uses_system(app_db):
    app, _ = app_db
    with app.test_request_context("/", headers={"X-Actor": "   "}):
        assert audit.current_actor() == "system"


# ── recorder ─────────────────────────────────────────────────────────────────


def test_recorder_writes_event(app_db):
    app, db = app_db
    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    with app.app_context():
        db.create_all()
        with app.test_request_context("/", headers={"X-Actor": "test"}):
            record(
                organization="acme",
                entity_type="video",
                entity_id=7,
                action="updated",
                before={"title": "Old"},
                after={"title": "New"},
            )
            db.session.commit()
        row = AuditEvent.query.first()
        assert row.organization == "acme"
        assert row.entity_id == "7"
        assert row.action == "updated"
        assert row.actor == "test"
        assert row.changes == {"before": {"title": "Old"}, "after": {"title": "New"}}


def test_recorder_normalizes_org(app_db):
    app, db = app_db
    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    with app.app_context():
        db.create_all()
        with app.test_request_context("/"):
            record(organization="  Acme  ", entity_type="x", entity_id=1, action="x")
            db.session.commit()
        assert AuditEvent.query.first().organization == "acme"


# ── namespace (HTTP level) ────────────────────────────────────────────────────


@pytest.fixture
def audit_client(restx_app_db):
    app, db, api = restx_app_db
    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    api.add_namespace(audit.make_namespace(db, AuditEvent))
    with app.app_context():
        db.create_all()
        # seed two events in org "acme", one in org "other"
        with app.test_request_context("/"):
            record(organization="acme", entity_type="video", entity_id=1, action="created")
            record(organization="acme", entity_type="video", entity_id=2, action="updated")
            record(organization="other", entity_type="video", entity_id=1, action="created")
            db.session.commit()
    yield app.test_client(), db, AuditEvent


def test_list_returns_org_scoped_events(audit_client):
    client, *_ = audit_client
    resp = client.get("/audit/", headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 2
    assert all(e["organization"] == "acme" for e in data)


def test_list_filter_entity_type(audit_client):
    client, *_ = audit_client
    resp = client.get("/audit/?entity_type=video", headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_list_filter_entity_id(audit_client):
    client, *_ = audit_client
    resp = client.get("/audit/?entity_id=1", headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    assert len(resp.get_json()) == 1


def test_get_event_by_id(audit_client):
    client, db, AuditEvent = audit_client
    with client.application.app_context():
        event_id = AuditEvent.query.first().id
    resp = client.get(f"/audit/{event_id}", headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    assert resp.get_json()["id"] == event_id


def test_get_event_wrong_org_returns_404(audit_client):
    client, db, AuditEvent = audit_client
    with client.application.app_context():
        event_id = AuditEvent.query.filter_by(organization="other").first().id
    resp = client.get(f"/audit/{event_id}", headers={"X-Organization": "acme"})
    assert resp.status_code == 404
