# Urban Development Master Mission — Package 01: `urban_planning_zoning`

Data-driven, bilingual (`fa`/`en`), screen-reader-friendly urban planning, land parcel, zoning, street network, neighborhood development, permit lifecycle, and map validation package for **`omidbadv/life-in-paradise`**.

## Key Architectural Rules
- Pure Python standard library (`decimal`, `json`, `dataclasses`, `enum`, `collections`, `unittest`) — zero external dependencies.
- `Decimal` arithmetic for land values, asking prices, permit fees, and financial calculations.
- `schema_version = 1` with recursive delta JSON diff/apply (`UrbanDistrictState.diff_from` / `UrbanDistrictState.from_delta`).
- Data-driven rules stored in `urban_planning_zoning/data/zoning_rules.json` and `urban_planning_zoning/data/messages_i18n.json` (no scattered magic numbers in Python code).
- Bilingual Persian (`fa`) / English (`en`) with `dir="rtl"` / `dir="ltr"` and `aria-live="polite"` / `"assertive"` metadata compatible with NVDA / system screen readers (no forced custom TTS).
- Characters default to sighted (`is_blind=False`).
- Preserves geography hierarchy: **500 provinces + 500 states + Paradise Province (64 districts)**.
- No root `README.md` is included in this package so it merges cleanly alongside the existing repo README.

## Module Overview (Sections A–H)
- **A. `urban_planning_zoning/parcels.py`** — `Parcel`, `OwnershipStatus`, `Point2D`, `BoundingBox`, `OwnershipRecord`, `subdivide_parcel`, area/bbox geometry, service access scores, restrictions, and ownership transfer audit log.
- **B. `urban_planning_zoning/zoning.py`** — `ZoneType` (all 20 zones), `ZoningSystem`, mixed-use overlays, rezoning workflow, and computed `ZoneImpact` (`Decimal` value, density, traffic, service demand).
- **C. `urban_planning_zoning/regulations.py` + `data/zoning_rules.json`** — `BuildingPlan`, `RegulationsEngine`, `ComplianceReport`, `Violation`, district overrides, overlay modifiers, setbacks, ground coverage (سطح اشغال), FAR (تراکم ساختمانی), open space, parking, and bilingual violation reporting.
- **D. `urban_planning_zoning/street_network.py`** — `CityBlock`, `RoadNode`, `RoadSegment`, `RoadType`, `StreetNetwork`, parcel/building entrance linkage, inadequate access detection, and graph-based orphan/disconnected-route detection.
- **E. `urban_planning_zoning/neighborhoods.py`** — `Neighborhood`, `NeighborhoodManager`, livability index, renewal/redevelopment & expansion flags, and gradual development ticks.
- **F. `urban_planning_zoning/permits.py`** — `PermitType` (6 permit types), `PermitStatus`, `PermitApplication`, `PermitOffice`, document checklist validation, automated zoning compliance verification, `Decimal` fees, turnaround days, revision loop, and full history.
- **G. `urban_planning_zoning/validator.py`** — `MapValidator`, `MapValidationReport`, `ValidationIssue` detecting missing/duplicate parcel IDs, unzoned parcels, buildings without parcels, broken geo links, and zoning conflicts.
- **H. `urban_planning_zoning/sample_district.py`, `cli.py`, `tests/test_urban_planning_zoning.py`** — Runnable `Paradise District 01 — Central Harbor` sample district, keyboard-first NVDA-friendly bilingual CLI, and comprehensive unittest suite.

## Run Locally
```bash
python3 -m unittest discover -s tests -v
python3 -m urban_planning_zoning.cli
```

## Windows `cmd` Integration Commands
```bat
cd /d C:\Users\ECC\life-in-paradise
git status
git checkout -b feat/urban-planning-zoning
tar -xf "%USERPROFILE%\Downloads\life_in_paradise_urban_planning_zoning.zip"
python -m unittest discover -s tests -v
git add urban_planning_zoning tests\test_urban_planning_zoning.py README_URBAN_PLANNING_ZONING.md
git commit -m "feat(urban): add urban_planning_zoning package (sections A-H)"
git push -u origin feat/urban-planning-zoning
```
