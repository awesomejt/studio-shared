"""SQLAlchemy model factories for Todoist integration tables.

Consumers call make_*_model(db) to get the class, then pass it to
TodoistEngine. This keeps Alembic autogenerate working per-app.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import UniqueConstraint

__all__ = ["make_connection_model", "make_mapping_model", "make_sync_state_model"]

_ENVIRONMENTS = ("test", "prod")


def make_connection_model(db):
    """Returns an IntegrationConnection ORM class bound to *db*."""

    class IntegrationConnection(db.Model):
        __tablename__ = "integration_connections"

        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(100), nullable=False, index=True)
        provider = db.Column(db.String(50), nullable=False, default="todoist", index=True)
        environment = db.Column(
            db.String(20), nullable=False, default="test", index=True
        )
        account_label = db.Column(db.String(255))
        api_token = db.Column(db.Text)  # plaintext fallback; prefer env var
        is_active = db.Column(db.Boolean, nullable=False, default=True)
        created_at = db.Column(
            db.DateTime(timezone=True), default=lambda: datetime.now(UTC)
        )
        updated_at = db.Column(
            db.DateTime(timezone=True),
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
        )

    return IntegrationConnection


def make_mapping_model(db, Connection):
    """Returns an IntegrationMapping ORM class with FK → Connection."""

    class IntegrationMapping(db.Model):
        __tablename__ = "integration_mappings"
        __table_args__ = (
            UniqueConstraint(
                "organization", "provider", "connection_id",
                "local_entity_type", "local_entity_id", "remote_entity_type",
                name="uq_integration_mappings_entity",
            ),
        )

        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(100), nullable=False, index=True)
        provider = db.Column(db.String(50), nullable=False, default="todoist", index=True)
        connection_id = db.Column(
            db.Integer,
            db.ForeignKey(f"{Connection.__tablename__}.id"),
            nullable=False,
            index=True,
        )
        local_entity_type = db.Column(db.String(50), nullable=False, index=True)
        local_entity_id = db.Column(db.Integer, nullable=False, index=True)
        remote_entity_type = db.Column(db.String(50), nullable=False)
        remote_entity_id = db.Column(db.String(100), nullable=False, index=True)
        last_synced_at = db.Column(db.DateTime(timezone=True))
        last_local_version = db.Column(db.DateTime(timezone=True))
        last_remote_version = db.Column(db.DateTime(timezone=True))
        created_at = db.Column(
            db.DateTime(timezone=True), default=lambda: datetime.now(UTC)
        )
        updated_at = db.Column(
            db.DateTime(timezone=True),
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
        )

    return IntegrationMapping


def make_sync_state_model(db, Connection):
    """Returns an IntegrationSyncState ORM class with FK → Connection."""

    class IntegrationSyncState(db.Model):
        __tablename__ = "integration_sync_state"

        id = db.Column(db.Integer, primary_key=True)
        organization = db.Column(db.String(100), nullable=False, index=True)
        provider = db.Column(db.String(50), nullable=False, default="todoist", index=True)
        connection_id = db.Column(
            db.Integer,
            db.ForeignKey(f"{Connection.__tablename__}.id"),
            nullable=False,
            index=True,
        )
        cursor = db.Column(db.Text)
        last_pull_at = db.Column(db.DateTime(timezone=True))
        last_push_at = db.Column(db.DateTime(timezone=True))
        last_error = db.Column(db.Text)
        created_at = db.Column(
            db.DateTime(timezone=True), default=lambda: datetime.now(UTC)
        )
        updated_at = db.Column(
            db.DateTime(timezone=True),
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
        )

    return IntegrationSyncState
