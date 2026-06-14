"""Audit subsystem: AuditEvent model factory, before/after recorder, and read namespace.

Extracted from the monorepo's routes_audit.py, domain.py, and models.py — with all
ContentItem coupling removed. Each consuming app calls make_audit_model(db) once to
define the table in its own schema, and make_recorder(db, AuditEvent) to get a bound
record() function it passes to its route handlers.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from flask import request

__all__ = ["current_actor", "make_audit_model", "make_recorder", "make_namespace"]


def current_actor() -> str:
    """Resolve the actor for the current request.

    Reads X-Actor header, then ?actor= query arg, then defaults to 'system'.
    Extracted from the monorepo's domain.current_actor.
    """
    actor = (request.headers.get("X-Actor") or request.args.get("actor") or "system").strip()
    return actor or "system"


def _utcnow() -> datetime:
    return datetime.now(UTC)


def make_audit_model(db):
    """Build an AuditEvent model bound to the app's SQLAlchemy db.

    Stores org-scoped, entity-typed change history with before/after JSON snapshots.
    Consumer creates the matching Alembic migration; this only declares the shape.

    Usage::

        AuditEvent = audit.make_audit_model(db)
        # define in models.py alongside domain models; include in Alembic target_metadata
    """

    class AuditEvent(db.Model):
        __tablename__ = "audit_events"

        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(100), nullable=False, default="default", index=True)
        entity_type = db.Column(db.String(50), nullable=False, index=True)
        entity_id = db.Column(db.String(100), nullable=False, index=True)
        action = db.Column(db.String(50), nullable=False)
        actor = db.Column(db.String(100), nullable=False, default="system")
        changes = db.Column(db.JSON, nullable=False, default=dict)
        created_at = db.Column(db.DateTime(timezone=True), default=_utcnow, index=True)

        def __repr__(self) -> str:  # pragma: no cover
            return f"<AuditEvent {self.entity_type}:{self.entity_id} {self.action}>"

    return AuditEvent


def make_recorder(db, AuditEvent):
    """Return a bound record() function for writing audit events within the current session.

    The returned function adds an AuditEvent row without committing; callers commit
    alongside their domain change so both land in one transaction.

    Usage::

        AuditEvent = audit.make_audit_model(db)
        record = audit.make_recorder(db, AuditEvent)
        # in route handlers:
        record(organization=org, entity_type="video", entity_id=v.id,
               action="updated", before=before_snap, after=after_snap)
        db.session.commit()
    """
    from .orgs import normalize_org_key

    def record(
        *,
        organization: str,
        entity_type: str,
        entity_id: Any,
        action: str,
        before: dict | None = None,
        after: dict | None = None,
    ) -> None:
        event = AuditEvent(
            organization=normalize_org_key(organization),
            entity_type=entity_type,
            entity_id=str(entity_id),
            action=action,
            actor=current_actor(),
            changes={"before": before, "after": after},
        )
        db.session.add(event)

    return record


def make_namespace(db, AuditEvent, *, path: str = "/audit"):
    """Build a flask-restx Namespace exposing the audit read API (read-only).

    Routes:
        GET /audit/            list (filterable by entity_type, entity_id, limit)
        GET /audit/{id}        get one

    Mount with::

        api.add_namespace(audit.make_namespace(db, AuditEvent))
    """
    from flask_restx import Namespace, Resource, fields

    from .orgs import request_organization

    ns = Namespace("audit", description="Audit trail and change history", path=path)

    event_model = ns.model(
        "AuditEvent",
        {
            "id": fields.Integer(readonly=True),
            "organization": fields.String,
            "entity_type": fields.String,
            "entity_id": fields.String,
            "action": fields.String,
            "actor": fields.String,
            "changes": fields.Raw,
            "created_at": fields.DateTime(dt_format="iso8601", readonly=True),
        },
    )

    @ns.route("/")
    class AuditEventList(Resource):
        @ns.doc("list_audit_events")
        @ns.param("entity_type", "Filter by entity type")
        @ns.param("entity_id", "Filter by entity ID")
        @ns.param("limit", "Max events to return (default 100, max 500)")
        @ns.marshal_list_with(event_model)
        def get(self):
            from flask import request as req

            org = request_organization()
            entity_type = (req.args.get("entity_type") or "").strip().lower()
            entity_id = (req.args.get("entity_id") or "").strip()
            limit = req.args.get("limit", default=100, type=int)
            limit = max(1, min(limit or 100, 500))

            q = AuditEvent.query.filter(AuditEvent.organization == org)
            if entity_type:
                q = q.filter(AuditEvent.entity_type == entity_type)
            if entity_id:
                q = q.filter(AuditEvent.entity_id == entity_id)

            return q.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(limit).all()

    @ns.route("/<int:event_id>")
    @ns.response(404, "Not found")
    class AuditEventDetail(Resource):
        @ns.doc("get_audit_event")
        @ns.marshal_with(event_model)
        def get(self, event_id):
            org = request_organization()
            event = db.session.get(AuditEvent, event_id)
            if not event or event.organization != org:
                ns.abort(404, "Audit event not found")
            return event

    return ns
