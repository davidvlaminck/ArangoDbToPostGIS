"""Tests for PostGIS table setup and schema compatibility."""

from __future__ import annotations

from unittest import mock

import psycopg

from arangodbtopostgis import setup_postgis_tables


def test_ensure_tables_adds_missing_agent_identificator_column() -> None:
    conn = mock.MagicMock(spec=psycopg.Connection)
    cursor = mock.Mock()
    conn.cursor.return_value.__enter__.return_value = cursor

    with mock.patch.object(setup_postgis_tables, "table_exists", return_value=True):
        assert setup_postgis_tables.ensure_tables(conn) is False

    cursor.execute.assert_called_once_with(
        "ALTER TABLE public.agents ADD COLUMN IF NOT EXISTS agent_identificator text"
    )
    conn.commit.assert_called_once()
