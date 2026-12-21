"""Tests for BestekkenSyncer._transform and REQUIRED_COLUMNS."""

from __future__ import annotations

from arangodbtopostgis.sync_bestekken import BestekkenSyncer


def test_bestekken_transform_maps_fields() -> None:
    syncer = BestekkenSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "eDeltaDossiernummer": "D/2024/12345",
        "eDeltaBesteknummer": "BK-2024-001",
        "aannemerNaam": "Aannemer NV",
        "awvId": "AWV-123",
        "aannemerReferentie": "REF-001",
        "actief": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["e_delta_dossiernummer"] == "D/2024/12345"
    assert row["e_delta_besteknummer"] == "BK-2024-001"
    assert row["aannemer_naam"] == "Aannemer NV"
    assert row["awv_id"] == "AWV-123"
    assert row["aannemer_referentie"] == "REF-001"
    assert row["actief"] is True


def test_bestekken_required_columns_uuid_only() -> None:
    syncer = BestekkenSyncer()
    # BestekkenSyncer overrides REQUIRED_COLUMNS to only ("uuid",), so a row
    # with only uuid and actief missing should still be valid.
    row = syncer._transform({"uuid": "11111111-1111-1111-1111-111111111111"})
    assert row is not None
    assert syncer._is_valid(row)


def test_bestekken_transform_missing_uuid_invalid() -> None:
    syncer = BestekkenSyncer()
    row = syncer._transform({"actief": True})
    assert row is not None
    assert not syncer._is_valid(row)
