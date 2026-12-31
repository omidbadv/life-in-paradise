# City Expansion, Urban Renewal & Municipal Projects (`city_expansion_municipal/`)

**Urban Development Master Mission — Package 05** for `omidbadv/life-in-paradise`.

## Features (Sections A–I)
- **A. Urban Development Planning (`master_plan.py`)** — City master plan, short/medium/long-term horizons, residential/commercial/industrial/mixed/green/civic growth zones, urban expansion boundary (UGB), satellite townships, fringe development, transit & public service linkage, and population-driven demand forecasts (housing, schools, hospitals, clinics, parks, libraries, transit).
- **B. Urban Renewal (`renewal.py`)** — Detection of deteriorated buildings, vacant parcels, and underserved neighborhoods; renovation plans with `Decimal` budgets, contractors, timelines, temporary resident relocation, property value lift, and neighborhood quality log.
- **C. Public Works Projects — 16 Types (`public_works.py`)** — `new_street`, `street_widening`, `bridge`, `tunnel`, `sidewalk_expansion`, `bike_lane`, `park`, `public_square`, `terminal`, `transit_station_expansion`, `school`, `clinic_healthcare_center`, `library`, `sports_complex`, `cultural_center`, `green_space_expansion`.
- **D. Municipal Management (`municipality.py`)** — 5 municipal departments, `Decimal` capital budget, project prioritization, tenders & bidding, contract signing, supervision inspections, progress-payment certificates (صورت‌وضعیت), financial & performance reports, handover, and completed projects archive.
- **E. Urban Environment & Public Spaces (`public_spaces.py`)** — Parks, squares, pedestrian/commercial streets, cultural spaces, playgrounds, amenities, maintenance, local events, and dynamic citizen footfall driven by time-of-day, weather, maintenance, and events.
- **F. Economy & Population Impact (`impacts.py`)** — Construction/permanent jobs, land value & rent changes (`Decimal`), cost-of-living index, housing demand shifts, commercial activity, migration, transit demand, service capacity, and bilingual before-vs-after report.
- **G. Autonomous NPC Development (`npc_developers.py`)** — Developer companies & investors, land competitions, residential/commercial private projects, autonomous district ticks, successful completions, and underfunded bankruptcy.
- **H. Development Timeline & Offline Persistence (`timeline.py`, `state.py`)** — Execution stages, delays, opening ceremonies, neighborhood change logs, **resource-bound guard** blocking unfunded builds, offline away-period bilingual report, `schema_version = 1`, and delta JSON save/load (`to_dict` / `from_dict` / `compute_delta` / `apply_delta`).
- **I. East Meadow Simulation & NVDA-Friendly CLI (`demo.py`, `cli.py`, `tests/test_city_expansion.py`)** — Full simulation of `East Meadow / چمنزار شرقی` accessible via keyboard-first bilingual (`fa`/`en`) CLI with `dir="rtl"`/`"ltr"` and `aria-live="polite"`/`"assertive"`. Characters default to sighted (`is_blind=False`). No custom TTS engine is forced.

## Adapter Hooks
- `UrbanPlanningAdapter` (`urban_planning_zoning/`)
- `ConstructionIndustryAdapter` (`construction_industry/`)
- `RealEstateMarketAdapter` (`real_estate_market/`)

## Running Tests & CLI
```cmd
cd /d C:\Users\ECC\life-in-paradise
python -m unittest discover -s tests -v
python -m city_expansion_municipal.cli --locale en --demo-once
python -m city_expansion_municipal.cli --locale fa --demo-once
```
