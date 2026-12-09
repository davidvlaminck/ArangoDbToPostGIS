# Plan: Rewrite RSA Reports PostGIS Queries to New Schema

## Goal
Migrate all report SQL in `/home/davidlinux/PycharmProjects/RSA/Reports/` (datasource `PostGIS`) from the old AWVInfraPostGISSyncer schema to the new ArangoDbToPostGIS schema, keeping results identical. Each report gets a verified status.

## Scope
- Only reports with `datasource='PostGIS'`. ArangoDB-datasource reports (0002, 0229, 0136, 0101, 0030, 0193-0195, 0222) are out of scope.
- 188 report files in `RSA/Reports/`; focus on active ones (archived in `RSA/ArchivedReports/` excluded).
- Reference: `docs/RSA_REPORT_MIGRATION_GUIDE.md` for table/column/view mappings.

## Git branch
Work happens on branch `postgis2` in the RSA repo.

## Environments
- **Old (reference)**: SSH `deploy@46.224.29.60`, Postgres on localhost via tunnel; credentials in `settings_postgis_remote.json` (database `infra_db`, user `infra_db_sync`). Run original query there, capture result set.
- **New (target)**: local Postgres; credentials in `/home/davidlinux/PycharmProjects/config/settings_postgis.json`. Run rewritten query, compare.

## Verification definition
A report is `verified` when rewritten query result set is byte-identical to old DB result (same rows, columns, order). If only close and data staleness is the cause, mark `data-stale` with note; user will refresh data and rerun.

## Phases

### Phase 0 — Setup (one-time)
1. SSH tunnel to remote Postgres: `ssh -L 5433:localhost:5432 deploy@46.224.29.60`.
2. Confirm local psql can connect to both DBs; record connection strings in a scratchpad (not committed).
3. Create a tracking file `docs/RSA_REPORT_STATUS.md` with one row per report: `report_id | status | notes`. Statuses: `todo`, `rewritten`, `verified`, `data-stale`, `blocked`.
4. Build a comparison harness script (in `/tmp/kilo/`) that runs a SQL file against both DBs and diffs normalized CSV output (sorted, trimmed). Reuse for every report.

### Phase 1 — Triage
1. Grep `Reports/*.py` for `datasource=` to classify: PostGIS vs ArangoDB vs other.
2. For each PostGIS report, extract `result_query` string and save to `RSA/Reports_sql_old/<id>.sql` (scratch, not committed) for baseline runs.
3. Run baseline queries on old DB; store expected CSV in `expected/<id>.csv`. Mark any that fail to run as `blocked` (schema/permission).

### Phase 2 — Rewrite (batched, ~10-20 reports per session)
Apply migration guide patterns:
- camelCase → snake_case columns.
- `locatie` JOIN → jsonb extraction from `assets.loc` or `geometrie`/`assets_geometry`.
- Assettype capability flags → `short_uri`/`uri` patterns.
- Relation types → use views (`voedt_relaties`, etc.) or UUID constants.
- SRID 3812; use `ST_Force2D` where 2D needed.
- `bestekkoppelingen` status lowercase + `actief`.
- ArangoDB-datasource reports are out of scope (no SQL rewrite needed here).

Edit each `ReportXXXX.py`, replacing `result_query`.

### Phase 3 — Verify
For each rewritten report: run new query on local DB, run old query on remote DB, diff CSV. Mark `verified` if identical, else `data-stale` (if close & data cause suspected) or iterate.

### Phase 4 — Cleanup
- Remove scratch SQL/CSV (keep status file).
- Update migration guide with any new patterns discovered.

## Deliverables
- Updated `RSA/Reports/Report*.py` files.
- `docs/RSA_REPORT_STATUS.md` tracking table.
- Comparison harness (kept in `/tmp/kilo/` or `RSA/scripts/`).

## Lessons from pilot (Report0212)
- Query was already schema-compatible (assets core columns); no rewrite needed.
- Baseline remote count 647 vs local 675 → data staleness; mark `data-stale`.
- SSH tunnel on 5433 works; psql available locally.
- Status tracking file not yet created; do in Phase 0.

## Command reference
- Tunnel: `ssh -f -N -L 5433:localhost:5432 deploy@46.224.29.60`
- Remote (old): `PGPASSWORD='b53Z!UGaPzTkohABAYcwPxuk' psql -h 127.0.0.1 -p 5433 -U infra_db_sync -d infra_db`
- Local (new): `PGPASSWORD='awv1nfr4_sync' psql -h 127.0.0.1 -p 5432 -U awvinfrasync -d awvinfra`
- Run query from file: `psql ... -f query.sql`.
- Count rows: wrap query in `SELECT count(*) FROM (...) q;`.

## Reusable scripts
Location: `scripts/`
- `run_query_local.py <file.sql>` — runs SQL against local (new) DB using credentials from `../config/settings_postgis.json`.
- `run_query_remote.py <file.sql>` — runs SQL against remote (old) DB via SSH tunnel on port 5433 using credentials from `../config/settings_postgis_remote.json`.
- Tunnel setup (required for remote): `ssh -f -N -L 5433:localhost:5432 deploy@46.224.29.60`
- Both scripts read credentials from config JSON; no hardcoded secrets.
