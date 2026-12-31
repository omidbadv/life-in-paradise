# Global Sports Master Mission — Package 04: `sports_individual_outdoor/`

Individual Sports, Adventure & Outdoor Activities simulation package for `omidbadv/life-in-paradise`.

## Key Design Rules
- **Pure Python stdlib** (zero heavy external dependencies).
- **`Decimal` arithmetic** for all fees, rentals, stabling/upkeep, maintenance, tickets, sponsorships, prizes, and tourism bundles.
- **`schema_version = 1`** with recursive delta JSON save/load (`to_dict`, `from_dict`, `save_delta_from`, `load_from_delta`).
- **Safe fictional game-world rules** for sport target scoring (`target_shooting`), recreational reef diving (`recreational_diving`), recreational color-tag paintball (`paintball`), and motorsports — zero real-world weapon or dangerous instruction.
- **Accessible & Bilingual**: Persian (`fa`) / English (`en`), `dir="rtl"` / `dir="ltr"`, `aria-live="polite"` / `aria-live="assertive"`, keyboard-first text-first CLI compatible with NVDA / system screen readers (no custom TTS engine).
- **Sighted by default**: `CharacterProfile.is_blind = False`.

## Sections Included (A–H)
- **A. `individual_sports.py`** — 16 disciplines (tennis, badminton, table tennis, competitive chess, athletics, swimming, gymnastics, cycling, skating, sport boxing, sport wrestling, judo, karate, taekwondo, safe in-game optical target sport, sport climbing).
- **B. `water_sports.py`** — Recreational & competitive swimming, water polo, rowing, kayaking, sailing, surfing, recreational reef diving, water skiing, paddling, boating races, instruction, coastal centers, specialist coaches, `Decimal` rentals.
- **C. `mountain_nature.py`** — Mountaineering, hiking, forest trails, camping, group ecotourism, skiing, snowboarding, mountain biking, rock climbing, adventure trails, nature centers, guides, `Decimal` rentals, seasonal events.
- **D. `equestrian.py`** — Centers, stables, independent horses (traits/stamina/age), ownership, rental, instructors, beginner/advanced classes, daily training, riding trails, competitions, horse care services, riding gear, `Decimal` upkeep, tourism linkage.
- **E. `motorsports.py`** — Race tracks, car racing, motorcycle racing, karting, endurance racing, pro cycling races, teams, NPC drivers, technical crew, `Decimal` sponsor contracts, ticket sales, lap/track records, championship points table, vehicle maintenance, seasonal races.
- **F. `recreation.py`** — Bowling, billiards, darts, mini-golf, safe recreational color-tag paintball, adventure park, game rooms, entertainment clubs, friendly matches, group outings, `Decimal` rentals, family activities.
- **G. `environment_ops.py`** — Weather linkage (`storm`/`snow`/`wind`/`clear`/`heat`), operating hours, venue capacity, temporary weather-triggered closures (`aria-live="assertive"`), bookings, pricing, equipment maintenance schedules, safe participation limits.
- **H. `demo.py`, `cli.py`, `tests/test_sports_individual_outdoor.py`** — 6-activity full-lifecycle acceptance demo, bilingual CLI, and comprehensive `unittest` suite.

## Adapter Hooks (`adapters.py`)
Protocols and default in-memory implementations connecting to:
- `sports_infrastructure/` (`InfrastructureAdapter`)
- `sports_athlete_dev/` (`AthleteDevAdapter`)
- Weather / Time (`WeatherTimeAdapter`)
- Cultural Tourism (`TourismAdapter`)

## Quick Verification
```cmd
python -m unittest discover -s tests -v
python -m sports_individual_outdoor.demo
python -m sports_individual_outdoor.cli --lang fa list-individual
```
