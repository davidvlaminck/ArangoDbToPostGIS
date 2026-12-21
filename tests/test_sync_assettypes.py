"""Tests for AssettypesSyncer._transform (BaseSyncer field mapping)."""

from __future__ import annotations

from arangodbtopostgis.sync_assettypes import AssettypesSyncer


def test_assettypes_transform_maps_all_fields() -> None:
    syncer = AssettypesSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "Pompstation",
        "label": "Pompstation",
        "uri": "https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#Pompstation",
        "short_uri": "PW",
        "definitie": "A placeholder.",
        "actief": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] == "Pompstation"
    assert row["label"] == "Pompstation"
    assert row["uri"] == "https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#Pompstation"
    assert row["short_uri"] == "PW"
    assert row["definitie"] == "A placeholder."
    assert row["actief"] is True


def test_assettypes_transform_missing_fields_none() -> None:
    syncer = AssettypesSyncer()
    row = syncer._transform({"uuid": "11111111-1111-1111-1111-111111111111"})
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] is None
    assert row["label"] is None
    assert row["uri"] is None
    assert row["short_uri"] is None
    assert row["definitie"] is None
    # DEFAULTS applies actief=True when missing
    assert row["actief"] is True


def test_assettypes_transform_actief_defaults_true() -> None:
    syncer = AssettypesSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "X",
        "label": "X",
        "uri": "https://example.org/X",
        "short_uri": "X",
        "definitie": "X",
        # actief missing -> DEFAULTS applies actief=True
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["actief"] is True
