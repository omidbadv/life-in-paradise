# Life in Paradise — Package 02: `ecology_climate_water/`

Climate, Weather & Water Resource Management module for `omidbadv/life-in-paradise` (branch `feat/ecology-climate-water`).

> **Note:** All weather anomalies, watersheds, water bodies, and pollutants in this package are **strictly fictional / in-world game data**.

## Key Rules & Design
- **Pure Python stdlib** — zero external dependencies.
- **`Decimal` precision** — used across water tariffs, billing, pipe repair budgets, conservation spending, crop prices, and drought impacts.
- **Persistence** — `schema_version = 1` canonical UTF-8 JSON with recursive delta diff & apply (`compute_delta`, `apply_delta`, `diff_from`, `restore_from_delta`).
- **Accessibility** — bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`), `aria-live` (`polite` / `assertive`), keyboard-first text-first CLI compatible with NVDA / system screen readers (no forced custom TTS engine).
- **Character default** — characters are **sighted by default** (`is_blind=False`).
- **Adapter hooks** — clean in-memory hook registry (`EcologyAdapterHub`) for `ecology_natural_biomes/`, energy, transit, tourism, sports, and NPC outdoor attendance.

## Sections Implemented (A–H)
- **A. `climate.py`** — Regional independent climates (`marj_basin`, `sarv_highlands`, `neel_coast`), seasons, day/night temp delta, humidity, rain/snow, wind, fog, cloud cover, aridity, fictional long-term climate drift, multi-day forecast, meteorological report.
- **B. `weather_events.py`** — All 11 weather event types (`normal_rain`, `heavy_rain`, `snow`, `extreme_cold`, `extreme_heat`, `dense_fog`, `strong_wind`, `natural_storm`, `drought`, `flood`, `sudden_weather_shift`), `aria-live="assertive"` environmental alerts, severity (1–5), duration, and history archive.
- **C. `world_impacts.py`** — Temperature -> electricity demand, rain/fog/flood/snow -> transit slowdown, snow -> municipal services, heat/drought -> water demand, drought -> agriculture stress, weather -> tourism, wind -> maritime safety, sports event status, NPC outdoor attendance, temporary closures, municipal shift adjustments.
- **D. `water_resources.py`** — Fictional rivers, lakes, natural reservoirs, management-level dams, springs, and groundwater aquifers with inflow, outflow, water level tracking, aquifer recharge, urban/agricultural/industrial consumption, and supply-demand balance.
- **E. `urban_water.py`** — Municipal water authority, watersheds, treatment plants, storage tanks, transmission/distribution networks, district consumption logs, `Decimal` tariffs & billing, pipe repair workflow, shortage levels, conservation policies, and expansion plans.
- **F. `water_quality.py`** — Water quality index (0–100), fictional pollutant incident monitoring, wastewater impact, remediation workflow, protection zones, and watershed restoration programs.
- **G. `agriculture_climate.py`** — Crop-to-climate matching, crop water demand, planting/harvest seasons, drought yield loss, rainfall yield boost, farm water storage, `Decimal` water-shortage crop price spikes, and crop rotation / switching.
- **H. `cli.py`, `demo.py`, `tests/test_ecology_climate_water.py`** — Bilingual keyboard-first NVDA-friendly CLI, complete cascading drought acceptance scenario with `schema_version = 1` delta JSON round-trip, and full `unittest` suite.

## Running Tests & Demo
```bash
python3 -m unittest discover -s ecology_climate_water/tests -v
python3 -m ecology_climate_water.demo
python3 -m ecology_climate_water.cli --fa
```
