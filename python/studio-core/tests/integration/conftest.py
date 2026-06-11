"""Integration test fixtures — require a running Postgres.

Tests here skip automatically when DATABASE_URL is not set so they are safe to
run in the standard ``uv run pytest`` invocation. Bring up Postgres first with:

    docker compose up -d postgres        # from python/studio-core/
    DATABASE_URL=postgresql://studio:studio@localhost:5435/studio_core_test \\
        uv run pytest tests/integration/ -v

Or run the fully isolated service:

    docker compose --profile test run --rm integration-tests
"""

from __future__ import annotations

import os

import pytest
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

_PG_URL = os.getenv("DATABASE_URL")


def pytest_collection_modifyitems(items):
    """Skip all integration tests when DATABASE_URL is not set."""
    if _PG_URL:
        return
    skip = pytest.mark.skip(reason="DATABASE_URL not set — skipping Postgres integration tests")
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(skip)


@pytest.fixture(scope="module")
def pg_app_db():
    """Flask app + SQLAlchemy bound to the Postgres test database.

    Drops and recreates all tables around each test module (module scope keeps it fast).
    """
    if not _PG_URL:
        pytest.skip("DATABASE_URL not set")

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = _PG_URL
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["TESTING"] = True
    db = SQLAlchemy(app)
    yield app, db
    # teardown: drop everything created by this module
    with app.app_context():
        db.drop_all()
