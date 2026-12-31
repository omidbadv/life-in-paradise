# `sports_leagues_pro` — Package 02 (Teams, Leagues & Professional Championships)

Part of the **Global Sports Master Mission** for `omidbadv/life-in-paradise`.
All clubs, leagues, cups, players, coaches, referees, and governing boards in this package are **strictly fictional / in-world**.

## Key Features & Constraints
- **Pure Python stdlib** (zero external dependencies)
- **`Decimal` financial precision** for budgets, revenues, expenses, salaries, transfer fees, fan memberships, ticket sales, and merchandise sales
- **`schema_version = 1`** with recursive delta JSON diff/apply (`compute_delta` / `apply_delta` / `save_json` / `load_json`)
- **Clean adapter hooks** for `sports_infrastructure/` (`StadiumVenueAdapter` / `DefaultStadiumVenueAdapter`) and `sports_integration_qa` (`IntegrationQAEventHook`)
- **Bilingual Persian (`fa`, `dir="rtl"`) & English (`en`, `dir="ltr"`)** with `aria-live` (`polite`/`assertive`) screen-reader-friendly text streams compatible with NVDA / system screen readers (no forced custom TTS engine)
- **Sighted by default** (`is_blind=False`) across players, coaches/staff, and referees

## Module Layout
- `sports_leagues_pro/core.py` — `Decimal` helpers, `SCHEMA_VERSION = 1`, delta JSON save/load, bilingual `fa`/`en` + `dir`/`aria-live` helpers, adapter hooks
- `sports_leagues_pro/sports_types.py` — **Section A**: 11 team sports (`football`, `futsal`, `basketball`, `volleyball`, `handball`, `rugby`, `baseball`, `hockey`, `cricket`, `american_football`, `water_polo`) + extensible `SportRegistry` and scoring bounds
- `sports_leagues_pro/clubs.py` — **Section B**: `Club`, `StaffMember` (CEO, sporting director, head/assistant coaches, technical staff), `Decimal` ledger, roster, history, fan base, reputation
- `sports_leagues_pro/leagues.py` — **Section C**: All 9 competition tiers (`pro_league`, `second_division`, `regional_league`, `youth_league`, `womens_league`, `knockout_tournament`, `domestic_cup`, `super_cup`, `international_championship`), round-robin/knockout scheduler, standings, tiebreakers, promotion/relegation, past season archive
- `sports_leagues_pro/match_engine.py` — **Section D**: Deterministic seeded simulation factoring team strength, player skill, fitness, home advantage, weather/fatigue, strict scoring bounds, per-player ratings, bilingual `aria-live` commentary
- `sports_leagues_pro/players.py` — **Section E**: `Player`, `PlayerContract`, `CareerRecord`, `TransferBid`, `TransferMarket` (bidding wars), growth/decline/aging, retirement
- `sports_leagues_pro/officiating.py` — **Section F**: `Referee`, `SportRulebook`, `IncidentReview`, `ResultProtest`, `OfficialMatchReport`, `OrganizingBoard`
- `sports_leagues_pro/fans.py` — **Section G**: `FanEcosystem` (memberships, ticket & merch `Decimal` sales, away-match fan travel, rivalry index, multi-city reputation, bilingual cheer descriptors)
- `sports_leagues_pro/demo.py` — **Section H**: Complete deterministic fictional acceptance season
- `sports_leagues_pro/cli.py` — **Section H**: Keyboard-first, text-first CLI (`en`/`fa`)
- `tests/test_sports_leagues_pro.py` — Comprehensive `unittest` suite

## Running Tests & Demo
```bash
python3 -m unittest discover -s tests -v
python3 -m sports_leagues_pro.cli --locale en demo-season
python3 -m sports_leagues_pro.cli --locale fa demo-season
```
