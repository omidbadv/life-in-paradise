# Ecology Package 06: `ecology_disasters_resilience/`

**Planet, Ecology & Sustainable Civilization Master Mission — Package 06**  
Target repository: `omidbadv/life-in-paradise` | Branch: `feat/ecology-disasters-resilience`

> **Fictional Gameplay Notice:** All disasters, emergency alerts, grants, reconstruction contracts, and insurance impacts are strictly fictional in-world game mechanics and provide zero real-world emergency, medical, or legal advice.

## Key Engineering Highlights
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` precision** for all fictional damage costs, repair budgets, reconstruction contracts, government relief grants, insurance payouts, and sustainability investments.
- **Typed Adapter Bridges (`adapters.py`)** linking Ecology Packages 01–05:
  - `ecology_natural_biomes`
  - `ecology_climate_water`
  - `ecology_energy_grid`
  - `ecology_waste_circular`
  - `ecology_protection_policy`
- **Persistence & Versioning (`persistence.py`)**: `schema_version = 1`, backward-compatible `v0 -> v1` migration, and compact recursive delta JSON save/load.
- **Accessibility (`cli.py`)**: Bilingual Persian (`fa`) / English (`en`), `dir="rtl"` / `"ltr"`, `aria-live="polite"` / `"assertive"`, keyboard-first NVDA / screen-reader-friendly CLI (no forced custom TTS engine).
- **Character Default**: Sighted by default (`is_blind=False`).

## Sections A–L Module Map
| Section | Module | Summary |
| --- | --- | --- |
| A | `disasters.py` | 11 environment-driven fictional disaster types |
| B | `crisis_management.py` | Directors, command centers, preparedness plans, assertive alerts, 5-agency coordination |
| C | `resilience.py` | City resilience index (0–100), district vulnerability, inter-city comparison, preventive `Decimal` investments |
| D | `disaster_economy.py` | Fictional `Decimal` damage, disruption, grants, contracts, insurance market impact |
| E | `reconstruction.py` | 8-phase rebuild lifecycle, contractor selection, quality check, closure & archive |
| F | `npc_ai.py` | NPC crisis behavior, relocation, dispatch, memory, learning, deduplication guard (`is_blind=False`) |
| G | `ecosystem_bridge.py` | 13 explicit cross-system ecology-to-city integration links |
| H | `cli.py` | Bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` keyboard-first CLI |
| I | `persistence.py` | Full & delta JSON save/load, `schema_version = 1`, `v0 -> v1` migration |
| J | `benchmarks.py`, `tests/test_ecology_resilience.py` | Long-run `perf_counter`/`tracemalloc` benchmark + 20 unittest methods covering all 18 areas |
| K | `acceptance_scenario.py` | End-to-end demand growth -> shortages -> adaptation -> disaster -> rebuild -> persistence |
| L | `metrics.py`, `FINAL_ECOLOGY_METRICS_REPORT.md` | Live extracted metrics report & caveats |

## Running Tests & Benchmark
```bash
python3 -m unittest discover -s tests -v
python3 -m ecology_disasters_resilience.benchmarks
```

## Delivery Note
This package was built and verified locally as `life_in_paradise_ecology_resilience.zip` (no root `README.md`, not uploaded to Google Drive, not pushed to GitHub). Push and PR merge await user execution on branch `feat/ecology-disasters-resilience`.
