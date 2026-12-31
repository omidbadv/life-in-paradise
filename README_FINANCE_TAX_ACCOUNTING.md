# Life in Paradise — Mission 10 Package 06: Finance, Tax, Double-Entry Accounting, Treasury & Audit

Target branch: `feat/finance-tax-accounting-audit`  
Package: `finance_tax_accounting_audit/`  
Schema version: `1`  
Dependencies: **Pure Python standard library only** (zero external packages).

> **Fictional Scope Notice:** All jurisdictions, tax rules, rates, penalties, entities, and compliance cases in this package are strictly fictional in-world game mechanics for *Life in Paradise*. Nothing here constitutes real-world tax, legal, or financial advice.

## Key Guarantees
- **Strict `Decimal` arithmetic** everywhere (floats are explicitly rejected by `to_decimal`).
- **`schema_version = 1`** with `to_dict` / `from_dict` and structural delta JSON save/load (`compute_delta`, `apply_delta`, `save_delta`, `load_delta`).
- **Geography compatibility** with the `500 provinces + 500 states + Paradise Province` hierarchy via `GeographyRef`.
- **Bilingual (`fa`/`en`) accessibility**: `dir="rtl"`/`"ltr"`, `aria-live="polite"|"assertive"` structured blocks, sighted by default (`is_blind=False`), keyboard-first text-first NVDA-friendly CLI (no forced custom TTS engine).
- **Zero rebuild of Mission 2**: clean adapter hooks (`BankingHook`, `BudgetHook`, `GovernmentHook`, `MonetaryHook`) integrate with existing government and budget systems.

## Modules
1. `core.py` — `Decimal` helpers, errors, `GeographyRef`, delta JSON serializer, adapter hook protocols and in-memory defaults.
2. `i18n.py` — Bilingual `fa`/`en` string catalog, `LocaleConfig`, and `format_accessible_block`.
3. `tax_system.py` — Tax authorities, 5 tax types (`personal_income`, `corporate_profit`, `sales_consumption`, `property_asset`, `regulatory_fee`), progressive brackets, exemptions, evolving rules, and strict double-taxation prevention.
4. `tax_returns.py` — Individual/entity tax dossiers, auto-calculated returns, banking payment hook, late penalties, installment plans, amended returns, overpayment refunds, and voice-ready receipts.
5. `accounting.py` — Strict double-entry core (`sum(debits) == sum(credits)`), chart of accounts, sub-ledgers, multi-currency FX per entry, period closing, reversing entries (never silent deletion), Income Statement (P&L), Balance Sheet, Cash Flow Statement, and bank-to-book reconciliation.
6. `treasury.py` — Treasury receipts & disbursements linked to budget hooks, anti-double-counting, public salaries/procurement/contractor entries, budget vs. actual variance reports, public debt coordination hook, and regional reporting.
7. `audit.py` — RBAC (`finance_clerk`, `auditor`, `manager`, `citizen`, `business_owner`), SHA-256 hash-chained append-only audit log, anomaly detection, cash discrepancy report, fictional compliance case files, and public transparency report.
8. `interaction_cli.py` — Citizen/business panels, exportable text statements, career roles, deterministic NPC business payment advisor, voice-ready notifications, record search, and keyboard-first NVDA CLI.
9. `system.py` — Unified `FinanceTaxAccountingSystem` facade and `execute_e2e_cycle(...)` helper.

## Running Tests
```bash
python3 -m unittest -v tests/test_finance_tax_accounting_audit.py
```

## Mission 10 Cross-Package Integration Points
- **Banking & Payment Network**: Implement `BankingHook` to replace `InMemoryBankingHook` for real citizen/business/treasury deposits, tax payments, and refund transfers.
- **Mission 2 Government & Budget**: Implement `GovernmentHook` and `BudgetHook` to validate authority jurisdictions against active regional governments and prevent double-counting revenue already booked in Mission 2 budgets.
- **Monetary & Central Bank System**: Implement `MonetaryHook` to provide authoritative FX rates per game date and register public debt obligations.
- **UI / Accessibility Layer**: Pass `LocaleConfig(lang="fa"|"en", is_blind=False)` and consume `format_accessible_block` / `VoiceNotification.render()` output directly inside screen-reader-friendly views.
