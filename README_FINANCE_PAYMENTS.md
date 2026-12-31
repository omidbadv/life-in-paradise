# Life in Paradise — Mission 10 / Package 03: `finance_payments_fintech/`

Pure Python standard-library simulation of a **fictional in-world** payment network, terminals & ATMs, multi-currency digital wallets, digital financial services, security & reliability guards, and a keyboard-first bilingual (`fa`/`en`) screen-reader-ready CLI.

> **Disclaimer:** All payment networks, authentication tokens, merchants, limits, and fraud/anomaly flags are strictly fictional in-world game mechanics — **NOT** real financial or security advice.

## Key Design Guarantees
- **Pure Python stdlib** (zero external dependencies)
- **Strict `Decimal` arithmetic** for every amount, fee, revenue split, balance, ATM cash vault, bill, subscription, and refund (floats are rejected at runtime)
- **At-most-once settlement**: `idempotency_key` tracking + SHA-256 payload fingerprinting + `threading.RLock` concurrency guards prevent duplicate charges and double-spend under parallel requests
- **Schema v1 & Delta JSON**: `schema_version = 1` with `to_dict()`, `from_dict()`, `export_delta()`, and `from_delta()`
- **Accessibility**: Bilingual Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`), `aria-live` (`polite`/`assertive`), keyboard-first text-first CLI compatible with NVDA / system screen readers (zero custom TTS engine, zero visual/color/chart dependencies)
- **Character default**: `CharacterRef.is_blind` defaults to `False` (sighted by default)

## Package Layout
- `finance_payments_fintech/models.py` — `Decimal` helpers, enums, `CharacterRef`, `AuditEvent`, `AriaAlert`, `IdempotencyRecord`, delta JSON diff/apply (`schema_version = 1`)
- `finance_payments_fintech/i18n.py` — Bilingual `fa`/`en` messages, `dir="rtl"`/`"ltr"`, `aria-live` pre-confirmation & receipt formatters
- `finance_payments_fintech/adapters.py` — Adapter hooks for `finance_monetary_central_bank/`, `finance_banking_credit/`, utilities, transit, payroll, and tourism
- `finance_payments_fintech/payment_network.py` — Section 1: National & inter-bank network, fee/revenue splits, lifecycle, idempotency, limits, disputes, reversal, reconciliation
- `finance_payments_fintech/terminals_atm.py` — Section 2: Merchant POS, payment instruments, ATMs with cash vault & replenishment, municipal/transit endpoints, fault/outage states
- `finance_payments_fintech/wallets.py` — Section 3: Personal & business wallets, top-ups, P2P transfers, merchant payments, multi-currency FX, limits, refunds/adjustments & audit log
- `finance_payments_fintech/digital_services.py` — Section 4: Utility bills, payroll, rent & loan installments, subscriptions, tourism bookings, autopay/scheduled payments, `aria-live` alerts
- `finance_payments_fintech/security.py` — Section 5: Fictional auth verification, risk/anomaly flags, simulated outage controller, reconciliation reports, balance-integrity & concurrency guards
- `finance_payments_fintech/engine.py` — Unified `FinancePaymentsEngine` orchestrator & JSON/delta persistence
- `finance_payments_fintech/cli.py` — Section 6: Keyboard-first NVDA-friendly bilingual CLI
- `finance_payments_fintech/demo.py` — Runnable end-to-end showcase
- `tests/test_finance_payments.py` — Complete `unittest` verification suite

## Quick Commands
```bash
python3 -m unittest discover -s tests -v
python3 -m finance_payments_fintech.demo
```
