# Changelog — studio-core

All notable changes to the `studio-core` Python package. Tags: `python-core-vX.Y.Z`.

## [Unreleased]

### Added
- Package scaffold: uv project, src layout, ruff + pytest config, CI matrix.
- `enums.py` — canonical `AssetType` and `AssetState`, instructor-shape helpers,
  `normalize_org_key` / `DEFAULT_ORGANIZATION` (single source of truth for the vocabulary).
- `orgs.py` — `slugify`, `request_organization` scoping (X-Organization header →
  `?organization=` → `default`), and `make_organization_model(db)` factory.
