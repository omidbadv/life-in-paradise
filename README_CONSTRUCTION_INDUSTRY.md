# Urban Development Master Mission — Package 02: `construction_industry/`

Pure Python stdlib module implementing **Construction Industry & Building Project Management** for `omidbadv/life-in-paradise`.

## Features & Design Rules
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` precision** for all capital, budgets, costs, invoices, prices, salaries, fuel, depreciation, and penalties.
- **`schema_version = 1`** with full snapshot and recursive **delta JSON** (`compute_delta`, `apply_delta`, `save_snapshot`, `load_snapshot`, `save_delta`, `load_delta`).
- **Package 01 compatibility**: `UrbanPlanningAdapter`, `InMemoryUrbanPlanningAdapter`, `ParcelRef`, and `ZoningPermitRef` in `construction_industry/adapters.py`.
- **Bilingual (`fa` / `en`) & NVDA-friendly**: `dir="rtl"` / `"ltr"`, `aria-live="polite"` / `"assertive"`, keyboard-first text-first CLI (no forced custom TTS).
- **Sighted by default**: `Character.is_blind = False`, `Worker.is_blind = False`.

## Module Map (Sections A–I)
- **A. Companies** (`construction_industry/companies.py`) — All 9 company types, HQ, manager/staff, capital, fleet, work history, contractor rating & credibility score updates.
- **B. Project Lifecycle** (`construction_industry/projects.py`) — Owner, parcel, specs, permit linkage, contract signing, funding, kickoff, milestones, handover, building deed registration, and `ConstructionWorld` container.
- **C. 17 Construction Stages** (`construction_industry/stages.py`) — Sequential stages from Site Preparation through Occupancy Certificate (`پایان کار`) with prerequisites, labor, materials, equipment, and costs.
- **D. Materials & Market** (`construction_industry/materials.py`) — All 15 materials, 5 supply-chain node roles, POs, invoices, dynamic price changes, shortages, and freight costs.
- **E. Machinery & Equipment** (`construction_industry/equipment.py`) — 9 equipment categories supporting purchase, rental, fuel, straight-line usage depreciation, repair, and usage logs.
- **F. Workforce** (`construction_industry/workforce.py`) — All 12 roles with skill, `Decimal` salary, capacity, shift, experience, bilingual job descriptions, and labor shortage delay impact.
- **G. Risks & Project Management** (`construction_industry/risks.py`) — Budget vs actual, delays, shortages, price changes, disputes, change orders, pause/resume, quality checks, progress reports, and contractual penalties.
- **H. 16 Project Templates** (`construction_industry/project_types.py`) — All 16 residential, commercial, institutional, industrial, and infrastructure templates.
- **I. Demo, CLI & Tests** (`construction_industry/demo.py`, `construction_industry/cli.py`, `tests/test_construction_industry.py`).

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 -m construction_industry.cli --demo --lang fa --export-dir out_demo
python3 -m construction_industry.cli --interactive --lang en
```
