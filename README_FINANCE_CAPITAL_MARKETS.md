# Life in Paradise — Mission 10 Package 04: `finance_capital_markets/`

**بازار سرمایه، بورس و سرمایه‌گذاری / Capital Markets, Stock Exchange & Investing**

Intended branch: `feat/finance-capital-markets`  
Schema version: `1`  
Dependencies: Python standard library only (zero external dependencies)

## Overview

`finance_capital_markets` implements a strictly fictional, in-world capital markets subsystem for *Life in Paradise*. It uses exact `decimal.Decimal` arithmetic for all monetary amounts, prices, par values, yields, NAVs, fees, dividends, and P&L calculations—raw Python `float` values are rejected.

Subsystems remain decoupled through `Protocol`-based adapters in `finance_capital_markets/adapters.py`:
- `CurrencyAdapter` (FX conversion between fictional currencies)
- `CentralBankRateAdapter` (policy rates)
- `BankAccountAdapter` (cash settlement balances)
- `PaymentNetworkAdapter` (atomic transfer settlement & idempotent references)
- `NewsEventAdapter` (in-world market news dispatch)

## Module Map

| File | Responsibility |
| --- | --- |
| `models.py` | Strict `Decimal` helpers, enums, dataclasses, `GeoRef` validation (500 provinces + 500 states + `paradise_province`) |
| `adapters.py` | Decoupled adapter Protocols & in-memory default adapters |
| `market_structure.py` | Regulators, exchanges, tiers, trading schedule/phases/holidays, circuit breakers, brokers, IPO & follow-on listings |
| `equities.py` | Fictional companies, shareholding ledger, dividends, splits, buybacks, delisting, price discovery & price bands |
| `bonds_and_funds.py` | Government/corporate bonds (current yield, approx. YTM, coupons, redemption) & investment funds (NAV, subscribe/redeem, fees) |
| `investors.py` | Player & NPC portfolios, realized/unrealized P&L, deterministic seeded NPC strategies |
| `matching_engine.py` | Atomic price-time priority matching (limit/market), partial fills, cancels, expirations, fee/tax splits, idempotency, strict no-short-over-ownership & balance invariants |
| `news_and_reports.py` | In-world news feed & bilingual screen-reader-friendly reports/alerts |
| `serialization.py` | `schema_version = 1` JSON save/load, recursive delta diff & apply, float-free verification |
| `i18n.py` | Bilingual `en`/`fa` strings, `dir="ltr"`/`"rtl"`, `aria-live="polite"`/`"assertive"` formatting (`is_blind=False` default) |
| `cli.py` | Keyboard-first, text-first NVDA screen-reader-friendly CLI (no custom TTS forced) |
| `seed_data.py` | Strictly fictional exchanges, regulators, brokers, companies, tickers, bonds, funds, and NPCs |
| `engine.py` | `CapitalMarketsEngine` facade & integrity checks |

## Running Tests

```bash
python3 -m unittest -v tests/test_finance_capital_markets.py
```

## Quick Usage

```python
from finance_capital_markets import CapitalMarketsEngine, CapitalMarketsCLI

engine = CapitalMarketsEngine(load_seed=True)
cli = CapitalMarketsCLI(engine, lang="en", is_blind=False)
cli.show_market_summary()
```

## Fictional-Only Notice

All exchanges (`PGX`, `ARX`), regulators (`PCMA`, `AFSA`), companies (`SHEN`, `CAMA`, `LOPH`), bonds (`PRDT31`, `SHNB29`), funds (`PRDEQ`, `PRDMM`), currencies (`PRD`, `AUR`, `SLN`), and NPC investors are completely fictional. There are no real-world market feeds, real tickers, or real investment advice.
