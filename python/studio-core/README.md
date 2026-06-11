# studio-core

Shared Python subsystems and the canonical vocabulary for the Creator Studio apps
(studio-courses, studio-playlists, studio-videos). Library only — no services, no owned
database. See the repo root `TECH-SPEC.md` and `AGENTS.md` for the design rules.

## Install (consumer side)

Local-only during the refactor (path pin):

```toml
# in a consuming app's pyproject.toml
[tool.uv.sources]
studio-core = { path = "../studio-shared/python/studio-core", editable = true }
```

Once the repos are pushed, consumers switch to a git-tag pin
(`studio-core @ git+https://github.com/<owner>/studio-shared@python-core-vX.Y.Z#subdirectory=python/studio-core`).

## What's here so far

| Module | Status | Purpose |
|---|---|---|
| `enums.py` | ✅ | Canonical asset types/states, instructor shape, org-key rule |
| `orgs.py` | ✅ | `slugify`, request org scoping, `Organization` model factory |
| `audit.py` | ⬜ | AuditEvent factory + recorder + namespace |
| `todos.py` | ⬜ | Todo model + namespace factory (pluggable FK target) |
| `settings.py` | ⬜ | Settings model + namespace |
| `observability.py` | ⬜ | healthz / metrics / JSON logging |
| `app_factory.py` | ⬜ | `create_studio_app` |
| `integrations/todoist/` | ⬜ | Todoist engine (Phase 2) |

## Develop

```bash
uv sync
uv run pytest
uv run ruff check .
```

Current tests run offline (SQLite in-memory). DB-backed factories that need Postgres
parity will use the `docker-compose.yaml` here once they land.
