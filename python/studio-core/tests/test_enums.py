from __future__ import annotations

import pytest

from studio_core.enums import (
    DEFAULT_ORGANIZATION,
    AssetState,
    AssetType,
    normalize_instructors,
    normalize_org_key,
)


def test_asset_type_values_are_the_canonical_set():
    assert [a.value for a in AssetType] == [
        "outline",
        "script",
        "audio_recording",
        "audio_editing",
        "video_recording",
        "video_editing",
        "illustrations",
        "titles",
        "captions",
    ]


def test_asset_state_values_are_the_canonical_set():
    assert [s.value for s in AssetState] == [
        "not_applicable",
        "not_started",
        "in_progress",
        "blocked",
        "done",
    ]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, DEFAULT_ORGANIZATION),
        ("", DEFAULT_ORGANIZATION),
        ("   ", DEFAULT_ORGANIZATION),
        ("Acme", "acme"),
        ("  Acme Corp  ", "acme corp"),
        (123, "123"),
    ],
)
def test_normalize_org_key(raw, expected):
    assert normalize_org_key(raw) == expected


def test_normalize_instructors_happy_path():
    out = normalize_instructors(
        [{"name": "  Ada  ", "email": " ada@x.io "}, {"name": "Linus"}]
    )
    assert out == [{"name": "Ada", "email": "ada@x.io"}, {"name": "Linus"}]


def test_normalize_instructors_drops_blank_email_and_extra_keys():
    out = normalize_instructors([{"name": "Ada", "email": "  ", "role": "lead"}])
    assert out == [{"name": "Ada"}]


def test_normalize_instructors_none_is_empty():
    assert normalize_instructors(None) == []


@pytest.mark.parametrize(
    "bad",
    [
        "not a list",
        [{"email": "x@y.io"}],  # missing name
        [{"name": "   "}],  # blank name
        [{"name": 5}],  # non-string name
        ["not an object"],
        [{"name": "Ada", "email": 5}],  # non-string email
    ],
)
def test_normalize_instructors_rejects_bad_shapes(bad):
    with pytest.raises(ValueError):
        normalize_instructors(bad)
