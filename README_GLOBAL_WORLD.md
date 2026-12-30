# Global Civilization Master Mission — Package 01: `global_world_countries/`

Data-driven Global World Map & Independent Countries module for `omidbadv/life-in-paradise`.

## Key Design Guarantees
- **Zero-code-edit JSON extensibility**: Drop any valid `*.json` file into `global_world_countries/data/countries/` or load it dynamically at runtime via `CountryRegistry.load_country_file(path)` or the CLI `load <path>` command.
- **Pure Python stdlib** with zero external dependencies.
- **`Decimal` precision** for wages, cost-of-living index, housing prices, service costs, FX rates, and GDP metrics.
- **`schema_version = 1`** with recursive delta JSON save/load (`to_dict`, `from_dict`, `compute_delta`, `apply_delta`, `save_delta`, `apply_delta_snapshot`).
- **Accessibility**: Bilingual English (`en`, `dir="ltr"`) / Persian (`fa`, `dir="rtl"`), `aria-live` (`polite` / `assertive`), keyboard-first text-first CLI compatible with NVDA and system screen readers (no forced custom TTS engine).
- **Sighted by default**: `CharacterProfile.is_blind = False`.
- **Paradise scale preserved**: Deterministic `ParadiseScaleGenerator` models all **500 provinces + 500 states** (1,000 total divisions) with zero disk/RAM bloat alongside featured `paradise_province`.

## Package Structure
- `global_world_countries/models.py` — Core dataclasses, `Decimal` helpers, `I18nText`, `AccessibleMessage`, `CharacterProfile`, delta diff/apply.
- `global_world_countries/registry.py` — Dynamic JSON loader, search, diplomacy mutation, delta save/load.
- `global_world_countries/geography.py` — Adjacency graph, BFS border distance/routing, city search, `ParadiseScaleGenerator`, `LocationTracker`.
- `global_world_countries/economy_profiles.py` — All 7 economic archetypes, FX conversion, `Decimal` cost/salary/housing comparisons & rankings.
- `global_world_countries/culture_languages.py` — Languages, dialects, deterministic name pools, etiquette, language learning progression, multilingual NPC interactions.
- `global_world_countries/cities.py` — International cities directory (capital, megacity, medium, small, tourism, industrial, port, university, commercial_hub), districts, neighborhoods, jobs, transit, services.
- `global_world_countries/global_time.py` — Timezone offset clocks, working hours, independent national holidays, N/S/Equatorial seasons, Haversine travel duration estimator, cross-timezone meeting scheduler, NPC schedule linkage.
- `global_world_countries/cli.py` — Keyboard-only NVDA-friendly bilingual CLI (`python3 -m global_world_countries.cli`).
- `global_world_countries/data/countries/` — 8 sovereign nation JSON files covering all 7 economic archetypes:
  1. `paradise.json` (`mixed`, 500 provinces + 500 states)
  2. `ferrumia.json` (`industrial`)
  3. `verdania.json` (`agricultural`, Southern Hemisphere)
  4. `solaris_archipelago.json` (`tourism`, island/Southern Hemisphere)
  5. `mercantis.json` (`trade`, port city-state)
  6. `aetheria.json` (`technology`)
  7. `velora.json` (`services`)
  8. `zaristan.json` (`mixed`, Persian-heritage highland plateau)
- `tests/test_global_world.py` — Comprehensive `unittest` suite.

## Run Tests
```bash
python3 -m unittest discover -s tests -v
```
