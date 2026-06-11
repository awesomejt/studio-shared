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
