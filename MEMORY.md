# MEMORY — studio-shared

Durable context for agents and future sessions. Append decisions with dates; read at
session start (per AGENTS.md).

## Identity

- Shared libraries for Creator Studio: `studio_core` (Python: todos, audit, settings,
  Todoist engine, observability, orgs, canonical enums) and `@studio/ui-core`
  (TypeScript: types, API client factory, shared components).
- Consumers: studio-courses, studio-playlists, studio-videos (studio-core); studio-web
  (ui-core). Go shared code deliberately lives in studio-cli instead.
- Born 2026-06-11 from the `course-management` monorepo refactor; this repo is built
  *first* and is mostly extraction, not invention.

## Decisions

- **2026-06-11 — Library, not service.** Shared concerns ship as versioned packages;
  a central metadata/identity service was explicitly rejected (homelab scale, refactor
  RECOMMENDATIONS.md §3).
- **2026-06-11 — Two packages, one repo, independent tags**
  (`python-core-vX.Y.Z`, `ui-core-vX.Y.Z`); consumers pin exact tags via git refs.
- **2026-06-11 — Factories over inheritance-magic.** Apps own `db` and tables; core
  shapes them (`make_todo_model(db, target=...)`). Keeps Alembic autogenerate working
  per app.
- **2026-06-11 — Todoist engine genericized behind `SyncSource`** so it never imports a
  domain model again (in the monorepo it joined `ContentItem` directly).
- **2026-06-11 — Rule of two** for admissions; no domain words in code.
- **2026-06-11 — enums.py is the single vocabulary source**; Python and TS stay in
  lockstep in the same PR; app Postgres enums mirror it via migrations.
- **2026-06-11 — Production-status vocabulary is NOT in shared enums.** Each app's
  pipeline differs (video → published; course/lesson → completed), so status enums live
  in each app's own schema. Shared `enums.py` is limited to domain-neutral vocabulary:
  `AssetType`, `AssetState`, instructor shape, and the org-key rule. Matches
  REQUIREMENTS §Vocabulary and the AGENTS "no domain knowledge" rule; supersedes the
  looser "production status enum" phrasing in refactor RECOMMENDATIONS.md §3.
- **2026-06-11 — Build is local-only for now.** GitHub owner + `studio` name deferred;
  consumers will pin studio-core by local path (`[tool.uv.sources]`) until the repos are
  pushed, then switch to git-tag pins. Scaffolding keeps `<owner>` placeholders.
- **2026-06-11 — Phase 3 complete.** ui-core TypeScript package built at
  `typescript/ui-core/`. Exports: `types/enums` (ASSET_TYPES/STATES + normalizeAssetProgress),
  `types/models` (TodoItem, AuditEvent, Setting, Organization), `api/client`
  (createApiClient factory injecting X-Organization header), `lib/duration`
  (pure time utilities), components (AssetProgress, TodoPanel, DetailLayout+StatusBadge).
  35 vitest tests pass. Components are data-driven (no TanStack Query dep in library).
  `resolveOrganizationFromEnv` helper included for Vite apps. Tagged `ui-core-v0.1.0`.
- **2026-06-11 — Phase 2 complete.** Todoist engine extracted to `studio_core.todoist`
  subpackage: `client` (stdlib HTTP), `models` (3 factory fns), `engine`
  (`TodoProxy`/`TodoSource` Protocol/`TodoistEngine`), `scheduler`, `routes`
  (`make_namespace`). 27 engine/client/routes tests. Tagged `python-core-v0.2.0`.
  Postgres 18 volume mount fixed (`/var/lib/postgresql` not `/data`).
- **2026-06-11 — Phase 0/1 complete.** All core subsystem modules implemented and tested:
  `enums`, `orgs`, `audit`, `todos`, `settings`, `observability`, `app_factory`. 62 unit
  tests pass offline (SQLite in-memory). compose.yaml (v2, no `version:` key) +
  Dockerfile.test + integration test scaffold; tests skip when DATABASE_URL unset.
  flask-restx 1.3.2 confirmed compatible with Python 3.14.
- **2026-06-11 — fields.Raw + validate=True is broken in flask-restx 1.3.** settings PUT
  uses `@ns.expect(model)` without validate=True; handler validates `"value" in data`
  manually. Typed fields (Integer, String) with validate=True work fine (used in todos).
- **2026-06-11 — compose.yaml, not docker-compose.yaml.** All repos use `compose.yaml`
  (Docker Compose v2, no `version:` key). Same pattern carries to all app repos.
- **2026-06-12 — Todoist live verification fix.** Todoist's old REST v2 base URL now
  returns HTTP 410, so `TodoistClient` targets `https://api.todoist.com/api/v1` and
  handles paginated project responses. `read_config()` also accepts legacy monorepo
  env names (`TODO_API_DEV_TOKEN` / `TODO_API_PROD_TOKEN`) as fallbacks for the new
  `TODOIST_*_API_TOKEN` keys. Live test-token verification passed for videos,
  playlists, and courses: status, connect, dry-run sync, live sync, dry-run reconcile,
  and remote task cleanup.
- **2026-06-12 — Consumer pin-bump checklist added.** Shared package PRs now have a
  `.github/pull_request_template.md` release checklist plus
  `docs/consumer-pin-bump.md`. The workflow records package scope, semver/tag decision,
  package validation, exact-tag consumer pins, consumer lockfile/test follow-up, and
  cross-repo checks for CLI/deploy behavior. Local path pins remain acceptable until the
  repos are pushed and consumers move to git-tag pins.

- **2026-06-12 — Suite review findings logged (see ../REPORT.md).** No code changed in
  studio-core this session, but the review queued engine work: `sync()` does no change
  detection (`last_local_version` stored, never compared) and calls Todoist per todo per
  cycle; remote-404 detected by string-matching `"404" in str(exc)` (needs a typed
  client exception); dry-run still dirties `sync_state` in-session; the three
  `map_*`/`get_*_id` method pairs are ~90% duplicated and should collapse into shared
  helpers; `integration_mappings` lacks a uniqueness constraint; `api_token` is stored
  in plaintext. These are tracked in TODO.md under "Review follow-ups (2026-06-12)".

## Operator context

- Solo developer (Jason): Python advanced, TypeScript intermediate. Keep packaging
  simple — git-tag pins, no private registry until friction demands it.

## Gotchas / open questions

- npm git-dependency installs need a `prepare` build script in ui-core; if that gets
  flaky, move to GitHub Packages (decision deferred).
- flask-restx is kept for Swagger parity with the monorepo; if it stagnates on
  Python 3.14, the namespace factories isolate the blast radius — swapping to another
  REST layer is contained here.
- Postgres enum evolution (ALTER TYPE ... ADD VALUE) can't run inside a transaction —
  document the pattern in consumer migration guides when first needed.
