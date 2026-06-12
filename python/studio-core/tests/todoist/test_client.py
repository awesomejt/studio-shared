"""Tests for studio_core.todoist.client."""

from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import pytest

from studio_core.todoist.client import TodoistApiError, TodoistClient


def _fake_response(data, status=200):
    body = json.dumps(data).encode()
    resp = MagicMock()
    resp.__enter__ = lambda s: s
    resp.__exit__ = MagicMock(return_value=False)
    resp.getcode.return_value = status
    resp.read.return_value = body
    return resp


def test_list_projects_returns_list():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.return_value = _fake_response(
            {"results": [{"id": "p1"}, {"id": "p2"}], "next_cursor": None}
        )
        result = client.list_projects()
    assert len(result) == 2


def test_list_projects_follows_cursor_pages():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.side_effect = [
            _fake_response({"results": [{"id": "p1"}], "next_cursor": "next"}),
            _fake_response({"results": [{"id": "p2"}], "next_cursor": None}),
        ]
        result = client.list_projects()
    assert [p["id"] for p in result] == ["p1", "p2"]


def test_list_projects_accepts_legacy_list_response():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.return_value = _fake_response([{"id": "p1"}])
        result = client.list_projects()
    assert result == [{"id": "p1"}]


def test_create_task_returns_task():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.return_value = _fake_response({"id": "t1", "content": "write tests"})
        result = client.create_task("write tests")
    assert result["id"] == "t1"


def test_close_task_no_response_body():
    client = TodoistClient("token")
    resp = MagicMock()
    resp.__enter__ = lambda s: s
    resp.__exit__ = MagicMock(return_value=False)
    resp.getcode.return_value = 204
    resp.read.return_value = b""
    with patch("studio_core.todoist.client.request.urlopen", return_value=resp):
        client.close_task("t1")  # should not raise


def test_raises_todoist_api_error_on_http_error():
    client = TodoistClient("token")
    exc = HTTPError(
        url="http://x",
        code=401,
        msg="Unauthorized",
        hdrs={},  # type: ignore[arg-type]
        fp=BytesIO(b'{"error": "invalid token"}'),
    )
    with patch("studio_core.todoist.client.request.urlopen", side_effect=exc):
        with pytest.raises(TodoistApiError) as exc_info:
            client.list_projects()
    assert exc_info.value.status == 401
    assert "invalid token" in exc_info.value.detail


def test_raises_value_error_when_no_token():
    client = TodoistClient("")
    with pytest.raises(ValueError, match="token"):
        client.list_projects()
