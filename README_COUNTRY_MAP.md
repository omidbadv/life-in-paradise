# Paradise Nationwide Map & Runtime System (`country_map` + `nationwide_runtime`)

Pure-Python, zero-dependency, accessible (screen-reader-ready in Persian `fa` and English `en`) nationwide map generator, multimodal routing engine, and unified system runtime for **`omidbadv/life-in-paradise`**.

## Package Structure

- `country_map/`
  - `models.py`: Data models (`ClimateZone`, `Settlement`, `Province`, `District`, `Neighborhood`, `Facility`, `MetrobusLine`, `RouteSegment`, `CountryMap`).
  - `generator.py`: Deterministic, seedable generator creating 5 provinces across all 5 climate zones (`urban_core`, `coastal`, `mountain_north`, `desert_east`, `default`), 15 settlements, districts, neighborhoods, all 12 facility types, `METB01`–`METB12` Metrobus lines, national highways, rail, ferry, and air corridors.
  - `routing.py`: Multimodal Dijkstra shortest-path router (`CountryRouter`) with bilingual Persian/English step-by-step accessible navigation cues.
  - `queries.py`: Spatial queries (`nearest_facilities`, `nearest_facility_from_node`, `search_by_name_or_address`, `list_provinces`, `list_cities`, `list_routes`, `export_summary_dict`, `export_geojson_dict`).
- `nationwide_runtime/`
  - `adapters.py`: Standalone adapters interoperable with `weather_time/`, `jobs_sim/`, `driving_sim/`, and `sound_gen/`.
  - `accessibility.py`: Bilingual `AccessibilityAnnouncer` and `aria-live` payload queue.
  - `engine.py`: `CountrySimulationEngine` with plug-in hooks and full JSON save/load persistence (`schema_version = 1`).
- `tests/`
  - `test_country_map.py`
  - `test_nationwide_runtime.py`

## Quick Start

```python
from country_map import generate_country_map, CountryRouter, TransportMode
from nationwide_runtime import CountrySimulationEngine

engine = CountrySimulationEngine(seed=42)
print(engine.get_accessible_snapshot("fa")["summary_text"])

report = engine.move_player("city_azure_port", modes=[TransportMode.CAR])
engine.save_json("paradise_save.json")
restored = CountrySimulationEngine.load_json("paradise_save.json")
```

## Plug-in Hooks for Repo Subsystems

```python
engine.register_weather_time_adapter(custom_weather_time_adapter)
engine.register_jobs_adapter(custom_jobs_adapter)
engine.register_driving_adapter(custom_driving_adapter)
engine.register_audio_listener(sound_gen_callback)
```

## Running Tests

With `pytest`:

```bash
pytest -q
```

Without `pytest`:

```bash
python3 - << 'EOF'
import importlib
for mod_name in ("tests.test_country_map", "tests.test_nationwide_runtime"):
    mod = importlib.import_module(mod_name)
    for name in sorted(dir(mod)):
        if name.startswith("test_") and callable(getattr(mod, name)):
            getattr(mod, name)()
            print(f"PASS: {mod_name}.{name}")
EOF
```

## Integrating Into `omidbadv/life-in-paradise` (Git Commands)

```bash
git clone https://github.com/omidbadv/life-in-paradise.git
cd life-in-paradise
git checkout -b feat/nationwide-country-map-runtime
unzip /path/to/life_in_paradise_country_map_system.zip -d .
pytest -q
git add country_map nationwide_runtime tests/test_country_map.py tests/test_nationwide_runtime.py README_COUNTRY_MAP.md
git commit -m "Add nationwide country_map and unified nationwide_runtime system"
git push -u origin feat/nationwide-country-map-runtime
```
