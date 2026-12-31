# Ecology, Waste Management & Circular Economy (`ecology_waste_circular`)

**Planet, Ecology & Sustainable Civilization Master Mission — Package 04** for `omidbadv/life-in-paradise`.

All waste companies, recycling plants, contracts, districts, and metrics in this package are **strictly fictional in-world game data**.

## Highlights
- **Pure Python stdlib** — zero heavy external dependencies.
- **Exact `Decimal` accounting** for collection fees, municipal/factory contracts, operating costs, recycling revenues, raw-material savings, repair costs, and refurbished resale values.
- **`schema_version = 1` & delta JSON save/load** (`to_dict`, `from_dict`, `compute_delta`, `apply_delta`).
- **Adapter hooks** for `supply_chain`, `construction`, `food_agriculture`, and `urban_cleanliness`.
- **Bilingual Persian (`fa`) / English (`en`)** with `dir="rtl"` / `dir="ltr"` and `aria-live` (`polite` / `assertive`) status payloads.
- **Keyboard-first, text-first CLI** compatible with NVDA and system screen readers (no forced custom TTS engine).
- **Characters are sighted by default (`is_blind=False`).**

## Sections A–I Structure
| Section | Module | Coverage |
|---|---|---|
| A | `ecology_waste_circular/waste_types.py` | 14 waste categories with generation rate, storage traits, `Decimal` collection cost, and processing method |
| B | `ecology_waste_circular/collection.py` | Waste authority, trucks (capacity limits), bins, drop-off centers, routes, daily schedule, source separation, municipal contracts, logs, district reports, special pickups |
| C | `ecology_waste_circular/recycling_plants.py` | 7 recycling plant types + recycled materials warehouse, daily capacity, staff, equipment, `Decimal` operating cost, yield efficiency, maintenance |
| D | `ecology_waste_circular/circular_economy.py` | Full loop (intake -> sorting -> processing -> recycled feedstock -> sales -> factory reuse -> virgin demand reduction -> savings) + adapter hooks |
| E | `ecology_waste_circular/companies.py` | 4 fictional waste service company types, hiring, fleet, contracts, `Decimal` revenue/expense, branch expansion, competition |
| F | `ecology_waste_circular/reuse_repair.py` | 7 reuse/repair facility types, spare-parts market, part harvesting, waste-reduction impact, `Decimal` repair cost vs refurbished resale value |
| G | `ecology_waste_circular/indicators.py` | Waste generation, separation/recycling rates, capacity, landfill volume, cleanliness index (0–100), collection efficiency, penalty, monthly report, improvement plan |
| H | `ecology_waste_circular/npc_behavior.py` | Household patterns, NPC separation, recycling visits, refurbished buying, participation, assertive low-cleanliness alerts, education programs, regional variance |
| I | `ecology_waste_circular/demo.py`, `cli.py`, `tests/test_ecology_waste_circular.py` | Acceptance city demo ("Solstice Harbor"), keyboard-first CLI, full `unittest` suite |

## Quick Commands
```bat
python -m unittest discover -s tests -v
python -m ecology_waste_circular.cli --demo --lang en
python -m ecology_waste_circular.cli --demo --lang fa
```
