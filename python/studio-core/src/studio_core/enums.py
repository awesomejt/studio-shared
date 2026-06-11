"""Canonical vocabulary for the Creator Studio family — the single source of truth.

Every app mirrors these values in its own Postgres enums (via migrations); the web
client mirrors them in ``@studio/ui-core``. Treat any change here as breaking until
proven additive: a new value implies a coordinated ``ALTER TYPE ... ADD VALUE`` in three
app databases.

Deliberately *not* defined here: production-status vocabulary. Each app's pipeline
differs (a video is published; a course is completed), so status enums live in each app's
schema. Only domain-neutral vocabulary is canonical: asset progress, the instructor
shape, and the organization-key rule.
"""

from __future__ import annotations

from enum import StrEnum

DEFAULT_ORGANIZATION = "default"


class AssetType(StrEnum):
    """A unit of production work tracked per content item."""

    OUTLINE = "outline"
    SCRIPT = "script"
    AUDIO_RECORDING = "audio_recording"
    AUDIO_EDITING = "audio_editing"
    VIDEO_RECORDING = "video_recording"
    VIDEO_EDITING = "video_editing"
    ILLUSTRATIONS = "illustrations"
    TITLES = "titles"
    CAPTIONS = "captions"


class AssetState(StrEnum):
    """Progress of a single asset."""

    NOT_APPLICABLE = "not_applicable"
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"


def normalize_org_key(value: object) -> str:
    """Normalize a raw organization value to a canonical key.

    Trims and lowercases; ``None`` or blank resolves to ``DEFAULT_ORGANIZATION``.
    Extracted from the monorepo's ``utils.normalize_organization`` so the rule has one
    home and the three apps stay consistent.
    """
    if value is None:
        return DEFAULT_ORGANIZATION
    normalized = str(value).strip().lower()
    return normalized or DEFAULT_ORGANIZATION


def normalize_instructors(value: object) -> list[dict[str, str]]:
    """Validate and normalize the shared instructor shape: ``[{name, email?}]``.

    ``name`` is required and non-blank; ``email`` is optional. Extra keys are dropped.
    Raises ``ValueError`` on anything that doesn't fit, so apps can reject bad input at
    the edge instead of storing malformed JSON.
    """
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("instructors must be a list")

    result: list[dict[str, str]] = []
    for index, entry in enumerate(value):
        if not isinstance(entry, dict):
            raise ValueError(f"instructor[{index}] must be an object")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"instructor[{index}] requires a non-empty 'name'")
        normalized: dict[str, str] = {"name": name.strip()}
        email = entry.get("email")
        if email is not None:
            if not isinstance(email, str):
                raise ValueError(f"instructor[{index}] 'email' must be a string")
            email = email.strip()
            if email:
                normalized["email"] = email
        result.append(normalized)
    return result
