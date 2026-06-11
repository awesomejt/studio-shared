# studio-shared — TODO

## Phase 0 — Bootstrap
- [x] Repo scaffold: python/studio-core (uv, src layout, ruff, pytest), CI (python job), .gitignore
- [ ] typescript/ui-core (npm, vitest) — deferred to Phase 3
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
- [ ] Run integration tests against Postgres + verify JSONB parity; tag `python-core-v0.1.0`

## Phase 2 — Todoist engine extraction
- [ ] `todoist/client.py` (near-verbatim from todoist_client.py)
- [ ] `todoist/models.py` — connection/mapping/sync_state factories
- [ ] `todoist/engine.py` — genericize todoist_service.py behind SyncSource protocol
- [ ] `todoist/scheduler.py` + env gating (from todoist_scheduler.py)
- [ ] `todoist/routes.py` — connect/disconnect/status/sync namespace
- [ ] Fake-client engine tests; port relevant cases from monorepo test_todoist_integration.py
- [ ] Tag `python-core-v0.2.0` (videos app consumes this)

## Phase 3 — ui-core extraction (from course-management/web-client/src)
- [ ] `types/` mirroring enums.py + todo/audit/org types (drop ContentItem)
- [ ] `api/client.ts` factory (org header injection, error normalization — from lib/api.ts)
- [ ] Components: AssetProgress, TodoPanel, DetailLayout; `lib/duration.ts`
- [ ] vitest suite; tag `ui-core-v0.1.0` (before studio-web starts)

## Ongoing
- [ ] Consumer pin-bump checklist automation (script or PR template)
