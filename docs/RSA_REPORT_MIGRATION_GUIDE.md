# RSA Report Migration Guide

**Source Schema**: AWVInfraPostGISSyncer (`setup_tables_querys.sql`)  
**Target Schema**: ArangoDbToPostGIS (`sql/postgis_tables.sql` + syncers)  

This guide documents the mapping between the two schemas to help rewrite RSA report queries.

---

## 1. Table Mapping Overview

| AWVInfraPostGISSyncer Table | ArangoDbToPostGIS Table | Notes |
|---|---|---|
| `assets` | `public.assets` | Core table - columns renamed, extra jsonb buckets added |
| `assettypes` | `public.assettypes` | Added `short_uri`, removed boolean capability flags |
| `geometrie` | `public.geometrie` | PK changed to `asset_uuid`, geom NOT NULL, SRID 3812 |
| `locatie` | ❌ **Removed** | Data in `assets.loc` (jsonb) + `geometrie` |
| `elek_aansluitingen` | ❌ **Removed** | Not synced |
| `vplan_koppelingen` | ❌ **Removed** | Not synced |
| `weglocaties` | ❌ **Removed** | Data in `assets.wl` (jsonb) |
| `gemeente` | ❌ **Removed** | Not synced |
| `attribuutWaarden` | ❌ **Removed** | Data in `assets.attributes` (jsonb) |
| `attribuutKoppelingen` | ❌ **Removed** | Not synced |
| `attributen` | ❌ **Removed** | Not synced |
| `assetRelaties` | `public.assetrelaties` | Column names snake_case, uses `relatietype_uuid` |
| `betrokkeneRelaties` | `public.betrokkenerelaties` | Column names snake_case |
| `bestekken` | `public.bestekken` | Columns snake_case, added `actief` |
| `bestekkoppelingen` | `public.bestekkoppelingen` | PK changed, columns snake_case |
| `toezichtgroepen` | `public.toezichtgroepen` | Column names snake_case |
| `identiteiten` | `public.identiteiten` | Column names snake_case |
| `beheerders` | `public.beheerders` | Column names snake_case |
| `agents` | `public.agents` | Added `agent_identificator`, `contact_info` jsonb |
| `relatietypes` | `public.relatietypes` | Added `short_uri` |

---

## 2. Column Name Mappings

### assets (most critical)

| Old (AWVInfraPostGISSyncer) | New (ArangoDbToPostGIS) | Notes |
|---|---|---|
| `assettype` | `assettype` | Same |
| `actief` | `actief` | Same |
| `toestand` | `toestand` | Same |
| `naam` | `naam` | Same |
| `naampad` | `naampad` | Same |
| `parent` | `parent` | Same (populated from naampad_parent) |
| `schadebeheerder` | `schadebeheerder` | Same (populated from attributes/grp) |
| `toezichter` | `toezichter` | Same (populated from attributes/grp) |
| `toezichtgroep` | `toezichtgroep` | Same (populated from attributes/grp) |
| `commentaar` | `commentaar` / `notitie` | Alias for `notitie` |
| `asset_id_identificator` | `asset_id_identificator` | New column |
| `asset_id_toegekend_door` | `asset_id_toegekend_door` | New column |
| `type_uri` | `type_uri` | New column |
| `asset_versie_*` | `asset_versie_*` | New columns (context, timestamp, versienummer) |
| `datum_oprichting_object` | `datum_oprichting_object` | New column |
| **`locatie.x/y/z`** | **`assets.loc` (jsonb)** | Extract via `assets.loc->'Locatie_puntlocatie'->'DtcPuntlocatie_adres'->>'DtcAdres_gemeente'` etc. |
| **`locatie.geometrie`** | **`assets.loc` (jsonb)** | Raw geometrie text in jsonb |
| **`locatie.geometry`** | **`geometrie.geom`** | Use `public.assets_geometry` view or join `geometrie` |

### geometrie

| Old | New | Notes |
|---|---|---|
| `assetUuid` | `asset_uuid` | Snake_case |
| `wkt_string` | `wkt` | Renamed |
| `geometry` | `geom` | Now NOT NULL, GeometryZ, SRID 3812 |

### assetrelaties

| Old | New | Notes |
|---|---|---|
| `bronUuid` | `bron_asset_uuid` | |
| `doelUuid` | `doel_asset_uuid` | |
| `relatietype` | `relatietype_uuid` | Now mandatory FK to `relatietypes.uuid` |
| `attributen` | `attributes` | jsonb |
| `actief` | `actief` | |
| **NEW** | `bron_type`, `doel_type`, `type_uri` | |
| **NEW** | `asset_id_identificator`, `asset_id_toegekend_door` | |

### betrokkenerelaties

| Old | New |
|---|---|
| `bronAssetUuid` | `bron_asset_uuid` |
| `bronAgentUuid` | `bron_agent_uuid` |
| `doelAgentUuid` / `doelUuid` | `doel_agent_uuid` |
| `rol` | `rol` |
| `actief` | `actief` |
| `contact_info` | `attributes` (jsonb) + new cols |
| **NEW** | `bron_type`, `doel_type`, `type_uri`, `asset_id_*` |

### assettypes

| Old | New |
|---|---|
| `uri` | `uri` |
| `naam` | `naam` |
| `label` | `label` |
| `definitie` | `definitie` |
| `actief` | `actief` |
| **REMOVED** | `bestek`, `geometrie`, `locatie`, `beheerder`, `toezicht`, `gevoedDoor`, `elek_aansluiting`, `vplan`, `attributen` |
| **NEW** | `short_uri` (e.g. `onderdeel#Verkeersregelaar`) |

### bestekken / bestekkoppelingen

| Old | New |
|---|---|
| `eDeltaDossiernummer` | `e_delta_dossiernummer` |
| `eDeltaBesteknummer` | `e_delta_besteknummer` |
| `aannemerNaam` | `aannemer_naam` |
| **NEW** | `awv_id`, `aannemer_referentie`, `actief` |
| `assetUuid` | `asset_uuid` |
| `bestekUuid` | `bestek_uuid` |
| `volgnummer` | `volgnummer` (PK part) |
| `koppelingStatus` | `koppeling_status` |

### toezichtgroepen / identiteiten / beheerders / agents

| Old | New |
|---|---|
| `typeGroep` | `type_groep` |
| `referentie` | `omschrijving` (toezichtgroepen) |
| `voornaam` | `voornaam` |
| `gebruikersnaam` | `gebruikersnaam` |
| `typeIdentiteit` | `type_identiteit` |
| `voId` | `vo_id` |
| `typeBeheerder` | `type_beheerder` |
| `naam` | `naam` |
| **NEW (agents)** | `agent_identificator`, `contact_info` (jsonb) |

---

## 3. Key Views (compatibility)

### AWVInfraPostGISSyncer Views → ArangoDbToPostGIS Equivalents

| Old View | New Equivalent | Notes |
|---|---|---|
| `aantallen` | `public.aantallen` | Fewer tables (no locatie, attribuutWaarden, etc.) |
| `assets_geometry` | `public.assets_geometry` | Uses `geometrie.geom` (SRID 3812) not `locatie.geometry` (SRID 31370) |
| `bevestiging_relaties` | `public.bevestiging_relaties` | Filters on `relatietype_uuid` |
| `hoortbij_relaties` | `public.hoortbij_relaties` | Same |
| `voedt_relaties` | `public.voedt_relaties` | Same |
| `sturing_relaties` | `public.sturing_relaties` | Same |
| `ligtop_relaties` | `public.ligtop_relaties` | Same |
| **NEW** | `heeftkeuring_relaties`, `gemigreerdnaar_relaties` | Additional relation filters |

---

## 4. Common Query Patterns & Rewrites

### 4.1 Locatie Data (Major Change)

**OLD (AWVInfraPostGISSyncer)**:
```sql
LEFT JOIN locatie ON assets.uuid = locatie.assetuuid
WHERE locatie.x IS NULL OR locatie.x = 0
```

**NEW (ArangoDbToPostGIS)**:
```sql
-- Option A: Use assets.loc jsonb (puntlocatie)
LEFT JOIN LATERAL (
    SELECT 
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_adres'->>'DtcAdres_gemeente') as gemeente,
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_adres'->>'DtcAdres_straat') as straat,
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_adres'->>'DtcAdres_nummer') as nummer,
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_adres'->>'DtcAdres_postcode') as postcode,
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_weglocatie'->>'DtcWeglocatie_ident8') as ident8,
        (loc->'Locatie_puntlocatie'->'DtcPuntlocatie_weglocatie'->>'DtcWeglocatie_ident2') as ident2
) loc ON true
WHERE loc.gemeente IS NULL

-- Option B: Use geometrie table for spatial queries
LEFT JOIN geometrie g ON assets.uuid = g.asset_uuid
WHERE g.geom IS NULL
```

### 4.2 Geometry Spatial Queries

**OLD** (SRID 31370, `locatie.geometry`):
```sql
st_geomfromtext(g.wkt_string, 31370) as geom
st_intersects(a.geom, prv.geom)
```

**NEW** (SRID 3812, `geometrie.geom`):
```sql
-- Use the view (preferred)
SELECT * FROM public.assets_geometry

-- Or join directly
LEFT JOIN geometrie g ON assets.uuid = g.asset_uuid
WHERE g.geom IS NOT NULL
-- Note: geom is GeometryZ, SRID 3812 (Lambert 2008)
-- For 2D operations: ST_Force2D(g.geom) or ST_ZDrop(g.geom)
```

### 4.3 Assettype Capability Flags (Removed)

**OLD**:
```sql
WHERE assettypes.locatie = TRUE
  AND assettypes.toezicht = TRUE
  AND assettypes.beheerder = TRUE
  AND assettypes.gevoedDoor = TRUE
```

**NEW** - Filter by `short_uri` or `uri` patterns:
```sql
WHERE at.short_uri IN ('onderdeel#Verkeersregelaar', 'onderdeel#Camera', ...)
   OR at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%'
   -- or join to a mapping table you maintain
```

### 4.4 Relation Type Joins

**OLD**:
```sql
INNER JOIN relatietypes ON assetrelaties.relatietype = relatietypes.uuid
WHERE relatietypes.label = 'Voedt'
   OR relatietypes.uri = 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#Voedt'
```

**NEW** - Use relation filter views (index-backed):
```sql
-- Simple: use predefined views
FROM voedt_relaties vr
INNER JOIN assets a ON vr.bron_asset_uuid = a.uuid

-- Or filter directly on UUID (faster, no join)
WHERE assetrelaties.relatietype_uuid = 'f2c5c4a1-0899-4053-b3b3-2d662c717b44'  -- Voedt
```

Known relation type UUIDs:
| Relation | UUID |
|---|---|
| Bevestiging | `3ff9bf1c-d852-442e-a044-6200fe064b20` |
| Sturing | `93c88f93-6e8c-4af3-a723-7e7a6d6956ac` |
| HoortBij | `812dd4f3-c34e-43d1-88f1-3bcd0b1e89c2` |
| Voedt | `f2c5c4a1-0899-4053-b3b3-2d662c717b44` |
| LigtOp | `321c18b8-92ca-4188-a28a-f00cdfaa0e31` |
| HeeftKeuring | `8677a92e-7021-4e39-a66a-251891b42bfd` |
| GemigreerdNaar | `f0ed1efa-fe29-4861-89dc-5d3bc40f0894` |

### Toezichtgroep / toezichter / schadebeheerder (local assets)

Local `assets` has NO `toezichtgroep`, `toezichter`, or `schadebeheerder` columns.
They are stored in `assets.tz` (jsonb), nested:

- `assets.tz->'Toezicht_toezichter'->>'DtcToezichter_naam'` / `DtcToezichter_voornaam` / `DtcToezichter_gebruikersnaam`
- `assets.tz->'Toezicht_toezichtgroep'->>'DtcToezichtGroep_naam'` / `_referentie` / `_id`
- `assets.tz->'Schadebeheerder_schadebeheerder'->>'DtcBeheerder_naam'` / `_referentie`

Join `toezichtgroepen` on `naam` = `tz->'Toezicht_toezichtgroep'->>'DtcToezichtGroep_naam'`.

**OLD** (direct FKs on assets - DO NOT WORK on new schema):
```sql
LEFT JOIN identiteiten ON assets.toezichter = identiteiten.uuid
LEFT JOIN beheerders ON assets.schadebeheerder = beheerders.uuid
LEFT JOIN toezichtgroepen ON assets.toezichtgroep = toezichtgroepen.uuid
```

**NEW** - Extract from `assets.tz` jsonb (no join needed for the name):
```sql
a.tz->'Toezicht_toezichter'->>'DtcToezichter_naam'            AS toezichter_naam
a.tz->'Toezicht_toezichtgroep'->>'DtcToezichtGroep_naam'     AS toezichtsgroep
a.tz->'Schadebeheerder_schadebeheerder'->>'DtcBeheerder_naam' AS schadebeheerder
```

**Lesson learned — Report0114 / Report0190**: do not assume `toezichter`/`schadebeheerder`/`toezichtgroep` columns exist on `assets` in the new schema. They live in `assets.tz` jsonb. Reports using the old direct-FK pattern will fail with `column ... does not exist` and must be rewritten to jsonb extraction.

### 4.6 Bestekkoppelingen

**OLD**:
```sql
LEFT JOIN bestekkoppelingen ON assets.uuid = bestekkoppelingen.assetUuid
WHERE bestekkoppelingen.koppelingStatus = 'Actief'
```

**NEW**:
```sql
LEFT JOIN bestekkoppelingen ON assets.uuid = bestekkoppelingen.asset_uuid
WHERE bestekkoppelingen.koppeling_status = 'actief'
  AND bestekkoppelingen.actief = true  -- new column on bestekken
```

---

## 5. Reports That Need Significant Rewrites

### 5.1 Reports Using `locatie` Table (34+ reports)
Reports: 0160, 0161, 0164, 0167, 0159, 0162, 0166, 0168, 0165, 0163, etc.

**Strategy**: Replace `LEFT JOIN locatie` with jsonb extraction from `assets.loc` or use `geometrie` table via `assets_geometry` view.

### 5.2 Reports Using Assettype Capability Flags
Reports checking `assettypes.locatie`, `assattypes.toezicht`, `assettypes.beheerder`, `assettypes.gevoedDoor`

**Strategy**: Replace with `assettypes.short_uri` IN (...) or `assettypes.uri` pattern matching.

### 5.3 Reports Using `elek_aansluitingen`, `vplan_koppelingen`, `weglocaties`, `gemeente`, `attribuutWaarden`
**Strategy**: These tables don't exist. Data may be in `assets.grp`, `assets.wl`, `assets.attributes` jsonb buckets.

### 5.4 Reports Using ArangoDB AQL (datasource='ArangoDB')
Reports: 0002, 0229, 0136, 0101, 0030, 0193, 0194, 0195, 0222

**Strategy**: These need complete rewrite to SQL. The ArangoDB document structure maps to the PostGIS tables via the syncers.

---

## 6. Reports That Work With Minor Changes

Reports that only use:
- `assets` (core columns)
- `assettypes` (uri, label, short_uri)
- `assetrelaties` (with relation filter views)
- `betrokkenerelaties` 
- `bestekken` / `bestekkoppelingen`
- `identiteiten` / `toezichtgroepen` / `beheerders`
- `geometrie` (via `assets_geometry` view)

**Changes needed**: Column renames (camelCase → snake_case), relation type UUIDs instead of label joins.

---

## 7. Example: Full Report Migration

### Original (Report0160 - Telematica):
```sql
WITH bestek_koppelingen AS (
    SELECT DISTINCT assetuuid FROM bestekkoppelingen
    WHERE lower(koppelingstatus) = 'actief'
),
voedingsrelaties AS (
    SELECT DISTINCT doelUuid
    FROM assetrelaties
    INNER JOIN relatietypes ON assetrelaties.relatietype = relatietypes.uuid
    WHERE relatietypes.label = 'Voedt'
),
records AS (
    SELECT assets.uuid, naampad, assettypes.LABEL AS "type", assets.toestand,
        CASE WHEN assettypes.toezicht = TRUE AND identiteiten.gebruikersnaam IS NULL THEN '1' ELSE '0' END AS zonder_toezichter,
        CASE WHEN assettypes.locatie = TRUE AND (locatie.x IS NULL OR locatie.x = 0) THEN '1' ELSE '0' END AS zonder_locatie,
        ...
    FROM assets
        LEFT JOIN toezichtgroepen ON assets.toezichtgroep = toezichtgroepen.uuid
        LEFT JOIN identiteiten ON assets.toezichter = identiteiten.uuid
        LEFT JOIN assettypes ON assets.assettype = assettypes.uuid
        LEFT JOIN voedingsrelaties ON assets.uuid = voedingsrelaties.doelUuid
        LEFT JOIN beheerders ON assets.schadebeheerder = beheerders.uuid
        LEFT JOIN bestek_koppelingen ON assets.uuid = bestek_koppelingen.assetUuid
        LEFT JOIN locatie ON assets.uuid = locatie.assetuuid
    WHERE assets.actief = TRUE 
      AND assettypes.uri NOT LIKE 'https://grp%' 
      AND assettypes.uri NOT LIKE 'https://wegen%' 
      AND toezichtgroepen.referentie = 'EMT_TELE'
)
SELECT * FROM records WHERE ...
```

### Migrated:
```sql
WITH bestek_koppelingen AS (
    SELECT DISTINCT asset_uuid FROM bestekkoppelingen
    WHERE lower(koppeling_status) = 'actief'
),
voedingsrelaties AS (
    SELECT DISTINCT doel_asset_uuid
    FROM voedt_relaties  -- use view, no join needed
),
records AS (
    SELECT a.uuid, a.naampad, at.label AS "type", a.toestand,
        CASE WHEN at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%' 
                  AND i.gebruikersnaam IS NULL THEN '1' ELSE '0' END AS zonder_toezichter,
        -- locatie check via jsonb
        CASE WHEN at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%' 
                  AND (a.loc->'Locatie_puntlocatie'->'DtcPuntlocatie_weglocatie'->>'DtcWeglocatie_ident8') IS NULL 
             THEN '1' ELSE '0' END AS zonder_locatie,
        CASE WHEN at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%' 
                  AND b.uuid IS NULL THEN '1' ELSE '0' END AS zonder_beheerder,
        CASE WHEN at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%' 
                  AND vr.doel_asset_uuid IS NULL 
                  AND at.uri NOT IN ('...excluded URIs...') 
             THEN '1' ELSE '0' END AS zonder_voeding,
        i.gebruikersnaam AS toezichter
    FROM assets a
        LEFT JOIN toezichtgroepen tg ON a.toezichtgroep = tg.uuid
        LEFT JOIN identiteiten i ON a.toezichter = i.uuid
        LEFT JOIN assettypes at ON a.assettype = at.uuid
        LEFT JOIN voedingsrelaties vr ON a.uuid = vr.doel_asset_uuid
        LEFT JOIN beheerders b ON a.schadebeheerder = b.uuid
        LEFT JOIN bestek_koppelingen bk ON a.uuid = bk.asset_uuid
    WHERE a.actief = TRUE 
      AND at.uri NOT LIKE 'https://grp%' 
      AND at.uri NOT LIKE 'https://wegen%' 
      AND tg.referentie = 'EMT_TELE'
      AND at.uri LIKE 'https://wegenenverkeer.data.vlaanderen.be/ns/onderdeel#%'
)
SELECT * FROM records WHERE zonder_toezichter = '1' OR ...;
```

---

## 8. Testing Checklist

For each migrated report:
- [ ] Query executes without syntax errors
- [ ] Row count matches expected (compare with old database)
- [ ] Key columns present and populated
- [ ] Spatial queries use correct SRID (3812)
- [ ] Relation filters use correct UUID constants
- [ ] jsonb extractions handle NULL gracefully
- [ ] Performance acceptable (check GIN indexes on `assets.loc`, `assets.grp`, `assets.attributes`, `assets.wl`, `geometrie.geom`)

---

## 9. Quick Reference: Column Name Transform

```python
# Pattern: camelCase -> snake_case
# Examples:
"assetUuid" -> "asset_uuid"
"bronUuid" -> "bron_asset_uuid"  
"doelUuid" -> "doel_asset_uuid"
"relatietype" -> "relatietype_uuid"
"koppelingStatus" -> "koppeling_status"
"eDeltaDossiernummer" -> "e_delta_dossiernummer"
"typeGroep" -> "type_groep"
"voId" -> "vo_id"
"typeIdentiteit" -> "type_identiteit"
"typeBeheerder" -> "type_beheerder"
"aannemerNaam" -> "aannemer_naam"
"bestekUuid" -> "bestek_uuid"
"volgnummer" -> "volgnummer"  # unchanged
```

---

## 10. Resources

- Source schema: `/home/davidlinux/PycharmProjects/AWVInfraPostGISSyncer/setup_tables_querys.sql`
- Target schema: `sql/postgis_tables.sql` + `sql/postgis_relations_create.sql`
- Sync logic: `arangodbtopostgis/sync_*.py`
- RSA reports: `/home/davidlinux/PycharmProjects/RSA/Reports/`

---

## 11. Migration Decisions & Conclusions (2026-12-08)

Based on discussion with stakeholders, the following decisions were made:

| # | Proposal | Decision | Rationale |
|---|---|---|---|
| 1 | `rsa_compat` schema with full compatibility views | **Rejected** | Adds maintenance burden; prefer direct migration |
| 2 | **GIN indexes on jsonb columns** (`assets.loc`, `grp`, `attributes`, `wl`) | **✅ Accepted** | Add to `postgis_relations_create.sql` in current pipeline |
| 3 | Assettype capability mapping table | **Not needed** | Filter by `short_uri` / `uri` patterns instead |
| 4 | Materialized view for SRID 31370 geometry | **Rejected** | **Target is SRID 3812 (Lambert 2008)** — migrating away from 31370 |
| 5 | Missing legacy columns on assets (`eigenaar`, `beheerder`, `opmerking`) | **Rejected** | Not currently needed |
| 6 | `rsa_compat.locatie` view | **Under consideration** | 34+ reports use `locatie`; may add if rewrite effort too high |
| 7 | Relation type label view | **Not needed** | `relatietypes` already has `label` and `short_uri` columns |

### Implemented Improvements

**GIN Indexes Added** (in `sql/postgis_relations_create.sql`):
```sql
CREATE INDEX IF NOT EXISTS idx_assets_loc_gin ON public.assets USING GIN (loc);
CREATE INDEX IF NOT EXISTS idx_assets_grp_gin ON public.assets USING GIN (grp);
CREATE INDEX IF NOT EXISTS idx_assets_attributes_gin ON public.assets USING GIN (attributes);
CREATE INDEX IF NOT EXISTS idx_assets_wl_gin ON public.assets USING GIN (wl);
CREATE INDEX IF NOT EXISTS idx_assets_bz_gin ON public.assets USING GIN (bz);
CREATE INDEX IF NOT EXISTS idx_assets_tz_gin ON public.assets USING GIN (tz);
CREATE INDEX IF NOT EXISTS idx_assets_lgc_gin ON public.assets USING GIN (lgc);
CREATE INDEX IF NOT EXISTS idx_assets_ins_gin ON public.assets USING GIN (ins);
CREATE INDEX IF NOT EXISTS idx_assets_ond_gin ON public.assets USING GIN (ond);
CREATE INDEX IF NOT EXISTS idx_assets_vtc_gin ON public.assets USING GIN (vtc);
```
These accelerate jsonb path queries used in locatie/weglocatie/toezichter extractions.

### Geometry SRID Note

**Target SRID is 3812 (Lambert 2008)**, not 31370 (Belge 1972). All spatial queries must use:
- `geometrie.geom` (GeometryZ, SRID 3812)  
- `public.assets_geometry` view
- `ST_Force2D()` or `ST_ZDrop()` for 2D operations

Old reports using `ST_GeomFromText(wkt, 31370)` or `locatie.geometry` (SRID 31370) must be rewritten.

---

### Lesson: Custom tables (Report0201 / `regex`)

Some reports depend on custom tables not part of the standard schema (e.g. `regex` for name-validation counts). These must be recreated in the new DB with their triggers (`update_count_column`, `update_updated_at_column`) and sequence (`regex_id_seq`). The table DDL and trigger functions are documented in the old DB (`\d regex`). Without this table the report fails with `relation "regex" does not exist`.