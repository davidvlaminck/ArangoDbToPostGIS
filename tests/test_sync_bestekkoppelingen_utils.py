"""Tests for pure helper functions in sync_bestekkoppelingen."""

from __future__ import annotations

from datetime import date, datetime

from arangodbtopostgis.sync_bestekkoppelingen import (
    _asset_uuid_from_edge,
    _parse_bestek_uuid,
    _parse_dt,
    _status_tail,
    _transform,
)


def test_parse_bestek_uuid_valid() -> None:
    doc = {
        "DtcBestekkoppeling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212-extra",
        }
    }
    assert _parse_bestek_uuid(doc) == "a9bfeccc-c381-47a2-9818-805e9a80b212"


def test_parse_bestek_uuid_short_identifier() -> None:
    doc = {
        "DtcBestekkoppeling_bestekId": {
            "DtcIdentificator_identificator": "short-id",
        }
    }
    assert _parse_bestek_uuid(doc) == "short-id"


def test_parse_bestek_uuid_missing() -> None:
    assert _parse_bestek_uuid({}) is None
    assert _parse_bestek_uuid({"DtcBestekkoppeleling_bestekId": {}}) is None
    assert _parse_bestek_uuid({"DtcBestekkoppeleling_bestekId": None}) is None


def test_asset_uuid_from_edge_valid() -> None:
    assert _asset_uuid_from_edge({"_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca"}) == (
        "5c81d732-70ce-42e5-9d6f-21eb06f092ca"
    )


def test_asset_uuid_from_edge_invalid() -> None:
    assert _asset_uuid_from_edge({"_from": "assets/00271208"}) == "00271208"
    assert _asset_uuid_from_edge({"_from": "no-slash"}) is None
    assert _asset_uuid_from_edge({}) is None
    assert _asset_uuid_from_edge({"_from": 123}) is None
    assert _asset_uuid_from_edge({"_from": "assets/"}) is None


def test_parse_dt_none_and_empty() -> None:
    assert _parse_dt(None) is None
    assert _parse_dt("") is None
    assert _parse_dt("   ") is None


def test_parse_dt_datetime() -> None:
    dt = datetime(2026, 12, 21, 9, 30, 0)
    assert _parse_dt(dt) == "2026-12-21T09:30:00"


def test_parse_dt_date() -> None:
    d = date(2026, 12, 21)
    assert _parse_dt(d) == "2026-12-21"


def test_parse_dt_string() -> None:
    assert _parse_dt("2026-12-21") == "2026-12-21"
    assert _parse_dt("  2026-12-21  ") == "2026-12-21"


def test_status_tail_valid() -> None:
    assert _status_tail("https://example.org/Status/actief") == "actief"
    assert _status_tail("actief") == "actief"
    assert _status_tail("  spaced  ") == "spaced"


def test_status_tail_none_when_invalid() -> None:
    assert _status_tail(None) is None
    assert _status_tail("") is None
    assert _status_tail("   ") is None
    assert _status_tail(123) is None


def test_transform_valid_edge() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
        "DtcBestekkoppeling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212",
        },
        "volgnummer": 3,
        "DtcBestekkoppeling_actiefVan": "2026-01-01",
        "DtcBestekkoppeling_actiefTot": "2026-12-31",
        "DtcBestekkoppeling_status": "https://example.org/Status/actief",
    }
    row = _transform(doc)
    assert row is not None
    assert row["_key"] == "edge-1"
    assert row["asset_uuid"] == "5c81d732-70ce-42e5-9d6f-21eb06f092ca"
    assert row["bestek_uuid"] == "a9bfeccc-c381-47a2-9818-805e9a80b212"
    assert row["volgnummer"] == 3
    assert row["start_datum"] == "2026-01-01"
    assert row["eind_datum"] == "2026-12-31"
    assert row["koppeling_status"] == "actief"


def test_transform_uses_volgorde_fallback() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
        "DtcBestekkoppeling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212",
        },
        "volgorde": 1,
    }
    row = _transform(doc)
    assert row is not None
    assert row["volgnummer"] == 1


def test_transform_skips_non_uuid_asset_key() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/00271208",
        "DtcBestekkoppeleling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212",
        },
        "volgnummer": 1,
    }
    assert _transform(doc) is None


def test_transform_skips_missing_fields() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
    }
    assert _transform(doc) is None


def test_transform_skips_out_of_range_volgnummer() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
        "DtcBestekkoppeleling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212",
        },
        "volgnummer": 40000,
    }
    assert _transform(doc) is None


def test_transform_skips_non_numeric_volgnummer() -> None:
    doc = {
        "_key": "edge-1",
        "_from": "assets/5c81d732-70ce-42e5-9d6f-21eb06f092ca",
        "DtcBestekkoppeleling_bestekId": {
            "DtcIdentificator_identificator": "a9bfeccc-c381-47a2-9818-805e9a80b212",
        },
        "volgnummer": "not-a-number",
    }
    assert _transform(doc) is None
