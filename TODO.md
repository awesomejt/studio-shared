# studio-shared — TODO

## Phase 0 — Bootstrap
- [x] Repo scaffold: python/studio-core (uv, src layout, ruff, pytest), CI (python job), .gitignore
- [ ] typescript/ui-core (npm, vitest) — deferred to Phase 3
- [~] GitHub owner / `studio` naming — **deferred** (building local-only with path pins; find/replace before push)

## Phase 1 — studio-core extraction (from course-management/api-service)
- [x] `enums.py` — canonical asset types/states, instructor shape, org-key rule (production-status intentionally excluded — see MEMORY)
- [x] `orgs.py` — Organization factory + request scoping (header→query→default, from utils.py)
- [ ] `audit.py` — AuditEvent factory + recorder + namespace (from routes_audit.py, domain.py)
- [ ] `todos.py` — model + namespace factories with pluggable FK target (from routes_todos.py)
- [ ] `settings.py` (from routes_settings.py)
- [ ] `observability.py` — healthz/metrics/JSON logging (from routes_health.py, app.py)
- [ ] `app_factory.py` — create_studio_app
- [ ] Fixture-app pytest suite against Postgres; tag `python-core-v0.1.0`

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
