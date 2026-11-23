# Performance Alternatives — ArangoDB → PostGIS bulk copy

Goal: finish a full fresh sync faster than ~45 minutes. Current throughput: ~50k assets / 6–7 s.

## Quick diagnosis (from the code)

| Bottleneck | Where | Evidence |
|---|---|---|
| Per-row `cur.execute()` + `SAVEPOINT`/`RELEASE` per row | `sync_assetrelaties.py:193-202`, `sync_betrokkenerelaties.py`, `sync_bestekkoppelingen.py` | One round-trip + savepoint overhead per row |
| Open/close Postgres connection per batch/syncer | `syncer.py:96-101`, `db.py:34-43` | `get_postgis_connection()` called fresh per op |
| Single-threaded sequential pipeline | `main.py:137-151` | Syncers run one after another |
| Python per-document transformation | `sync_assets.py:_transform` | Field extraction, JSON serialisation, lookup resolution in Python |
| Small Arango AQL batch_size | `syncer.py:46` (`BATCH_SIZE=1000`) | More HTTP round-trips than necessary |
| Per-row geometry parsing | `sql/postgis_tables.sql:153` (`ST_GeomFromEWKT`) + per-row COPY path | WKT → geometry parsed for every row |
| Index/FK maintenance during load | `sql/postgis_tables.sql` (`idx_assets_assettype`, `NOT VALID` FKs) | Every COPY row updates B-tree + checks FK |

### Key finding: none of #1–#7 improved assets performance

Assets already use `COPY ... FROM STDIN` in `sync_assets.py`. Tried and measured as **no change**:

- **#7** arangoexport → NDJSON → CSV → COPY: added disk round-trips without removing per-row costs.
- **#1** Schema relaxation (UNLOGGED, drop indexes/FKs during COPY): no measurable gain.
- **#2** Defer geometry (bulk UPDATE after COPY): no measurable gain.

The remaining candidate that attacks the actual ceiling — ArangoDB document scan throughput — is **#5 parallel chunked loads**.

---

## Refactoring complete: assets + all edge tables use parallel chunked COPY

**Status:** Implemented. The following tables now use the same parallel chunked COPY mechanism:

| Table | Exporter module | Staging table? |
|---|---|---|
| `assets` | `arangodbtopostgis/export_assets.py` | No |
| `geometrie` | loaded as part of assets | No |
| `assetrelaties` | `arangodbtopostgis/export_assetrelaties.py` | No |
| `betrokkenerelaties` | `arangodbtopostgis/export_betrokkenerelaties.py` | No |
| `bestekkoppelingen` | `arangodbtopostgis/export_bestekkoppelingen.py` | Yes (`bestekkoppelingen_staging`) |

### Generic infrastructure: `arangodbtopostgis/export_table.py`

Provides `export_table()` which:

1. Computes `_key` range boundaries by sampling sorted `_key` at evenly spaced offsets
2. Spawns N worker threads (default 4), each with its own Arango + Postgres connection
3. Each worker AQL-queries its chunk (`FILTER d._key >= @lo AND d._key < @hi`), transforms docs, and streams rows via `COPY ... FROM STDIN WITH (FORMAT csv)`
4. Truncates target table(s) before load
5. Each worker logs chunk start and per-50k-row progress with cursor
6. Optional `post_load` callback runs after all chunks (e.g. geometry computation, dedup insert)

### Per-table exporters

Each exporter loads lookups once (relatietypes, agents), builds a transform closure, and calls `export_table()`:

- `export_assets.export_assets(arango_env, postgis_env, workers)` — loads assettypes lookup; COPYs `assets` + `geometrie`; bulk-computes `geom` post-load
- `export_assetrelaties.export_assetrelaties(...)` — loads relatietype lookups; COPYs `assetrelaties`
- `export_betrokkenerelaties.export_betrokkenerelaties(...)` — loads relatietype + agent lookups; COPYs `betrokkenerelaties`
- `export_bestekkoppelingen.export_bestekkoppelingen(...)` — COPYs into staging table `bestekkoppelingen_staging`, then deduplicates by (asset_uuid, volgnummer) keeping highest `_key`, inserts into real table, truncates staging

### Usage

```bash
# Full pipeline (all tables, assets + edge tables use parallel export)
python -m arangodbtopostgis

# Single table standalone
python -m arangodbtopostgis.export_assetrelaties --workers 4
python -m arangodbtopostgis.export_betrokkenerelaties --workers 4
python -m arangodbtopostgis.export_bestekkoppelingen --workers 4
python -m arangodbtopostgis.export_assets --workers 4
```

Wired into `arangodbtopostgis/main.py`: export-driven steps (assets, bestekkoppelingen, assetrelaties, betrokkenerelaties) are always run and handle their own truncate/resume; the remaining small-table syncers keep the original `run_resumable`/`run` pattern.

**Impact:** Medium–high — parallelizes the Arango read + Postgres write pipeline for all large tables. Attacks the fixed Arango read throughput ceiling.

**Effort:** Medium — generic exporter module + per-table transform + main.py wiring.

---

## Remaining alternatives (not yet implemented)

### 3. COPY FROM PROGRAM — pipe Arango directly into Postgres COPY

**What:** Replace the per-worker Python transform → `copy.write()` loop with a single pipe: `arangoexport` stdout → `COPY ... FROM PROGRAM` / `psycopg` copy from subprocess stdout.

**Why:** Removes the Python per-row transform and `copy.write()` call overhead entirely; streams Arango → Postgres in one pipe.

**Files:** `arangodbtopostgis/export_table.py`

**Impact:** Low–medium — removes Python per-row overhead from the load path.

**Effort:** Medium — subprocess plumbing, CSV framing, error handling.

---

### 4. Binary COPY — `COPY ... WITH (FORMAT binary)` instead of CSV

**What:** Switch from `FORMAT csv` to `FORMAT binary`.

**Why:** Avoids CSV escaping/parsing overhead for every cell on the Postgres side.

**Files:** `arangodbtopostgis/export_table.py`

**Impact:** Low — additive.

**Effort:** Low — format change + client-side binary encoding.

---

### 6. AQL-side field projection — custom-query projection

**What:** Export only the columns actually needed via `RETURN { uuid: d.uuid, ... }` in the AQL custom query instead of full documents.

**Why:** Less JSON serialized by Arango and fewer bytes transferred per document.

**Files:** Each exporter's `AQL_QUERY` constant

**Impact:** Low — reduces Arango → client payload.

**Effort:** Low — query change.

---

### 7. Larger batches + tuned Postgres memory (`work_mem`, `maintenance_work_mem`)

**What:** Raise `work_mem` and `maintenance_work_mem` for the load session.

**Why:** Fewer Postgres commits; faster post-load operations.

**Files:** `arangodbtopostgis/db.py`, `arangodbtopostgis/main.py`

**Impact:** Low — marginal once COPY is already used.

**Effort:** Low — config changes.

---

### 8. `pg_bulkload` instead of `COPY`

**What:** Use PostgreSQL's `pg_bulkload` extension instead of `COPY ... FROM STDIN`.

**Why:** `pg_bulkload` can be faster than `COPY` for very large loads (own WAL handling, direct page writes).

**Files:** `arangodbtopostgis/export_table.py`

**Impact:** Low–medium — alternative load path.

**Effort:** Medium — install extension, new load code path.

---

## Already tried / ruled out

| Alternative | Result |
|---|---|
| #7 Arangoexport → NDJSON → CSV → COPY | Implemented then rolled back. No perf gain — assets already used COPY; added disk round-trips without removing per-row costs. |
| #1 Schema relaxation (UNLOGGED, drop indexes/FKs) | Implemented then rolled back. No measurable perf gain. |
| #2 Defer geometry (bulk UPDATE after COPY) | Implemented then rolled back. No measurable perf gain. |

---

## Recommended order of work

1. **Parallel chunked loads** (#5) — implemented for assets + all edge tables; attacks the Arango read ceiling.
2. **COPY FROM PROGRAM** (#3) — remove Python per-row transform overhead.
3. **Binary COPY** (#4) and **AQL projection** (#6) — small additive gains.
4. **Larger batches + tuned memory** (#7) — marginal.
5. **`pg_bulkload`** (#8) — alternative load path if COPY hits a ceiling.
