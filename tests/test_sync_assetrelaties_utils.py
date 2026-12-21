"""Tests for sync_assetrelaties._transform (edge collection with lookups)."""

from __future__ import annotations

from arangodbtopostgis.sync_assetrelaties import _transform

VALID_UUID = "5c81d732-70ce-42e5-9d6f-21eb06f092ca"
VALID_UUID2 = "11111111-1111-1111-1111-111111111111"
VALID_KEY = "c8f05b88-563e-4e51-9a9e-04f5f2c580dd"


def test_assetrelaties_transform_valid_edge() -> None:
    lookup = (
        {"rt-key-1": "rt-uuid-1"},  # by_key
        {"https://example.org/Heeft": "rt-uuid-1"},  # by_uri
    )
    doc = {
        "_key": VALID_KEY,
        "_from": f"assets/{VALID_UUID}",
        "_to": f"assets/{VALID_UUID2}",
        "relatietype_key": "rt-key-1",
        "RelatieObject_bron": {"@type": "https://example.org/Asset"},
        "RelatieObject_doel": {"@type": "https://example.org/Asset"},
        "RelatieObject_assetId": {
            "DtcIdentificator_identificator": "ID-123",
            "DtcIdentificator_toegekendDoor": "AWV",
        },
        "RelatieObject_typeURI": "https://example.org/Heeft",
        "AIMDBStatus_isActief": True,
        "extra_field": "should be in attributes",
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["uuid"] == VALID_KEY
    assert row["bron_asset_uuid"] == VALID_UUID
    assert row["doel_asset_uuid"] == VALID_UUID2
    assert row["relatietype_uuid"] == "rt-uuid-1"
    assert row["bron_type"] == "https://example.org/Asset"
    assert row["doel_type"] == "https://example.org/Asset"
    assert row["type_uri"] == "https://example.org/Heeft"
    assert row["asset_id_identificator"] == "ID-123"
    assert row["asset_id_toegekend_door"] == "AWV"
    assert row["actief"] is True
    assert "extra_field" in row["attributes"]


def test_assetrelaties_transform_skips_invalid_uuids() -> None:
    lookup: tuple[dict[str, str], dict[str, str]] = ({}, {})
    # non-UUID _key
    assert (
        _transform(
            {"_key": "not-a-uuid", "_from": f"assets/{VALID_UUID}", "_to": f"assets/{VALID_UUID2}"},
            lookup,
        )
        is None
    )
    # non-UUID _from
    assert (
        _transform(
            {"_key": VALID_KEY, "_from": "assets/not-a-uuid", "_to": f"assets/{VALID_UUID2}"},
            lookup,
        )
        is None
    )
    # non-UUID _to
    assert (
        _transform(
            {"_key": VALID_KEY, "_from": f"assets/{VALID_UUID}", "_to": "assets/not-a-uuid"}, lookup
        )
        is None
    )


def test_assetrelaties_transform_resolves_relatietype_by_uri_fallback() -> None:
    lookup: tuple[dict[str, str], dict[str, str]] = (
        {},  # by_key empty
        {"https://example.org/Sturing": "rt-uuid-sturing"},
    )
    doc = {
        "_key": VALID_KEY,
        "_from": f"assets/{VALID_UUID}",
        "_to": f"assets/{VALID_UUID2}",
        "relatietype_key": "unknown-key",
        "@type": "https://example.org/Sturing",
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["relatietype_uuid"] == "rt-uuid-sturing"


def test_assetrelaties_transform_actief_defaults_from_isDeleted() -> None:
    lookup: tuple[dict[str, str], dict[str, str]] = ({}, {})
    doc = {
        "_key": VALID_KEY,
        "_from": f"assets/{VALID_UUID}",
        "_to": f"assets/{VALID_UUID2}",
        "AIMDBStatus_isActief": None,
        "isDeleted": False,
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["actief"] is True  # not False


def test_assetrelaties_transform_actief_false_when_isDeleted_true() -> None:
    lookup: tuple[dict[str, str], dict[str, str]] = ({}, {})
    doc = {
        "_key": VALID_KEY,
        "_from": f"assets/{VALID_UUID}",
        "_to": f"assets/{VALID_UUID2}",
        "AIMDBStatus_isActief": None,
        "isDeleted": True,
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["actief"] is False


def test_assetrelaties_transform_excludes_attribute_keys() -> None:
    lookup: tuple[dict[str, str], dict[str, str]] = ({}, {})
    doc = {
        "_key": VALID_KEY,
        "_from": f"assets/{VALID_UUID}",
        "_to": f"assets/{VALID_UUID2}",
        "_id": f"{VALID_KEY}/123",
        "_rev": "_abc",
        "@id": "urn:x",
        "@type": "https://example.org/x",
        "uuid": VALID_KEY,
        "relatietype_key": "k",
        "RelatieObject_bron": {},
        "RelatieObject_doel": {},
        "RelatieObject_bronAssetId": "should-be-excluded",
        "RelatieObject_doelAssetId": "should-be-excluded",
        "RelatieObject_assetId": {},
        "RelatieObject_typeURI": "https://example.org/x",
        "AIMDBStatus_isActief": True,
        "custom_field": "keep-me",
    }
    row = _transform(doc, lookup)
    assert row is not None
    attrs = row["attributes"]
    assert attrs is not None
    assert "custom_field" in attrs
    assert "_id" not in attrs
    assert "_key" not in attrs
    assert "@id" not in attrs
    assert "@type" not in attrs
    assert "relatietype_key" not in attrs
