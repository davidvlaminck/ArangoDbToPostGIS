"""Tests for ToezichtgroepenSyncer._transform (BaseSyncer field mapping)."""

from __future__ import annotations

from arangodbtopostgis.sync_toezichtgroepen import ToezichtgroepenSyncer


def test_toezichtgroepen_transform_maps_fields() -> None:
    syncer = ToezichtgroepenSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "Toezichtgroep Wegen",
        "type": "https://wegenenverkeer.data.vlaanderen.be/ns/organisatie#Toezichtgroep",
        "omschrijving": "Toezicht op wegen",
        "actief": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] == "Toezichtgroep Wegen"
    assert (
        row["type_groep"]
        == "https://wegenenverkeer.data.vlaanderen.be/ns/organisatie#Toezichtgroep"
    )
    assert row["omschrijving"] == "Toezicht op wegen"
    assert row["actief"] is True


def test_toezichtgroepen_transform_missing_fields_none() -> None:
    syncer = ToezichtgroepenSyncer()
    row = syncer._transform({"uuid": "11111111-1111-1111-1111-111111111111"})
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] is None
    assert row["type_groep"] is None
    assert row["omschrijving"] is None
    # DEFAULTS applies actief=True when missing
    assert row["actief"] is True


def test_toezichtgroepen_transform_actief_defaults_true() -> None:
    syncer = ToezichtgroepenSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "X",
        "type": "https://example.org/X",
        "omschrijving": "X",
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["actief"] is True
