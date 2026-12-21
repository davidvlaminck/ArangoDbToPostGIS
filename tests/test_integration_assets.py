"""Integration tests for assets export against real ArangoDB and PostGIS.

These tests require running ArangoDB (127.0.0.1:8529) and PostGIS
(127.0.0.1:5434) containers. They are marked ``integration`` and skipped
unless explicitly requested with ``-m integration``.
"""

from __future__ import annotations

from typing import Any

import pytest

from arangodbtopostgis.sync_assets import export_assets

pytestmark = pytest.mark.integration


VALID_ASSET_UUID = "5c81d732-70ce-42e5-9d6f-21eb06f092ca"
VALID_ASSETTYPE_UUID = "11111111-1111-1111-1111-111111111111"


@pytest.fixture
def seeded_assets_and_types(
    arango_db: Any,
    ensure_test_tables: None,
    clean_managed_tables: None,
) -> None:
    """Seed Arango assettypes and assets collections; ensure PostGIS tables exist."""
    # Seed assettypes so the assettype lookup resolves.
    try:
        arango_db.create_collection("assettypes")
    except Exception:
        pass
    at_col = arango_db.collection("assettypes")
    try:
        at_col.truncate()
    except Exception:
        pass
    at_col.insert_many(
        [
            {
                "_key": "assettype-key-1",
                "uuid": VALID_ASSETTYPE_UUID,
                "naam": "Pompstation",
                "label": "Pompstation",
                "uri": "https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#Pompstation",
                "short_uri": "PW",
                "definitie": "A pompstation.",
                "actief": True,
            }
        ]
    )

    # Seed assets.
    try:
        arango_db.create_collection("assets")
    except Exception:
        pass
    a_col = arango_db.collection("assets")
    try:
        a_col.truncate()
    except Exception:
        pass
    a_col.insert_many(
        [
            {
                "_key": VALID_ASSET_UUID,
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
            },
            {
                "_key": "22222222-2222-2222-2222-222222222222",
                "assettype_key": "assettype-key-1",
                "AIMDBStatus_isActief": False,
                "AIMNaamObject_naam": "Inactive Asset",
                "wkt": "POINT(1 1)",
            },
            {
                # Non-UUID _key → should be skipped.
                "_key": "not-a-uuid",
                "AIMDBStatus_isActief": True,
                "AIMNaamObject_naam": "Bad Asset",
            },
        ]
    )


def test_export_assets_loads_valid_assets(
    arango_db: Any,
    pg_conn: Any,
    seeded_assets_and_types: None,
) -> None:
    """export_assets should insert valid assets and skip invalid ones."""
    count = export_assets(arango_env="test", postgis_env="test", workers=1)
    assert count == 2  # 2 valid assets (non-UUID key skipped)

    with pg_conn.cursor() as cur:
        cur.execute("SELECT uuid, naam, actief, assettype FROM public.assets ORDER BY uuid")
        rows = cur.fetchall()

    uuids = {str(r[0]) for r in rows}
    assert VALID_ASSET_UUID in uuids
    assert "22222222-2222-2222-2222-222222222222" in uuids
    assert len(rows) == 2

    # Check first asset details.
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT assettype, actief, asset_id_identificator, naam, wkt, attributes "
            "FROM public.assets WHERE uuid = %s",
            (VALID_ASSET_UUID,),
        )
        row = cur.fetchone()
    assert row is not None
    assert str(row[0]) == VALID_ASSETTYPE_UUID
    assert row[1] is True
    assert row[2] == "ID-123"
    assert row[3] == "My Asset"
    assert row[4] == "POINT(0 0)"
    assert row[5] is not None
    assert "extra_field" in row[5]


def test_export_assets_creates_geometrie_rows(
    arango_db: Any,
    pg_conn: Any,
    seeded_assets_and_types: None,
) -> None:
    """export_assets should compute geometry rows in the geometrie table."""
    export_assets(arango_env="test", postgis_env="test", workers=1)

    with pg_conn.cursor() as cur:
        cur.execute("SELECT asset_uuid, wkt FROM public.geometrie ORDER BY asset_uuid")
        rows = cur.fetchall()

    assert len(rows) == 2
    uuids = {str(r[0]) for r in rows}
    assert VALID_ASSET_UUID in uuids
    assert "22222222-2222-2222-2222-222222222222" in uuids

    # Check WKT stored.
    with pg_conn.cursor() as cur:
        cur.execute("SELECT wkt FROM public.geometrie WHERE asset_uuid = %s", (VALID_ASSET_UUID,))
        assert cur.fetchone()[0] == "POINT(0 0)"
