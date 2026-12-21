"""Pytest fixtures and configuration for integration tests.

Integration tests require real ArangoDB and PostGIS databases. They use the
``test`` environment and point ``config.CONFIG_DIR`` at a temporary directory
containing test-only credential JSON files. Real credential files outside the
repo are never touched.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest import mock

import psycopg
import pytest
from arango import ArangoClient

from arangodbtopostgis import config
from arangodbtopostgis.db import get_postgis_connection

logger = logging.getLogger(__name__)

TEST_ARANGO_DB = "arango_test"
TEST_POSTGIS_DB = "postgis_test"


@pytest.fixture(scope="session")
def test_config_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a temp config dir with test credentials and mock config.CONFIG_DIR."""
    config_dir = tmp_path_factory.mktemp("config")

    arango_settings = {
        "databases": {
            "test": {
                "hosts": "http://127.0.0.1:8529",
                "database": TEST_ARANGO_DB,
                "user": "root",
                "password": "admin",
            }
        }
    }
    postgis_settings = {
        "databases": {
            "test": {
                "host": "127.0.0.1",
                "port": 5434,
                "database": TEST_POSTGIS_DB,
                "user": "postgres",
                "password": "testpass",
            }
        }
    }
    (config_dir / "settings_arangodb.json").write_text(json.dumps(arango_settings))
    (config_dir / "settings_postgis.json").write_text(json.dumps(postgis_settings))

    with mock.patch.object(config, "CONFIG_DIR", config_dir):
        yield config_dir


@pytest.fixture
def arango_db(test_config_dir: Path) -> Generator[Any]:
    """Yield an authenticated ArangoDB database handle for the test environment."""
    client = ArangoClient(hosts="http://127.0.0.1:8529", request_timeout=30)
    db = client.db(TEST_ARANGO_DB, username="root", password="admin")
    try:
        yield db
    finally:
        pass


@pytest.fixture
def pg_conn(test_config_dir: Path) -> Generator[psycopg.Connection]:
    """Yield a PostGIS connection for the test environment."""
    conn = get_postgis_connection("test")
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def clean_managed_tables(pg_conn: psycopg.Connection) -> Generator[None]:
    """Truncate all managed tables after each test to avoid cross-test contamination."""
    yield
    tables = (
        "params",
        "agents",
        "assettypes",
        "assets",
        "geometrie",
        "bestekken",
        "bestekkoppelingen",
        "beheerders",
        "toezichtgroepen",
        "identiteiten",
        "relatietypes",
        "assetrelaties",
        "betrokkenerelaties",
    )
    with pg_conn.cursor() as cur:
        for table in tables:
            cur.execute(f'TRUNCATE TABLE public."{table}" CASCADE')
    pg_conn.commit()


@pytest.fixture
def ensure_test_tables(pg_conn: psycopg.Connection) -> None:
    """Ensure all managed tables exist in the test PostGIS database."""
    from arangodbtopostgis.setup_postgis_tables import ensure_tables

    ensure_tables(pg_conn)


def seed_arango_collection(
    arango_db: Any,
    collection: str,
    docs: list[dict[str, Any]],
) -> None:
    """Seed an Arango collection with documents, replacing any existing data."""
    try:
        arango_db.create_collection(collection)
    except Exception:
        pass
    col = arango_db.collection(collection)
    # Truncate existing docs
    try:
        col.truncate()
    except Exception:
        pass
    if docs:
        col.insert_many(docs)
