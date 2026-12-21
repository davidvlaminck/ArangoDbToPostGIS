"""Tests for CSV row building in sync_parallel."""

from __future__ import annotations

from datetime import date, datetime

from arangodbtopostgis.sync_parallel import _csv_value, _row_csv


def test_csv_value_none_returns_none() -> None:
    assert _csv_value(None) is None


def test_csv_value_bool_is_true_false() -> None:
    assert _csv_value(True) == "true"
    assert _csv_value(False) == "false"


def test_csv_value_date_and_datetime_isoformat() -> None:
    d = date(2026, 12, 21)
    assert _csv_value(d) == "2026-12-21"

    dt = datetime(2026, 12, 21, 9, 30, 0)
    assert _csv_value(dt) == "2026-12-21T09:30:00"


def test_csv_value_passthrough() -> None:
    assert _csv_value("hello") == "hello"
    assert _csv_value(42) == 42


def test_row_csv_builds_csv_row() -> None:
    row = {"uuid": "abc", "naam": "test", "actief": True, "volgnummer": None}
    columns = ("uuid", "naam", "actief", "volgnummer")
    assert _row_csv(row, columns) == "abc,test,true,\r\n"


def test_row_csv_missing_column_yields_empty() -> None:
    row = {"uuid": "abc"}
    columns = ("uuid", "naam")
    assert _row_csv(row, columns) == "abc,\r\n"
