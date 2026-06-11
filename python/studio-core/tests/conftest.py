"""Shared fixtures. Current tests run offline against SQLite in-memory; DB-backed
factories that need Postgres parity will move to the compose ``postgres`` service as
they land."""

from __future__ import annotations

import pytest
from flask import Flask
from flask_sqlalchemy import SQLAlchemy


@pytest.fixture
def app_db():
    """A throwaway Flask app + SQLAlchemy bound to in-memory SQLite.

    Yields ``(app, db)`` so a test can build a model factory, create the schema, and
    exercise it inside an app context.
    """
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db = SQLAlchemy(app)
    yield app, db
