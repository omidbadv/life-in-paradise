# Global Civilization Master Mission — Package 04: `global_travel_immigration/`

Strictly fictional, in-world simulation module for `omidbadv/life-in-paradise` covering **Sections A–H**:
International Travel, Fictional Travel Regulations, Immigration & Residency, Autonomous NPC Migration, Life in Destination Country, International Education, 11 International Careers, Bilingual Accessibility (`fa`/`en`), End-to-End Demo, CLI, and Unit Tests.

> **Disclaimer:** All travel permits, entry passes, immigration rules, and dossiers in this package are strictly fictional and in-world only. This is **never** real-world immigration or legal advice.

## Key Design Guarantees
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` precision** for ticket costs, hotel costs, application fees, relocation costs, scholarships, salaries, rents, and economic impacts.
- **Persistence:** `schema_version = 1` with `to_dict` / `from_dict` / `to_json` / `from_json` and recursive delta diff/apply (`compute_delta_from` / `from_delta`).
- **Adapters:** Compatible with `global_world_countries/` (country/city IDs, timezones, languages, currencies) and `global_diplomacy/` (bilateral travel-ease modifiers, fee discounts, student/labor exchange agreements).
- **Accessibility:** Bilingual Persian (`fa`) / English (`en`), `dir="rtl"` / `dir="ltr"`, `aria-live` (`polite` / `assertive`), keyboard-first text-first CLI compatible with NVDA / system screen readers (no forced custom TTS engine).
- **Character default:** Characters are **sighted by default** (`is_blind=False`).

## Module Map
- `global_travel_immigration/__init__.py` — Public exports
- `global_travel_immigration/models.py` — Shared models, `Decimal` helpers, `schema_version = 1`, delta diff/apply
- `global_travel_immigration/i18n.py` — Bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` formatting
- `global_travel_immigration/adapters.py` — `WorldCountriesAdapter` & `DiplomacyAdapter`
- `global_travel_immigration/travel.py` — **Section A:** International Travel System
- `global_travel_immigration/permits.py` — **Section B:** Fictional Travel Regulations & Permit Workflow
- `global_travel_immigration/immigration.py` — **Section C:** Immigration & Residency
- `global_travel_immigration/npc_migration.py` — **Section D:** Autonomous NPC Migration & Market Impacts
- `global_travel_immigration/expat_life.py` — **Section E:** Life in Destination Country
- `global_travel_immigration/intl_education.py` — **Section F:** International Education
- `global_travel_immigration/careers.py` — **Section G:** 11 International Careers
- `global_travel_immigration/simulation.py` — Unified facade & delta JSON save/load
- `global_travel_immigration/demo.py` — **Section H:** Complete end-to-end scenario
- `global_travel_immigration/cli.py` — **Section H:** Bilingual NVDA-friendly keyboard-first CLI
- `tests/test_global_travel.py` — Unit & integration test suite

## Running Tests & Demo
```bash
python3 -m unittest discover -s tests -v
python3 -m global_travel_immigration.demo
python3 -m global_travel_immigration.cli en --demo
```
