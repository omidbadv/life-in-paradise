# Urban Development Master Mission — Package 06: `property_business_integration`

Pure Python stdlib module (`schema_version = 1`, zero heavy external dependencies) implementing Property Business, Real Estate Entrepreneurship, Large Complex & Hospitality Management, Playable Missions, Integrity Guards, Benchmarks, and Final Integration QA for `omidbadv/life-in-paradise`.

## Key Design Guarantees
- **Exact Monetary Math**: All capital, bids, contracts, revenue, expenses, taxes, rent, hotel rates, and profit/loss use `decimal.Decimal` quantized to `0.01`.
- **Persistence & Delta Saves**: `to_dict()` / `from_dict()`, `Decimal`-preserving JSON serialization, `schema_version = 1`, plus recursive `compute_delta()` / `apply_delta()`.
- **Typed Adapter Bridges (Packages 01–05)**: Clean runtime-checkable Protocols and standalone reference adapters for `urban_planning_zoning`, `construction_industry`, `real_estate_market`, `architecture_interior_home`, and `city_expansion_municipal`.
- **Bilingual & Accessible**: Persian (`fa`) / English (`en`), `dir="rtl"` / `"ltr"`, `aria-live` (`polite` / `assertive`), keyboard-first text-first CLI compatible with NVDA and system screen readers (no custom TTS engine forced). Characters default to sighted (`is_blind=False`).

## Sections A–L Overview
- **A (`company_founding.py`)**: Company founding, specialization, HQ, capital, hiring, equipment, office lease, operating license, economy & bank registration, tenders/bids, concurrent projects, P&L, branch expansion, and sale/transfer.
- **B (`business_types.py`)**: 14 property business types with minimum `Decimal` capital and average margin specs.
- **C (`complexes.py`)**: 6 large complex types tracking manager, staff, independent units, tenants, owners, shared expenses, maintenance services, rental income, occupancy, and financial report.
- **D (`hospitality.py`)**: 6 hospitality/hotel types tracking rooms, capacity, bookings, check-in/out, housekeeping, guest services, staff, restaurant revenue, dynamic peak-season pricing, satisfaction, and cancellations.
- **E (`assets.py`)**: Player & company asset portfolio with rental income, maintenance, taxes, appraised value, contracts, due dates, repairs, expiring-contract alerts, delegation, sale, and expansion.
- **F (`ecosystem_bridge.py`)**: 11 cross-system economic/job links plus `city_economic_report`.
- **G (`missions.py`)**: 16 playable urban missions with prerequisites, progress tracking, completion checks, and `Decimal` rewards.
- **H (`cli.py`)**: Keyboard-first NVDA-friendly bilingual management CLI.
- **I (`guards.py`)**: Integrity guards blocking duplicate trades, incompatible contracts, contradictory ownership, unpermitted construction, and unrealistic economic growth.
- **J (`benchmarks.py`)**: `tracemalloc` & `perf_counter` benchmarks covering land search, market throughput, concurrent projects, and history caps.
- **K (`acceptance_scenario.py`)**: Full end-to-end scenario with autonomous NPC traders and lossless JSON save/reload verification.
- **L (`metrics.py` + `FINAL_METRICS_REPORT.md`)**: Live extracted statistics report.

## Running Tests & Metrics
```bash
python3 -m unittest discover -s tests -v
```

See `FINAL_METRICS_REPORT.md` for live extracted counts and benchmarks, `docs/API_REFERENCE.md` for API signatures, and `docs/CONTENT_EXTENSION_GUIDE.md` for extending content and wiring live Urban Packages 01–05.

**Git Status Note**: This package is bundled locally only. GitHub push to branch `feat/property-business-integration` and PR merge await user execution.
