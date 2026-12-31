# Package 02: `music_industry/` — Music Industry, Recording Studios & Live Performance

Built for `omidbadv/life-in-paradise` (branch `feat/music-industry`) using pure Python stdlib, `Decimal` financial arithmetic, `schema_version = 1`, delta JSON save/load, and bilingual Persian (`fa`, `dir="rtl"`) / English (`en`, `dir="ltr"`) NVDA-friendly accessibility metadata.

> **Original / Fictional Content Only:** All tracks, albums, record labels, and copyright/ownership records in this package are strictly fictional / original / licensed (`license_status="original_fictional"`). Zero unauthorized copyrighted works are included.

## Defaults & Accessibility
- Characters and NPCs are **sighted by default** (`is_blind=False`).
- Keyboard-first, text-first CLI compatible with NVDA / system screen readers (no forced custom TTS engine).
- `aria-live` (`polite` / `assertive`) announcement metadata with `dir="rtl"` (`fa`) and `dir="ltr"` (`en`).
- Independent music (`0..100`) and speech (`0..100`) volume levels plus automatic ducking guard on critical/assertive announcements.

## Sections A–H Module Map
- **A. `music_industry/careers.py`** — 14 music career roles (musician, vocalist, composer, arranger, conductor, music producer, recording engineer, sound engineer, artist manager, studio manager, music teacher, music critic, concert promoter, band manager) with skills, training paths, `Decimal` income, tools, workplace, and 5-rank progression.
- **B. `music_industry/education.py`** — Music school with 8 class types (instrument, vocal, composition, arrangement, electronic music, music theory, rhythm training, ensemble), `Decimal` tuition, daily practice, skill exam, and completion certificates.
- **C. `music_industry/instruments_bands.py`** — All 17 instrument types (piano, guitar, violin, cello, tar, setar, santur, kamancheh, tonbak, daf, ney, flute, clarinet, saxophone, trumpet, drums, electronic instruments) with buy/own/rent/return/repair/train/use lifecycle (`Decimal`), plus all 5 ensemble types (orchestra, folk/local band, pop band, classical ensemble, jazz band).
- **D. `music_industry/studio_production.py`** — Studio rooms (recording, rehearsal, mixing, mastering), equipment, booking (`Decimal`), fictional record labels, stage names, recording contracts, fictional tracks & albums, crew fees, production costs, streaming/sales royalties (`Decimal`), and ownership records.
- **E. `music_industry/live_performance.py`** — Band rehearsal, licensed/fictional setlist selection, venue booking, ticket sales (`Decimal`), promotion & crew budgets, live show execution, quality score, audience mood, fame updates, city tours, intercity tours, and music festivals.
- **F. `music_industry/daily_music.py`** — Cultural center ambient hook, `radio_music_studio` show hook, home practice, school attendance, group jam, ticket buying, concert attendance/interaction, and NPC musical taste variation.
- **G. `music_industry/audio_adapter.py`** — Original/licensed track metadata registry (`WAV`/`MP3`/`OGG`/`FLAC`), ambient cue profiles (studio, rehearsal, live, hall acoustics, audience), independent music/speech volumes, and ducking/priority guard.
- **H. `music_industry/demo.py`, `music_industry/cli.py`, `tests/test_music_industry.py`** — End-to-end runnable player lifecycle demo, bilingual NVDA-friendly CLI, and unittest suite.

## Quick Commands
```cmd
python -m unittest discover -s tests -v
python -m music_industry.demo
python -m music_industry.cli
```
