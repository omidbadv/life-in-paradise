# Global Sports Master Mission — Package 01: `sports_infrastructure/`

Pure Python standard library module (`schema_version = 1`) implementing fictional / in-world **Sports Infrastructure & Athletic Organizations** for `omidbadv/life-in-paradise`.

## Key Guarantees
- **Strictly fictional / in-world** organizations, federations, venues, clubs, and regions.
- **Zero external dependencies** (Python stdlib only).
- **Exact `Decimal` accounting** for budgets, usage fees, tuition, maintenance costs, peak surcharges, revenue reports, and salaries.
- **Delta JSON save/load** (`to_dict`, `from_dict`, `compute_delta_from`, `from_delta`, `save_json`, `load_json`) with `schema_version = 1`.
- **Sighted by default** (`CharacterProfile.is_blind = False`, `StaffMember.is_blind = False`).
- **Bilingual `fa`/`en` accessibility**: `dir="rtl"` / `"ltr"`, `aria-live="polite"` / `"assertive"`, keyboard-first text-first CLI compatible with NVDA / system screen readers (no forced custom TTS engine).
- **Clean typed adapter hooks** (`LocationsAdapter`, `EconomyAdapter`, `JobsAdapter`, `SportsIntegrationQAAdapter`) in `sports_infrastructure/adapters.py`.

## Package Layout
- `sports_infrastructure/models.py` — Enums, dataclasses, `Decimal` helpers, `AmbientAudioProfile`, delta diff/apply
- `sports_infrastructure/adapters.py` — Typed integration adapter protocols + default in-memory adapters
- `sports_infrastructure/i18n.py` — Bilingual `fa`/`en` message catalog, `dir`, and `aria-live` announcements
- `sports_infrastructure/organizations.py` — **Section A**: 10 organization types, 500 provinces + 500 states + Paradise Province hierarchy, budgets, staff, calendars, reports
- `sports_infrastructure/venues.py` — **Sections B & C**: 21 venue types + all 14 venue specification fields + searchable registry
- `sports_infrastructure/clubs.py` — **Section D**: 5 club types, branches, managers/coaches/staff, tuition, membership lifecycle
- `sports_infrastructure/management.py` — **Section E**: Bookings, capacity & equipment enforcement, maintenance, staff shifts, peak pricing, revenue reports, satisfaction surveys
- `sports_infrastructure/cli.py` — **Section F**: Voice-ready, keyboard-first, screen-reader-friendly bilingual CLI
- `sports_infrastructure/state.py` — Unified `SportsInfrastructureWorld` container with `schema_version = 1`
- `sports_infrastructure/demo.py` — Runnable Paradise Sports District acceptance scenario
- `tests/test_sports_infrastructure.py` — Full `unittest` test suite

## Quick Verification
```cmd
python -m unittest discover -s tests -v
python -m sports_infrastructure.demo
```
