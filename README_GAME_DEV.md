# Game Development & Digital Entertainment (`game_dev_digital_entertainment/`)

Package 04 for `omidbadv/life-in-paradise` — pure Python stdlib simulation with `Decimal` financial precision, `schema_version = 1`, delta JSON save/load, bilingual Persian (`fa`) / English (`en`) support (`dir="rtl"` / `"ltr"`, `aria-live`), NVDA-friendly keyboard-first CLI, and sighted-by-default characters (`is_blind=False`).

All studios, games, publishers, esports teams, arenas, sponsors, and streaming platforms in this package are strictly fictional / in-world.

## Modules (Sections A–H)
- `core.py` — `Decimal` helpers (`D`, `d_to_str`, `d_from_str`), `schema_version = 1`, delta JSON diff/apply/save/load, `Character(is_blind=False)`, and bilingual `AriaAnnouncement` (`fa`/`en`, `dir`, `aria-live`).
- `adapters.py` — Clean adapter records for `cultural_infrastructure/`, `music_industry/` (game composers), and `film_theatre_media/` (media links).
- **A.** `studios.py` — `GameStudio`, 6 specialist teams, hiring, payroll, branch offices, studio history, and `Decimal` P&L.
- **B.** `careers.py` — 13 industry career roles with specializations, `Decimal` income, duties, and promotion ladders.
- **C.** `production.py` — Full 17-stage production lifecycle from concept/idea through QA, bug fixing, launch, feedback, patch, and DLC.
- **D.** `store.py` — In-world `DigitalGameStore`, `Decimal` pricing, discounts, purchases, game subscription pass, NPC ratings/reviews, revenue share, and competitive market rankings.
- **E.** `entertainment.py` — 7 entertainment categories, `GamingClub`, friendly NPC matches, competitions/events, rankings, and fictional awards.
- **F.** `esports.py` — `EsportsLeague`, `EsportsTeam`, `ProPlayer(is_blind=False)`, coach/manager, arena, sponsors, player contracts, prize pools, media headlines, and team revenue.
- **G.** `online_media.py` — `StreamingPlatform`, `CreatorProfile`, audio channels, live streams, followers, ad + subscription revenue (`Decimal`), analytics, brand contracts, reputation, and gaming media links.
- **H.** `demo.py`, `cli.py`, `tests/test_game_dev.py` — End-to-end sample studio demo, keyboard-first bilingual CLI, and unit tests.

## Running Demo, CLI & Tests
```bash
# Run unit tests (from package directory)
cd game_dev_digital_entertainment
python3 -m unittest discover -s tests -v

# Run end-to-end demo (from repo root)
python3 -m game_dev_digital_entertainment.demo

# Run interactive keyboard-first bilingual CLI
python3 -m game_dev_digital_entertainment.cli
python3 -m game_dev_digital_entertainment.cli --fa
```

## Note on Root README
This archive intentionally contains **no root `README.md`**; documentation is provided here in `README_GAME_DEV.md`.
