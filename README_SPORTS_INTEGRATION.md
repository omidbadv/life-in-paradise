# Package 06: `sports_integration/` — Sports, Public Wellbeing, System Integration & Final Quality

Repository: `omidbadv/life-in-paradise`  
Branch: `feat/sports-integration-qa`  
Python Requirement: Python 3.10+ (pure Python stdlib, zero external dependencies)  
Schema Version: `1` (with `v0 -> v1` legacy migration)

## Overview
This package implements **Sections A–L** for `life-in-paradise`:
- **A (`facilities.py`)**: Gym, sports hall, swimming pool, stadium, soccer field, futsal hall, volleyball hall, basketball hall, tennis court, public sports centers, sports schools, talent scouting centers, facility management, `Decimal` membership fees, equipment inventory, and maintenance/repair tickets.
- **B (`athletes.py`)**: Sighted-by-default NPC/player athletes (`is_blind=False`), coaches, skills/fitness/readiness, training plans, clubs, teams, training groups, matches, city leagues, rankings/standings, `Decimal` contracts/income, transfers, retirement (with coach transition), and player athletic career progression.
- **C (`recreation.py`)**: Walking, running, cycling, swimming, group workouts, family sports, neighborhood tournaments, public classes, school/university sports programs, city sports events, activity logging, and real health/energy/stress impact.
- **D–F (`ecosystem_bridge.py`)**: Typed `Protocol` adapters + working default bridges for:
  - Education & Labor (school -> university -> vocational -> job eligibility -> `Decimal` salary scaling -> internships -> part-time study -> retraining -> specialist shortage -> university economic growth)
  - Health & Economy (hospital budget, insurance claims, clinic appointments, staff payroll, pharmacy stock, supply chain, capacity, needs link, transit access, EMS dispatch, city health economy report)
  - Research & Tech (university -> research center -> project -> budget -> publication -> patent -> company -> hiring -> library link -> science event media)
- **G (`npc_roles_ai.py`)**: Autonomous scheduler for 8 institutional roles (`student`, `university_student`, `professor`, `doctor`, `healthcare_staff`, `researcher`, `athlete`, `facility_manager`), group interactions, event memory, needs-based overrides, lightweight distant-NPC cohort ticks, and anti-repetition/anti-contradiction guards.
- **H (`accessibility.py`)**: Bilingual (`en`/`fa`), `dir="ltr"`/`"rtl"`, `aria-live` (`polite`/`assertive`), NVDA-compatible text-first manager (no forced custom TTS), priority queue, anti-spam throttling, speech rate/volume metadata, keyboard shortcuts, pagination, financial/schedule readers, and back-navigation stack.
- **I (`persistence.py`)**: Unified snapshot save/load, `v0 -> v1` schema migration, backward compatibility check, delta JSON diff/apply, and `.bak` recovery on corrupted JSON.
- **J (`dashboards.py`)**: 4 text-first dashboards (Education, Health, Science & Tech, Sports) with JSON & Markdown export.
- **K (`acceptance_scenario.py`, `cli.py`, `tests/test_sports_integration.py`)**: Full end-to-end lifecycle acceptance scenario, long-run stress benchmark (`perf_counter`, `tracemalloc`, save byte size), and keyboard-first bilingual CLI.

## Installation & Running
```bat
cd /d C:\Users\ECC\life-in-paradise
python -m unittest discover -s tests -v
python -m sports_integration.cli --lang en --action acceptance
python -m sports_integration.cli --lang fa --action benchmark
```

## Developer Guide
- All monetary values **must** use `sports_integration.models.money()` (`Decimal` quantized to 2 decimals).
- Characters default to `is_blind=False`.
- Replace default bridges inside `EcosystemBridge` with concrete Package 01–05 adapters matching `EducationLaborAdapter`, `HealthEconomyAdapter`, or `ResearchTechAdapter`.
- All UI/CLI output exposes `dir` (`"rtl"` for `fa`, `"ltr"` for `en`) and `aria-live` metadata without forcing a custom TTS engine.
