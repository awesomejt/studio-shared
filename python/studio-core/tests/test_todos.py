"""Tests for studio_core.todos."""

from __future__ import annotations

import pytest

from studio_core import audit, todos

# ── model factory ────────────────────────────────────────────────────────────


def test_make_todo_model_stores_fk(app_db):
    app, db = app_db

    class Widget(db.Model):
        __tablename__ = "widgets"
        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(50))

    TodoItem = todos.make_todo_model(
        db, target_table="widgets", target_col="id", fk_attr="widget_id"
    )
    with app.app_context():
        db.create_all()
        db.session.add(Widget(id=1, organization="acme"))
        db.session.add(TodoItem(widget_id=1, title="Do the thing"))
        db.session.commit()
        row = TodoItem.query.first()
        assert row.widget_id == 1
        assert row.title == "Do the thing"
        assert row.is_completed is False


# ── namespace (HTTP level) ────────────────────────────────────────────────────


@pytest.fixture
def todo_client(restx_app_db):
    app, db, api = restx_app_db

    class Widget(db.Model):
        __tablename__ = "widgets"
        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(50), default="acme")

    AuditEvent = audit.make_audit_model(db)
    record = audit.make_recorder(db, AuditEvent)
    TodoItem = todos.make_todo_model(
        db, target_table="widgets", target_col="id", fk_attr="widget_id"
    )

    def lookup(widget_id: int, org: str):
        return db.session.execute(
            db.select(Widget).where(Widget.id == widget_id, Widget.organization == org)
        ).scalar_one_or_none()

    api.add_namespace(todos.make_namespace(db, TodoItem, record, lookup_parent=lookup))
    with app.app_context():
        db.create_all()
        db.session.add(Widget(id=1, organization="acme"))
        db.session.add(Widget(id=2, organization="other"))
        db.session.commit()

    yield app.test_client(), db, TodoItem


def test_create_todo(todo_client):
    client, *_ = todo_client
    resp = client.post(
        "/todos/",
        json={"entity_id": 1, "title": "First task"},
        headers={"X-Organization": "acme"},
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["title"] == "First task"
    assert data["is_completed"] is False
    assert data["widget_id"] == 1


def test_create_todo_wrong_org_returns_404(todo_client):
    client, *_ = todo_client
    resp = client.post(
        "/todos/",
        json={"entity_id": 2, "title": "Nope"},
        headers={"X-Organization": "acme"},  # widget 2 is in "other"
    )
    assert resp.status_code == 404


def test_list_todos(todo_client):
    client, db, TodoItem = todo_client
    with client.application.app_context():
        db.session.add(TodoItem(widget_id=1, title="A"))
        db.session.add(TodoItem(widget_id=1, title="B"))
        db.session.commit()
    resp = client.get("/todos/?entity_id=1", headers={"X-Organization": "acme"})
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_list_todos_requires_entity_id(todo_client):
    client, *_ = todo_client
    resp = client.get("/todos/", headers={"X-Organization": "acme"})
    assert resp.status_code == 400


def test_update_todo(todo_client):
    client, db, TodoItem = todo_client
    with client.application.app_context():
        db.session.add(TodoItem(widget_id=1, title="Original"))
        db.session.commit()
        todo_id = TodoItem.query.first().id
    resp = client.put(
        f"/todos/{todo_id}",
        json={"is_completed": True},
        headers={"X-Organization": "acme"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["is_completed"] is True


def test_delete_todo(todo_client):
    client, db, TodoItem = todo_client
    with client.application.app_context():
        db.session.add(TodoItem(widget_id=1, title="Gone"))
        db.session.commit()
        todo_id = TodoItem.query.first().id
    resp = client.delete(f"/todos/{todo_id}", headers={"X-Organization": "acme"})
    assert resp.status_code == 204
    with client.application.app_context():
        assert db.session.get(TodoItem, todo_id) is None


def test_get_todo_wrong_org_returns_404(todo_client):
    client, db, TodoItem = todo_client
    # create a todo for widget 1 (acme), try to read it as "other" org
    with client.application.app_context():
        db.session.add(TodoItem(widget_id=1, title="Secret"))
        db.session.commit()
        todo_id = TodoItem.query.first().id
    resp = client.get(f"/todos/{todo_id}", headers={"X-Organization": "other"})
    assert resp.status_code == 404
