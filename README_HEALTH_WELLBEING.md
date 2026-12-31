# Package 04: `health_insurance_wellbeing/` — Personal Health, Insurance & Public Wellbeing

Module for `omidbadv/life-in-paradise` covering Sections A–I using pure Python stdlib, `Decimal` financial precision, `schema_version = 1` delta JSON persistence, bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`) screen-reader-ready output (`aria-live="polite"` / `"assertive"`), strict health & counseling confidentiality, and non-stigmatizing neutral phrasing.

> **Disclaimer:** All health events, ailments, and services in this package are **strictly fictional and non-educational** game mechanics. Nothing here provides real medical diagnosis, clinical treatment, or medication dosing instructions.

## Structure

- `health_insurance_wellbeing/models.py` — `Decimal` helpers, `AccessRole`/`AccessContext`, `LocalizedText`, `schema_version = 1`, delta JSON diff/apply (`compute_delta`, `apply_delta`, `build_delta_envelope`, `apply_delta_envelope`).
- `health_insurance_wellbeing/personal_health.py` — **Section A**: `HealthDossier` (`is_blind=False` by default), energy, fatigue, sleep, nutrition, activity, rest need, bounded age/environment/job/sports modifiers, visit history.
- `health_insurance_wellbeing/health_events.py` — **Section B**: Fictional health events, temporary dips, appointment booking, follow-up tracking, recovery cycles, preventive/elder/child/occupational/sports services, economic access impact.
- `health_insurance_wellbeing/wellbeing.py` — **Section C**: Life satisfaction, in-game stress, social belonging, voluntary opt-in counseling visits, neutral NPC dialogues, confidentiality guard, anti-stigmatization validator.
- `health_insurance_wellbeing/insurance.py` — **Section D**: Basic, supplemental, and private plans; `Decimal` premiums, deductibles, coverage caps, adjudication, basic+supplemental stacking, reimbursement workflow, renewals, and plan switching.
- `health_insurance_wellbeing/health_economy.py` — **Section E**: `Decimal` service pricing (economy-level only), household health budget, subsidies, regional disparities, health equity index, `BankingLedgerAdapter` (`deposit`/`withdraw`/`balance_of`).
- `health_insurance_wellbeing/public_health.py` — **Section F**: City health education, nutrition, civic sports, family, elder, child, and occupational programs; regional reports; underserved-district expansion planner.
- `health_insurance_wellbeing/emergency_ops.py` — **Section G**: Hospital emergency capacity, surge expansion, staff reallocation, EMS inter-hospital transfer, equipment stock, fictional scenarios, and return-to-normal recovery plan.
- `health_insurance_wellbeing/accessibility.py` — **Section H**: `AccessibilityBroadcaster` (bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live`), `ConfidentialityGuard` with audit trail.
- `health_insurance_wellbeing/cli.py` — **Section H**: Keyboard-first, screen-reader-friendly CLI (compatible with NVDA/system screen readers; no custom TTS engine forced).
- `health_insurance_wellbeing/simulation.py` — Unified `HealthWellbeingWorld` orchestrator with full and delta JSON save/load.
- `health_insurance_wellbeing/demo.py` — **Section I**: End-to-end runnable cycle (fictional event → visit → insurance claim → `Decimal` ledger settlement → bilingual announcements).
- `tests/test_health_wellbeing.py` — Comprehensive `unittest` suite.

## Run Demo & Tests

```bash
python3 -m unittest discover -s tests -v
python3 -m health_insurance_wellbeing.demo
python3 -m health_insurance_wellbeing.cli
```

## Windows `cmd` Git Integration (`feat/health-insurance-wellbeing`)

```cmd
cd /d C:\Users\ECC\life-in-paradise
git checkout -b feat/health-insurance-wellbeing
tar -xf life_in_paradise_health_wellbeing.zip
python -m unittest discover -s tests -v
git status
git add health_insurance_wellbeing tests/test_health_wellbeing.py README_HEALTH_WELLBEING.md
git commit -m "feat: add health_insurance_wellbeing package (Sections A-I)"
git push -u origin feat/health-insurance-wellbeing
```
