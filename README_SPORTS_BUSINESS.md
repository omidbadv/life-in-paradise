# Sports Business, Sponsorship & Equipment Industry (`sports_business_economy/`)

**Global Sports Master Mission — Package 05** for `omidbadv/life-in-paradise`.

All companies, sponsors, products, equities, clubs, athletes, and contracts in this package are **strictly fictional / in-world**.

## Key Architecture & Standards
- **Pure Python stdlib** (zero external dependencies).
- **`Decimal` Double-Entry Ledger** (`ledger.py`): Every monetary transaction (manufacturing, wholesale/retail, rentals, repairs, sponsorships, club P&L, debt, bankruptcy thresholds, athlete finances, tourism packages, investments, equity, ROI) enforces `debits == credits` with `ROUND_HALF_UP` cent precision.
- **Schema & Persistence** (`state.py`): `schema_version = 1`, full JSON `to_dict`/`from_dict`, plus deterministic `compute_delta` / `apply_delta` delta JSON save/load.
- **Adapter Hooks** (`adapters.py`): Clean `Protocol` interfaces and fictional default stubs for:
  - `sports_infrastructure/`
  - `sports_leagues_pro/`
  - `sports_athlete_dev/`
  - `sports_individual_outdoor/`
- **Bilingual Accessibility** (`i18n.py`, `cli.py`): Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`), `aria-live` (`polite` / `assertive`), keyboard-first text-first CLI compatible with NVDA and system screen readers (no custom TTS engine forced).
- **Character Default**: Characters and athletes are sighted by default (`is_blind=False`).

## Module Map (Sections A–I)
- **A. `businesses.py`**: 12 sports business types, player ownership, CEO appointments, hiring, branch expansion, and valuation.
- **B. `manufacturing.py`**: 13 product categories with raw materials, quality score, production cost, factory capacity, and stock inventory.
- **C. `marketplace.py`**: Specialty store, online, wholesale bulk, club supply contracts, seasonal discounts, used gear, rentals (`Decimal`), repairs (`Decimal`), warehouse inventory, and shipping status.
- **D. `sponsorship.py`**: Fictional sponsors, multi-year contracts (athlete, club, competition, stadium ads, media ads), deliverables, effectiveness evaluation, renewal, termination, and ledger revenue posting.
- **E. `club_finance.py`**: Tickets, memberships, merch, ads, transfers, payroll, coaching, travel, stadium maintenance, equipment, debt management, investments, `Decimal` P&L statements, and automatic bankruptcy trigger.
- **F. `athlete_finance.py`**: Pro contracts, fixed salary, performance bonuses, competition prizes, endorsements, signature merch, personal coach & gear expenses, schedule link, and `Decimal` financial statement.
- **G. `sports_tourism.py`**: Tournament tours, fan travel, inter-city/international events, recreational tours, hotel/ticket/transit booking hooks, and revenue accounting.
- **H. `investments.py`**: Club acquisition, academy funding, stadium building, complex expansion, branch opening, fictional sports equities, commercial partnerships, economic competition, and `Decimal` ROI calculation.
- **I. `demo.py`, `cli.py`, `tests/test_sports_business.py`**: End-to-end acceptance demo, accessible CLI, and comprehensive `unittest` suite.

## Quick Commands
```cmd
python -m unittest discover -s tests -v
python -m sports_business_economy.demo
python -m sports_business_economy.cli
```
