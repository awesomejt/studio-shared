from __future__ import annotations

import pytest

from studio_core.orgs import make_organization_model, request_organization, slugify, unique_slug


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Why Git Matters", "why-git-matters"),
        ("  Hello, World!  ", "hello-world"),
        ("a---b__c", "a-b-c"),
        ("UPPER case", "upper-case"),
    ],
)
def test_slugify(raw, expected):
    assert slugify(raw) == expected


def test_request_organization_prefers_header(app_db):
    app, _ = app_db
    with app.test_request_context(
        "/?organization=fromquery", headers={"X-Organization": "FromHeader"}
    ):
        assert request_organization() == "fromheader"


def test_request_organization_falls_back_to_query(app_db):
    app, _ = app_db
    with app.test_request_context("/?organization=Acme"):
        assert request_organization() == "acme"


def test_request_organization_defaults(app_db):
    app, _ = app_db
    with app.test_request_context("/"):
        assert request_organization() == "default"


def test_organization_model_factory_persists(app_db):
    app, db = app_db
    Organization = make_organization_model(db)
    with app.app_context():
        db.create_all()
        db.session.add(Organization(key="acme", display_name="Acme Corp", settings={"x": 1}))
        db.session.commit()

        org = db.session.query(Organization).filter_by(key="acme").one()
        assert org.display_name == "Acme Corp"
        assert org.settings == {"x": 1}
        assert org.created_at is not None


def test_unique_slug_handles_collisions_and_exclude_id(app_db):
    app, db = app_db

    class Item(db.Model):
        __tablename__ = "slug_test_items"
        id = db.Column(db.Integer, primary_key=True)
        org_id = db.Column(db.Integer, nullable=False)
        slug = db.Column(db.String(100), nullable=False)

    with app.app_context():
        db.create_all()
        first = Item(org_id=1, slug="hello-world")
        db.session.add(first)
        db.session.commit()

        assert unique_slug(Item, "Hello World", scope_filters={"org_id": 1}) == "hello-world-1"
        assert (
            unique_slug(Item, "Hello World", scope_filters={"org_id": 1}, exclude_id=first.id)
            == "hello-world"
        )
        assert unique_slug(Item, "Hello World", scope_filters={"org_id": 2}) == "hello-world"
        assert unique_slug(Item, "!!!", scope_filters={"org_id": 1}, fallback="video") == "video"
