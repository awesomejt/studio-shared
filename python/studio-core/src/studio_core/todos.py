"""Todos subsystem: TodoItem model factory (pluggable FK) and full CRUD namespace.

Each app supplies the FK target so todos are strongly typed — a video's todos FK to
video_id, a course's todos FK to course_id. The namespace receives a lookup_parent
callback that validates org scope without this library knowing anything about the
consumer's domain models.

Extracted from the monorepo's routes_todos.py and models.py, with the
ContentItem/content_type coupling fully removed.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

__all__ = ["make_todo_model", "make_namespace"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def make_todo_model(db, *, target_table: str, target_col: str, fk_attr: str):
    """Build a TodoItem model with an FK to the consumer's entity table.

    Args:
        target_table: e.g. ``"videos"``
        target_col:   e.g. ``"id"``
        fk_attr:      column name on TodoItem, e.g. ``"video_id"``

    Usage::

        TodoItem = todos.make_todo_model(
            db, target_table="videos", target_col="id", fk_attr="video_id"
        )
    """
    fk_ref = f"{target_table}.{target_col}"

    attrs: dict[str, Any] = {
        "__tablename__": "todos",
        "id": db.Column(db.Integer, primary_key=True),
        fk_attr: db.Column(
            db.Integer,
            db.ForeignKey(fk_ref, ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        "title": db.Column(db.String(255), nullable=False),
        "is_completed": db.Column(db.Boolean, nullable=False, default=False),
        "created_at": db.Column(db.DateTime(timezone=True), default=_utcnow),
        "updated_at": db.Column(db.DateTime(timezone=True), default=_utcnow, onupdate=_utcnow),
        # stash FK attribute name so make_namespace can read it
        "_fk_attr": fk_attr,
    }

    return type("TodoItem", (db.Model,), attrs)


def make_namespace(
    db,
    TodoItem,
    record,
    *,
    lookup_parent: Callable[[int, str], Any | None],
    path: str = "/todos",
):
    """Build a flask-restx Namespace for todo CRUD.

    Args:
        record:        bound recorder from ``audit.make_recorder``
        lookup_parent: ``(entity_id: int, org_key: str) -> entity | None`` — returns
                       None if the entity doesn't exist or is not in the given org.
                       Used to scope all reads and writes.
        path:          route prefix

    Routes::

        GET    /todos/?entity_id=X      list todos for entity X (entity_id required)
        POST   /todos/                  create  {entity_id, title}
        GET    /todos/{id}              get one
        PUT    /todos/{id}              update  {title?, is_completed?}
        DELETE /todos/{id}              delete

    Mount with::

        api.add_namespace(todos.make_namespace(db, TodoItem, record,
                                               lookup_parent=get_video_or_none))
    """
    from flask import request as req
    from flask_restx import Namespace, Resource, fields

    from .orgs import request_organization

    ns = Namespace("todos", description="To-do items", path=path)
    fk_attr: str = TodoItem._fk_attr  # type: ignore[attr-defined]

    todo_model = ns.model(
        "Todo",
        {
            "id": fields.Integer(readonly=True),
            fk_attr: fields.Integer(readonly=True, attribute=fk_attr),
            "title": fields.String(required=True),
            "is_completed": fields.Boolean(default=False),
            "created_at": fields.DateTime(dt_format="iso8601", readonly=True),
            "updated_at": fields.DateTime(dt_format="iso8601", readonly=True),
        },
    )
    create_model = ns.model(
        "TodoCreate",
        {
            "entity_id": fields.Integer(required=True, description="Parent entity ID"),
            "title": fields.String(required=True),
        },
    )
    update_model = ns.model(
        "TodoUpdate",
        {
            "title": fields.String,
            "is_completed": fields.Boolean,
        },
    )

    def _parent_or_404(entity_id: int):
        org = request_organization()
        parent = lookup_parent(entity_id, org)
        if parent is None:
            ns.abort(404, "Parent entity not found")
        return parent

    def _todo_or_404(todo_id: int):
        todo = db.session.get(TodoItem, todo_id)
        if not todo:
            ns.abort(404, "To-do item not found")
        _parent_or_404(getattr(todo, fk_attr))
        return todo

    def _snapshot(todo: Any) -> dict:
        return {
            "id": todo.id,
            fk_attr: getattr(todo, fk_attr),
            "title": todo.title,
            "is_completed": bool(todo.is_completed),
        }

    @ns.route("/")
    class TodoList(Resource):
        @ns.doc("list_todos")
        @ns.param("entity_id", "Parent entity ID (required)")
        @ns.marshal_list_with(todo_model)
        def get(self):
            entity_id = req.args.get("entity_id", type=int)
            if entity_id is None:
                ns.abort(400, "entity_id query param is required")
            _parent_or_404(entity_id)
            return (
                TodoItem.query.filter(getattr(TodoItem, fk_attr) == entity_id)
                .order_by(TodoItem.id)
                .all()
            )

        @ns.doc("create_todo")
        @ns.expect(create_model, validate=True)
        @ns.marshal_with(todo_model, code=201)
        def post(self):
            data = req.get_json()
            _parent_or_404(data["entity_id"])
            title = (data.get("title") or "").strip()
            if not title:
                ns.abort(400, "title is required")
            todo = TodoItem(**{fk_attr: data["entity_id"], "title": title, "is_completed": False})
            db.session.add(todo)
            db.session.flush()
            record(
                organization=request_organization(),
                entity_type="todo",
                entity_id=todo.id,
                action="created",
                after=_snapshot(todo),
            )
            db.session.commit()
            return todo, 201

    @ns.route("/<int:todo_id>")
    @ns.response(404, "Not found")
    class TodoDetail(Resource):
        @ns.doc("get_todo")
        @ns.marshal_with(todo_model)
        def get(self, todo_id):
            return _todo_or_404(todo_id)

        @ns.doc("update_todo")
        @ns.expect(update_model, validate=True)
        @ns.marshal_with(todo_model)
        def put(self, todo_id):
            todo = _todo_or_404(todo_id)
            before = _snapshot(todo)
            data = req.get_json()
            if "title" in data:
                title = (data["title"] or "").strip()
                if not title:
                    ns.abort(400, "title cannot be empty")
                todo.title = title
            if "is_completed" in data:
                todo.is_completed = bool(data["is_completed"])
            record(
                organization=request_organization(),
                entity_type="todo",
                entity_id=todo.id,
                action="updated",
                before=before,
                after=_snapshot(todo),
            )
            db.session.commit()
            return todo

        @ns.doc("delete_todo")
        @ns.response(204, "Deleted")
        def delete(self, todo_id):
            todo = _todo_or_404(todo_id)
            before = _snapshot(todo)
            todo_id_val = todo.id
            db.session.delete(todo)
            record(
                organization=request_organization(),
                entity_type="todo",
                entity_id=todo_id_val,
                action="deleted",
                before=before,
            )
            db.session.commit()
            return "", 204

    return ns
