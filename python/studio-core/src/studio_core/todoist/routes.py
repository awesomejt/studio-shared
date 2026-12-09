"""Flask-restx namespace factory for Todoist integration routes."""

from __future__ import annotations

import logging

from flask import request
from flask_restx import Namespace, Resource, fields

_log = logging.getLogger("studio.todoist.routes")

__all__ = ["make_namespace"]

_ENVIRONMENTS = ("test", "prod")


def make_namespace(engine, *, path: str = "/integrations/todoist") -> Namespace:
    """Return a flask-restx Namespace wired to *engine*.

    Mount it via api.add_namespace(ns) in your app factory.
    """
    ns = Namespace(path.strip("/"), description="Todoist integration")

    status_model = ns.model(
        "TodoistStatus",
        {
            "provider": fields.String,
            "organization": fields.String,
            "environment": fields.String,
            "connected": fields.Boolean,
            "has_token": fields.Boolean,
            "reachable": fields.Boolean,
            "project_count": fields.Integer,
            "error": fields.String,
        },
    )

    connect_req = ns.model(
        "TodoistConnectRequest",
        {
            "organization": fields.String(required=True),
            "environment": fields.String(required=False, enum=list(_ENVIRONMENTS)),
            "account_label": fields.String(required=False),
            "api_token": fields.String(required=False),
        },
    )

    sync_req = ns.model(
        "TodoistSyncRequest",
        {
            "organization": fields.String(required=True),
            "environment": fields.String(required=False, enum=list(_ENVIRONMENTS)),
            "dry_run": fields.Boolean(required=False, default=True),
        },
    )

    @ns.route("/status")
    class _Status(Resource):
        @ns.doc(
            params={
                "organization": {"description": "Organization key", "required": True},
                "environment": {"description": "test or prod", "required": False},
            }
        )
        @ns.marshal_with(status_model)
        def get(self):
            org = (
                request.args.get("organization")
                or request.headers.get("X-Organization")
                or ""
            ).strip()
            if not org:
                ns.abort(400, "organization query parameter or X-Organization header is required")
            try:
                env = engine.normalize_env(request.args.get("environment"))
                return engine.status(org, env), 200
            except ValueError as exc:
                ns.abort(400, str(exc))

    @ns.route("/connect")
    class _Connect(Resource):
        @ns.expect(connect_req)
        def post(self):
            data = request.get_json() or {}
            org = (
                data.get("organization") or request.headers.get("X-Organization") or ""
            ).strip()
            if not org:
                ns.abort(400, "organization is required")
            try:
                env = engine.normalize_env(data.get("environment"))
                return engine.connect(
                    organization=org,
                    environment=env,
                    account_label=data.get("account_label"),
                    api_token=data.get("api_token"),
                ), 200
            except ValueError as exc:
                ns.abort(400, str(exc))
            except Exception as exc:
                _log.error("Todoist upstream error: %s", exc)
                ns.abort(502, "Todoist service unavailable")

    @ns.route("/disconnect")
    class _Disconnect(Resource):
        @ns.expect(connect_req)
        def post(self):
            data = request.get_json() or {}
            org = (
                data.get("organization") or request.headers.get("X-Organization") or ""
            ).strip()
            if not org:
                ns.abort(400, "organization is required")
            try:
                env = engine.normalize_env(data.get("environment"))
                return engine.disconnect(org, env), 200
            except ValueError as exc:
                ns.abort(400, str(exc))

    @ns.route("/sync")
    class _Sync(Resource):
        @ns.expect(sync_req)
        def post(self):
            data = request.get_json() or {}
            org = (
                data.get("organization") or request.headers.get("X-Organization") or ""
            ).strip()
            if not org:
                ns.abort(400, "organization is required")
            try:
                env = engine.normalize_env(data.get("environment"))
                return engine.sync(
                    organization=org,
                    environment=env,
                    dry_run=bool(data.get("dry_run", True)),
                ), 200
            except ValueError as exc:
                ns.abort(400, str(exc))
            except Exception as exc:
                _log.error("Todoist upstream error: %s", exc)
                ns.abort(502, "Todoist service unavailable")

    @ns.route("/reconcile")
    class _Reconcile(Resource):
        @ns.expect(sync_req)
        def post(self):
            data = request.get_json() or {}
            org = (
                data.get("organization") or request.headers.get("X-Organization") or ""
            ).strip()
            if not org:
                ns.abort(400, "organization is required")
            try:
                env = engine.normalize_env(data.get("environment"))
                return engine.reconcile(
                    organization=org,
                    environment=env,
                    dry_run=bool(data.get("dry_run", True)),
                ), 200
            except ValueError as exc:
                ns.abort(400, str(exc))
            except Exception as exc:
                _log.error("Todoist upstream error: %s", exc)
                ns.abort(502, "Todoist service unavailable")

    map_projects_req = ns.model(
        "TodoistMapProjectsRequest",
        {
            "organization": fields.String(required=True),
            "environment": fields.String(required=False, enum=list(_ENVIRONMENTS)),
            "dry_run": fields.Boolean(required=False, default=True),
            "entities": fields.List(
                fields.Raw,
                required=True,
                description=(
                    "List of {entity_type, entity_id, name} dicts "
                    "to map to Todoist projects"
                ),
            ),
        },
    )

    @ns.route("/map-projects")
    class _MapProjects(Resource):
        @ns.expect(map_projects_req)
        def post(self):
            """Create Todoist projects for unmapped entities (e.g. courses)."""
            data = request.get_json() or {}
            org = (
                data.get("organization") or request.headers.get("X-Organization") or ""
            ).strip()
            if not org:
                ns.abort(400, "organization is required")
            entities = data.get("entities")
            if not isinstance(entities, list):
                ns.abort(400, "entities must be a list")
            try:
                env = engine.normalize_env(data.get("environment"))
                return engine.map_projects(
                    organization=org,
                    environment=env,
                    entities=entities,
                    dry_run=bool(data.get("dry_run", True)),
                ), 200
            except ValueError as exc:
                ns.abort(400, str(exc))
            except Exception as exc:
                _log.error("Todoist upstream error: %s", exc)
                ns.abort(502, "Todoist service unavailable")

    return ns
