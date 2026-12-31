# Package I: `world_devtools/`

Grand Autonomous World Expansion — Chapters 15–16 & 18, Sections 44–47 & 50–52  
Repository: `omidbadv/life-in-paradise` (branch: `feat/world-devtools`)

## Overview
- Pure Python standard library, zero external dependencies
- `Decimal` precision for all economic metrics
- `schema_version = 1` with delta JSON save/load (`compute_delta_state` / `apply_delta_state`)
- Bilingual `fa`/`en` with `dir="rtl"` / `dir="ltr"` and `aria-live="polite"`
- Text-first NVDA-friendly CLI (`cli.py`), sighted by default

## Modules
1. `world_devtools/content_packs.py` — 16 data-driven entity templates, world validator (missing fields, duplicate IDs, broken links), versioned content pack manager (enable/disable, dependency check, ID collision blocker, compatibility check), and delta JSON persistence.
2. `world_devtools/diagnostics_dashboard.py` — Developer diagnostics dashboard aggregating population, cities, households, NPCs, companies, businesses, jobs, locations, transit lines, active events/missions, infrastructure status, economy, unemployment, production/consumption, RAM/CPU (`tracemalloc`/`perf_counter`), event queue, data errors, and JSON/Markdown exports.
3. `world_devtools/scenario_simulator.py` — Deep-copy isolated sandboxed scenario simulator supporting all 8 scenarios (`population_growth`, `economic_recession`, `industrial_expansion`, `resource_shortage`, `transit_expansion`, `mass_migration`, `tourism_boom`, `housing_expansion`), multi-year runs, baseline vs scenario deltas, and JSON report exports.
4. `world_devtools/cli.py` — Text-first bilingual CLI (`diagnostics`, `validate`, `simulate`, `packs`).
5. `tests/test_world_devtools.py` — Unit, isolation, stability, validator, benchmark, and bilingual tests.

## Quick Usage
```bash
python3 -m unittest discover -s tests -v
python3 -m world_devtools.cli --lang en diagnostics
python3 -m world_devtools.cli --lang fa simulate --scenario tourism_boom --years 5
```
