# Consumer Pin-Bump Checklist

Use this checklist whenever `studio-core` or `@studio/ui-core` changes in a way that a
consumer must adopt. It mirrors the pull request template and is intentionally manual:
the shared repo owns version decisions, while each consumer repo owns its lockfiles,
tests, TODOs, and release timing.

## Version decision

1. Decide whether the change needs a package release.
2. Pick the semver level independently for each package.
3. Record the planned tag:
   - Python: `python-core-vX.Y.Z`
   - TypeScript: `ui-core-vX.Y.Z`
4. Update the relevant package changelog before tagging.
5. Do not publish or consume an untagged commit.

Breaking changes require a major version bump, a changelog entry naming affected
consumers, and a TODO item in each affected consumer repo.

## Local development pins

Until the remote repos are pushed and consumers move to git-tag pins, local path pins
are acceptable for development. Keep those path pins out of any release notes that imply
a stable external install target.

## Git tag pins

Python consumers should pin exact git tags:

```toml
studio-core = { git = "https://github.com/<owner>/studio-shared", tag = "python-core-vX.Y.Z", subdirectory = "python/studio-core" }
```

If a consumer uses PEP 508 syntax instead:

```text
studio-core @ git+https://github.com/<owner>/studio-shared@python-core-vX.Y.Z#subdirectory=python/studio-core
```

The web consumer should pin the UI package to an exact tag:

```json
"@studio/ui-core": "github:<owner>/studio-shared#ui-core-vX.Y.Z"
```

The npm git dependency depends on the package `prepare` script to build installable
artifacts. If that becomes flaky, revisit the deferred GitHub Packages decision.

## Consumer updates

For `studio-core`:

- Update dependency pins and lockfiles in `studio-videos`, `studio-playlists`, and
  `studio-courses`.
- Run the affected consumer test suites.
- Check migrations if shared enum or model-factory behavior changed.
- Add consumer TODO items before merging any breaking change.

For `@studio/ui-core`:

- Update dependency pins and lockfiles in `studio-web`.
- Run typecheck, tests, and build in `studio-web`.
- Add a `studio-web/TODO.md` item before merging any breaking UI, type, or API-client
  change.

For cross-repo behavior:

- Check `studio-cli` when API contracts, fixtures, or generated client assumptions
  change.
- Check `studio-deploy` when image names, ports, env vars, health checks, or runbook
  behavior change.

## Shared repo validation

Run the package checks that match the changed surface:

```bash
cd python/studio-core
uv run ruff check .
uv run pytest -q
```

```bash
cd typescript/ui-core
npm ci
npm test
npm run build
```

For docs/tooling-only changes, `git diff --check` is enough unless the edit changes
release behavior that should be exercised in a package or consumer.
