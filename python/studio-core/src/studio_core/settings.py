"""Settings subsystem: per-app key/value configuration model and CRUD namespace.

Settings are global per app (not org-scoped) — they represent app-level configuration
like default instructors or preferred platforms. Mutations are audited.

Extracted from the monorepo's routes_settings.py and models.py.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

__all__ = ["make_setting_model", "seed_defaults", "make_namespace"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def make_setting_model(db):
    """Build a Setting model bound to the app's db.

    Simple key/value store where ``value`` is JSON (any serializable type). The ``key``
    is the primary key (string). No org scoping — settings are per-app config.

    Usage::

        Setting = settings.make_setting_model(db)
    """

    class Setting(db.Model):
        __tablename__ = "settings"

        key = db.Column(db.String(100), primary_key=True)
        value = db.Column(db.JSON, nullable=False)
        description = db.Column(db.Text)
        updated_at = db.Column(db.DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

        def __repr__(self) -> str:  # pragma: no cover
            return f"<Setting {self.key!r}>"

    return Setting


def seed_defaults(db, Setting, defaults: dict[str, tuple[Any, str | None]]) -> None:
    """Upsert default settings if they don't already exist.

    Runs at app startup to ensure required settings are present. Existing values are
    left untouched (idempotent).

    Args:
        defaults: mapping of ``{key: (value, description)}``

    Usage::

        settings.seed_defaults(db, Setting, {
            "default_instructor": (None, "Default instructor JSON applied on creation"),
            "preferred_platform": ("youtube", "Default publishing platform"),
        })
    """
    with db.session.no_autoflush:
        for key, (value, desc) in defaults.items():
            if db.session.get(Setting, key) is None:
                db.session.add(Setting(key=key, value=value, description=desc))
    db.session.commit()


def make_namespace(db, Setting, record, *, path: str = "/settings"):
    """Build a flask-restx Namespace for settings CRUD.

    Routes::

        GET  /settings/          list all settings
        GET  /settings/{key}     get one
        PUT  /settings/{key}     update value (and optionally description)

    Keys must be seeded at startup via seed_defaults; create/delete are not exposed
    (settings are managed by the app, not by API callers).

    Mount with::

        api.add_namespace(settings.make_namespace(db, Setting, record))
    """
    from flask_restx import Namespace, Resource, fields

    from .orgs import request_organization

    ns = Namespace("settings", description="Application settings", path=path)

    setting_model = ns.model(
        "Setting",
        {
            "key": fields.String(readonly=True),
            "value": fields.Raw(description="JSON value"),
            "description": fields.String,
            "updated_at": fields.DateTime(dt_format="iso8601", readonly=True),
        },
    )
    update_model = ns.model(
        "SettingUpdate",
        {
            "value": fields.Raw(required=True, description="New JSON value"),
            "description": fields.String,
        },
    )

    def _snapshot(setting: Any) -> dict:
        return {"key": setting.key, "value": setting.value, "description": setting.description}

    @ns.route("/")
    class SettingList(Resource):
        @ns.doc("list_settings")
        @ns.marshal_list_with(setting_model)
        def get(self):
            return Setting.query.order_by(Setting.key).all()

    @ns.route("/<string:key>")
    @ns.response(404, "Not found")
    class SettingDetail(Resource):
        @ns.doc("get_setting")
        @ns.marshal_with(setting_model)
        def get(self, key):
            setting = db.session.get(Setting, key)
            if not setting:
                ns.abort(404, "Setting not found")
            return setting

        @ns.doc("update_setting")
        @ns.expect(update_model)
        @ns.marshal_with(setting_model)
        def put(self, key):
            from flask import request as req

            setting = db.session.get(Setting, key)
            if not setting:
                ns.abort(404, "Setting not found")
            before = _snapshot(setting)
            data = req.get_json() or {}
            if "value" not in data:
                ns.abort(400, "value is required")
            setting.value = data["value"]
            if "description" in data:
                setting.description = data["description"]
            record(
                organization=request_organization(),
                entity_type="setting",
                entity_id=setting.key,
                action="updated",
                before=before,
                after=_snapshot(setting),
            )
            db.session.commit()
            return setting

    return ns
