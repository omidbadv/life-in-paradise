# Real Estate Market (`real_estate_market/`)

Urban Development Master Mission — **Package 03** for `omidbadv/life-in-paradise`.

Pure Python stdlib package (zero heavy external dependencies) using `Decimal` for all financial accounting, `schema_version = 1`, recursive delta JSON save/load, clean adapters for `urban_planning_zoning/` and `construction_industry/`, bilingual Persian (`fa`) / English (`en`) accessibility (`dir="rtl"`/`"ltr"`, `aria-live`), and sighted-by-default characters (`is_blind=False`).

## Sections Implemented (A–J)

- **A. Property Database (`registry.py`)**: Property records linked to parcel IDs, owners, zoning, areas, floors, units, age, amenities, maintenance state, location metadata, appraised value, sale price, rent, transaction history, and ownership history log.
- **B. 17 Property Types (`property_types.py`)**: Raw land, detached villa, apartment, residential tower, residential complex, commercial unit, shop/retail, office unit, corporate building, factory, warehouse, hotel, agricultural land, tourism property, mixed-use building, public/government property, investment property.
- **C. Buy & Sell Market (`sales.py`)**: Search & filter, inspect, viewing appointment, negotiation/counter-offer, accept/reject offer, contract signing, `Decimal` payment settlement, ownership & deed transfer, transfer tax & closing fees, transaction history, and resale.
- **D. Rental Market (`rentals.py`)**: Listing, search, rent & security deposit escrow, lease term, rent payments, late fee logging, maintenance requests, contractual disputes, renewal, termination, move-out, and end-of-lease deposit settlement.
- **E. Real Estate Brokerages (`brokerages.py`)**: Offices, multi-branch support, NPC agents, listings, client registry, viewing schedules, agreements, commissions, ratings, and player-founded brokerage workflow.
- **F. Dynamic Pricing Engine (`pricing.py`)**: 12 pricing factors, historical price series, market index, and anti-bubble / anti-crash clamping guards.
- **G. Property Investment (`investments.py`)**: Portfolio tracking, buy-to-let rental income, renovation/value lift, resale, investment companies, partner co-investment, income vs expense ledger, true net profit & ROI (`Decimal`), vacancy risk, and recurring maintenance.
- **H. Mortgages & Financing (`financing.py`)**: Home mortgage, construction loan, commercial loan, down payment, `Decimal` amortization schedule, DSR affordability check, collateral linkage, debt ledger, installment payments, and late penalties.
- **I. Independent Market NPCs (`npcs.py`)**: Sellers, buyers, tenants, landlords, investors, brokers (`is_blind=False` by default), budgets, preferred districts, relocations, autonomous NPC-to-NPC transactions, and market index updates.
- **J. Accessibility, Demo, CLI & Tests (`demo.py`, `cli.py`, `tests/test_real_estate_market.py`)**: Runnable end-to-end sample market, keyboard-first NVDA-compatible CLI (no forced custom TTS), and full `unittest` suite.

## Running Tests & Demo

```bash
python3 -m unittest discover -s tests -v
python3 -m real_estate_market.demo
python3 -m real_estate_market.cli
```
