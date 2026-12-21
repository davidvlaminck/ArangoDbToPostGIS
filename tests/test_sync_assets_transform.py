"""Tests for sync_assets._transform (full asset document transform)."""

from __future__ import annotations

from arangodbtopostgis.sync_assets import _transform

VALID_UUID = "5c81d732-70ce-42e5-9d6f-21eb06f092ca"


def test_transform_full_document() -> None:
    lookup = {"assettype-key-1": "assettype-uuid-1"}
    doc = {
        "_key": VALID_UUID,
        "assettype_key": "assettype-key-1",
        "AIMDBStatus_isActief": True,
        "AIMObject_assetId": {
            "DtcIdentificator_identificator": "ID-123",
            "DtcIdentificator_toegekendDoor": "AWV",
        },
        "AIMObject_typeURI": "https://example.org/Asset",
        "AIMToestand_toestand": "https://example.org/Toestand/actief",
        "AIMObject_notitie": "A note",
        "AIMNaamObject_naam": "My Asset",
        "NaampadObject_naampad": "/straat/nummer/bus",
        "AIMVersie_assetVersie": {
            "DtcAssetVersie_context": "ctx",
            "DtcAssetVersie_timestamp": "2026-01-01T00:00:00",
            "DtcAssetVersie_versienummer": 1,
        },
        "datumOprichtingObject": "2026-01-01",
        "wkt": "POINT(0 0)",
        "geo": {"type": "Point", "coordinates": [0, 0]},
        "extra_field": "should be in attributes",
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["uuid"] == VALID_UUID
    assert row["assettype"] == "assettype-uuid-1"
    assert row["actief"] is True
    assert row["asset_id_identificator"] == "ID-123"
    assert row["asset_id_toegekend_door"] == "AWV"
    assert row["type_uri"] == "https://example.org/Asset"
    assert row["toestand"] == "actief"
    assert row["notitie"] == "A note"
    assert row["naam"] == "My Asset"
    assert row["naampad"] == "/straat/nummer/bus"
    assert row["naampad_parts"] == '["straat","nummer","bus"]'
    assert row["naampad_parent"] == "/straat/nummer"
    assert row["asset_versie_context"] == "ctx"
    assert row["asset_versie_timestamp"] == "2026-01-01T00:00:00"
    assert row["asset_versie_versienummer"] == "1"
    assert row["datum_oprichting_object"] == "2026-01-01"
    assert row["wkt"] == "POINT(0 0)"
    assert row["geo"] == '{"type":"Point","coordinates":[0,0]}'
    assert "extra_field" in row["attributes"]


def test_transform_skips_non_uuid_key() -> None:
    assert _transform({"_key": "not-a-uuid"}, {}) is None


def test_transform_missing_assettype_key() -> None:
    doc = {"_key": VALID_UUID, "AIMDBStatus_isActief": True}
    row = _transform(doc, {})
    assert row is not None
    assert row["assettype"] is None


def test_transform_actief_defaults_from_isDeleted_false() -> None:
    doc = {
        "_key": VALID_UUID,
        "AIMDBStatus_isActief": None,
        "isDeleted": False,
    }
    row = _transform(doc, {})
    assert row is not None
    assert row["actief"] is True


def test_transform_actief_defaults_from_isDeleted_true() -> None:
    doc = {
        "_key": VALID_UUID,
        "AIMDBStatus_isActief": None,
        "isDeleted": True,
    }
    row = _transform(doc, {})
    assert row is not None
    assert row["actief"] is False


def test_transform_actief_explicit_false() -> None:
    doc = {
        "_key": VALID_UUID,
        "AIMDBStatus_isActief": False,
    }
    row = _transform(doc, {})
    assert row is not None
    assert row["actief"] is False


def test_transform_type_uri_falls_back_to_at_type() -> None:
    doc = {
        "_key": VALID_UUID,
        "@type": "https://example.org/FallbackType",
    }
    row = _transform(doc, {})
    assert row is not None
    assert row["type_uri"] == "https://example.org/FallbackType"


def test_transform_wkt_none_when_missing_or_empty() -> None:
    doc = {"_key": VALID_UUID}
    row = _transform(doc, {})
    assert row is not None
    assert row["wkt"] is None

    doc2 = {"_key": VALID_UUID, "wkt": ""}
    row2 = _transform(doc2, {})
    assert row2 is not None
    assert row2["wkt"] is None


def test_transform_extra_fields_go_to_attributes() -> None:
    doc = {
        "_key": VALID_UUID,
        "custom_field": "keep-me",
        "another": 42,
    }
    row = _transform(doc, {})
    assert row is not None
    attrs = row["attributes"]
    assert attrs is not None
    assert "custom_field" in attrs
    assert "another" in attrs


def test_transform_attributes_none_when_only_excluded_keys() -> None:
    doc = {
        "_key": VALID_UUID,
        "@id": "urn:x",
        "@type": "https://example.org/x",
        "_id": "edge-1/123",
        "_rev": "_abc",
        "uuid": VALID_UUID,
    }
    row = _transform(doc, {})
    assert row is not None
    assert row["attributes"] is None
