## Shared Package Scope

- [ ] `studio-core` Python package
- [ ] `@studio/ui-core` TypeScript package
- [ ] Both packages
- [ ] Docs/tooling only

## Version Decision

- [ ] No package release needed
- [ ] Patch release
- [ ] Minor release
- [ ] Major release

Planned tag(s):

- `python-core-v`
- `ui-core-v`

## Required Validation

- [ ] `cd python/studio-core && uv run ruff check .`
- [ ] `cd python/studio-core && uv run pytest -q`
- [ ] `cd typescript/ui-core && npm ci && npm test && npm run build`
- [ ] Docs/tooling-only change: `git diff --check`

## Release Hygiene

- [ ] Updated the relevant package `CHANGELOG.md`, or confirmed no package release is needed
- [ ] Confirmed consumers will pin exact tags, not branches
- [ ] Confirmed no package will be published or consumed from an untagged commit
- [ ] Added `MEMORY.md` notes for durable behavior, release, or integration decisions
- [ ] Updated `TODO.md` in this repo and any affected consumer repos

## Consumer Pin-Bump Checklist

For `studio-core` releases:

- [ ] `studio-videos` dependency pin and lockfile updated
- [ ] `studio-playlists` dependency pin and lockfile updated
- [ ] `studio-courses` dependency pin and lockfile updated
- [ ] Consumer tests run for each touched app
- [ ] Breaking changes have consumer `TODO.md` items before merge

For `@studio/ui-core` releases:

- [ ] `studio-web` dependency pin and lockfile updated
- [ ] `studio-web` typecheck, tests, and build run
- [ ] Breaking UI/API changes have a `studio-web/TODO.md` item before merge

Cross-repo follow-up:

- [ ] `studio-cli` fixture/client updates checked if API contracts changed
- [ ] `studio-deploy` runbooks/manifests checked if image, port, env, or health behavior changed
