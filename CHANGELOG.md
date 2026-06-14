# Changelog

## Unreleased

- R9: documented scheduler worker constraint in `scheduler.py` docstring.
- S2: `_resolve_token` now prefers env-var token over DB token; logs a warning when DB fallback is used. `api_token` column marked with plaintext-fallback comment.
- R8: all `db.DateTime` columns in shared models converted to `db.DateTime(timezone=True)`.
- R3: `client._call` retries on 429/5xx (up to 3 attempts) with exponential backoff and `Retry-After` support; `list_sections` paginated with cursor.
- R2: `TodoistClient` raises typed `TodoistApiError(status, detail)` instead of bare `RuntimeError`; engine checks `exc.status == 404`.
- R1: `sync()` compares `todo.updated_at` against `mapping.last_local_version` and skips unchanged todos.
- R5: `sync()`/`reconcile()` no longer write to `sync_state` inside dry-run mode.
- R6: added `UniqueConstraint` to `make_mapping_model` factory.
- Q1: extracted `_map_entities` / `_get_remote_id` helpers in engine; collapsed three nearly-identical map_*/get_*_id triplets.
- Q3: `normalize_env()` is now public; `_normalize_env` kept as alias.
- Q4: exported `to_bool` from `studio_core.config`.
- S3: generic error bodies in `/healthz` and Todoist routes (no internal detail leakage).

## python-core-v0.2.0

- Added Todoist engine, client, models, scheduler, and routes (Phase 2).
- Added `TodoistClient`: projects, sections, tasks, subtasks, labels.
- Added `TodoistEngine`: sync, reconcile, map-projects, map-sections, map-tasks.

## python-core-v0.1.0 / ui-core-v0.1.0

- Initial studio_core library: orgs, audit, todos, settings, observability, app_factory.
- Initial @studio/ui-core TypeScript library: enums, API client factory, duration utils, AssetProgress, TodoPanel, DetailLayout components.
