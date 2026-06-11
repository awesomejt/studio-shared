"""Shared fixtures.

Unit tests run offline against SQLite in-memory. Integration tests (tests/integration/)
run against Postgres via compose and skip automatically when DATABASE_URL is not set.
"""

from __future__ import annotations

import pytest
from flask import Flask
from flask_sqlalchemy import SQLAlchemy


@pytest.fixture
def app_db():
    """Throwaway Flask app + SQLAlchemy bound to in-memory SQLite.

    Yields ``(app, db)`` — call ``db.create_all()`` inside the app context after
    building your models if you need the schema, then exercise via ``app.test_client()``.
    """
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db = SQLAlchemy(app)
    yield app, db


@pytest.fixture
def restx_app_db():
    """Flask app + SQLAlchemy + flask-restx Api wired up for namespace tests."""
    from flask_restx import Api

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["TESTING"] = True
    db = SQLAlchemy(app)
    api = Api(app, doc=False)
    yield app, db, api
