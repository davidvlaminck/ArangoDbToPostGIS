"""Tests for RelatietypesSyncer._transform (URI-based skip)."""

from __future__ import annotations

from arangodbtopostgis.sync_relatietypes import RelatietypesSyncer


def test_relatietypes_transform_skips_missing_uri() -> None:
    syncer = RelatietypesSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "GevoedDoor",
        "label": "Gevoed Door",
        "uri": None,
        "short_uri": None,
        "definitie": "...",
        "actief": True,
        "gericht": True,
    }
    assert syncer._transform(doc) is None


def test_relatietypes_transform_skips_empty_uri() -> None:
    syncer = RelatietypesSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "GevoedDoor",
        "label": "Gevoed Door",
        "uri": "",
        "short_uri": None,
        "definitie": "...",
        "actief": True,
        "gericht": True,
    }
    assert syncer._transform(doc) is None


def test_relatietypes_transform_passes_with_uri() -> None:
    syncer = RelatietypesSyncer()
    doc = {
        "uuid": "11111111-1111-1111-1111-111111111111",
        "naam": "Heeft",
        "label": "Heeft",
        "uri": "https://wegenenverkeer.data.vlaanderen.be/ns/relatieobject#Heeft",
        "short": "H",
        "definitie": "A relation.",
        "actief": True,
        "gericht": True,
    }
    row = syncer._transform(doc)
    assert row is not None
    assert row["uuid"] == "11111111-1111-1111-1111-111111111111"
    assert row["naam"] == "Heeft"
    assert row["uri"] == "https://wegenenverkeer.data.vlaanderen.be/ns/relatieobject#Heeft"
    assert row["short_uri"] == "H"
    assert row["definitie"] == "A relation."
    assert row["actief"] is True
    assert row["gericht"] is True


def test_relatietypes_required_columns_uuid_and_uri() -> None:
    syncer = RelatietypesSyncer()
    assert syncer.REQUIRED_COLUMNS == ("uuid", "uri")
    # uri missing → invalid
    row = syncer._transform({"uuid": "abc", "uri": None})
    assert row is None
    # uri present but actief missing → DEFAULTS sets actief=True
    row = syncer._transform({"uuid": "abc", "uri": "https://example.org/x"})
    assert row is not None
    assert row["actief"] is True
