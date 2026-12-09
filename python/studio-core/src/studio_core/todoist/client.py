"""Todoist API v1 HTTP client. Zero runtime dependencies outside the stdlib."""

from __future__ import annotations

import json
import time
from urllib import error, parse, request

__all__ = ["TodoistApiError", "TodoistClient"]

# HTTP status codes that warrant a retry attempt.
_RETRYABLE = frozenset({429, 500, 502, 503, 504})
# Maximum number of retry attempts after the initial request fails.
_MAX_RETRIES = 3
# Upper bound (seconds) on Retry-After / backoff sleeps.
_MAX_RETRY_DELAY = 60.0


class TodoistApiError(Exception):
    """Raised when the Todoist API returns a non-2xx HTTP response."""

    def __init__(self, status: int, detail: str = "") -> None:
        super().__init__(f"Todoist API error {status}: {detail}")
        self.status = status
        self.detail = detail


class TodoistClient:
    def __init__(self, api_token: str) -> None:
        self.api_token = (api_token or "").strip()
        self.base_url = "https://api.todoist.com/api/v1"

    def _call(self, method: str, path: str, payload: dict | None = None):
        if not self.api_token:
            raise ValueError("Todoist API token is not configured")

        url = f"{self.base_url}{path}"
        body = None
        headers: dict[str, str] = {"Authorization": f"Bearer {self.api_token}"}

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        for attempt in range(_MAX_RETRIES + 1):
            req = request.Request(url, data=body, method=method, headers=headers)
            try:
                with request.urlopen(req, timeout=20) as resp:
                    status = resp.getcode()
                    raw = resp.read().decode("utf-8")
                    return status, json.loads(raw) if raw else None
            except error.HTTPError as exc:
                if exc.code in _RETRYABLE and attempt < _MAX_RETRIES:
                    # Respect Retry-After for 429 (bounded); exponential backoff for 5xx.
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    try:
                        delay = float(retry_after) if retry_after else float(2 ** attempt)
                    except (TypeError, ValueError):
                        delay = float(2 ** attempt)
                    time.sleep(max(0.0, min(delay, _MAX_RETRY_DELAY)))
                    continue
                raw = exc.read().decode("utf-8") if exc.fp else ""
                detail = raw
                try:
                    parsed = json.loads(raw) if raw else {}
                    detail = parsed.get("error") or raw
                except Exception:
                    pass
                raise TodoistApiError(exc.code, detail) from None
            except (error.URLError, TimeoutError) as exc:
                if attempt < _MAX_RETRIES:
                    delay = min(float(2 ** attempt), _MAX_RETRY_DELAY)
                    time.sleep(delay)
                    continue
                detail = str(getattr(exc, "reason", exc))
                raise TodoistApiError(0, detail) from None

    def list_projects(self) -> list[dict]:
        projects: list[dict] = []
        cursor: str | None = None

        while True:
            path = "/projects"
            if cursor:
                path = f"{path}?{parse.urlencode({'cursor': cursor})}"
            _, data = self._call("GET", path)

            if isinstance(data, list):
                return data

            if not data:
                return projects

            projects.extend(data.get("results") or [])
            cursor = data.get("next_cursor")
            if not cursor:
                return projects

    def create_project(self, name: str, parent_id: str | None = None) -> dict:
        payload: dict = {"name": name}
        if parent_id:
            payload["parent_id"] = parent_id
        _, data = self._call("POST", "/projects", payload)
        return data

    def list_sections(self, project_id: str) -> list[dict]:
        sections: list[dict] = []
        cursor: str | None = None

        while True:
            params: dict[str, str] = {"project_id": project_id}
            if cursor:
                params["cursor"] = cursor
            _, data = self._call("GET", f"/sections?{parse.urlencode(params)}")

            if isinstance(data, list):
                return data

            if not data:
                return sections

            sections.extend(data.get("results") or [])
            cursor = data.get("next_cursor")
            if not cursor:
                return sections

    def create_section(self, name: str, project_id: str) -> dict:
        _, data = self._call("POST", "/sections", {"name": name, "project_id": project_id})
        return data

    def create_task(
        self,
        content: str,
        project_id: str | None = None,
        section_id: str | None = None,
        parent_id: str | None = None,
    ) -> dict:
        payload: dict = {"content": content}
        if project_id:
            payload["project_id"] = project_id
        if section_id:
            payload["section_id"] = section_id
        if parent_id:
            payload["parent_id"] = parent_id
        _, data = self._call("POST", "/tasks", payload)
        return data

    def get_task(self, task_id: str) -> dict:
        _, data = self._call("GET", f"/tasks/{parse.quote(str(task_id))}")
        return data

    def update_task_content(self, task_id: str, content: str) -> dict:
        _, data = self._call("POST", f"/tasks/{parse.quote(str(task_id))}", {"content": content})
        return data

    def close_task(self, task_id: str) -> None:
        self._call("POST", f"/tasks/{parse.quote(str(task_id))}/close")

    def reopen_task(self, task_id: str) -> None:
        self._call("POST", f"/tasks/{parse.quote(str(task_id))}/reopen")
