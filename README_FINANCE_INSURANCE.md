# Life in Paradise — Mission 10 Package 05: `finance_insurance_risk`

**بخش صنعت بیمه، پوشش دارایی‌ها و مدیریت ریسک (غیر درمانی)**  
Intended branch: `feat/finance-insurance-risk`  
Schema version: `1`  
Dependencies: Pure Python standard library only (`decimal`, `dataclasses`, `enum`, `json`, `datetime`, `pathlib`, `typing`).

> **Scope & Disclaimer:** Strictly fictional in-world insurers, policies, claims, regulations, and risk models for the game *Life in Paradise*. Zero real-world insurance or financial advice. Medical/health insurance is intentionally **excluded** and delegated to `healthcare_network` / `health_wellbeing`.

## Key Features
1. **Insurance Companies & Structure (`models.py`, `underwriting.py`)**
   - Insurer & branch models with capital, reserves, premium revenue, liabilities, and active status.
   - Categories: `general`, `specialty`, `commercial`.
   - Licensed agents, brokers, claims adjusters, underwriters, and branch managers with commission hooks.
   - Price and service-quality competition (`compare_offers`).
   - Bankruptcy, merger, and economy-gated branch expansion simulations.
2. **Non-Medical Insurance Types (`models.py`)**
   - `auto_vehicle`, `building_real_estate`, `personal_property`, `cargo_freight`, `travel`, `business_liability`, `industrial_equipment`, `agriculture_livestock_crops`, `natural_disaster_environmental`, `professional_cyber_digital`.
3. **Policy Contracts & Premiums (`underwriting.py`, `money.py`)**
   - Strict `Decimal` arithmetic (floats are rejected).
   - Purchase, renew, modify, and cancel (pro-rata refund) flows with banking payment hooks.
   - Plain-language bilingual exclusions and accessible renewal/expiration notifications.
4. **Claims & Payouts (`claims.py`)**
   - Linked to actual `RecordedEvent` instances and policy validity at incident date.
   - Full stage lifecycle: `filed` -> `under_review` -> `approved` / `rejected` -> `paid` / `appealed` with decision reasons & audit trail.
   - Payout capped by policy liability cap (unless `allow_cap_override_rule=True`).
   - Strict duplicate-claim payout prevention via `(event_id, asset_id, policy_id)` idempotency.
5. **Risk Modeling & Reinsurance (`risk_reinsurance.py`)**
   - Risk score consuming climate/ecology and economy hooks.
   - Required reserves and solvency ratio index.
   - Co-insurance split and reinsurance pooling treaties for catastrophe loss surges.
   - Systemic safeguards preventing unlimited payouts beyond liquid funds.
6. **NPC Behavior, Economy Integration & Jobs (`npc_economy.py`, `hooks.py`)**
   - Household and business purchase decisions driven by income, asset value, and risk.
   - Post-catastrophe repricing and solvency impact summaries.
   - Hooks linking insurance checks to vehicle sales, real estate closing, and freight dispatch.
   - Full insurance job roles roster (`agent`, `broker`, `claims_adjuster`, `underwriter`, `branch_manager`).

## Geography Compatibility (`geography.py`)
Supports `paradise_province`, `province_1`..`province_500`, and `state_1`..`state_500`.

## Serialization & Delta Save/Load (`serialization.py`)
- `schema_version = 1`
- `to_dict()` / `from_dict()` on all models and `InsuranceWorldState`.
- Integrity checks via `validate_state()`.
- Delta JSON diff & apply via `compute_delta`, `apply_delta`, `save_delta_json`, and `load_delta_json`.

## Accessibility & Localization (`i18n.py`, `cli.py`)
- Bilingual English (`en`, `dir="ltr"`) and Persian (`fa`, `dir="rtl"`).
- `aria-live="polite"` / `"assertive"` annotations on CLI output.
- Keyboard-first, text-first NVDA screen-reader-friendly menu (no forced custom TTS).
- Sighted by default (`is_blind=False`).

## Running Tests
```bash
python3 -m unittest -v tests/test_finance_insurance_risk.py
```
