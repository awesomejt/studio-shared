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


# ---------------------------------------------------------------------------
# Retry / backoff (R3)
# ---------------------------------------------------------------------------

def _http_error(code: int, retry_after: str | None = None) -> HTTPError:
    hdrs = {}
    if retry_after is not None:
        hdrs["Retry-After"] = retry_after
    return HTTPError(url="http://x", code=code, msg="err", hdrs=hdrs, fp=BytesIO(b"{}"))  # type: ignore[arg-type]


def test_retries_on_429_then_succeeds():
    client = TodoistClient("token")
    calls = [_http_error(429), _fake_response([{"id": "p1"}])]
    with patch("studio_core.todoist.client.request.urlopen", side_effect=calls):
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            result = client.list_projects()
    assert result == [{"id": "p1"}]
    mock_sleep.assert_called_once()


def test_retries_on_503_then_succeeds():
    client = TodoistClient("token")
    calls = [_http_error(503), _fake_response({"results": [{"id": "p1"}], "next_cursor": None})]
    with patch("studio_core.todoist.client.request.urlopen", side_effect=calls):
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            result = client.list_projects()
    assert result == [{"id": "p1"}]
    mock_sleep.assert_called_once()


def test_respects_retry_after_header():
    client = TodoistClient("token")
    calls = [_http_error(429, retry_after="5"), _fake_response([{"id": "p1"}])]
    with patch("studio_core.todoist.client.request.urlopen", side_effect=calls):
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            client.list_projects()
    mock_sleep.assert_called_once_with(5.0)


def test_raises_after_max_retries_exhausted():
    client = TodoistClient("token")
    calls = [_http_error(503)] * 10  # more than _MAX_RETRIES
    with patch("studio_core.todoist.client.request.urlopen", side_effect=calls):
        with patch("studio_core.todoist.client.time.sleep"):
            with pytest.raises(TodoistApiError) as exc_info:
                client.list_projects()
    assert exc_info.value.status == 503


def test_does_not_retry_on_4xx():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen", side_effect=_http_error(404)):
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            with pytest.raises(TodoistApiError) as exc_info:
                client.list_projects()
    mock_sleep.assert_not_called()
    assert exc_info.value.status == 404


# ---------------------------------------------------------------------------
# list_sections pagination (R3)
# ---------------------------------------------------------------------------

def test_list_sections_returns_results():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.return_value = _fake_response(
            {"results": [{"id": "s1"}, {"id": "s2"}], "next_cursor": None}
        )
        result = client.list_sections("proj1")
    assert [s["id"] for s in result] == ["s1", "s2"]


def test_list_sections_follows_cursor_pages():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.side_effect = [
            _fake_response({"results": [{"id": "s1"}], "next_cursor": "pg2"}),
            _fake_response({"results": [{"id": "s2"}], "next_cursor": None}),
        ]
        result = client.list_sections("proj1")
    assert [s["id"] for s in result] == ["s1", "s2"]
    assert mock_open.call_count == 2


def test_list_sections_accepts_legacy_list_response():
    client = TodoistClient("token")
    with patch("studio_core.todoist.client.request.urlopen") as mock_open:
        mock_open.return_value = _fake_response([{"id": "s1"}])
        result = client.list_sections("proj1")
    assert result == [{"id": "s1"}]


# ---------------------------------------------------------------------------
# Transport errors & Retry-After cap (N2)
# ---------------------------------------------------------------------------

def test_retries_urlerror_then_succeeds():
    from urllib import error as url_error

    client = TodoistClient("token")
    with patch(
        "studio_core.todoist.client.request.urlopen",
        side_effect=[url_error.URLError("connection reset"), _fake_response([])],
    ) as mock_open:
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            result = client.list_projects()
    assert result == []
    assert mock_open.call_count == 2
    mock_sleep.assert_called_once()


def test_urlerror_exhaustion_raises_todoist_api_error():
    from urllib import error as url_error

    client = TodoistClient("token")
    with patch(
        "studio_core.todoist.client.request.urlopen",
        side_effect=url_error.URLError("DNS lookup failed"),
    ):
        with patch("studio_core.todoist.client.time.sleep"):
            with pytest.raises(TodoistApiError) as exc_info:
                client.list_projects()
    assert exc_info.value.status == 0
    assert "DNS lookup failed" in exc_info.value.detail


def test_retry_after_header_is_capped():
    client = TodoistClient("token")
    with patch(
        "studio_core.todoist.client.request.urlopen",
        side_effect=[_http_error(429, retry_after="9999"), _fake_response([])],
    ):
        with patch("studio_core.todoist.client.time.sleep") as mock_sleep:
            client.list_projects()
    mock_sleep.assert_called_once_with(60.0)
