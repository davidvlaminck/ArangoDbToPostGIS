"""Entry point: check access, ensure tables, then run all syncers."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Any

from arangodbtopostgis.db import get_arango_db, get_postgis_connection
from arangodbtopostgis.resume import (
    RESUMABLE_STEPS,
    STEP_ORDER,
    get_param,
    mark_step_started,
    prepare_step,
)
from arangodbtopostgis.setup_postgis_tables import (
    create_relations,
    drop_relations,
    ensure_tables,
)
from arangodbtopostgis.sync_agents import AgentsSyncer
from arangodbtopostgis.sync_assetrelaties import export_assetrelaties as sync_export_assetrelaties
from arangodbtopostgis.sync_assets import export_assets as sync_export_assets
from arangodbtopostgis.sync_assettypes import AssettypesSyncer
from arangodbtopostgis.sync_beheerders import BeheerdersSyncer
from arangodbtopostgis.sync_bestekken import BestekkenSyncer
from arangodbtopostgis.sync_bestekkoppelingen import (
    export_bestekkoppelingen as sync_export_bestekkoppelingen,
)
from arangodbtopostgis.sync_betrokkenerelaties import (
    export_betrokkenerelaties as sync_export_betrokkenerelaties,
)
from arangodbtopostgis.sync_identiteiten import IdentiteitenSyncer
from arangodbtopostgis.sync_params import sync_finished_at
from arangodbtopostgis.sync_relatietypes import RelatietypesSyncer
from arangodbtopostgis.sync_toezichtgroepen import ToezichtgroepenSyncer

logger = logging.getLogger(__name__)


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )


def _postgis_install_instructions(dbname: str, user: str, exc: Exception) -> str:
    return (
        f"PostGIS extension is not installed (or could not be enabled) in database '{dbname}'.\n"
        f"Error: {exc}\n\n"
        "To install/enable it, connect as a PostgreSQL superuser (or a role with CREATE privilege "
        f"on database '{dbname}') and run:\n"
        f'  psql -d {dbname} -U <superuser> -c "CREATE EXTENSION IF NOT EXISTS postgis;"\n\n'
        "If the PostGIS packages are not installed on the server, install them first (Debian/Ubuntu):\n"
        "  sudo apt install postgis postgresql-<version>-postgis-3\n"
        "then rerun the CREATE EXTENSION command. Verify with:\n"
        "  psql -d {dbname} -c \"SELECT extname, extversion FROM pg_extension WHERE extname='postgis';\"\n"
        f"(current app user: '{user}')"
    )


def check_postgis_access(env: str = "prd") -> bool:
    """Verify PostGIS credentials and ensure the PostGIS extension is available."""
    conn = None
    try:
        conn = get_postgis_connection(env)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
            cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'postgis'")
            if cur.fetchone() is None:
                # Try to enable it; this requires sufficient privileges.
                conn.rollback()
                try:
                    conn.autocommit = True
                    with conn.cursor() as c2:
                        c2.execute("CREATE EXTENSION IF NOT EXISTS postgis")
                    conn.autocommit = False
                    with conn.cursor() as c2:
                        c2.execute("SELECT 1 FROM pg_extension WHERE extname = 'postgis'")
                        if c2.fetchone() is None:
                            raise RuntimeError(
                                "CREATE EXTENSION reported success but postgis not found"
                            )
                    logger.info("PostGIS access OK (enabled 'postgis' extension)")
                    return True
                except Exception as exc:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    dbname = conn.info.dbname if conn.info else "awvinfra"
                    user = conn.info.user if conn.info else "unknown"
                    logger.warning("PostGIS access FAILED: PostGIS extension missing.")
                    logger.error(_postgis_install_instructions(dbname, user, exc))
                    return False
    except Exception as exc:
        logger.warning(f"PostGIS access FAILED: {exc}")
        return False
    finally:
        if conn is not None:
            conn.close()
    logger.info("PostGIS access OK (extension 'postgis' present)")
    return True


def check_arango_access(env: str = "prd") -> bool:
    """Verify the ArangoDB credentials are valid."""
    try:
        db = get_arango_db(env)
        db.collections()
    except Exception as exc:
        logger.warning(f"ArangoDB access FAILED: {exc}")
        return False
    logger.info("ArangoDB access OK")
    return True


def setup_postgis_tables(env: str = "prd") -> None:
    """Ensure all managed PostGIS tables exist."""
    conn = get_postgis_connection(env)
    try:
        ensure_tables(conn)
    finally:
        conn.close()


EXPORTERS: dict[str, Any] = {
    "assets": sync_export_assets,
    "bestekkoppelingen": sync_export_bestekkoppelingen,
    "assetrelaties": sync_export_assetrelaties,
    "betrokkenerelaties": sync_export_betrokkenerelaties,
}


def fill_database(env: str = "prd") -> None:
    """Run every configured syncer with params-based resume/checkpoints.

    On a fresh start (sentinel ``params`` missing), FK constraints and
    secondary indexes are dropped before bulk loading so relations load fast,
    then restored after all data has been synced. Finally, the ArangoDB
    ``finished_at`` marker is copied into the PostGIS ``params`` table.
    """
    syncers_by_step: dict[str, Any] = {
        getattr(s, "RESUME_STEP", s.ARANGO_COLLECTION): s
        for s in [
            AgentsSyncer(),
            AssettypesSyncer(),
            BeheerdersSyncer(),
            BestekkenSyncer(),
            IdentiteitenSyncer(),
            RelatietypesSyncer(),
            ToezichtgroepenSyncer(),
        ]
    }
    ensure_tables_and_maybe_drop_constraints(env)
    try:
        _run_steps(env, syncers_by_step)
    finally:
        # Restore FK constraints and secondary indexes after all data has been synced.
        conn = get_postgis_connection(env)
        try:
            create_relations(conn)
        finally:
            conn.close()
    sync_finished_at(arango_env=env, postgis_env=env)


def ensure_tables_and_maybe_drop_constraints(env: str = "prd") -> bool:
    """Ensure tables exist; drop FKs/indexes on a fresh start.

    Returns ``True`` when a fresh start was performed.
    """
    conn = get_postgis_connection(env)
    try:
        fresh = ensure_tables(conn)
    finally:
        conn.close()
    if fresh:
        conn = get_postgis_connection(env)
        try:
            drop_relations(conn)
        finally:
            conn.close()
    return fresh


def _run_steps(env: str, syncers_by_step: dict[str, Any]) -> None:
    conn0 = get_postgis_connection(env)
    try:
        param = get_param(conn0, "sync_current_step")
    finally:
        conn0.close()
    current = param.get("value_text") if param else None
    start = STEP_ORDER.index(current) if current in STEP_ORDER else 0
    for step in STEP_ORDER[start:]:
        if step in EXPORTERS:
            conn = get_postgis_connection(env)
            try:
                mark_step_started(conn, step)
                cursor = prepare_step(conn, step)
            finally:
                conn.close()
            if cursor == "__DONE__":
                continue
            logger.info("%s: running parallel export", step)
            EXPORTERS[step](arango_env=env, postgis_env=env)
            continue
        syncer = syncers_by_step[step]
        conn = get_postgis_connection(env)
        try:
            mark_step_started(conn, step)
            cursor = prepare_step(conn, step)
        finally:
            conn.close()
        if cursor == "__DONE__":
            continue
        if step in RESUMABLE_STEPS and hasattr(syncer, "run_resumable"):
            syncer.run_resumable(resume_cursor=cursor)
        else:
            syncer.run()


def main() -> None:
    _configure_logging()
    parser = argparse.ArgumentParser(description="Copy data from ArangoDB to PostGIS")
    parser.add_argument(
        "--env",
        default="prd",
        help="Environment name used to look up DB credentials (default: prd)",
    )
    args = parser.parse_args()
    env = args.env

    postgis_ok = check_postgis_access(env)
    arango_ok = check_arango_access(env)
    if not postgis_ok or not arango_ok:
        logger.warning("Aborting: database access check failed.")
        sys.exit(1)

    setup_postgis_tables(env)
    fill_database(env)


if __name__ == "__main__":
    main()
