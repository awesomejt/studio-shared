"""App factory: create_studio_app wires a consumer's db and namespaces into a Flask app.

The factory reads configuration from environment variables (12-factor), so apps stay
portable across local Docker, CI, and k3s without code changes.
"""

from __future__ import annotations

import os

from flask import Flask
from flask_restx import Api

from .observability import register_healthz, register_metrics, setup_json_logging

__all__ = ["create_studio_app", "read_config", "to_bool"]


def to_bool(val: str | bool | None, default: bool = False) -> bool:
    """Convert an env-var string (or bool) to a Python bool.

    Truthy strings: "1", "true", "yes", "on" (case-insensitive).
    """
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    return val.strip().lower() in ("1", "true", "yes", "on")


def read_config() -> dict:
    """Read the standard env vars into a config dict.

    ``DATABASE_URL`` is required and raises ``RuntimeError`` if missing. All other
    vars have safe defaults (Todoist keys default to empty strings; scheduler defaults
    to disabled).
    """

    _to_bool = to_bool

    def _env_first(*names: str) -> str:
        for name in names:
            value = os.environ.get(name, "").strip()
            if value:
                return value
        return ""

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL environment variable is required")

    sync_env = (os.environ.get("TODOIST_SYNC_ENV") or "test").strip().lower()
    if sync_env not in ("test", "prod"):
        sync_env = "test"

    return {
        "DATABASE_URL": db_url,
        "SERVICE_NAME": os.environ.get("SERVICE_NAME", "studio-api"),
        "TODOIST_SYNC_ENV": sync_env,
        "TODOIST_TEST_API_TOKEN": _env_first("TODOIST_TEST_API_TOKEN", "TODO_API_DEV_TOKEN"),
        "TODOIST_PROD_API_TOKEN": _env_first("TODOIST_PROD_API_TOKEN", "TODO_API_PROD_TOKEN"),
        "TODOIST_RECONCILE_ENABLED": _to_bool(os.environ.get("TODOIST_RECONCILE_ENABLED")),
        "TODOIST_RECONCILE_DRY_RUN": _to_bool(os.environ.get("TODOIST_RECONCILE_DRY_RUN")),
        "TODOIST_RECONCILE_INTERVAL_SECONDS": int(
            os.environ.get("TODOIST_RECONCILE_INTERVAL_SECONDS", "60")
        ),
    }


def create_studio_app(
    db,
    *,
    extra_namespaces: list | None = None,
    title: str | None = None,
    api_version: str = "1.0",
    config: dict | None = None,
) -> Flask:
    """Create and configure a Flask app for a Creator Studio service.

    Reads ``DATABASE_URL`` (required) and optional vars from the environment via
    ``read_config()``, unless ``config`` is passed explicitly (useful in tests).

    Args:
        db:               The consumer's ``flask_sqlalchemy.SQLAlchemy`` instance.
                          Domain models must be defined *before* calling this factory so
                          Alembic's ``target_metadata`` is complete.
        extra_namespaces: ``flask_restx.Namespace`` objects to mount. Typically the
                          domain namespaces plus the core subsystem namespaces
                          (audit, todos, settings, todoist).
        title:            Swagger UI title. Defaults to SERVICE_NAME from env.
        api_version:      OpenAPI version string.
        config:           Override env-var config dict (for tests). Keys mirror
                          the return value of ``read_config()``.

    Returns:
        A fully wired Flask app ready to run or use with ``app.test_client()``.

    Usage::

        app = create_studio_app(
            db,
            extra_namespaces=[
                audit.make_namespace(db, AuditEvent),
                todos.make_namespace(db, TodoItem, record, lookup_parent=...),
                settings.make_namespace(db, Setting, record),
                videos_ns,      # domain namespace
            ],
        )
    """
    cfg = config if config is not None else read_config()
    service_name: str = cfg.get("SERVICE_NAME", "studio-api")

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = cfg["DATABASE_URL"]
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config.update({k: v for k, v in cfg.items() if k != "DATABASE_URL"})

    db.init_app(app)

    setup_json_logging(service_name)

    api = Api(
        app,
        version=api_version,
        title=title or service_name,
        description=f"{service_name} API",
        doc="/",
    )

    for ns in extra_namespaces or []:
        api.add_namespace(ns)

    register_healthz(app, db)
    register_metrics(app)

    return app
