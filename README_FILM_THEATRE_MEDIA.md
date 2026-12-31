# Creative Civilization Master Mission — Package 03: `film_theatre_media/`

Film, Theatre, Television & Audio Media Industry simulation package for `omidbadv/life-in-paradise` (pure Python standard library, `Decimal` financial precision, `schema_version = 1`, delta JSON save/load, bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` support, NVDA-friendly keyboard-first CLI, sighted-by-default characters `is_blind=False`).

All films, plays, TV shows, radio shows, podcasts, and audiobooks in this package are strictly fictional / in-world.

## Modules (Sections A–G)
- `film_theatre_media/core.py` — `Decimal` helpers (`money`), `compute_delta`/`apply_delta` JSON persistence, bilingual `fa`/`en` translations, RTL/LTR direction, `AccessibilityEmitter` (`aria-live="polite"|"assertive"`), `CharacterProfile` (`is_blind=False`).
- `film_theatre_media/film_industry.py` (**A**) — Film companies, movie studios, crew roles, artistic contracts (`Decimal`), fictional works, copyright/ownership registry.
- `film_theatre_media/film_production.py` (**B**) — All 8 film genres (`drama`, `comedy`, `adventure`, `mystery`, `fictional_documentary`, `family`, `sci_fi`, `historical`), studio booking, expenses (`Decimal`), quality evaluation, marketing, premiere prep, distribution rights sale, box office & net revenue (`Decimal`), crew fame updates.
- `film_theatre_media/cinemas.py` (**C**) — Independent & multiplex cinemas, screening halls, showtimes, ticket sales (`Decimal`), **100% non-visual accessible seat reservation** (row/number labels + `center`/`aisle`/`accessible` tags), double-booking guard, concessions (`Decimal`), weekly schedule, screening archive, audience survey, revenue summary.
- `film_theatre_media/theatre.py` (**D**) — Theatre troupes, performance halls, plays, puppet shows, opera, comedy/satire, rehearsals, set/costume design, live shows, critic reviews, festivals & awards.
- `film_theatre_media/television.py` (**E**) — Fictional TV networks (`local`, `entertainment`, `educational`, `cultural`, `sports`, `news`), studios, staff, broadcast schedule, live/game/talk/series shows, ad revenue & production contracts (`Decimal`).
- `film_theatre_media/radio_podcasts.py` (**F**) — Radio networks, morning/night/cultural/music/talk/radio drama, podcasts, audiobooks, episodes, listener stats, ad + subscription revenue (`Decimal`), PR #31 `radio_music_studio` compatibility hook (`RadioMusicStudioCompat`).
- `film_theatre_media/demo.py` & `film_theatre_media/cli.py` (**G**) — End-to-end acceptance demo and bilingual NVDA-friendly keyboard-first CLI.
- `tests/test_film_theatre_media.py` — Full `unittest` verification suite.

## Running Tests & CLI
```cmd
python -m unittest discover -s tests -v
python -m film_theatre_media.cli --demo --lang en
python -m film_theatre_media.cli --demo --lang fa
python -m film_theatre_media.cli --lang en
```
