# Global Sports Master Mission — Package 03: `sports_athlete_dev/`

Pure Python standard-library implementation of **Athlete Development, Training Academies & Professional Careers** for `omidbadv/life-in-paradise`.

## Key Guarantees
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` accounting** for tuition, academy revenue, coach salaries, club base salaries, performance bonuses, tournament prizes, sponsorships, and ad endorsements.
- **`schema_version = 1`** with recursive delta JSON diff/apply persistence (`compute_delta`, `apply_delta`, `to_dict`, `from_dict`).
- **Clean adapter hooks** in `sports_athlete_dev/adapters.py` for:
  - `sports_infrastructure/`
  - `sports_leagues_pro/`
  - Existing health system (`health_insurance_wellbeing` / `healthcare_network`)
- **Bilingual Persian (`fa`) / English (`en`)** with `dir="rtl"` / `"ltr"`, `aria-live` (`polite` / `assertive`), and a keyboard-first text-first CLI compatible with NVDA and system screen readers (no forced custom TTS engine).
- **Sighted by default** (`is_blind=False`).
- **Fictional health mechanics only**: `health_readiness.py` tracks strictly general, fictional in-game fatigue/recovery meters and checkup logs—never real medical diagnosis, clinical treatment, or dosing advice.

## Sections Implemented (A–I)
- **A. `sports_athlete_dev/athlete_profile.py`** — Athlete profile, personal records, goals, club history, reputation, `Decimal` income, career history (`is_blind=False` default).
- **B. `sports_athlete_dev/skills.py`** — All 10 core athletic skills with progression levels, prerequisites, XP upgrade checks, and weighted performance impact.
- **C. `sports_athlete_dev/academies.py`** — All 13 sports academy types + personal academy founding helper and `Decimal` tuition/revenue.
- **D. `sports_athlete_dev/training_cycle.py`** — Full lifecycle from enrollment, placement test, assessment, coach assignment, plan, solo/group practice, exam, promotion, certificate, competition entry, to pro club referral.
- **E. `sports_athlete_dev/coaches.py`** — NPC coaches, licenses, `Decimal` salaries, hiring, contracts, evaluations, schedules, promotions, and multi-coach collaboration.
- **F. `sports_athlete_dev/pro_career.py`** — Pro club contracts, salaries, bonuses, prizes, sponsorships, ad endorsements, transfers, honors archive, retirement, and coaching transition.
- **G. `sports_athlete_dev/health_readiness.py`** — Fictional in-game fatigue/fitness meters, rest-need flag, activity restriction guardrail, generic recovery schedule, generic clinic visit log, and health adapter hooks.
- **H. `sports_athlete_dev/pathway.py`** — 12-stage state machine from `beginner` to `personal_academy_founded`.
- **I. `sports_athlete_dev/demo.py`, `sports_athlete_dev/cli.py`, `tests/test_sports_athlete_dev.py`** — Acceptance demo, bilingual keyboard-first CLI, and `unittest` suite.

## Quick Commands
```cmd
python -m unittest discover -s tests -v
python -m sports_athlete_dev.demo
python -m sports_athlete_dev.cli
python -m sports_athlete_dev.cli --fa
```
