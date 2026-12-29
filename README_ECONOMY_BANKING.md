# Life in Paradise — `economy_banking/`

A pure-Python, zero-dependency, accessible (`fa` / `en`, `aria-live`) nationwide economy, currency, progressive tax, banking, credit card, loan, and marketplace package designed for `omidbadv/life-in-paradise` (`schema_version = 1`, deterministic seed support, lazy scaling across 500 provinces + 500 states).

## Modules

- `economy_banking/currency.py` — Exact `Decimal`/minor-unit `Money` (rejects raw `float`), multi-currency `ExchangeRateTable`, `InflationIndex`, and `CashWallet` with coin/bill breakdown narration.
- `economy_banking/income_tax.py` — Income streams (`jobs_sim/`, `creative_arts/`, `education_system/`, `mission_gen/`), progressive brackets, corporate tax, regional VAT, property/utility tax hooks (`infrastructure_system/`), deductions, credits, refunds, late penalties, and `TaxReceipt`.
- `economy_banking/banking.py` — `CentralBank`, commercial banks, checking/savings/term-deposit accounts, IBAN transfers, auto-pay mandates, debit & credit cards (PIN hash, freeze/unfreeze, limits, monthly statements, APR, late fees), deterministic credit score (`300–850`), and loans/mortgages with amortization schedules.
- `economy_banking/marketplace.py` — 9-category product catalog, lazy `PROV-001..500` / `STATE-001..500` dynamic pricing (supply/demand, shortages, weather), retail & wholesale bulk discounts, itemized VAT receipts, P2P barter/negotiation, and escrow/refunds.
- `economy_banking/economy_engine.py` — Unified `EconomyManager` with deterministic `tick` (daily/monthly/yearly), macro news, tax reminders, utility bill autopay hooks, and JSON save/load.
- `economy_banking/accessibility.py` — Bilingual (`fa`/`en`) `aria-live` (`polite`/`assertive`) announcements and `sound_gen/` event keys (`cash_register`, `notification_chime`, `error_tone`, `success_tone`, `warning_tone`).

## Quick Integration Example

```python
from decimal import Decimal
from economy_banking import EconomyManager, Money

econ = EconomyManager(seed=42)
checking = econ.banking.open_account("player_1", account_type="checking", initial_deposit=Money("2500", "PRD"))

# Payroll from jobs_sim/
econ.pay_income("player_1", Money("4200", "PRD"), source_type="salary", source_module="jobs_sim", deposit_iban=checking.iban)

# Utility bill from infrastructure_system/
econ.charge_utility_bill("player_1", checking.iban, "Water & Power", Money("120", "PRD"))

# Regional marketplace purchase across 500 provinces + 500 states
econ.marketplace.add_inventory("shop_prov_12", "ELEC-PHONE", 10)
receipt = econ.marketplace.buy("player_1", "shop_prov_12", "ELEC-PHONE", 1, region_id="PROV-012")
print(receipt.describe("fa"))

# Advance 30 days & save state
econ.tick(days=30)
econ.save_json("saves/economy.json")
```

## Run Tests on Windows (`cmd`)

```cmd
python -m unittest discover -s tests -p "test_economy_banking.py" -v
```
