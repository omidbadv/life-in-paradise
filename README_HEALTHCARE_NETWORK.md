# Package 03: `healthcare_network/` — Healthcare Network & Hospital Simulation

Pure Python standard-library administrative, scheduling, logistics, staffing, capacity, and finance simulation for `omidbadv/life-in-paradise`.

> **Safety & Scope Notice:** This package provides **strictly no real medical diagnosis, clinical dosing, or treatment advice**. All departments (including ICU and surgery) operate exclusively at the management, scheduling, bed-capacity, and billing simulation level.

## Key Technical Guarantees
- **Zero external dependencies**: 100% Python stdlib.
- **Exact money math**: `Decimal` quantized to `0.01` (`ROUND_HALF_UP`) for all budgets, fees, salaries, procurement, maintenance, and billing.
- **Delta JSON save/load**: `schema_version = 1`, `to_dict()` / `from_dict()` / `compute_delta()` / `apply_delta()`.
- **Accessibility & i18n**: Bilingual Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`), structured `aria-live` (`polite` / `assertive`) cues for NVDA and system screen readers (no forced custom TTS engine).
- **Character default**: Sighted by default (`is_blind=False`).

## Module Map (Sections A–I)
- `healthcare_network/core.py` — `SCHEMA_VERSION = 1`, `DEFAULT_IS_BLIND = False`, `Decimal` helpers, domain exceptions, delta JSON diff/apply.
- `healthcare_network/i18n.py` — Bilingual `fa`/`en` translations, `dir="rtl"`/`"ltr"`, `aria-live` screen-reader announcement helpers.
- `healthcare_network/infrastructure.py` — **Section A**: `MinistryOfHealth`, `ProvincialHealthcareNetwork`, `CityPopulationRecord`, `QualityStandard`, `InspectionReport`, healthcare access index.
- `healthcare_network/facilities.py` — **Section B**: All 19 `FacilityType` enums and independent `HealthcareFacility` records.
- `healthcare_network/departments.py` — **Section C**: All 18 `DepartmentType` enums and `HospitalDepartment` bed/queue management.
- `healthcare_network/admissions.py` — **Section D**: `PatientProfile`, `InsurancePolicy`, `Appointment`, `VisitDossier`, priority waiting queue, billing, discharge, follow-ups, satisfaction surveys.
- `healthcare_network/staff.py` — **Section E**: All 15 `StaffRole` enums, `ShiftType`, working hours, overtime, fatigue, leave, and evaluation.
- `healthcare_network/resources.py` — **Section F**: Consumables vs durable equipment, suppliers, supply contracts, purchase requests, maintenance/repair tickets, shortage alerts, and direct facility budget deduction.
- `healthcare_network/operations.py` — **Section G**: Shift assignment, referrals, inter-department coordination, staffing shortage detection, surge/peak-load mode, daily/monthly operational reports.
- `healthcare_network/careers.py` — **Section H**: Degree-compatible (`university_vocational/`) hiring, interviews, contracts, promotions, in-service training, transfers, and founding new healthcare facilities.
- `healthcare_network/sample_hospital.py` — **Section I**: `HealthcareWorld` and `build_sample_hospital()` interconnected simulation.
- `healthcare_network/cli.py` — **Section I**: Keyboard-first, text-first bilingual CLI.
- `tests/test_healthcare_network.py` — Unit tests covering Sections A–I.

## Running Tests & CLI
```bash
python3 -m unittest discover -s tests -v
python3 -m healthcare_network.cli
```
