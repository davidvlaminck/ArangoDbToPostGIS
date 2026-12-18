"""Final sync step: publish the ArangoDB ``finished_at`` marker to PostGIS."""

from __future__ import annotations

import argparse
import logging
from datetime import date, datetime
from typing import Any

from arangodbtopostgis.db import get_arango_db, get_postgis_connection

logger = logging.getLogger(__name__)

ARANGO_PARAMS_COLLECTION = "params"
FINISHED_AT_KEY = "finished_at"
POSTGIS_PARAMS_TABLE = "public.params"


def _parse_timestamp(value: Any) -> datetime | None:
    """Parse an Arango timestamp value into a datetime when possible."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            logger.warning("Ignoring unparsable finished_at value %r", value)
            return None
    logger.warning("Ignoring unsupported finished_at value %r", value)
    return None


def _fetch_finished_at_doc(db: Any) -> dict[str, Any] | None:
    """Return the ArangoDB document carrying the finished_at marker."""
    doc = db.collection(ARANGO_PARAMS_COLLECTION).get(FINISHED_AT_KEY)
    if doc is not None:
        return doc
    rows = list(
        db.aql.execute(
            "FOR d IN params FILTER d.finished_at != null LIMIT 1 RETURN d",
        )
    )
    return rows[0] if rows else None


def _read_finished_at(db: Any) -> tuple[str, datetime | None] | None:
    """Return ``(raw_value, parsed_timestamp)`` for the Arango finished_at marker."""
    doc = _fetch_finished_at_doc(db)
    if doc is None:
        logger.warning(
            "No ArangoDB %s/%s document found; skipping finished_at sync",
            ARANGO_PARAMS_COLLECTION,
            FINISHED_AT_KEY,
        )
        return None
    raw = doc.get("finished_at")
    if raw is None:
        raw = doc.get("value")
    if raw is None:
        logger.warning(
            "ArangoDB %s/%s document has neither 'finished_at' nor 'value'; skipping",
            ARANGO_PARAMS_COLLECTION,
            FINISHED_AT_KEY,
        )
        return None
    return str(raw), _parse_timestamp(raw)


def _upsert_finished_at(
    conn: Any,
    raw: str,
    timestamp: datetime | None,
) -> None:
    """Upsert the finished_at marker into the PostGIS params table."""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {POSTGIS_PARAMS_TABLE} (key_name, value_text, value_timestamp)
            VALUES (%s, %s, %s)
            ON CONFLICT (key_name) DO UPDATE
            SET value_text = EXCLUDED.value_text,
                value_timestamp = EXCLUDED.value_timestamp
            """,
            (FINISHED_AT_KEY, raw, timestamp),
        )
    conn.commit()


def sync_finished_at(
    arango_env: str = "prd",
    postgis_env: str = "prd",
) -> datetime | None:
    """Copy the ArangoDB ``params/finished_at`` marker into the PostGIS params table.

    Returns the parsed timestamp, or ``None`` when no marker was found.
    """
    db = get_arango_db(arango_env)
    read = _read_finished_at(db)
    if read is None:
        return None
    raw, timestamp = read

    conn = get_postgis_connection(postgis_env)
    try:
        _upsert_finished_at(conn, raw, timestamp)
    finally:
        conn.close()

    logger.info(
        "finished_at %s copied to %s (key_name=%s)",
        raw,
        POSTGIS_PARAMS_TABLE,
        FINISHED_AT_KEY,
    )
    return timestamp


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy ArangoDB finished_at to PostGIS params")
    parser.add_argument("--arango-env", default="prd")
    parser.add_argument("--postgis-env", default="prd")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )
    sync_finished_at(arango_env=args.arango_env, postgis_env=args.postgis_env)


if __name__ == "__main__":
    main()
