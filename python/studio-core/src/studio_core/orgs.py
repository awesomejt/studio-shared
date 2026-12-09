"""Tenancy: the ``Organization`` model factory and request-scope resolution.

Extracted from the monorepo's ``utils.py``. Apps own their ``db`` (a Flask-SQLAlchemy
instance) and call ``make_organization_model(db)`` to materialize the table in their own
schema. Request scoping reads the tenant from the request, defaulting to ``default``.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from flask import request

from .enums import DEFAULT_ORGANIZATION, normalize_org_key

__all__ = ["slugify", "unique_slug", "request_organization", "make_organization_model"]


def slugify(text: str) -> str:
    """Lowercase, collapse non-alphanumerics to single hyphens, trim hyphens.

    Identical behavior to the monorepo's ``utils.slugify``.
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def unique_slug(
    model,
    title: str,
    *,
    scope_filters: dict | None = None,
    exclude_id: int | None = None,
    fallback: str = "item",
) -> str:
    """Return a slug unique for *model* within *scope_filters*.

    Appends ``-1``, ``-2``, ... on collision. When updating an existing row,
    pass ``exclude_id`` so the row doesn't collide with itself.
    """
    base = slugify(title) or fallback
    filters = dict(scope_filters or {})
    candidate = base
    n = 1
    while True:
        q = model.query.filter_by(slug=candidate, **filters)
        if exclude_id is not None:
            q = q.filter(model.id != exclude_id)
        if not q.first():
            return candidate
        candidate = f"{base}-{n}"
        n += 1


def request_organization() -> str:
    """Resolve the organization for the current request.

    Precedence (per ARCHITECTURE.md): ``X-Organization`` header, then ``?organization=``
    query arg, then ``default``. Always returns a normalized key.
    """
    header = request.headers.get("X-Organization")
    if header is not None and header.strip():
        return normalize_org_key(header)
    return normalize_org_key(request.args.get("organization", DEFAULT_ORGANIZATION))


def _utcnow() -> datetime:
    return datetime.now(UTC)


def make_organization_model(db):
    """Build an ``Organization`` model bound to the app's ``db``.

    First-class tenant: ``key`` (the slug shared by convention across apps),
    ``display_name`` and a ``settings`` JSON blob. The app owns migrations; this only
    declares the shape so the three apps don't drift.
    """

    class Organization(db.Model):
        __tablename__ = "organizations"

        id = db.Column(db.Integer, primary_key=True)
        key = db.Column(db.String(100), nullable=False, unique=True)
        display_name = db.Column(db.String(255), nullable=False)
        settings = db.Column(db.JSON, nullable=False, default=dict)
        created_at = db.Column(db.DateTime(timezone=True), default=_utcnow)
        updated_at = db.Column(db.DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

        def __repr__(self) -> str:  # pragma: no cover - debug aid
            return f"<Organization {self.key!r}>"

    return Organization
