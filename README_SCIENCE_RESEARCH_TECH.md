# Package 05: `science_research_tech/` — Science, Research, Libraries & Tech Innovation

> **Fictional Simulation Notice:** All scientific data, journals, papers, datasets, patents, awards, publishers, and companies inside this package are strictly **fictional / in-world simulation data** for `omidbadv/life-in-paradise`. They NEVER represent real scientific research or real-world entities.

## Key Design Decisions
- **Pure Python stdlib** — zero external dependencies.
- **`Decimal` precision** — all budgets, grants, royalties, investments, revenues, expenses, and profit/loss use `Decimal` quantized to `0.01`.
- **`schema_version = 1` + Delta JSON Save/Load** — `to_dict()`, `from_dict()`, `diff_from()`, `from_delta()`, `save_json()`, `load_json()`, `save_delta()`, `load_delta()`.
- **Bilingual `fa` / `en` Accessibility** — `dir="rtl"` for Persian (`fa`), `dir="ltr"` for English (`en`), `aria-live` (`polite` / `assertive`) structured announcements, keyboard-first text-first CLI compatible with NVDA and system screen readers (no forced custom TTS engine).
- **Sighted by Default** — `Character.is_blind` defaults to `False`.

## Module Map (Sections A–K)
- `science_research_tech/core.py` — `Decimal` helpers, `schema_version = 1`, delta JSON diff/apply, bilingual `fa`/`en`, `dir`, `aria-live`, `Character(is_blind=False)`.
- `science_research_tech/infrastructure.py` — **A.** National Research Organization, Academy of Sciences, 9 center types, grants, institutional ranking, inter-university collaboration.
- `science_research_tech/research_lifecycle.py` — **B.** Full research project lifecycle, team formation, milestones, fictional experimental data, descriptive simulation analysis, reproducibility checksum, abstract peer review, archiving, industry linkage.
- `science_research_tech/fields.py` — **C.** 18 independent scientific domains with centers, researchers, projects, `Decimal` budgets, and outputs.
- `science_research_tech/publications.py` — **D.** Fictional journals, papers/reviews/reports/books, conferences/symposia/panels, peer review workflow, paper archive, researcher profiles, awards.
- `science_research_tech/libraries_publishing.py` — **E.** 7 library types, study halls, borrowing/renewal/reservation/search, publishers, NPC authors, translators/editors, contracts, `Decimal` royalties, used book market, book fairs.
- `science_research_tech/innovation.py` — **F.** Science & tech parks, incubators, accelerators, coworking, innovation labs, prototyping centers, startups, idea evaluation, competitions, university-industry partnerships.
- `science_research_tech/companies.py` — **G.** Tech company founding, fundraising, office leasing, hiring, product development/testing/launch/redesign, services, branches, acquisition, bankruptcy, `Decimal` profit/loss.
- `science_research_tech/technologies.py` — **H.** 14 simulatable technology domains with maturity, `Decimal` market value, linked patents, and jobs.
- `science_research_tech/ip_patents.py` — **I.** Fictional patents, trademarks, copyrights, scientific works, licensing/tech transfer, `Decimal` royalties, competitions, achievement archive.
- `science_research_tech/economy_bridge.py` — **J.** Research-to-product commercialization, researcher hiring, corporate investment, commissioned orders, service purchases, university/publisher revenue, book/tech valuation, jobs created.
- `science_research_tech/world.py` — Unified `ScienceWorld` state container and persistence layer.
- `science_research_tech/demo.py` — **K.** End-to-end fictional research-to-market cycle.
- `science_research_tech/cli.py` — **K.** Keyboard-first NVDA-friendly bilingual CLI.
- `tests/test_science_research_tech.py` — Unit tests covering all sections, `Decimal` math, delta JSON, accessibility, and `is_blind=False`.

## Running Demo, CLI & Tests
```bash
python3 -m unittest discover -s tests -v
python3 -m science_research_tech.demo
python3 -m science_research_tech.cli en
python3 -m science_research_tech.cli fa
```
