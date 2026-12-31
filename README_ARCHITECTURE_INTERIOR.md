# Life in Paradise — Package 04: `architecture_interior_home/`

Pure Python stdlib module implementing Architecture, Interior Design, Residential Lifestyle, HOA Complexes, Maintenance/Renovation, and Spatial Audio Graph Navigation (zero graphics/image dependencies).

## Key Design Constraints
- **Zero external dependencies**: Pure Python standard library (`dataclasses`, `decimal`, `enum`, `json`, `collections`, `uuid`, `pathlib`).
- **Financial precision**: `Decimal` quantized to 2 decimal places for furniture/appliance prices, groceries, utility bills, HOA fees, repair costs, and renovation valuations.
- **Persistence**: `schema_version = 1` with `to_dict()` / `from_dict()` and recursive delta JSON (`compute_delta` / `apply_delta`).
- **Accessibility & Localization**: Bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`), `aria-live` (`polite`/`assertive`), keyboard-first text-first CLI compatible with NVDA and system screen readers.
- **Default character vision**: Sighted by default (`is_blind=False`).
- **Compatibility hooks**:
  - `RealEstateHook` (`real_estate_market/` property IDs, quality score, renovation value lift)
  - `UrbanZoningHook` (`urban_planning_zoning/` floor limit & mixed-use compliance)
  - `AudioCueDescriptor` (`audio_sfx_engine` metadata descriptors — no forced custom TTS)
  - `PetCareHook` (optional pet-care adapter)

## Module Map (Sections A–I)
- **A. `architecture.py`**: 6 architectural styles (`modern`, `classic`, `minimal`, `traditional`, `industrial`, `mixed_use`), templates, facades, floor counts/heights, corridors, stairs, elevator, entrance/exit, common areas, accessibility routes, navigation graph edges.
- **B. `spaces.py`**: All 19 residential room types with room-specific spatial acoustic profiles and ambient cue metadata.
- **C. `interior_design.py`**: 12 furniture categories, color variants, decoration styles, `Decimal` purchase costs, buy/move/replace/upgrade workflows, room design scoring.
- **D. `appliances.py`**: All 15 appliance & amenity types with `Decimal` price, energy draw (kWh/hr), health/condition, lifespan, installed room ID, and `Decimal` maintenance cost.
- **E. `home_life.py`**: Grocery catalog, shopping list, pantry/inventory, cooking recipes, cleaning, laundry, minor repairs, utility bills (`electricity`, `water`, `gas`, `internet`), housekeeping schedule, guests, house parties, family activities, pet-care hook, expense tracking.
- **F. `complexes.py`**: Residential complexes & HOA — independent units, building manager, monthly HOA fee (`Decimal`), common-area cleaning, elevator maintenance, shared parking, green space, assembly hall bookings, sports amenities, security booth, repair tickets, resident meetings, dispute handling, shared expenses, building notice board.
- **G. `maintenance.py`**: Usage-based wear & breakdowns, periodic service schedules, NPC repair technicians, wait time, `Decimal` service & parts costs, renovation projects with property quality/value lift, maintenance history log.
- **H. `spatial_audio.py`**: Unique room IDs, current room announcement, BFS shortest-path room-to-room routing, indoor distances, accessible-only routing, room acoustic descriptors, keyboard navigation commands, and `"where am I?"` query.
- **I. `demo.py` & `cli.py` & `tests/test_architecture_interior.py`**: Unified `HomeSimulationState`, playable sample home, scripted end-to-end demo, interactive bilingual CLI, and 13-test `unittest` suite.

## Quick Commands
```cmd
python -m unittest discover -s tests -v
python -m architecture_interior_home.cli
python -m architecture_interior_home.cli --fa
```
