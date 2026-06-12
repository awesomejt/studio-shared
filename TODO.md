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
- [ ] Engine: change detection in sync() — compare todo.updated_at vs mapping.last_local_version; skip unchanged (cuts Todoist calls drastically)
- [ ] Client: typed TodoistApiError(status, detail); replace "404" string-matching in reconcile()
- [ ] Client: bounded retry/backoff for 429/5xx; paginate list_sections like list_projects
- [ ] Engine: do not touch sync_state in dry-run (phantom session writes)
- [ ] Engine: collapse map_projects/map_sections/map_tasks (+ get_*_id) into shared helpers (~300 LOC duplication)
- [ ] Models: unique constraint on integration_mappings (org, provider, connection, local_entity_type, local_entity_id, remote_entity_type) + per-app migration
- [ ] Public normalize_env() (routes currently call engine._normalize_env)
- [ ] Export shared to_bool(); drop per-app _is_truthy copies
- [ ] Security: stop storing api_token plaintext (env-only tokens, or encrypt at rest); generic error bodies on /healthz + Todoist 502s
- [ ] ui-core: component tests for TodoPanel / AssetProgress / DetailLayout
