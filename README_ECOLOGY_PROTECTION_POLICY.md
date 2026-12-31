# `ecology_protection_policy/` — Package 05 (Life in Paradise)

**Planet, Ecology & Sustainable Civilization Master Mission — Environmental Protection, Natural Resources & Green Policy**

> **Notice:** All environmental laws, permits, taxes, fines, reserves, and polluting factories in this package are **strictly fictional / in-world game mechanics**. Nothing here constitutes real legal advice.

## Key Properties
- Pure Python stdlib (zero heavy external dependencies).
- `Decimal` precision for conservation budgets, fines, green taxes, incentives, restoration budgets, and job salaries.
- `schema_version = 1` with recursive delta JSON persistence (`save_delta_json` / `load_delta_json`).
- Adapter hooks in `adapters.py` for:
  - `ecology_natural_biomes/`
  - `ecology_climate_water/`
  - `ecology_energy_grid/`
  - `ecology_waste_circular/`
- Bilingual Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`) with `aria-live="polite"` / `"assertive"` (for violations & pollution spikes).
- Keyboard-first, text-first CLI (`cli.py`) compatible with NVDA / system screen readers (no forced custom TTS engine).
- Characters are sighted by default (`is_blind=False`).

## Sections A–I
- **A. `institutions.py`** — 5 environmental institution types, specialists/officers, `Decimal` conservation budgets, national programs, regional performance reports.
- **B. `protected_areas.py`** — 6 protected area types, human activity restrictions, tourism capacity, NPC rangers, protected species population tracking, linked restoration projects.
- **C. `natural_resources.py`** — 6 resource categories, renewability index, extraction quota enforcement, consumption logs, regeneration programs, inventory balance.
- **D. `laws_enforcement.py`** — 7 fictional law domains, industrial/mining permits, in-game EIA, inspections, violation reports, `Decimal` fines, remediation workflow, law revision history.
- **E. `monitoring.py`** — Air, water, soil, and noise indices, pollution sources, zone monitoring, gradual drift, regional comparisons, policy effect estimation.
- **F. `restoration.py`** — 10 nature restoration project types with `Decimal` budgets, worker hiring, progress tracking, and measured ecological gains.
- **G. `green_policy.py`** — 7 green policy measures, fictional green taxes & incentives (`Decimal`), city green performance index, inter-city leaderboard, annual sustainability report.
- **H. `jobs.py`** — 11 environmental roles with skills, duties, `Decimal` salaries, and career progression.
- **I. `demo.py`, `cli.py`, `tests/test_ecology_protection_policy.py`** — End-to-end acceptance demo (protected area restoration + polluting factory fine/remediation), accessible CLI, and full `unittest` suite.

## Running Locally
```bat
cd C:\Users\ECC\life-in-paradise\ecology_protection_policy
python -m unittest discover -s tests -v
python -m ecology_protection_policy.demo
python -m ecology_protection_policy.cli
```
(When running `python -m ecology_protection_policy.demo` or `.cli`, run from the repository root `C:\Users\ECC\life-in-paradise`.)
