# Creative Civilization Master Mission — Package 01: `cultural_infrastructure/`

Cultural Infrastructure & Art Centers module for `omidbadv/life-in-paradise`.

- **Pure Python stdlib** (zero external dependencies)
- **Exact `Decimal` accounting** for budgets, grants, salaries, ticket prices, revenue, expenses, maintenance, and neighborhood economic impact
- **`schema_version = 1`** with `to_dict` / `from_dict` and recursive delta diff/apply (`compute_delta` / `apply_delta`)
- **Bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`)** with `aria-live` (`polite` / `assertive`) screen-reader output
- **Ambient audio cue metadata** ready for `audio_sfx_engine` (no forced custom TTS)
- **Sighted by default** (`is_blind=False`) for all characters (NPC artists and venue staff)
- **Strictly fictional / in-world** institutions, venues, artistic works, and artists

## Sections A–F

- **A (`cultural_infrastructure/institutions.py`)**: Cultural institutions (including Farhangsara / فرهنگسرا), `Decimal` budgets & grants, development plans, performance reports, and city cultural calendar.
- **B (`cultural_infrastructure/venues.py`)**: All 20 cultural venue types with capacity, operating hours, staff, amenities, `Decimal` service pricing, events, and ambient audio cue metadata.
- **C (`cultural_infrastructure/operations.py`)**: Venue manager, hiring, shifts, `Decimal` revenue/expense ledger & payroll, equipment inventory, hall booking with conflict detection, ticketing with strict capacity enforcement, complaints, visitor satisfaction surveys, and maintenance tickets.
- **D (`cultural_infrastructure/artists.py`)**: NPC artists (`is_blind=False`), disciplines, skill, XP, fame, `Decimal` income, interests, relationships, collaborations, rivalries, work schedules, and career progression.
- **E (`cultural_infrastructure/neighborhood_culture.py`)**: Neighborhood cultural identity, popular activities, flagship centers, local events, cultural groups, legal non-destructive street art, attractiveness score, and `Decimal` local economic impact.
- **F (`cultural_infrastructure/sample_district.py`, `cultural_infrastructure/cli.py`, `tests/test_cultural_infra.py`)**: Complete fictional *Amber Lantern Cultural Quarter* district, keyboard-first NVDA-friendly bilingual CLI, and unit tests.

## Quick Start

```cmd
python3 -m unittest discover -s tests -v
python3 -m cultural_infrastructure.cli --demo
python3 -m cultural_infrastructure.cli --fa
```
