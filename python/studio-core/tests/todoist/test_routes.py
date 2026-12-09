"""Tests for studio_core.todoist.routes."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from flask import Flask
from flask_restx import Api
from flask_sqlalchemy import SQLAlchemy

from studio_core.todoist.client import TodoistClient
from studio_core.todoist.engine import TodoistEngine
from studio_core.todoist.models import (
    make_connection_model,
    make_mapping_model,
    make_sync_state_model,
)
from studio_core.todoist.routes import make_namespace


class _FakeSource:
    def list_todos(self, org):
        return []

    def get_todo(self, todo_id):
        return None

    def update_todo(self, todo_id, *, title, is_completed):
        pass


@pytest.fixture()
def todoist_client():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    db = SQLAlchemy(app)

    Connection = make_connection_model(db)
    Mapping = make_mapping_model(db, Connection)
    SyncState = make_sync_state_model(db, Connection)

    with app.app_context():
        db.create_all()

    engine = TodoistEngine(
        db,
        Connection,
        Mapping,
        SyncState,
        todo_source=_FakeSource(),
        get_env_token=lambda env: None,
    )
    api = Api(app, prefix="/api")
    ns = make_namespace(engine)
    api.add_namespace(ns)

    return app.test_client(), engine, app


def test_status_requires_organization(todoist_client):
    client, engine, app = todoist_client
    resp = client.get("/api/integrations/todoist/status")
    assert resp.status_code == 400


def test_status_returns_not_connected(todoist_client):
    client, engine, app = todoist_client
    resp = client.get("/api/integrations/todoist/status?organization=my-org")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["connected"] is False


def test_status_accepts_x_organization_header(todoist_client):
    client, engine, app = todoist_client
    resp = client.get(
        "/api/integrations/todoist/status",
        headers={"X-Organization": "header-org"},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["connected"] is False
    assert data["organization"] == "header-org"


def test_connect_success(todoist_client):
    client, engine, app = todoist_client
    with patch.object(TodoistClient, "list_projects", return_value=[{"id": "p1"}]):
        resp = client.post(
            "/api/integrations/todoist/connect",
            json={"organization": "org-a", "api_token": "tok"},
        )
    assert resp.status_code == 200
    assert resp.get_json()["connected"] is True


def test_connect_requires_organization(todoist_client):
    client, engine, app = todoist_client
    resp = client.post("/api/integrations/todoist/connect", json={})
    assert resp.status_code == 400


def test_disconnect_not_connected(todoist_client):
    client, engine, app = todoist_client
    resp = client.post(
        "/api/integrations/todoist/disconnect",
        json={"organization": "ghost"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["disconnected"] is False


def test_sync_dry_run(todoist_client):
    client, engine, app = todoist_client
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
    resp = client.post(
        "/api/integrations/todoist/sync",
        json={"organization": "org-a", "dry_run": True},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["dry_run"] is True


def test_sync_not_connected_returns_400(todoist_client):
    client, engine, app = todoist_client
    resp = client.post(
        "/api/integrations/todoist/sync",
        json={"organization": "ghost", "dry_run": True},
    )
    assert resp.status_code == 400


def test_reconcile_not_connected_returns_400(todoist_client):
    client, engine, app = todoist_client
    resp = client.post(
        "/api/integrations/todoist/reconcile",
        json={"organization": "ghost"},
    )
    assert resp.status_code == 400
