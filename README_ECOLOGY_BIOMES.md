# Ecology & Natural Biomes (`ecology_natural_biomes/`)

Planet, Ecology & Sustainable Civilization Master Mission — **Package 01** for `omidbadv/life-in-paradise`.

All regions, flora, invasive species, and rare wildlife in this package are **strictly fictional in-world game data**.

## Highlights
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` economics** for conservation funds, national park entry fees, eco-lodge rates, and tour pricing.
- **`schema_version = 1`** with recursive JSON delta diff/apply (`to_dict`, `from_dict`, `export_delta`, `from_delta`).
- **Geography Hierarchy Preserved**: `500` provinces + `500` states + `Paradise Province`, with clean adapter hooks (`CityMapAdapter`, `WeatherTimeAdapter`, `TourismAdapter`).
- **Bilingual Accessibility**: Persian (`fa`) & English (`en`), `dir="rtl"` / `"ltr"`, `aria-live` (`polite` / `assertive`), keyboard-first NVDA-compatible text CLI (no forced custom TTS engine).
- **Character Default**: Sighted by default (`is_blind=False`).

## Sections A–G
- **A. `geography.py`**: 15 natural feature types, coordinates, bidirectional adjacency graph, shortest path, search, city map hook.
- **B. `biomes.py`**: 8 biome types (`forest`, `mountain`, `desert`, `coastal`, `riverine`, `wetland`, `grassland`, `agricultural`), carrying capacity, sensitivity, food-web chains, hydrological state.
- **C. `flora.py`**: Trees, shrubs, pasture grasses, wildflowers, agricultural crops, native & fictional invasive species, water demand, growing seasons, canopy density, drought dieback, regeneration, habitat-destruction erosion.
- **D. `wildlife.py`**: 6 classes (`mammal`, `bird`, `reptile`, `amphibian`, `fish`, `insect`), daily activity schedule, seasonal migration, reproduction, autonomous behaviors, observation/species logging registry, rare & protected species.
- **E. `cycles.py`**: Water cycle (precipitation, runoff, evaporation, surface/soil/aquifer), flora/canopy cycle, bounded Lotka-Volterra-like predator/prey dynamics, drought impact, rainfall boost, regeneration.
- **F. `ecotourism.py`**: National parks, protected reserves, ecotourism zones, walking/mountain trails, guide centers, campgrounds, eco-lodges, visit schedules, audio-ready species guides (text/metadata), wildlife tours, visitor rules, tourism footprint impact (`Decimal` fees).
- **G. `demo.py`, `cli.py`, `tests/test_ecology_biomes.py`**: 3-biome acceptance demo (Forest, Wetland, Desert), rainfall-vs-drought comparison, bilingual keyboard-first CLI, full `unittest` suite.

## Quick Commands
```cmd
python -m unittest discover -s tests -v
python -m ecology_natural_biomes.demo
python -m ecology_natural_biomes.cli
python -m ecology_natural_biomes.cli --fa
```
