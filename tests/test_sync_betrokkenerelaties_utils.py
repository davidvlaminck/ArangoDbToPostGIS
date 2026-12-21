"""Tests for sync_betrokkenerelaties._transform (edge collection with agent lookups)."""

from __future__ import annotations

from arangodbtopostgis.sync_betrokkenerelaties import _transform

VALID_ASSET_UUID = "5c81d732-70ce-42e5-9d6f-21eb06f092ca"
AGENT_KEY = "agent-key-1"
AGENT_UUID = "agent-uuid-1"


def test_betrokkenerelaties_transform_valid_edge() -> None:
    lookup: tuple[dict[str, str], dict[str, str], dict[str, str]] = (
        {},  # rt_by_key
        {},  # rt_by_uri
        {AGENT_KEY: AGENT_UUID},  # agent_by_key
    )
    doc = {
        "_key": "edge-1",
        "_from": f"assets/{VALID_ASSET_UUID}",
        "_to": f"agents/{AGENT_KEY}",
        "rol": "https://example.org/Rol/eigenaar",
        "RelatieObject_bron": {"@type": "https://example.org/Asset"},
        "RelatieObject_doel": {"@type": "https://example.org/Agent"},
        "RelatieObject_assetId": {
            "DtcIdentificator_identificator": "ID-456",
            "DtcIdentificator_toegekendDoor": "AWV",
        },
        "RelatieObject_typeURI": "https://example.org/Rol/eigenaar",
        "AIMDBStatus_isActief": True,
        "custom_field": "keep-me",
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["uuid"] == "edge-1"
    assert row["bron_asset_uuid"] == VALID_ASSET_UUID
    assert row["bron_agent_uuid"] is None
    assert row["doel_agent_uuid"] == AGENT_UUID
    assert row["rol"] == "https://example.org/Rol/eigenaar"
    assert row["bron_type"] == "https://example.org/Asset"
    assert row["doel_type"] == "https://example.org/Agent"
    assert row["type_uri"] == "https://example.org/Rol/eigenaar"
    assert row["asset_id_identificator"] == "ID-456"
    assert row["asset_id_toegekend_door"] == "AWV"
    assert row["actief"] is True
    assert "custom_field" in row["attributes"]


def test_betrokkenerelaties_transform_skips_missing_doel_agent() -> None:
    lookup: tuple[dict[str, str], dict[str, str], dict[str, str]] = ({}, {}, {})
    doc = {
        "_key": "edge-1",
        "_from": f"assets/{VALID_ASSET_UUID}",
        "_to": "agents/missing-key",
    }
    assert _transform(doc, lookup) is None


def test_betrokkenerelaties_transform_skips_no_bron_at_all() -> None:
    lookup: tuple[dict[str, str], dict[str, str], dict[str, str]] = ({}, {}, {})
    doc = {
        "_key": "edge-1",
        "_from": f"agents/{AGENT_KEY}",
        "_to": f"agents/{AGENT_KEY}",
    }
    assert _transform(doc, lookup) is None


def test_betrokkenerelaties_transform_uuid_from_ref_prefix_match() -> None:
    # _from must start with "assets/" to be treated as asset
    doc = {
        "_key": "edge-1",
        "_from": f"assets/{VALID_ASSET_UUID}",
        "_to": f"agents/{AGENT_KEY}",
    }
    row = _transform(doc, ({}, {}, {AGENT_KEY: AGENT_UUID}))
    assert row is not None
    assert row["bron_asset_uuid"] == VALID_ASSET_UUID


def test_betrokkenerelaties_transform_rol_from_HeeftBetrokkene_rol_fallback() -> None:
    lookup: tuple[dict[str, str], dict[str, str], dict[str, str]] = (
        {},
        {},
        {AGENT_KEY: AGENT_UUID},
    )
    doc = {
        "_key": "edge-1",
        "_from": f"assets/{VALID_ASSET_UUID}",
        "_to": f"agents/{AGENT_KEY}",
        "rol": None,
        "HeeftBetrokkene_rol": "https://example.org/Rol/gebruiker",
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["rol"] == "https://example.org/Rol/gebruiker"


def test_betrokkenerelaties_transform_actief_defaults_from_isDeleted() -> None:
    lookup: tuple[dict[str, str], dict[str, str], dict[str, str]] = (
        {},
        {},
        {AGENT_KEY: AGENT_UUID},
    )
    doc = {
        "_key": "edge-1",
        "_from": f"assets/{VALID_ASSET_UUID}",
        "_to": f"agents/{AGENT_KEY}",
        "AIMDBStatus_isActief": None,
        "isDeleted": False,
    }
    row = _transform(doc, lookup)
    assert row is not None
    assert row["actief"] is True
