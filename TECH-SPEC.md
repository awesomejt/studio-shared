# studio-shared — Technical Specification

## Repository layout

```
studio-shared/
  python/studio-core/
    pyproject.toml              # uv-managed; package name studio-core, module studio_core
    src/studio_core/
      __init__.py
      enums.py                  # canonical vocabulary (single source of truth)
      orgs.py                   # Organization model factory + request scoping
      todos.py                  # TodoItem factory + namespace factory
      audit.py                  # AuditEvent factory + recorder + namespace
      settings.py               # Setting factory + namespace
      observability.py          # healthz/metrics blueprints, JSON logging
      app_factory.py            # create_studio_app(config) → Flask app with core wiring
      integrations/
        __init__.py
        todoist/
          client.py             # REST client (from monorepo todoist_client.py)
          engine.py             # sync/reconcile (from todoist_service.py, genericized)
          scheduler.py          # background reconcile loop (from todoist_scheduler.py)
          models.py             # connection/mapping/sync_state factories
          routes.py             # connect/disconnect/status/sync namespace
          source.py             # SyncSource protocol apps implement
    tests/
    docker-compose.yaml         # postgres for tests
  typescript/ui-core/
    package.json                # @studio/ui-core
    src/
      types/                    # enums.ts, todo.ts, audit.ts, org.ts, per-domain statuses
      api/client.ts             # createApiClient({baseUrl, organization})
      components/AssetProgress.tsx, TodoPanel.tsx, DetailLayout.tsx
      lib/duration.ts
    vitest + tsconfig
  .github/workflows/ci.yaml     # matrix: python tests + ts tests; tag-triggered releases
```

## Key API sketches

### Model factories (pattern)

Apps own their `db` and tables; the library shapes them:

```python
# app/models.py (consumer side)
from studio_core import todos, audit
TodoItem = todos.make_todo_model(db, target="videos.id", target_attr="video_id")
AuditEvent = audit.make_audit_model(db)

# app/__init__.py
api.add_namespace(todos.make_namespace(db, TodoItem, parent_model=Video))
api.add_namespace(audit.make_namespace(db, AuditEvent))
```

### Todoist SyncSource protocol

```python
class SyncSource(Protocol):
    def list_todos(self, organization: str) -> list[CoreTodo]: ...
    def entity_label(self, organization: str) -> str: ...   # Todoist project naming
```

The engine (`engine.py`) keeps the monorepo's semantics: push on demand, scheduled pull
reconcile, last-write-wins + audit, mapping rows with
`(provider, local_entity_type, local_entity_id, connection_id)` uniqueness.

### create_studio_app

```python
app = create_studio_app(
    config,                       # DATABASE_URL, TODOIST_*, SERVICE_NAME
    db=db,
    extra_namespaces=[...],       # domain routes from the app
)
# wires: restx Api + swagger, /healthz, /metrics, JSON logging, org scoping hook,
# todoist scheduler (env-gated)
```

## Versioning & release

- Tags: `python-core-v0.1.0`, `ui-core-v0.1.0` — independent cadences, one repo.
- Consumers pin exact tags:
  - Python: `studio-core @ git+https://github.com/<owner>/studio-shared@python-core-v0.1.0#subdirectory=python/studio-core`
  - npm: `"@studio/ui-core": "github:<owner>/studio-shared#ui-core-v0.1.0"` (with
    `prepare` build) — switch to GitHub Packages if install friction appears.
- Breaking change protocol: major bump + CHANGELOG entry listing consumers + open a TODO
  item in each affected app repo.
- Pin-bump workflow: use `.github/pull_request_template.md` and
  `docs/consumer-pin-bump.md` to record the version decision, matching package checks,
  and consumer repo dependency/lockfile follow-up.

## Extraction sources (monorepo → module map)

| Monorepo file | Destination |
|---|---|
| `api-service/todoist_client.py` | `integrations/todoist/client.py` (near verbatim) |
| `api-service/todoist_service.py` | `integrations/todoist/engine.py` (replace ContentItem join with SyncSource) |
| `api-service/todoist_scheduler.py` | `integrations/todoist/scheduler.py` |
| `api-service/models.py` (Todo/Audit/Setting/Integration*) | factories in `todos.py`, `audit.py`, `settings.py`, `todoist/models.py` |
| `api-service/routes_{todos,audit,settings,health}.py` | namespace factories |
| `api-service/domain.py` (snapshots, record_audit_event, actor) | `audit.py` |
| `api-service/utils.py` (slugify, org helpers) | `orgs.py` + `enums.py` |
| `web-client/src/lib/{asset-progress.ts,duration.ts,todo-panel.tsx,detail-ui.tsx}` | ui-core `components/` + `lib/` |
| `web-client/src/types.ts` (Todo/Setting parts) | ui-core `types/` (ContentItem type is **not** carried over) |

## Testing

- studio-core: pytest against Postgres (compose); a minimal fixture Flask app exercises
  each namespace factory; Todoist engine tested against a fake client.
- ui-core: vitest + testing-library for components; type-only modules get compile tests.
- CI runs both suites; releases are tag-triggered.
