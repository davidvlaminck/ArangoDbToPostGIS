"""Tests for IdentiteitenSyncer._transform (BaseSyncer field mapping)."""

from __future__ import annotations

from arangodbtopostgis.sync_identiteiten import IdentiteitenSyncer


def test_identiteiten_transform_maps_fields() -> None:
    syncer = IdentiteitenSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "type": "https://wegenenverkeer.data.vlaanderen.be/ns/persoon#NatuurlijkPersoon",
        "naam": "Jansen",
        "voornaam": "Piet",
        "gebruikersnaam": "pjansen",
        "systeem": True,
        "voId": "vo-123",
        "bron": "AGIV",
        "actief": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert (
        row["type_identiteit"]
        == "https://wegenenverkeer.data.vlaanderen.be/ns/persoon#NatuurlijkPersoon"
    )
    assert row["naam"] == "Jansen"
    assert row["voornaam"] == "Piet"
    assert row["gebruikersnaam"] == "pjansen"
    assert row["systeem"] is True
    assert row["vo_id"] == "vo-123"
    assert row["bron"] == "AGIV"
    assert row["actief"] is True


def test_identiteiten_transform_missing_fields_none() -> None:
    syncer = IdentiteitenSyncer()
    row = syncer._transform({"uuid": "11111111-1111-1111-1111-111111111111"})
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["type_identiteit"] is None
    assert row["naam"] is None
    assert row["voornaam"] is None
    assert row["gebruikersnaam"] is None
    assert row["systeem"] is None
    assert row["vo_id"] is None
    assert row["bron"] is None
    # DEFAULTS applies actief=True when missing
    assert row["actief"] is True


def test_identiteiten_transform_actief_defaults_true() -> None:
    syncer = IdentiteitenSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "type": "https://example.org/X",
        "naam": "X",
        "voornaam": "X",
        "gebruikersnaam": "X",
        "systeem": False,
        "voId": None,
        "bron": None,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["actief"] is True
