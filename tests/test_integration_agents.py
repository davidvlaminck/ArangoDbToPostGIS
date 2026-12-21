"""Integration tests for syncers against real ArangoDB and PostGIS.

These tests require running ArangoDB (127.0.0.1:8529) and PostGIS
(127.0.0.1:5434) containers. They are marked ``integration`` and skipped
unless explicitly requested with ``-m integration``.
"""

from __future__ import annotations

from typing import Any

import pytest

from arangodbtopostgis.sync_agents import AgentsSyncer

pytestmark = pytest.mark.integration


@pytest.fixture
def seeded_agents(
    arango_db: Any,
    ensure_test_tables: None,
    clean_managed_tables: None,
) -> None:
    """Seed Arango ``agents`` collection and ensure PostGIS tables exist."""
    docs = [
        {
            "uuid": "11111111-1111-1111-1111-111111111111",
            "AIMDBStatus_isActief": True,
            "purl": {"Agent_naam": "Agent One", "Agent_agentId": {}},
            "tz": {"Agent_voId": None, "Agent_ovoCode": "OVO001"},
        },
        {
            "uuid": "22222222-2222-2222-2222-222222222222",
            "AIMDBStatus_isActief": False,
            "purl": {"Agent_naam": "Agent Two", "Agent_agentId": {}},
            "tz": {},
        },
        {
            # actief missing → should default to True
            "uuid": "33333333-3333-3333-3333-333333333333",
            "purl": {"Agent_naam": "Agent Three", "Agent_agentId": {}},
            "tz": {},
        },
        {
            # empty uuid → should be skipped by _is_valid
            "uuid": "",
            "AIMDBStatus_isActief": True,
            "purl": {"Agent_naam": "Bad Agent", "Agent_agentId": {}},
            "tz": {},
        },
        {
            # missing uuid → should be skipped by _is_valid
            "AIMDBStatus_isActief": True,
            "purl": {"Agent_naam": "No UUID Agent", "Agent_agentId": {}},
            "tz": {},
        },
    ]
    try:
        arango_db.create_collection("agents")
    except Exception:
        pass
    col = arango_db.collection("agents")
    try:
        col.truncate()
    except Exception:
        pass
    if docs:
        col.insert_many(docs)


def test_agents_syncer_inserts_valid_agents(
    arango_db: Any,
    pg_conn: Any,
    seeded_agents: None,
) -> None:
    """AgentsSyncer should insert valid agents and skip invalid ones."""
    count = AgentsSyncer(arango_env="test", postgis_env="test").run()
    assert count == 3  # 3 valid agents (2 with actief, 1 with missing actief defaulting to True)

    with pg_conn.cursor() as cur:
        cur.execute("SELECT uuid, naam, actief FROM public.agents ORDER BY uuid")
        rows = cur.fetchall()

    uuids = {str(r[0]) for r in rows}
    assert "11111111-1111-1111-1111-111111111111" in uuids
    assert "22222222-2222-2222-2222-222222222222" in uuids
    assert "33333333-3333-3333-3333-333333333333" in uuids

    # Empty-uuid and missing-uuid agents must NOT be present
    assert len(rows) == 3

    # Check defaulting: missing actief → True
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT actief FROM public.agents WHERE uuid = %s",
            ("33333333-3333-3333-3333-333333333333",),
        )
        assert cur.fetchone()[0] is True

    # Check actief=False preserved
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT actief FROM public.agents WHERE uuid = %s",
            ("22222222-2222-2222-2222-222222222222",),
        )
        assert cur.fetchone()[0] is False


def test_agents_syncer_contact_info_jsonb(
    arango_db: Any,
    pg_conn: Any,
    seeded_agents: None,
) -> None:
    """contact_info should be stored as JSONB."""
    AgentsSyncer(arango_env="test", postgis_env="test").run()

    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT contact_info FROM public.agents WHERE uuid = %s",
            ("11111111-1111-1111-1111-111111111111",),
        )
        row = cur.fetchone()
    assert row is not None
    assert row[0] is not None
    assert "Agent_naam" in row[0]
