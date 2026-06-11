# AGENTS.md — studio-shared

Instructions for coding agents working in this repository.

## What this repo is

Shared libraries for Creator Studio: `studio_core` (Python) and `@studio/ui-core`
(TypeScript). Every line here runs inside three or more consumers — treat it as
infrastructure, not application code.

## Boundaries (do not violate)

- **No domain knowledge.** The words "course", "playlist", "video", "chapter", "lesson"
  appear here only in docs/examples, never in code. If a module needs to know which
  domain it serves, it belongs in that app.
- **Rule of two.** New code needs ≥2 real consumers or it waits in the consuming app.
  Don't build speculative abstraction.
- **No services, no owned databases.** Factories shape the *consumer's* tables.
- `enums.py` is the canonical vocabulary — changes there ripple into three Postgres
  enum migrations. Treat any enum change as breaking until proven additive.

## Commands

```bash
# Python (from python/studio-core)
docker compose up -d postgres
uv run pytest -q
uv run ruff check .

# TypeScript (from typescript/ui-core)
npm ci && npm test && npm run build
```

## Hard rules

1. **Semver per package, pinned tags for consumers.** Breaking change ⇒ major bump +
   CHANGELOG entry naming affected consumers + TODO item filed in each consumer repo.
2. Never publish from an untagged commit; tags are `python-core-vX.Y.Z` / `ui-core-vX.Y.Z`.
3. Public APIs (factory signatures, SyncSource protocol, exported TS types) get
   docstrings and tests; internal refactors must not change them silently.
4. The Todoist engine keeps the monorepo's proven semantics (push + scheduled pull,
   last-write-wins + audit, idempotent mappings) — behavior changes need a MEMORY.md
   decision entry first.
5. Keep both packages' types in lockstep: an enum added in Python lands in TS in the
   same PR.

## Session workflow

- Start: read `MEMORY.md` and `TODO.md`. End: update both; dated decisions with why.
- Commits: imperative subject, body explains why. CHANGELOG per package.

## Definition of done

Tests green (both packages if both touched) + CHANGELOG + version/tag decision recorded +
TODO/MEMORY updated.
