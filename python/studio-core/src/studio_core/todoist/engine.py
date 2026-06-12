"""Todoist sync engine — domain-free.

The engine operates on TodoProxy objects returned by a TodoSource. Consumers
implement TodoSource to bridge their own ORM models; the engine never imports
any domain-specific model.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from .client import TodoistClient

__all__ = ["TodoProxy", "TodoSource", "TodoistEngine"]

_ENVIRONMENTS = ("test", "prod")


@dataclass
class TodoProxy:
    """Lightweight view of a local todo, decoupled from any ORM model."""

    id: int
    title: str
    is_completed: bool
    updated_at: datetime | None = None
    project_id: str | None = None  # remote Todoist project ID, if already mapped


@runtime_checkable
class TodoSource(Protocol):
    """Interface a consumer provides so the engine can list and mutate todos."""

    def list_todos(self, organization: str) -> list[TodoProxy]:
        """Return all todos belonging to *organization* (across all envs)."""
        ...

    def get_todo(self, todo_id: int) -> TodoProxy | None:
        """Return a single todo by id, or None if not found."""
        ...

    def update_todo(self, todo_id: int, *, title: str, is_completed: bool) -> None:
        """Persist title/is_completed changes; called inside an active session."""
        ...


class TodoistEngine:
    """Facade over Todoist operations, wired to consumer's db + ORM models.

    All methods must be called inside a Flask application context.
    """

    def __init__(
        self,
        db,
        Connection,
        Mapping,
        SyncState,
        *,
        todo_source: TodoSource,
        get_env_token,
    ) -> None:
        """
        Args:
            db: Flask-SQLAlchemy extension object.
            Connection: IntegrationConnection model class.
            Mapping: IntegrationMapping model class.
            SyncState: IntegrationSyncState model class.
            todo_source: Implements TodoSource protocol.
            get_env_token: Callable(environment: str) -> str | None — returns
                the app-config token for an environment, used when no explicit
                token is provided.
        """
        self.db = db
        self.Connection = Connection
        self.Mapping = Mapping
        self.SyncState = SyncState
        self.todo_source = todo_source
        self.get_env_token = get_env_token

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _normalize_env(self, environment: str | None) -> str:
        env = (environment or "test").lower()
        if env not in _ENVIRONMENTS:
            raise ValueError(f"environment must be one of {', '.join(_ENVIRONMENTS)}")
        return env

    def _get_connection(self, organization: str, environment: str):
        return (
            self.Connection.query.filter_by(
                organization=organization,
                provider="todoist",
                environment=environment,
                is_active=True,
            ).first()
        )

    def _resolve_token(
        self, connection, environment: str, explicit_token: str | None = None
    ) -> str | None:
        if explicit_token:
            return explicit_token.strip()
        if connection and connection.api_token:
            return connection.api_token
        return self.get_env_token(environment) or None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def connect(
        self,
        organization: str,
        environment: str = "test",
        account_label: str | None = None,
        api_token: str | None = None,
    ) -> dict:
        env = self._normalize_env(environment)
        token = self._resolve_token(None, env, api_token)
        if not token:
            raise ValueError(
                "No Todoist API token provided and no environment token configured"
            )

        client = TodoistClient(token)
        projects = client.list_projects()

        connection = self.Connection.query.filter_by(
            organization=organization, provider="todoist", environment=env
        ).first()

        if not connection:
            connection = self.Connection(
                organization=organization, provider="todoist", environment=env
            )
            self.db.session.add(connection)

        if account_label is not None:
            connection.account_label = account_label
        if api_token:
            connection.api_token = api_token.strip()
        connection.is_active = True
        connection.updated_at = datetime.now(UTC)

        self.db.session.flush()

        sync_state = self.SyncState.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
        ).first()
        if not sync_state:
            sync_state = self.SyncState(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
            )
            self.db.session.add(sync_state)

        self.db.session.commit()
        return {
            "connected": True,
            "environment": env,
            "organization": organization,
            "project_count": len(projects),
            "connection_id": connection.id,
        }

    def disconnect(self, organization: str, environment: str = "test") -> dict:
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            return {"disconnected": False, "message": "No active Todoist connection found"}

        connection.is_active = False
        connection.updated_at = datetime.now(UTC)
        self.db.session.commit()
        return {"disconnected": True, "connection_id": connection.id}

    def status(self, organization: str, environment: str = "test") -> dict:
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        token = self._resolve_token(connection, env)

        result: dict = {
            "provider": "todoist",
            "organization": organization,
            "environment": env,
            "connected": bool(connection),
            "has_token": bool(token),
            "reachable": False,
            "project_count": 0,
        }

        if token:
            try:
                projects = TodoistClient(token).list_projects()
                result["reachable"] = True
                result["project_count"] = len(projects)
            except Exception as exc:
                result["error"] = str(exc)

        return result

    def sync(
        self,
        organization: str,
        environment: str = "test",
        dry_run: bool = True,
    ) -> dict:
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            raise ValueError(
                "Todoist is not connected for this organization and environment"
            )

        token = self._resolve_token(connection, env)
        if not token:
            raise ValueError("No Todoist API token available for sync")

        client = TodoistClient(token)
        todos = self.todo_source.list_todos(organization)
        now = datetime.now(UTC)

        report: dict = {
            "organization": organization,
            "environment": env,
            "dry_run": bool(dry_run),
            "local_todos": len(todos),
            "created_remote_tasks": 0,
            "updated_remote_tasks": 0,
            "closed_remote_tasks": 0,
            "reopened_remote_tasks": 0,
        }

        for todo in todos:
            mapping = self.Mapping.query.filter_by(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type="todo",
                local_entity_id=todo.id,
                remote_entity_type="task",
            ).first()

            if not mapping:
                report["created_remote_tasks"] += 1
                if not dry_run:
                    created = client.create_task(todo.title, project_id=todo.project_id)
                    mapping = self.Mapping(
                        organization=organization,
                        provider="todoist",
                        connection_id=connection.id,
                        local_entity_type="todo",
                        local_entity_id=todo.id,
                        remote_entity_type="task",
                        remote_entity_id=str(created.get("id")),
                        last_synced_at=now,
                        last_local_version=todo.updated_at,
                    )
                    self.db.session.add(mapping)
                continue

            report["updated_remote_tasks"] += 1
            if dry_run:
                continue

            client.update_task_content(mapping.remote_entity_id, todo.title)
            if todo.is_completed:
                client.close_task(mapping.remote_entity_id)
                report["closed_remote_tasks"] += 1
            else:
                client.reopen_task(mapping.remote_entity_id)
                report["reopened_remote_tasks"] += 1

            mapping.last_synced_at = now
            mapping.last_local_version = todo.updated_at

        sync_state = self.SyncState.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
        ).first()
        if sync_state:
            sync_state.last_push_at = now
            sync_state.last_error = None

        if not dry_run:
            self.db.session.commit()

        return report

    def map_projects(
        self,
        organization: str,
        environment: str = "test",
        *,
        entities: list[dict],
        dry_run: bool = True,
    ) -> dict:
        """Ensure each entity in *entities* has a Todoist project mapping.

        Each entity dict must have keys:
            entity_type: str  (e.g. "course")
            entity_id:   int
            name:        str  (Todoist project name to create if needed)

        Returns a report with created/skipped counts and per-entity details.
        """
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            raise ValueError(
                "Todoist is not connected for this organization and environment"
            )

        token = self._resolve_token(connection, env)
        if not token:
            raise ValueError("No Todoist API token available")

        client = TodoistClient(token)
        now = datetime.now(UTC)

        report: dict = {
            "organization": organization,
            "environment": env,
            "dry_run": bool(dry_run),
            "created": 0,
            "skipped": 0,
            "details": [],
        }

        for entity in entities:
            entity_type = entity["entity_type"]
            entity_id = int(entity["entity_id"])
            name = entity["name"]

            existing = self.Mapping.query.filter_by(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="project",
            ).first()

            if existing:
                report["skipped"] += 1
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "skipped",
                    "remote_project_id": existing.remote_entity_id,
                })
                continue

            report["created"] += 1
            if dry_run:
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "would_create",
                    "name": name,
                })
                continue

            project = client.create_project(name)
            remote_project_id = str(project.get("id", ""))
            mapping = self.Mapping(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="project",
                remote_entity_id=remote_project_id,
                last_synced_at=now,
                last_local_version=now,
            )
            self.db.session.add(mapping)
            report["details"].append({
                "entity_type": entity_type,
                "entity_id": entity_id,
                "action": "created",
                "remote_project_id": remote_project_id,
                "name": name,
            })

        if not dry_run:
            self.db.session.commit()

        return report

    def get_project_id(
        self,
        organization: str,
        environment: str,
        entity_type: str,
        entity_id: int,
    ) -> str | None:
        """Return the remote Todoist project ID for the given entity, or None."""
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            return None
        mapping = self.Mapping.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
            local_entity_type=entity_type,
            local_entity_id=entity_id,
            remote_entity_type="project",
        ).first()
        return mapping.remote_entity_id if mapping else None

    def map_sections(
        self,
        organization: str,
        environment: str = "test",
        *,
        project_id: str,
        entities: list[dict],
        dry_run: bool = True,
    ) -> dict:
        """Ensure each entity in *entities* has a Todoist Section mapping within *project_id*.

        Each entity dict must have:
            entity_type: str  (e.g. "chapter")
            entity_id:   int
            name:        str  (Section name to create if not mapped)

        Returns a report with created/skipped counts and per-entity details.
        """
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            raise ValueError("Todoist is not connected for this organization and environment")

        token = self._resolve_token(connection, env)
        if not token:
            raise ValueError("No Todoist API token available")

        client = TodoistClient(token)
        now = datetime.now(UTC)

        report: dict = {
            "organization": organization,
            "environment": env,
            "dry_run": bool(dry_run),
            "project_id": project_id,
            "created": 0,
            "skipped": 0,
            "details": [],
        }

        for entity in entities:
            entity_type = entity["entity_type"]
            entity_id = int(entity["entity_id"])
            name = entity["name"]

            existing = self.Mapping.query.filter_by(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="section",
            ).first()

            if existing:
                report["skipped"] += 1
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "skipped",
                    "remote_section_id": existing.remote_entity_id,
                })
                continue

            report["created"] += 1
            if dry_run:
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "would_create",
                    "name": name,
                })
                continue

            section = client.create_section(name, project_id)
            remote_section_id = str(section.get("id", ""))
            mapping = self.Mapping(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="section",
                remote_entity_id=remote_section_id,
                last_synced_at=now,
                last_local_version=now,
            )
            self.db.session.add(mapping)
            report["details"].append({
                "entity_type": entity_type,
                "entity_id": entity_id,
                "action": "created",
                "remote_section_id": remote_section_id,
                "name": name,
            })

        if not dry_run:
            self.db.session.commit()

        return report

    def get_section_id(
        self,
        organization: str,
        environment: str,
        entity_type: str,
        entity_id: int,
    ) -> str | None:
        """Return the remote Todoist section ID for the given entity, or None."""
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            return None
        mapping = self.Mapping.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
            local_entity_type=entity_type,
            local_entity_id=entity_id,
            remote_entity_type="section",
        ).first()
        return mapping.remote_entity_id if mapping else None

    def map_tasks(
        self,
        organization: str,
        environment: str = "test",
        *,
        project_id: str,
        entities: list[dict],
        dry_run: bool = True,
    ) -> dict:
        """Ensure each entity in *entities* has a Todoist Task mapping.

        Each entity dict must have:
            entity_type:  str  (e.g. "lesson")
            entity_id:    int
            name:         str  (task content)
            section_id:   str | None  (Todoist section ID, optional)
            parent_id:    str | None  (Todoist parent task ID for subtasks)

        Returns a report with created/skipped counts and per-entity details.
        """
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            raise ValueError("Todoist is not connected for this organization and environment")

        token = self._resolve_token(connection, env)
        if not token:
            raise ValueError("No Todoist API token available")

        client = TodoistClient(token)
        now = datetime.now(UTC)

        report: dict = {
            "organization": organization,
            "environment": env,
            "dry_run": bool(dry_run),
            "project_id": project_id,
            "created": 0,
            "skipped": 0,
            "details": [],
        }

        for entity in entities:
            entity_type = entity["entity_type"]
            entity_id = int(entity["entity_id"])
            name = entity["name"]
            section_id = entity.get("section_id")
            parent_id = entity.get("parent_id")

            existing = self.Mapping.query.filter_by(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="task",
            ).first()

            if existing:
                report["skipped"] += 1
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "skipped",
                    "remote_task_id": existing.remote_entity_id,
                })
                continue

            report["created"] += 1
            if dry_run:
                report["details"].append({
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "action": "would_create",
                    "name": name,
                    "section_id": section_id,
                    "parent_id": parent_id,
                })
                continue

            task = client.create_task(
                name,
                project_id=project_id,
                section_id=section_id,
                parent_id=parent_id,
            )
            remote_task_id = str(task.get("id", ""))
            mapping = self.Mapping(
                organization=organization,
                provider="todoist",
                connection_id=connection.id,
                local_entity_type=entity_type,
                local_entity_id=entity_id,
                remote_entity_type="task",
                remote_entity_id=remote_task_id,
                last_synced_at=now,
                last_local_version=now,
            )
            self.db.session.add(mapping)
            report["details"].append({
                "entity_type": entity_type,
                "entity_id": entity_id,
                "action": "created",
                "remote_task_id": remote_task_id,
                "name": name,
            })

        if not dry_run:
            self.db.session.commit()

        return report

    def get_task_id(
        self,
        organization: str,
        environment: str,
        entity_type: str,
        entity_id: int,
    ) -> str | None:
        """Return the remote Todoist task ID for the given entity, or None."""
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            return None
        mapping = self.Mapping.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
            local_entity_type=entity_type,
            local_entity_id=entity_id,
            remote_entity_type="task",
        ).first()
        return mapping.remote_entity_id if mapping else None

    def reconcile(
        self,
        organization: str,
        environment: str = "test",
        dry_run: bool = True,
    ) -> dict:
        env = self._normalize_env(environment)
        connection = self._get_connection(organization, env)
        if not connection:
            raise ValueError(
                "Todoist is not connected for this organization and environment"
            )

        token = self._resolve_token(connection, env)
        if not token:
            raise ValueError("No Todoist API token available for reconciliation")

        client = TodoistClient(token)
        now = datetime.now(UTC)

        mappings = self.Mapping.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
            local_entity_type="todo",
            remote_entity_type="task",
        ).all()

        report: dict = {
            "organization": organization,
            "environment": env,
            "dry_run": bool(dry_run),
            "mapped_todos": len(mappings),
            "updated_local_todos": 0,
            "missing_remote_tasks": 0,
        }

        for mapping in mappings:
            todo = self.todo_source.get_todo(mapping.local_entity_id)
            if not todo:
                continue

            try:
                remote_task = client.get_task(mapping.remote_entity_id)
            except Exception as exc:
                if "404" in str(exc):
                    report["missing_remote_tasks"] += 1
                    continue
                raise

            remote_title = (remote_task.get("content") or "").strip()
            remote_done = bool(remote_task.get("is_completed", False))
            has_changes = (todo.title != remote_title) or (bool(todo.is_completed) != remote_done)

            if not has_changes:
                if not dry_run:
                    mapping.last_synced_at = now
                    mapping.last_remote_version = now
                continue

            report["updated_local_todos"] += 1
            if dry_run:
                continue

            self.todo_source.update_todo(
                mapping.local_entity_id,
                title=remote_title or todo.title,
                is_completed=remote_done,
            )
            mapping.last_synced_at = now
            mapping.last_remote_version = now

        sync_state = self.SyncState.query.filter_by(
            organization=organization,
            provider="todoist",
            connection_id=connection.id,
        ).first()
        if sync_state:
            sync_state.last_pull_at = now
            sync_state.last_error = None

        if not dry_run:
            self.db.session.commit()

        return report

    def reconcile_all(self, dry_run: bool = False) -> dict:
        """Reconcile every active Todoist connection. Used by the scheduler."""
        connections = self.Connection.query.filter_by(
            provider="todoist", is_active=True
        ).all()

        report: dict = {
            "dry_run": bool(dry_run),
            "active_connections": len(connections),
            "reconciled_connections": 0,
            "failed_connections": 0,
            "updated_local_todos": 0,
            "missing_remote_tasks": 0,
        }

        for connection in connections:
            try:
                cr = self.reconcile(
                    organization=connection.organization,
                    environment=connection.environment,
                    dry_run=dry_run,
                )
                report["reconciled_connections"] += 1
                report["updated_local_todos"] += int(cr.get("updated_local_todos", 0))
                report["missing_remote_tasks"] += int(cr.get("missing_remote_tasks", 0))
            except Exception as exc:
                self.db.session.rollback()
                report["failed_connections"] += 1

                sync_state = self.SyncState.query.filter_by(
                    organization=connection.organization,
                    provider="todoist",
                    connection_id=connection.id,
                ).first()
                if not sync_state:
                    sync_state = self.SyncState(
                        organization=connection.organization,
                        provider="todoist",
                        connection_id=connection.id,
                    )
                    self.db.session.add(sync_state)

                sync_state.last_pull_at = datetime.now(UTC)
                sync_state.last_error = str(exc)
                self.db.session.commit()

        return report
