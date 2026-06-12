# studio-shared

Shared libraries for the Creator Studio family. Two independently versioned packages in
one repo:

* **`python/studio-core`** — Python package `studio_core`: the cross-app subsystems
  (todos, audit, settings, Todoist sync engine, observability, org scoping, canonical
  enums/vocabulary). Consumed by all three apps via pinned git tags.
* **`typescript/ui-core`** — npm package `@studio/ui-core`: shared types, API client
  helpers, and React components (asset progress, todo panel, detail layout, duration
  formatting). Consumed by studio-web.

Shared **Go** code intentionally lives in [studio-cli](../studio-cli/) (its only
consumer), not here.

| | |
|---|---|
| Status | planned — **built first**; everything else depends on it |
| Stack | Python 3.14 + UV (studio-core); TypeScript + Node 24 (ui-core) |
| Depends on | — |
| Consumed by | studio-courses, studio-playlists, studio-videos (studio-core); studio-web (ui-core) |

## Documents

* [REQUIREMENTS.md](REQUIREMENTS.md) — what belongs here (and what doesn't)
* [TECH-SPEC.md](TECH-SPEC.md) — package layout, APIs, versioning/release process
* [docs/consumer-pin-bump.md](docs/consumer-pin-bump.md) — release and consumer pin checklist
* [AGENTS.md](AGENTS.md) — workflow instructions for coding agents
* [TODO.md](TODO.md) — extraction backlog (maps monorepo files → modules)
* [MEMORY.md](MEMORY.md) — seeded decisions and context
* [project.yaml](project.yaml) — machine-readable project metadata

## Origin

Direct extraction of the proven, domain-neutral ~45% of the `course-management`
monorepo: the Todoist engine, audit/todo/settings subsystems, observability endpoints,
and the web client's shared lib files.
