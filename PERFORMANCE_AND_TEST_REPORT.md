# Performance & Test Report — Package 06 (`sports_integration/`)

## Test Execution
Command: `python3 -m unittest discover -s tests -v`
Result: **10 / 10 passed (100%) in 0.136s**

Tests verified:
1. `test_facilities_membership_equipment_and_maintenance` — ok
2. `test_league_ranking_contract_transfer_and_retirement` — ok
3. `test_activity_logging_impacts_vitals` — ok
4. `test_protocol_conformance_and_three_bridges` — ok
5. `test_anti_contradiction_and_distant_cohort` — ok
6. `test_priority_antispam_rate_volume_backstack_and_rtl` — ok
7. `test_v0_migration_delta_and_corruption_recovery` — ok
8. `test_four_dashboards_export_json_and_markdown` — ok
9. `test_end_to_end_acceptance_and_benchmarks` — ok
10. `test_cli_entry_points` — ok

## Benchmark Results (Python stdlib `perf_counter` + `tracemalloc`)
Workload: `240` hourly ticks, `40` active NPCs, `5000` distant-cohort NPCs.
- **CPU Time:** `59.1 ms`
- **Peak RAM:** `80.47 KB`
- **Benchmark Save File Size:** `12214 bytes`

## Acceptance Scenario Snapshot
- **Data integrity after save/reload:** `true`
- **Acceptance Save File Size:** `2896 bytes`
- **Offered Salary (`Decimal`):** `6450.08` (scale factor `1.43`)
- **Insurance Claim (`Decimal`):** `400.00` total (`320.00` covered / `80.00` patient paid)
- **Tech Venture:** `SenseMotion Tech` (`120000.00` seed capital, `5` hires)

## Honest Status Checklist (Sections A–L)
- [x] **A. Sports Infrastructure (`facilities.py`)** — 12 facility types, memberships (`Decimal`), equipment inventory, maintenance/repair tickets.
- [x] **B. Athletes & Coaches (`athletes.py`)** — Sighted-by-default NPCs/players, coaches, training plans, clubs, leagues, rankings, contracts (`Decimal`), transfers, retirement, career path.
- [x] **C. Public Sports & Recreation (`recreation.py`)** — 11 activity types, city events, activity logging, health/energy/stress impact.
- [x] **D. Education & Labor Bridge (`ecosystem_bridge.py`)** — Typed protocol + working default adapter covering school/uni/job/salary/internship/part-time study/retraining/shortage/economic growth.
- [x] **E. Health & Economy Bridge (`ecosystem_bridge.py`)** — Typed protocol + working default adapter covering hospital budget, insurance, clinics, staff, pharmacy, supply chain, capacity, needs, transit, EMS, report.
- [x] **F. Research & Tech Bridge (`ecosystem_bridge.py`)** — Typed protocol + working default adapter covering center, project, publication, patent, company/hiring, library link, media event.
- [x] **G. Role-Based NPC AI Scheduler (`npc_roles_ai.py`)** — 8 roles, group interactions, memory, needs override, distant-cohort lightweight tick, anti-repetition & anti-contradiction guards.
- [x] **H. Unified Accessibility Manager (`accessibility.py`)** — Bilingual `en`/`fa`, `dir="ltr"`/`"rtl"`, `aria-live`, NVDA-compatible (no forced TTS), priority queue, anti-spam throttling, rate/volume metadata, pagination, back stack.
- [x] **I. Persistence & Migration (`persistence.py`)** — `schema_version = 1`, `v0 -> v1` migration, delta JSON diff/apply, `.bak` corruption recovery.
- [x] **J. Developer Dashboards (`dashboards.py`)** — Education, Health, Science & Tech, Sports with JSON & Markdown export.
- [x] **K. Acceptance Scenario, CLI & Benchmarks (`acceptance_scenario.py`, `cli.py`)** — Full lifecycle runnable scenario, stress test, and bilingual keyboard-first CLI.
- [x] **L. Packaging, Docs & QA (`README_SPORTS_INTEGRATION.md`, `PERFORMANCE_AND_TEST_REPORT.md`)** — Packaged locally as `life_in_paradise_sports_integration.zip` with NO root `README.md`.
