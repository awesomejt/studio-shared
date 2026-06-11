# Changelog — studio-core

All notable changes to the `studio-core` Python package. Tags: `python-core-vX.Y.Z`.

## [Unreleased]

### Added
- Package scaffold: uv project, src layout, ruff + pytest config, CI matrix, compose.yaml
  (Postgres, v2 format), Dockerfile.test + integration test scaffold.
- `enums.py` — canonical `AssetType` and `AssetState`, instructor-shape helpers,
  `normalize_org_key` / `DEFAULT_ORGANIZATION`.
- `orgs.py` — `slugify`, `request_organization` scoping (X-Organization → ?organization=
  → default), `make_organization_model(db)` factory.
- `audit.py` — `make_audit_model(db)`, `make_recorder(db, AuditEvent)`, `current_actor()`,
  `make_namespace(db, AuditEvent)` with GET list + GET single (org-scoped).
- `todos.py` — `make_todo_model(db, *, target_table, target_col, fk_attr)` with pluggable
  FK; `make_namespace(db, TodoItem, record, *, lookup_parent)` with full CRUD + audit.
- `settings.py` — `make_setting_model(db)`, `seed_defaults(db, Setting, defaults)`,
  `make_namespace(db, Setting, record)` with list/get/put + audit.
- `observability.py` — `setup_json_logging(service_name)`, `register_healthz(app, db)`,
  `register_metrics(app)` (graceful when prometheus_client absent).
- `app_factory.py` — `create_studio_app(db, *, extra_namespaces, title, config)` and
  `read_config()` (reads DATABASE_URL + Todoist env vars with safe defaults).
