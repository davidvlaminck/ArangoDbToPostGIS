"""Tests for UUID normalization."""

from __future__ import annotations

from arangodbtopostgis.uuid_utils import normalize_uuid


def test_normalize_uuid_returns_canonical_form() -> None:
    assert normalize_uuid("0027e368-fe2e-4b95-ae54-d311d0ef31f8") == (
        "0027e368-fe2e-4b95-ae54-d311d0ef31f8"
    )


def test_normalize_uuid_uppercase_is_normalized() -> None:
    assert normalize_uuid("0027E368-FE2E-4B95-AE54-D311D0EF31F8") == (
        "0027e368-fe2e-4b95-ae54-d311d0ef31f8"
    )


def test_normalize_uuid_with_braces_is_normalized() -> None:
    assert normalize_uuid("{0027e368-fe2e-4b95-ae54-d311d0ef31f8}") == (
        "0027e368-fe2e-4b95-ae54-d311d0ef31f8"
    )


def test_normalize_uuid_invalid_string_returns_none() -> None:
    assert normalize_uuid("not-a-uuid") is None
    assert normalize_uuid("") is None
    assert normalize_uuid("0027e368-fe2e-4b95-ae54-d311d0ef31f8-extra") is None


def test_normalize_uuid_non_string_returns_none() -> None:
    assert normalize_uuid(None) is None
    assert normalize_uuid(123) is None
    assert normalize_uuid(["0027e368-fe2e-4b95-ae54-d311d0ef31f8"]) is None
