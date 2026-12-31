# Global Trade & Customs (`global_trade_customs/`)

Global Civilization Master Mission — **Package 03** for `omidbadv/life-in-paradise`.

Pure Python standard library simulation module covering Sections A through H with deterministic `Decimal` arithmetic, `schema_version = 1`, recursive delta JSON save/load, clean adapter hooks for `global_world_countries/` and `global_diplomacy/`, bilingual Persian (`fa`) / English (`en`) accessibility (`dir="rtl"` / `"ltr"`, `aria-live` `polite` / `assertive`), keyboard-first NVDA-friendly CLI, and sighted-by-default characters (`is_blind=False`).

## Sections Implemented

- **A. Foreign Trade Structure** (`global_trade_customs/structure.py`): Ministry of Commerce, Foreign Trade Organization, import/export departments, international trade offices, order registration system, origin/destination tracking, annual stats, `Decimal` trade balance (`exports - imports`), and country trade reports.
- **B. Global Goods Market** (`global_trade_customs/goods_market.py`): All **18 categories** with `good_id`, producer country, `Decimal` base/market price, production volume, quality, demand, and supply capacity.
- **C. Imports** (`global_trade_customs/imports.py`): Import request, supplier selection, contract terms (`FOB`/`CIF`/`DDP`), freight, insurance, tariff, order registration/approval, shipment tracking, arrival, delivery, settlement, and landed cost.
- **D. Exports** (`global_trade_customs/exports.py`): Exporter registration, listings, offers, negotiation, contract signing, transport booking, customs clearance, dispatch, delivery confirmation, `Decimal` payment receipt, revenue booking, and export history.
- **E. Customs** (`global_trade_customs/customs.py`): Land, airport, and seaport checkpoints; staff, inbound/outbound logs, declarations, commercial docs, duties/fees (`Decimal`), inspection workflow, dynamic wait times, capacity limits, bonded warehouse storage/release, and performance reports.
- **F. Currencies & International Payments** (`global_trade_customs/fx_market.py`): Base-anchored `Decimal` FX rates, spread/fees, contract valuation, economy-linked rate ticks, rate history, FX revenue report, cross-country price comparison, and **anti-arbitrage guard**.
- **G. Regional & Global Trade** (`global_trade_customs/global_dynamics.py`): Regional markets, fictional free-trade agreements, dynamic tariffs, competition discount factor, demand shifts, raw material shortages, weather & transport shocks, diplomatic relation impact, and autonomous NPC-to-NPC trades.
- **H. Supply Chain** (`global_trade_customs/supply_chain.py`): All 6 route types (`factory_to_exporter`, `producer_to_foreign_buyer`, `seaport_to_distribution_center`, `cargo_airport_to_distribution_center`, `rail_to_customs`, `warehouse_to_imports`), multi-leg delivery, delay handling, inventory management, cargo damage write-downs (`Decimal`), and `calculate_landed_cost`.

## Quick Verification

```bash
python3 -m unittest discover -s tests -v
python3 -m global_trade_customs.demo
python3 -m global_trade_customs.cli
python3 -m global_trade_customs.cli --fa
```

## Adapter Compatibility

- `WorldCountriesAdapter` in `global_trade_customs/adapters.py` integrates with `global_world_countries/` via duck typing (`has_country`, `get_currency`, `get_region`, `get_economy_index`, `list_countries`).
- `DiplomacyAdapter` integrates with `global_diplomacy/` via duck typing (`get_relation_score`, `get_fta_tariff_modifier`).
