# studio-shared — Requirements

## Purpose

Hold the code that must behave identically across the three apps, so it's written once,
versioned, and pinned — instead of copy-pasted and drifting.

## Admission rule

Code enters this repo only when it is (a) needed by ≥2 consumers **or** (b) the canonical
vocabulary. Anything speculative stays in the app that needs it until a second consumer
appears ("rule of two"). Domain knowledge (courses, playlists, videos) never enters.

## `studio_core` (Python) — required modules

### Vocabulary (`studio_core.enums`)
- Canonical enums: asset types (outline, script, audio_recording, audio_editing,
  video_recording, video_editing, illustrations, titles, captions), asset states
  (not_applicable, not_started, in_progress, blocked, done), instructor JSON shape,
  org-key normalization rules. Apps mirror these in Postgres enums; this module is the
  source of truth.

### Tenancy (`studio_core.orgs`)
- Organization model factory (key, display_name, settings) + request-scope resolution
  (`X-Organization` header, `?organization=` fallback, `default` fallback) — extracted
  from monorepo `utils.py`.

### Todos (`studio_core.todos`)
- Model factory (FK target supplied by the app) + flask-restx namespace factory with
  list/create/update/delete, org scoping, audit hooks — extracted from
  `routes_todos.py` + `TodoItem`.

### Audit (`studio_core.audit`)
- `AuditEvent` model factory, `record_audit_event` (before/after snapshots, `X-Actor`),
  read/filter namespace — extracted from `routes_audit.py` + `domain.py`.

### Settings (`studio_core.settings`)
- Key/value JSONB settings model + namespace — extracted from `routes_settings.py`.

### Todoist integration (`studio_core.integrations.todoist`)
- Client, connect/disconnect/status/sync/reconcile engine, background scheduler,
  connection/mapping/sync-state model factories — extracted from `todoist_client.py`,
  `todoist_service.py`, `todoist_scheduler.py`, **genericized**: the engine works against
  a small `SyncSource` protocol (list todos for org, entity titles) instead of importing
  `ContentItem`.
- Same env contract as the monorepo (`TODOIST_SYNC_ENV`, tokens, reconcile flags).

### Observability (`studio_core.observability`)
- `/healthz`, `/metrics` (Prometheus), JSON stdout logging setup, app-factory helpers.

## `@studio/ui-core` (TypeScript) — required modules

- Shared types mirroring `studio_core.enums` (asset types/states, statuses per domain,
  instructor, todo, audit event, organization).
- API client factory: base-URL per service, org header injection, error normalization
  (extracted from `web-client/src/lib/api.ts` patterns).
- Components/utilities extracted from the monorepo web client: `AssetProgress`
  (asset-progress.ts), `TodoPanel` (todo-panel.tsx), detail layout primitives
  (detail-ui.tsx), `formatDuration` (duration.ts).

## Non-functional

- Each package independently versioned and released by git tag
  (`python-core-vX.Y.Z`, `ui-core-vX.Y.Z`); consumers pin exact tags.
- Semver discipline: breaking changes bump major and get a CHANGELOG entry naming
  affected consumers.
- studio-core tested with pytest against a real Postgres (compose); ui-core with vitest.
- No runtime services, no databases owned here — libraries only.

## Out of scope

- Go code (lives in studio-cli).
- Any domain models (courses/playlists/videos).
- A shared "metadata service" — explicitly rejected (refactor RECOMMENDATIONS.md §3).
