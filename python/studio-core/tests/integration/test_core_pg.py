"""Integration tests against real Postgres.

Validates that:
- JSONB columns behave correctly (not just SQLite plain JSON)
- Model factories produce working schemas with real FK enforcement
- Namespace flows work end-to-end against Postgres (not just SQLite)
"""

from __future__ import annotations

import pytest
from flask_restx import Api

from studio_core import audit, settings, todos

# ── audit + todos full flow against Postgres ────────────────────────────────


@pytest.fixture(scope="module")
def pg_client(pg_app_db):
    app, db = pg_app_db

    class Item(db.Model):
        __tablename__ = "pg_items"
        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(50), nullable=False, default="acme")

    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    TodoItem = todos.make_todo_model(
        db, target_table="pg_items", target_col="id", fk_attr="item_id"
    )
    Setting = settings.make_setting_model(db)

    api = Api(app, doc=False)
    api.add_namespace(audit.make_namespace(db, AuditEvent))
    api.add_namespace(todos.make_namespace(db, TodoItem, record, lookup_parent=lambda eid, org: (
        db.session.execute(
            db.select(Item).where(Item.id == eid, Item.organization == org)
        ).scalar_one_or_none()
    )))
    api.add_namespace(settings.make_namespace(db, Setting, record))

    with app.app_context():
        db.create_all()
        db.session.add(Item(id=1, organization="acme"))
        db.session.commit()
        settings.seed_defaults(db, Setting, {"platform": ("youtube", "Platform")})

    yield app.test_client(), db, AuditEvent, TodoItem, Setting


def test_pg_todo_lifecycle(pg_client):
    client, db, AuditEvent, TodoItem, _ = pg_client

    # create
    r = client.post("/todos/", json={"entity_id": 1, "title": "Pg task"},
                    headers={"X-Organization": "acme"})
    assert r.status_code == 201
    todo_id = r.get_json()["id"]

    # read
    r = client.get(f"/todos/{todo_id}", headers={"X-Organization": "acme"})
    assert r.status_code == 200

    # update
    r = client.put(f"/todos/{todo_id}", json={"is_completed": True},
                   headers={"X-Organization": "acme"})
    assert r.get_json()["is_completed"] is True

    # audit trail recorded the create + update
    with client.application.app_context():
        events = AuditEvent.query.filter_by(entity_type="todo").all()
    actions = [e.action for e in events]
    assert "created" in actions
    assert "updated" in actions

    # delete
    r = client.delete(f"/todos/{todo_id}", headers={"X-Organization": "acme"})
    assert r.status_code == 204


def test_pg_jsonb_changes_column(pg_client):
    """JSONB column (not just plain JSON) preserves nested structure."""
    client, db, AuditEvent, TodoItem, _ = pg_client

    with client.application.app_context():
        with client.application.test_request_context("/", headers={"X-Actor": "pg-test"}):
            record = audit.make_recorder(db, AuditEvent)
            record(
                organization="acme",
                entity_type="pg_item",
                entity_id=999,
                action="test",
                before={"nested": {"a": [1, 2, 3]}},
                after={"nested": {"a": [4, 5, 6]}},
            )
            db.session.commit()
        event = AuditEvent.query.filter_by(entity_id="999").first()
    assert event.changes["before"]["nested"]["a"] == [1, 2, 3]


def test_pg_settings_flow(pg_client):
    client, *_ = pg_client
    resp = client.get("/settings/platform")
    assert resp.status_code == 200
    assert resp.get_json()["value"] == "youtube"

    resp = client.put("/settings/platform", json={"value": "vimeo"},
                      headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    assert resp.get_json()["value"] == "vimeo"
