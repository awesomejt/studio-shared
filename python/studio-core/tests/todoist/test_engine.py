"""Tests for studio_core.todoist.engine — uses SQLite + FakeTodoSource."""

from __future__ import annotations

from datetime import UTC
from unittest.mock import patch

import pytest
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from studio_core.todoist.client import TodoistApiError, TodoistClient
from studio_core.todoist.engine import TodoistEngine, TodoProxy, TodoSource
from studio_core.todoist.models import (
    make_connection_model,
    make_mapping_model,
    make_sync_state_model,
)

# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


class FakeTodoSource:
    """In-memory TodoSource for engine tests."""

    def __init__(self, todos: list[TodoProxy] | None = None) -> None:
        self._todos: dict[int, TodoProxy] = {t.id: t for t in (todos or [])}

    def list_todos(self, organization: str) -> list[TodoProxy]:
        return list(self._todos.values())

    def get_todo(self, todo_id: int) -> TodoProxy | None:
        return self._todos.get(todo_id)

    def update_todo(self, todo_id: int, *, title: str, is_completed: bool) -> None:
        t = self._todos[todo_id]
        self._todos[todo_id] = TodoProxy(
            id=t.id, title=title, is_completed=is_completed, updated_at=t.updated_at
        )


@pytest.fixture()
def sqlite_engine_ctx():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    db = SQLAlchemy(app)

    Connection = make_connection_model(db)
    Mapping = make_mapping_model(db, Connection)
    SyncState = make_sync_state_model(db, Connection)

    with app.app_context():
        db.create_all()

    source = FakeTodoSource()
    engine = TodoistEngine(
        db,
        Connection,
        Mapping,
        SyncState,
        todo_source=source,
        get_env_token=lambda env: None,
    )
    return app, db, engine, source


# ------------------------------------------------------------------
# TodoSource protocol check
# ------------------------------------------------------------------


def test_fake_todo_source_satisfies_protocol():
    assert isinstance(FakeTodoSource(), TodoSource)


# ------------------------------------------------------------------
# connect / disconnect / status
# ------------------------------------------------------------------


def test_connect_stores_connection(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[{"id": "p1"}]):
            result = engine.connect("org-a", "test", api_token="tok")
    assert result["connected"] is True
    assert result["project_count"] == 1
    assert result["connection_id"] is not None


def test_connect_idempotent(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
            result = engine.connect("org-a", api_token="tok2")
    assert result["connected"] is True
    # should not have created a second row
    with app.app_context():
        assert engine.Connection.query.count() == 1


def test_disconnect_marks_inactive(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        result = engine.disconnect("org-a")
    assert result["disconnected"] is True


def test_disconnect_when_not_connected(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        result = engine.disconnect("ghost-org")
    assert result["disconnected"] is False


def test_status_not_connected(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        result = engine.status("new-org")
    assert result["connected"] is False
    assert result["has_token"] is False


def test_status_reachable(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    two_projects = [{"id": "p1"}, {"id": "p2"}]
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=two_projects):
            engine.connect("org-a", api_token="tok")
            with patch.object(TodoistClient, "list_projects", return_value=two_projects):
                result = engine.status("org-a")
    assert result["reachable"] is True
    assert result["project_count"] == 2


# ------------------------------------------------------------------
# sync
# ------------------------------------------------------------------


def test_sync_dry_run_counts_creates(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {
        1: TodoProxy(id=1, title="Task A", is_completed=False),
        2: TodoProxy(id=2, title="Task B", is_completed=False),
    }
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        result = engine.sync("org-a", dry_run=True)
    assert result["dry_run"] is True
    assert result["local_todos"] == 2
    assert result["created_remote_tasks"] == 2
    # dry_run — no actual remote calls or DB mappings written
    with app.app_context():
        assert engine.Mapping.query.count() == 0


def test_sync_live_creates_mapping(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {1: TodoProxy(id=1, title="Do it", is_completed=False)}
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        with patch.object(
            TodoistClient, "create_task", return_value={"id": "remote-1"}
        ):
            result = engine.sync("org-a", dry_run=False)
    assert result["created_remote_tasks"] == 1
    with app.app_context():
        assert engine.Mapping.query.count() == 1


def test_sync_raises_when_not_connected(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        with pytest.raises(ValueError, match="not connected"):
            engine.sync("ghost-org")


# ------------------------------------------------------------------
# reconcile
# ------------------------------------------------------------------


def test_reconcile_dry_run_detects_diff(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {1: TodoProxy(id=1, title="Old title", is_completed=False)}
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        # manually seed a mapping
        with db.session.no_autoflush:
            conn = engine.Connection.query.first()
            mapping = engine.Mapping(
                organization="org-a",
                provider="todoist",
                connection_id=conn.id,
                local_entity_type="todo",
                local_entity_id=1,
                remote_entity_type="task",
                remote_entity_id="remote-1",
            )
            db.session.add(mapping)
            db.session.commit()

        with patch.object(
            TodoistClient,
            "get_task",
            return_value={"content": "New title", "is_completed": True},
        ):
            result = engine.reconcile("org-a", dry_run=True)

    assert result["dry_run"] is True
    assert result["updated_local_todos"] == 1
    # dry_run — source should NOT be mutated
    assert source._todos[1].title == "Old title"


def test_reconcile_live_updates_source(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {1: TodoProxy(id=1, title="Old title", is_completed=False)}
    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        conn = engine.Connection.query.first()
        mapping = engine.Mapping(
            organization="org-a",
            provider="todoist",
            connection_id=conn.id,
            local_entity_type="todo",
            local_entity_id=1,
            remote_entity_type="task",
            remote_entity_id="remote-1",
        )
        db.session.add(mapping)
        db.session.commit()

        with patch.object(
            TodoistClient,
            "get_task",
            return_value={"content": "New title", "is_completed": True},
        ):
            engine.reconcile("org-a", dry_run=False)

    assert source._todos[1].title == "New title"
    assert source._todos[1].is_completed is True


# ------------------------------------------------------------------
# reconcile_all
# ------------------------------------------------------------------


def test_reconcile_all_skips_inactive(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        conn_a = engine.Connection(
            organization="org-a", provider="todoist", environment="test",
            api_token="tok-a", is_active=True,
        )
        conn_b = engine.Connection(
            organization="org-b", provider="todoist", environment="test",
            api_token="tok-b", is_active=False,
        )
        db.session.add_all([conn_a, conn_b])
        db.session.commit()

        calls = []

        def fake_reconcile(organization, environment="test", dry_run=True):
            calls.append(organization)
            return {"updated_local_todos": 0, "missing_remote_tasks": 0}

        with patch.object(engine, "reconcile", side_effect=fake_reconcile):
            report = engine.reconcile_all(dry_run=True)

    assert report["active_connections"] == 1
    assert report["reconciled_connections"] == 1
    assert "org-b" not in calls


def test_reconcile_all_records_failure(sqlite_engine_ctx):
    app, db, engine, source = sqlite_engine_ctx
    with app.app_context():
        conn = engine.Connection(
            organization="org-a", provider="todoist", environment="test",
            api_token="tok-a", is_active=True,
        )
        db.session.add(conn)
        db.session.commit()

        def boom(organization, environment="test", dry_run=True):
            raise RuntimeError("network down")

        with patch.object(engine, "reconcile", side_effect=boom):
            report = engine.reconcile_all(dry_run=False)

    assert report["failed_connections"] == 1
    with app.app_context():
        ss = engine.SyncState.query.first()
        assert ss is not None
        assert "network down" in ss.last_error


# ------------------------------------------------------------------
# R1: change detection in sync()
# ------------------------------------------------------------------


def test_sync_skips_unchanged_todo(sqlite_engine_ctx):
    """R1: todo whose updated_at <= last_local_version must not be re-sent."""
    from datetime import datetime as dt

    app, db, engine, source = sqlite_engine_ctx
    ts = dt(2026, 1, 1, tzinfo=UTC)
    source._todos = {1: TodoProxy(id=1, title="Stable task", is_completed=False, updated_at=ts)}

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        conn = engine.Connection.query.first()
        # seed a mapping with last_local_version == todo.updated_at
        mapping = engine.Mapping(
            organization="org-a",
            provider="todoist",
            connection_id=conn.id,
            local_entity_type="todo",
            local_entity_id=1,
            remote_entity_type="task",
            remote_entity_id="remote-1",
            last_local_version=ts,
        )
        db.session.add(mapping)
        db.session.commit()

        update_calls = []
        with patch.object(TodoistClient, "update_task_content", side_effect=update_calls.append):
            result = engine.sync("org-a", dry_run=False)

    assert result["skipped_unchanged"] == 1
    assert result["updated_remote_tasks"] == 0
    assert update_calls == []


def test_sync_sends_changed_todo(sqlite_engine_ctx):
    """R1: todo with updated_at newer than last_local_version must be sent."""
    from datetime import datetime as dt

    app, db, engine, source = sqlite_engine_ctx
    old_ts = dt(2026, 1, 1, tzinfo=UTC)
    new_ts = dt(2026, 6, 1, tzinfo=UTC)
    source._todos = {1: TodoProxy(id=1, title="Changed", is_completed=False, updated_at=new_ts)}

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        conn = engine.Connection.query.first()
        mapping = engine.Mapping(
            organization="org-a",
            provider="todoist",
            connection_id=conn.id,
            local_entity_type="todo",
            local_entity_id=1,
            remote_entity_type="task",
            remote_entity_id="remote-1",
            last_local_version=old_ts,
        )
        db.session.add(mapping)
        db.session.commit()

        with patch.object(TodoistClient, "update_task_content", return_value={}):
            with patch.object(TodoistClient, "reopen_task"):
                result = engine.sync("org-a", dry_run=False)

    assert result["skipped_unchanged"] == 0
    assert result["updated_remote_tasks"] == 1


# ------------------------------------------------------------------
# R5: dry-run must not write sync_state
# ------------------------------------------------------------------


def test_sync_dry_run_does_not_write_sync_state(sqlite_engine_ctx):
    """R5: dry-run sync() must not modify SyncState.last_push_at."""
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {}

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        engine.sync("org-a", dry_run=True)

    with app.app_context():
        ss = engine.SyncState.query.first()
        assert ss is not None
        assert ss.last_push_at is None


def test_reconcile_dry_run_does_not_write_sync_state(sqlite_engine_ctx):
    """R5: dry-run reconcile() must not modify SyncState.last_pull_at."""
    app, db, engine, source = sqlite_engine_ctx

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        engine.reconcile("org-a", dry_run=True)

    with app.app_context():
        ss = engine.SyncState.query.first()
        assert ss is not None
        assert ss.last_pull_at is None


# ------------------------------------------------------------------
# R2: TodoistApiError 404 handling in reconcile()
# ------------------------------------------------------------------


def test_reconcile_handles_404_gracefully(sqlite_engine_ctx):
    """R2: a 404 from get_task should increment missing_remote_tasks, not raise."""
    app, db, engine, source = sqlite_engine_ctx
    source._todos = {1: TodoProxy(id=1, title="Deleted remotely", is_completed=False)}

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        conn = engine.Connection.query.first()
        mapping = engine.Mapping(
            organization="org-a",
            provider="todoist",
            connection_id=conn.id,
            local_entity_type="todo",
            local_entity_id=1,
            remote_entity_type="task",
            remote_entity_id="deleted-remote",
        )
        db.session.add(mapping)
        db.session.commit()

        with patch.object(
            TodoistClient, "get_task", side_effect=TodoistApiError(404, "Not Found")
        ):
            result = engine.reconcile("org-a", dry_run=True)

    assert result["missing_remote_tasks"] == 1
    assert result["updated_local_todos"] == 0


# ------------------------------------------------------------------
# Q1: _map_entities / _get_remote_id helpers
# ------------------------------------------------------------------


def test_map_projects_dry_run(sqlite_engine_ctx):
    """Q1: map_projects dry-run reports would_create without hitting API."""
    app, db, engine, _ = sqlite_engine_ctx

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        result = engine.map_projects(
            "org-a",
            entities=[{"entity_type": "course", "entity_id": 1, "name": "Intro to Python"}],
            dry_run=True,
        )

    assert result["created"] == 1
    assert result["skipped"] == 0
    assert result["details"][0]["action"] == "would_create"
    with app.app_context():
        assert engine.Mapping.query.count() == 0


def test_map_projects_live_and_get_project_id(sqlite_engine_ctx):
    """Q1: map_projects live creates mapping; get_project_id returns it."""
    app, db, engine, _ = sqlite_engine_ctx

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        with patch.object(TodoistClient, "create_project", return_value={"id": "proj-1"}):
            engine.map_projects(
                "org-a",
                entities=[{"entity_type": "course", "entity_id": 42, "name": "Py"}],
                dry_run=False,
            )
        project_id = engine.get_project_id("org-a", "test", "course", 42)

    assert project_id == "proj-1"


def test_map_sections_idempotent(sqlite_engine_ctx):
    """Q1: map_sections skips already-mapped entities."""
    app, db, engine, _ = sqlite_engine_ctx

    with app.app_context():
        with patch.object(TodoistClient, "list_projects", return_value=[]):
            engine.connect("org-a", api_token="tok")
        with patch.object(TodoistClient, "create_section", return_value={"id": "sec-1"}):
            engine.map_sections(
                "org-a",
                project_id="p1",
                entities=[{"entity_type": "chapter", "entity_id": 10, "name": "Ch1"}],
                dry_run=False,
            )
        # run again — should skip
        with patch.object(TodoistClient, "create_section") as mock_create:
            result = engine.map_sections(
                "org-a",
                project_id="p1",
                entities=[{"entity_type": "chapter", "entity_id": 10, "name": "Ch1"}],
                dry_run=False,
            )
        assert mock_create.call_count == 0
        assert result["skipped"] == 1
        assert engine.get_section_id("org-a", "test", "chapter", 10) == "sec-1"
