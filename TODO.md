# studio-shared — TODO

## Phase 0 — Bootstrap
- [x] Repo scaffold: python/studio-core (uv, src layout, ruff, pytest), CI (python job), .gitignore
- [x] typescript/ui-core (npm, vitest) — completed in Phase 3
- [~] GitHub owner / `studio` naming — **deferred** (building local-only with path pins; find/replace before push)

## Phase 1 — studio-core extraction (from course-management/api-service)
- [x] `enums.py` — canonical asset types/states, instructor shape, org-key rule (production-status intentionally excluded — see MEMORY)
- [x] `orgs.py` — Organization factory + request scoping (header→query→default, from utils.py)
- [x] `audit.py` — AuditEvent factory, make_recorder, make_namespace (from routes_audit.py, domain.py)
- [x] `todos.py` — TodoItem factory + make_namespace with pluggable FK target + lookup_parent callback (from routes_todos.py)
- [x] `settings.py` — Setting factory, seed_defaults, make_namespace (from routes_settings.py)
- [x] `observability.py` — JSON logging, /healthz, /metrics (graceful if prometheus_client absent)
- [x] `app_factory.py` — create_studio_app + read_config
- [x] compose.yaml (v2) + Dockerfile.test — Postgres for local dev + integration-test profile
- [x] Integration test scaffold (tests/integration/) — skip when DATABASE_URL unset
- [x] Run integration tests against Postgres + verify JSONB parity; tag `python-core-v0.1.0`

## Phase 2 — Todoist engine extraction
- [x] `todoist/client.py` (near-verbatim from todoist_client.py)
- [x] `todoist/models.py` — connection/mapping/sync_state factories
- [x] `todoist/engine.py` — genericize todoist_service.py behind SyncSource protocol
- [x] `todoist/scheduler.py` + env gating (from todoist_scheduler.py)
- [x] `todoist/routes.py` — connect/disconnect/status/sync namespace
- [x] Fake-client engine tests; port relevant cases from monorepo test_todoist_integration.py
- [x] Tag `python-core-v0.2.0` (videos app consumes this)

## Phase 3 — ui-core extraction (from course-management/web-client/src)
- [x] `types/` mirroring enums.py + todo/audit/org types (drop ContentItem)
- [x] `api/client.ts` factory (org header injection, error normalization — from lib/api.ts)
- [x] Components: AssetProgress, TodoPanel, DetailLayout; `lib/duration.ts`
- [x] vitest suite; tag `ui-core-v0.1.0` (before studio-web starts)

## Ongoing
- [x] Consumer pin-bump checklist automation (PR template + docs)

## Review follow-ups (2026-06-12, see ../REPORT.md)
- [x] Engine: change detection in sync() — compare todo.updated_at vs mapping.last_local_version; skip unchanged (2026-06-12)
- [x] Client: typed TodoistApiError(status, detail); replace "404" string-matching in reconcile() (2026-06-12)
- [x] Client: bounded retry/backoff for 429/5xx; paginate list_sections like list_projects (2026-06-14)
- [x] Engine: do not touch sync_state in dry-run (phantom session writes) (2026-06-12)
- [x] Engine: collapse map_projects/map_sections/map_tasks (+ get_*_id) into shared helpers (2026-06-12)
- [x] Models: unique constraint on integration_mappings + per-app migration 0003 (2026-06-12)
- [x] Public normalize_env() (2026-06-12)
- [x] Export shared to_bool(); drop per-app _is_truthy copies (2026-06-12)
- [x] Security: generic error bodies on /healthz + Todoist 502s (2026-06-12)
- [~] Security: stop storing api_token plaintext — mitigated 2026-06-14 (env tokens preferred, warning logged); column removal/encryption carried to 2026-07-12 section
- [x] ui-core: component tests for TodoPanel / AssetProgress / DetailLayout (2026-06-14)

## Review follow-ups (2026-07-12, see ../REPORT.md)
- [ ] Lint: E402 in todoist/engine.py — `_log` assignment sits above the client import; `ruff check` currently fails
- [ ] Client: wrap URLError/timeouts in TodoistApiError (or retry them) — transport errors bypass the typed handling; cap Retry-After sleep
- [ ] Client: docstring says "REST v2" but targets the unified /api/v1 API — update comment
- [ ] Engine: sync()/map_* commit only at loop end — mid-loop Todoist failure leaves created remote tasks without committed mappings (duplicates on retry); consider per-item commit
- [ ] CI: add ui-core job (lint/typecheck/vitest) to ci.yaml — TS package landed, workflow comment is stale
- [ ] Q4 leftover: scheduler.py still has a private _to_bool; use studio_core config helper
- [ ] Q2 (June, still open): provide a shared `unique_slug` helper in studio-core — apps carry 6 near-identical copies
- [ ] S2 (June, still open): stop storing api_token plaintext (env-only tokens, or encrypt at rest)
