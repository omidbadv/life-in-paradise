# Package 03: `ecology_energy_grid/` — Energy Industry, Power Plants & Smart Electricity Network

Pure Python stdlib module for **Planet, Ecology & Sustainable Civilization Master Mission** in `omidbadv/life-in-paradise`.

All utilities, emissions indices, incentives, tariffs, and power companies are **strictly fictional in-world game data**. Characters default to `is_blind=False`.

## Features (Sections A–H)
- **A. Power Plants (`power_plants.py`)**: 8 types (`thermal`, `gas`, `hydroelectric`, `solar`, `wind`, `geothermal`, `biomass`, `energy_storage`), capacity (MW), efficiency, `Decimal` maintenance & fuel costs, lifespan, maintenance schedule, and capacity expansion.
- **B. Electricity Grid (`grid.py`)**: Generation nodes, substations, transmission lines, distribution zones, line capacity limits, transmission losses (%), spinning reserve, regional faults, rolling blackouts (`aria-live="assertive"`), repair workflow, expansion, and connecting new cities.
- **C. Energy Companies (`companies.py`)**: Generation, distribution utility, and ESCO firms; `Decimal` capital, staff hiring, plant managers, PPAs, tariffs, P&L reporting, market share competition, investments, and player-founded energy companies.
- **D. Consumers & Billing (`consumers.py`)**: 7 sectors (`residential`, `commercial`, `industrial`, `healthcare`, `university`, `electric_transit`, `public_buildings`) with daily load curves, seasonal shifts, `Decimal` billing, payment history, and DSM load shedding/efficiency.
- **E. Energy Storage (`storage.py`)**: Grid-scale, residential, and commercial storage with MWh capacity, state of charge (SoC), charge/discharge MW limits, `Decimal` maintenance, solar/wind surplus absorption, and peak-shaving dispatch.
- **F. Clean Energy (`clean_energy.py`)**: Fictional emissions index, `Decimal`/MWh cost & efficiency comparison, environmental quality score, reduction programs, clean investments, fictional government incentives, and renewable mix tracking.
- **G. Energy Jobs (`jobs.py`)**: 11 roles with skills, duties, `Decimal` monthly salary, and promotion paths.
- **H. Demo, CLI & Tests (`demo.py`, `cli.py`, `tests/test_ecology_energy_grid.py`)**: Acceptance city demo, bilingual `fa`/`en` keyboard-first NVDA-friendly CLI (`dir="rtl"`/`"ltr"`, `aria-live`), and `schema_version = 1` delta JSON round-trip.

## Running Tests & Demo

```bash
# Run unit tests (from repo root)
python3 -m unittest discover -s ecology_energy_grid/tests -v

# Run acceptance city demo
python3 -m ecology_energy_grid.demo

# Run bilingual keyboard-first CLI
python3 -m ecology_energy_grid.cli
```

## Adapter Hooks (`adapters.py`)
- `ClimateWaterAdapter` (`ecology_climate_water/` weather/temp/inflow -> solar/wind/hydro & HVAC demand)
- `CityAdapter`, `JobsAdapter`, `BankingAdapter`
