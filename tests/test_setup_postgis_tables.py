"""Tests for PostGIS table setup and schema compatibility."""

from __future__ import annotations

import logging
from unittest import mock

import psycopg
import pytest

from arangodbtopostgis import setup_postgis_tables


def test_create_relations_logs_progress_for_each_relation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    conn = mock.MagicMock(spec=psycopg.Connection)
    statements = [
        "DO $$ BEGIN ALTER TABLE public.assets ADD CONSTRAINT assets_assettypes_fkey "
        "FOREIGN KEY (assettype) REFERENCES public.assettypes (uuid); END $$",
        "CREATE INDEX IF NOT EXISTS idx_assets_assettype ON public.assets (assettype)",
    ]

    with (
        mock.patch.object(setup_postgis_tables, "_load_relations_sql", return_value=statements),
        caplog.at_level(logging.INFO),
    ):
        setup_postgis_tables.create_relations(conn)

    assert "Finished constraint assets_assettypes_fkey (1/2)" in caplog.text
    assert "Finished index idx_assets_assettype (2/2)" in caplog.text
    assert conn.commit.call_count == 1


def test_ensure_tables_renames_legacy_agent_identificator_column() -> None:
    conn = mock.MagicMock(spec=psycopg.Connection)
    cursor = mock.Mock()
    conn.cursor.return_value.__enter__.return_value = cursor

    with mock.patch.object(setup_postgis_tables, "table_exists", return_value=True):
        assert setup_postgis_tables.ensure_tables(conn) is False

    cursor.execute.assert_called_once_with(
        "DO $$ "
        "BEGIN "
        "IF EXISTS ("
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'agents' "
        "AND column_name = 'agent_identificator'"
        ") AND NOT EXISTS ("
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'agents' "
        "AND column_name = 'agent_id_identificator'"
        ") THEN "
        "ALTER TABLE public.agents RENAME COLUMN agent_identificator "
        "TO agent_id_identificator; "
        "ELSIF NOT EXISTS ("
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'agents' "
        "AND column_name = 'agent_id_identificator'"
        ") THEN "
        "ALTER TABLE public.agents ADD COLUMN agent_id_identificator text; "
        "END IF; "
        "END $$"
    )
    conn.commit.assert_called_once()
