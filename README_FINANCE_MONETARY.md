# Mission 10 — Package 01: `finance_monetary_central_bank/`

Monetary System & Central Bank package for `omidbadv/life-in-paradise`.

> **Fictional Simulation Notice:** All currencies (`PRD`, `SLR`, `VRD`, `KRL`), central banks, policy rates, CPI baskets, crisis scenarios, and monetary reforms in this package are strictly **fictional in-world game mechanics**. Nothing here represents real-world financial, monetary, or investment advice.

## Key Design Guarantees
- **Pure Python stdlib** (zero external runtime dependencies).
- **Strict `Decimal` arithmetic** across all monetary amounts, denominations, FX rates, reserves, money supply aggregates (`M0`/`M1`/`M2`), CPI, inflation, and purchasing power. Python `float` inputs raise `StrictDecimalError`.
- **Strict Conservation-of-Money Ledger** (`monetary_ledger.py`): Every mint, burn, transfer, FX conversion, OMO, tax, wage, and redenomination logs an explicit `origin -> destination` entry and replays/validates total circulating supply against net issuance. Unrecorded creation or destruction is rejected.
- **`schema_version = 1` + Delta JSON Persistence**: Full `to_dict()` / `from_dict()` plus `compute_delta()` / `apply_delta()` (`diff_from` / `from_delta`).
- **Accessible Bilingual CLI (`en` / `fa`)**: `dir="ltr"` / `dir="rtl"`, `aria-live="polite"` / `"assertive"`, keyboard-first text-first output compatible with NVDA and system screen readers (no custom TTS engine forced).
- **Sighted by Default**: `CharacterProfile.is_blind = False`.

## Package Layout
- `finance_monetary_central_bank/common.py` — Decimal helpers, rounding, exact allocation, `schema_version = 1`, delta JSON patcher, bilingual/RTL/ARIA helpers, `CharacterProfile`.
- `finance_monetary_central_bank/currency.py` — Section 1: Currency model, denominations, holding rules, multi-country currencies, exact `Decimal` FX engine, asset/price/wage adapter protocol.
- `finance_monetary_central_bank/central_bank.py` — Section 2: Central bank mandate, mint/burn issuance, M0/M1/M2 aggregates, policy rate, reserve requirement ratio, open market operations, scheduled rate changes, immutable policy history log.
- `finance_monetary_central_bank/inflation.py` — Section 3: Deterministic inflation formula, weighted CPI basket, purchasing power index, regional variance, anti-spike damping/circuit breaker, history archive, market hooks.
- `finance_monetary_central_bank/monetary_ledger.py` — Section 4: Strict `origin -> destination` ledger and conservation validator with rollback support.
- `finance_monetary_central_bank/stability.py` — Section 4: Crisis scenarios, counter-policy responses, periodic monetary health reports, redenomination reform, and atomic rollback wrapper.
- `finance_monetary_central_bank/adapters.py` — Section 5: World clock, household/business, international trade FX, tax/capital markets adapters, verified news emitter, and unified `MonetarySystem` orchestrator.
- `finance_monetary_central_bank/cli.py` — Section 5: Keyboard-first bilingual NVDA-friendly monetary report CLI.
- `finance_monetary_central_bank/demo.py` — Runnable end-to-end showcase across all 5 sections.
- `tests/test_finance_monetary.py` — 6 mandatory test suites.

## Quick Verification
```bash
python3 -m unittest discover -s tests -v
python3 -m finance_monetary_central_bank.demo
python3 -m finance_monetary_central_bank.cli --lang fa --country PAR
```
