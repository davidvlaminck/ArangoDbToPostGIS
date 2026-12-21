"""Tests for pure helper functions in sync_assets."""

from __future__ import annotations

from datetime import date, datetime

from arangodbtopostgis.sync_assets import (
    _jsonb,
    _naampad_parent,
    _naampad_parts,
    _remaining_attributes,
    _resolve_assettype,
    _to_date,
    _toestand,
)


def test_jsonb_none_and_empty() -> None:
    assert _jsonb(None) is None
    assert _jsonb("") is None
    assert _jsonb([]) is None
    assert _jsonb({}) is None


def test_jsonb_serializes_dict() -> None:
    assert _jsonb({"a": 1, "b": 2}) == '{"a":1,"b":2}'


def test_jsonb_serializes_list() -> None:
    assert _jsonb(["x", "y"]) == '["x","y"]'


def test_to_date_none_and_empty() -> None:
    assert _to_date(None) is None
    assert _to_date("") is None


def test_to_date_datetime() -> None:
    dt = datetime(2026, 12, 21, 9, 30, 0)
    assert _to_date(dt) == "2026-12-21T09:30:00"


def test_to_date_date() -> None:
    d = date(2026, 12, 21)
    assert _to_date(d) == "2026-12-21"


def test_to_date_valid_string() -> None:
    assert _to_date("2026-12-21") == "2026-12-21"
    assert _to_date("2026-12-21T09:30:00") == "2026-12-21"


def test_to_date_invalid_string() -> None:
    assert _to_date("not-a-date") is None
    assert _to_date("  ") is None


def test_toestands_from_AIMToestand_toestand() -> None:
    assert _toestand({"AIMToestand_toestand": "https://example.org/Toestand/actief"}) == "actief"
    assert _toestand({"AIMToestand_toestand": "actief"}) == "actief"


def test_toestands_from_toestand() -> None:
    assert _toestand({"toestand": "https://example.org/Toestand/niet-actief"}) == "niet-actief"


def test_toestand_none_when_missing_or_nonstring() -> None:
    assert _toestand({}) is None
    assert _toestand({"AIMToestand_toestand": 123}) is None
    assert _toestand({"AIMToestand_toestand": ""}) is None
    assert _toestand({"toestand": ""}) is None


def test_naampad_parts_from_list() -> None:
    doc = {"naampad_parts": ["straat", "nummer"]}
    assert _naampad_parts(doc) == '["straat","nummer"]'


def test_naampad_parts_from_naampad_string() -> None:
    doc = {"NaampadObject_naampad": "/straat/nummer/bus"}
    assert _naampad_parts(doc) == '["straat","nummer","bus"]'


def test_naampad_parts_none_when_empty() -> None:
    assert _naampad_parts({}) is None
    assert _naampad_parts({"naampad_parts": []}) is None
    assert _naampad_parts({"NaampadObject_naampad": ""}) is None


def test_naampad_parent_from_field() -> None:
    doc = {"naampad_parent": "/straat/nummer"}
    assert _naampad_parent(doc) == "/straat/nummer"


def test_naampad_parent_from_parts_list() -> None:
    doc = {"naampad_parts": ["straat", "nummer", "bus"]}
    assert _naampad_parent(doc) == "straat/nummer"


def test_naampad_parent_from_naampad_string() -> None:
    doc = {"NaampadObject_naampad": "/straat/nummer/bus"}
    assert _naampad_parent(doc) == "/straat/nummer"


def test_naampad_parent_none_when_single_part() -> None:
    doc = {"naampad_parts": ["straat"]}
    assert _naampad_parent(doc) is None


def test_remaining_attributes_excludes_known_keys() -> None:
    doc = {
        "uuid": "abc",
        "@id": "urn:x",
        "@type": "https://x",
        "_key": "k",
        "custom_field": "value",
        "another": 42,
    }
    result = _remaining_attributes(doc)
    assert result is not None
    assert "custom_field" in result
    assert "another" in result
    assert "@id" not in result
    assert "@type" not in result
    assert "_key" not in result


def test_remaining_attributes_none_when_all_excluded() -> None:
    doc = {
        "@id": "urn:x",
        "@type": "https://x",
        "_key": "k",
        "uuid": "abc",
    }
    assert _remaining_attributes(doc) is None


def test_resolve_assettype_from_lookup() -> None:
    lookup = {"key-1": "uuid-1", "key-2": "uuid-2"}
    assert _resolve_assettype({"assettype_key": "key-1"}, lookup) == "uuid-1"


def test_resolve_assettype_none_when_missing() -> None:
    assert _resolve_assettype({}, {}) is None
    assert _resolve_assettype({"assettype_key": None}, {}) is None
    assert _resolve_assettype({"assettype_key": "unknown"}, {}) is None
