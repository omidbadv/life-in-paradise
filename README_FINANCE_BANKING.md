# finance_banking_credit — Mission 10, Package 02

Fictional, in-world Banking, Accounts & Credit System for `omidbadv/life-in-paradise`.

> **Disclaimer:** All banks, accounts, deposit plans, credit scores (300–850), and loan terms in this package are strictly fictional in-world game mechanics and are **NOT** real financial advice.

## Highlights
- **Pure Python stdlib** with strict `Decimal` arithmetic for all balances, interest, deposits, loans, installments, fees, and bank capital.
- **Schema version:** `schema_version = 1` with full `to_dict` / `from_dict` and delta diff/apply (`export_delta` / `from_delta`).
- **Idempotency guards:** Blocks duplicate withdrawals/transfers (`used_idempotency_keys`) and duplicate loan installment/early-payoff payments (`used_payment_keys`).
- **Adapters:** `MonetaryPolicyAdapter` (link to `finance_monetary_central_bank/` for currencies, FX rates, policy rate, and reserve ratio), `WorldClockAdapter`, and `ExternalLoanHooks` (housing, vehicle, education, business, default consequences).
- **Accessibility & i18n:** Keyboard-first, text-first bilingual CLI (`en` / `fa`) with `dir="ltr"`/`"rtl"` and `aria-live` (`polite`/`assertive`) markers compatible with NVDA and system screen readers (no forced custom TTS engine).
- **Sighted by default:** All characters (`NPCProfile`, `StaffMember`) default to `is_blind=False`.

## Structure
- `finance_banking_credit/types.py` — `Decimal` helpers, enums, adapters, `AriaNotification`, delta JSON helpers
- `finance_banking_credit/i18n.py` — Bilingual `fa`/`en` labels and ARIA formatting
- `finance_banking_credit/banks.py` — Section 1: Commercial/specialized/development/digital banks, branches, staff, open/close/merge, P&L
- `finance_banking_credit/accounts.py` — Section 2: Accounts, joint/corporate ownership, closure rules, ledger, intra/inter-bank transfers, FX, freeze/restrict/unfreeze
- `finance_banking_credit/savings.py` — Section 3: Deposit plans, periodic interest payouts, early withdrawal penalty, maturity `aria-live` notifications
- `finance_banking_credit/loans_credit.py` — Section 4: Loans, strict `Decimal` amortization, underwriting (incl. business financials), credit score, repayment, late fees, restructuring, defaults
- `finance_banking_credit/npc_banking.py` — Section 5: NPC bank selection, branch visits/crowds/hours, account switching
- `finance_banking_credit/system.py` — Top-level `FinanceBankingSystem` facade
- `finance_banking_credit/cli.py` — Keyboard-first NVDA-friendly bilingual CLI
- `finance_banking_credit/demo.py` — Runnable demonstration
- `tests/test_finance_banking.py` — Unit test suite covering all 7 mandatory areas

## Quick Commands
```bash
python3 -m unittest discover -s tests -v
python3 -m finance_banking_credit.demo
python3 -m finance_banking_credit.cli --lang=en
python3 -m finance_banking_credit.cli --lang=fa
```
