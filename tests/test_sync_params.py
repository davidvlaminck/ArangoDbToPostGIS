"""Tests for the final finished_at sync step."""

from __future__ import annotations

from datetime import datetime
from unittest import mock

import pytest

from arangodbtopostgis.sync_params import (
    FINISHED_AT_KEY,
    _parse_timestamp,
    _read_finished_at,
    sync_finished_at,
)


def _fake_connection() -> tuple[mock.MagicMock, mock.MagicMock]:
    conn = mock.MagicMock()
    cursor = mock.MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    return conn, cursor


def test_parse_timestamp_handles_offsets_and_z() -> None:
    assert _parse_timestamp("2026-12-18T13:03:48.385799+01:00") == datetime.fromisoformat(
        "2026-12-18T13:03:48.385799+01:00"
    )
    assert _parse_timestamp("2026-12-18T12:03:48Z") == datetime.fromisoformat(
        "2026-12-18T12:03:48+00:00"
    )
    assert _parse_timestamp("") is None
    assert _parse_timestamp("not-a-timestamp") is None


def test_read_finished_at_prefers_value_attribute() -> None:
    db = mock.Mock()
    db.collection.return_value.get.return_value = {
        "_key": FINISHED_AT_KEY,
        "value": "2026-12-18T13:03:48.385799+01:00",
    }
    read = _read_finished_at(db)
    assert read is not None
    raw, timestamp = read
    assert raw == "2026-12-18T13:03:48.385799+01:00"
    assert timestamp == datetime.fromisoformat(raw)


def test_read_finished_at_falls_back_to_finished_at_attribute() -> None:
    db = mock.Mock()
    db.collection.return_value.get.return_value = None
    db.aql.execute.return_value = iter([{"_key": "other", "finished_at": "2026-01-02T03:04:05Z"}])
    read = _read_finished_at(db)
    assert read is not None
    raw, timestamp = read
    assert raw == "2026-01-02T03:04:05Z"
    assert timestamp == datetime.fromisoformat("2026-01-02T03:04:05+00:00")


def test_read_finished_at_returns_none_when_missing() -> None:
    db = mock.Mock()
    db.collection.return_value.get.return_value = None
    db.aql.execute.return_value = iter([])
    assert _read_finished_at(db) is None


def test_sync_finished_at_upserts_key_value_and_timestamp() -> None:
    raw = "2026-12-18T13:03:48.385799+01:00"
    db = mock.Mock()
    db.collection.return_value.get.return_value = {"_key": FINISHED_AT_KEY, "value": raw}
    conn, cursor = _fake_connection()

    with (
        mock.patch(
            "arangodbtopostgis.sync_params.get_arango_db",
            return_value=db,
        ),
        mock.patch(
            "arangodbtopostgis.sync_params.get_postgis_connection",
            return_value=conn,
        ),
    ):
        result = sync_finished_at()

    assert result == datetime.fromisoformat(raw)
    sql, params = cursor.execute.call_args.args
    assert "INSERT INTO public.params" in sql
    assert "ON CONFLICT (key_name) DO UPDATE" in sql
    assert params == (FINISHED_AT_KEY, raw, datetime.fromisoformat(raw))
    conn.commit.assert_called_once_with()
    conn.close.assert_called_once_with()


def test_sync_finished_at_skips_when_marker_missing() -> None:
    db = mock.Mock()
    db.collection.return_value.get.return_value = None
    db.aql.execute.return_value = iter([])

    with (
        mock.patch(
            "arangodbtopostgis.sync_params.get_arango_db",
            return_value=db,
        ),
        mock.patch(
            "arangodbtopostgis.sync_params.get_postgis_connection",
            side_effect=AssertionError("should not connect"),
        ),
    ):
        assert sync_finished_at() is None


def test_fill_database_runs_finished_at_last() -> None:
    from arangodbtopostgis import main

    with (
        mock.patch.object(main, "ensure_tables_and_maybe_drop_constraints"),
        mock.patch.object(main, "_run_steps"),
        mock.patch.object(main, "get_postgis_connection"),
        mock.patch.object(main, "create_relations"),
        mock.patch.object(main, "sync_finished_at") as sync_finished,
    ):
        main.fill_database("prd")

    sync_finished.assert_called_once_with(arango_env="prd", postgis_env="prd")


def test_fill_database_skips_finished_at_when_steps_fail() -> None:
    from arangodbtopostgis import main

    with (
        mock.patch.object(main, "ensure_tables_and_maybe_drop_constraints"),
        mock.patch.object(main, "_run_steps", side_effect=RuntimeError("boom")),
        mock.patch.object(main, "get_postgis_connection"),
        mock.patch.object(main, "create_relations"),
        mock.patch.object(main, "sync_finished_at") as sync_finished,
    ):
        with pytest.raises(RuntimeError, match="boom"):
            main.fill_database("prd")

    sync_finished.assert_not_called()
