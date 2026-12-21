"""Tests for BeheerdersSyncer._transform (BaseSyncer field mapping)."""

from __future__ import annotations

from arangodbtopostgis.sync_beheerders import BeheerdersSyncer


def test_beheerders_transform_maps_fields() -> None:
    syncer = BeheerdersSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "De Werkvennootschap",
        "type": "https://wegenenverkeer.data.vlaanderen.be/ns/organisatie#Bestuur",
        "referentie": "DWV",
        "actief": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] == "De Werkvennootschap"
    assert (
        row["type_beheerder"] == "https://wegenenverkeer.data.vlaanderen.be/ns/organisatie#Bestuur"
    )
    assert row["referentie"] == "DWV"
    assert row["actief"] is True


def test_beheerders_transform_missing_fields_none() -> None:
    syncer = BeheerdersSyncer()
    row = syncer._transform({"uuid": "11111111-1111-1111-1111-111111111111"})
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] is None
    assert row["type_beheerder"] is None
    assert row["referentie"] is None
    # DEFAULTS applies actief=True when missing
    assert row["actief"] is True


def test_beheerders_transform_actief_defaults_true() -> None:
    syncer = BeheerdersSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "X",
        "type": "https://example.org/X",
        "referentie": "X",
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["actief"] is True
