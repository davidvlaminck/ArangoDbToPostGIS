"""Extended tests for BaseSyncer."""

from __future__ import annotations

from unittest import mock

import psycopg

from arangodbtopostgis.syncer import BaseSyncer


class _DummySyncer(BaseSyncer):
    ARANGO_COLLECTION = "dummy"
    POSTGIS_TABLE = "public.dummy"
    FIELD_MAP = {
        "uuid": "uuid",
        "naam": "naam",
        "actief": "actief",
    }


def test_run_calls_fetch_and_insert() -> None:
    syncer = _DummySyncer()
    with (
        mock.patch.object(syncer, "fetch", return_value=[{"uuid": "1", "naam": "a"}]) as m_fetch,
        mock.patch.object(syncer, "insert", return_value=1) as m_insert,
    ):
        count = syncer.run()
    m_fetch.assert_called_once()
    m_insert.assert_called_once_with([{"uuid": "1", "naam": "a"}])
    assert count == 1


def test_insert_with_rows_uses_execute_insert() -> None:
    syncer = _DummySyncer()
    rows = [{"uuid": "1", "naam": "a"}, {"uuid": "2", "naam": "b"}]
    fake_conn = mock.MagicMock(spec=psycopg.Connection)
    with (
        mock.patch(
            "arangodbtopostgis.syncer.get_postgis_connection", return_value=fake_conn
        ) as m_conn,
        mock.patch("arangodbtopostgis.syncer.execute_insert", return_value=2) as m_exec,
    ):
        count = syncer.insert(rows)
    m_conn.assert_called_once_with("prd")
    m_exec.assert_called_once_with(
        fake_conn, "public.dummy", syncer.FIELD_MAP, rows, batch_size=1000
    )
    fake_conn.close.assert_called_once()
    assert count == 2


def test_insert_empty_rows_returns_zero() -> None:
    syncer = _DummySyncer()
    with mock.patch("arangodbtopostgis.syncer.get_postgis_connection") as m_conn:
        assert syncer.insert([]) == 0
    m_conn.assert_not_called()


def test_upsert_is_insert() -> None:
    syncer = _DummySyncer()
    # upsert is an alias for insert at the class level
    assert type(syncer).upsert is type(syncer).insert


def test_arango_collection_property() -> None:
    syncer = _DummySyncer()
    fake_db = mock.Mock()
    fake_col = mock.Mock()
    fake_db.collection.return_value = fake_col
    with mock.patch("arangodbtopostgis.syncer.get_arango_db", return_value=fake_db):
        result = syncer.arango_collection
    fake_db.collection.assert_called_once_with("dummy")
    assert result is fake_col


def test_postgis_connection_property() -> None:
    syncer = _DummySyncer()
    fake_conn = mock.MagicMock(spec=psycopg.Connection)
    with mock.patch("arangodbtopostgis.syncer.get_postgis_connection", return_value=fake_conn):
        result = syncer.postgis_connection
    assert result is fake_conn
