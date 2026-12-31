# Creative Festivals & Final Integration (`creative_festivals_integration`)

Creative Civilization Master Mission — **Package 06** for `omidbadv/life-in-paradise` (branch `feat/creative-festivals-integration`).

Pure Python standard library implementation (`zero` heavy external dependencies) using strict `Decimal` arithmetic for all financial flows, bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`) NVDA-compatible text-first CLI with `aria-live` (`polite`/`assertive`), `schema_version = 1` persistence with `v0 -> v1` migration and delta JSON round-trips, and clean typed adapter bridges linking Creative Packages 01–05.

## Sections Covered (A–K)

- **A (`events.py`)**: 15 canonical city event types (`music_festival`, `film_festival`, `theatre_festival`, `visual_arts_festival`, `book_fair`, `handicrafts_expo`, `creative_tech_expo`, `food_festival`, `fashion_expo`, `art_competition`, `local_cultural_festival`, `photography_expo`, `legal_street_art`, `seasonal_festival`, `occasion_event`).
- **B (`festival_manager.py`)**: Full festival lifecycle — organizer, host city, venue, dates, `Decimal` budget, sponsors, artist booking & contracts, hall reservations, capacity checks, ticket sales, performance schedules, marketing, audience management, expenses/revenue, and final reports.
- **C (`event_economy.py`)**: Ticket, sponsorship, booth, product sales, and ad-contract revenues; venue rent, staff, production, marketing, and artist fee costs; `Decimal` P&L & ROI; computed spillover impacts on hotels, restaurants, transit, and neighborhood economy.
- **D (`npc_ai.py`)**: Artists and audiences (`is_blind=False` sighted by default), independent goals, taste profiles, autonomous event selection & ticket buying, attendance, social interactions, reviews/ratings, fame growth, art group formation, and offline cultural activity ticks.
- **E (`media_pr.py`)**: Radio promos, concert/film/theatre/expo previews, fictional commercial ads, artist interviews, reviews, festival news, event archive, and 0–100 media reputation score.
- **F (`cultural_tourism.py`)**: Cultural tourism routes (museum, music, art, festival travel), `Decimal` ticket + lodging + guide + transit bundles, and cross-country event connectivity.
- **G (`cli.py`)**: Keyboard-first, text-first bilingual CLI compatible with NVDA / system screen readers (`dir="rtl"`/`"ltr"`, `aria-live="polite"`/`"assertive"`), voice-ready event search, ticket booking, gallery/museum/cinema/theatre audio guides, independent music vs. speech volume controls, and new event alerts. Zero dependency on posters or images; no forced custom TTS engine.
- **H (`ecosystem_bridge.py`)**: All 12 cross-system integration links verified live.
- **I (`persistence.py`)**: `schema_version = 1`, backward-compatible `v0 -> v1` migration, snapshot save/load, and delta JSON round-trip.
- **J (`acceptance_scenario.py`, `benchmarks.py`, `tests/test_creative_festivals.py`)**: End-to-end interconnected acceptance scenario, `perf_counter` CPU ms & `tracemalloc` peak KB benchmarks, and unittest suite.
- **K (`metrics.py`, `FINAL_CREATIVE_METRICS_REPORT.md`)**: Live extracted metrics and final report generator.

## Quick Start

```cmd
cd /d C:\Users\ECC\life-in-paradise
python -m unittest discover -s tests -v
```

Note: This package intentionally omits a root `README.md` so it can be merged cleanly alongside the existing repository `README.md`.
