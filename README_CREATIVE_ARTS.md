# Creative Arts Package (`creative_arts/`)

Modular, pure-Python, screen-reader-accessible (`fa`/`en`) creative and artistic life-skills system for `omidbadv/life-in-paradise` (`schema_version = 1`, zero external dependencies, deterministic RNG seeding, `aria-live` announcements).

## Modules

- `creative_arts/accessibility.py` — `SCHEMA_VERSION`, `LiveAnnouncement`, `AnnouncementBuffer`, `format_aria_live`, `QualityTier`, `SkillProgress`.
- `creative_arts/cooking.py` — Persian & international recipes, ingredients, tools, timing/temperature control, spoilage, eating/selling, catering.
- `creative_arts/design.py` — Graphic design, painting, sketching, architecture, interior design, pottery/sculpture, photography, fashion/craft, commissions, exhibitions, accessible artwork descriptions.
- `creative_arts/music.py` — Piano, guitar, violin, tar, setar, santoor, drums, flute, vocals, practice accuracy, compositions, concerts/busking, `NOTE_FREQUENCIES_HZ` & `sound_gen/` event keys.
- `creative_arts/acting.py` — Auditions, rehearsal/line memorization, theater/TV/film shoots, critics ratings, awards, fame, fanbase, agent contract tiers.
- `creative_arts/other_arts.py` — Writing/poetry, filmmaking/directing, choreography/dance, calligraphy & handicrafts.
- `creative_arts/engine.py` — Unified `CreativeArtsManager` integrating stats, optional hooks (`character_creator/`, `weather_time/`, `country_map/`, `jobs_sim/`, `sound_gen/`), and JSON save/load.

## Quick Integration Example

```python
from creative_arts import CreativeArtsManager, DesignDiscipline, ExternalHooks, Instrument

hooks = ExternalHooks(
    on_sound_event=lambda key, payload: print("SOUND:", key, payload),
    on_income=lambda amount, source: print("INCOME:", amount, source),
)
mgr = CreativeArtsManager(seed=2026, language="fa", hooks=hooks)

mgr.cook_and_update("ghormeh_sabzi")
mgr.create_artwork("پوستر پارادایس", "Paradise Poster", DesignDiscipline.GRAPHIC_DESIGN)
mgr.music.practice(Instrument.TAR, scale="persian_shur")
mgr.perform_music(Instrument.TAR, venue_type="concert")

for event in mgr.drain_announcements("fa"):
    print(event["aria_live"], event["dir"], event["text"])

mgr.save_json("creative_arts_save.json")
restored = CreativeArtsManager.load_json("creative_arts_save.json", hooks=hooks)
```

## Running Tests

```bash
python -m unittest tests/test_creative_arts.py -v
# or with pytest:
pytest tests/test_creative_arts.py -v
```

## Windows `cmd` — Extract, Commit & Push (Without Overwriting Root `README.md`)

```cmd
cd /d C:\path\to\life-in-paradise
tar -xf life_in_paradise_creative_arts.zip
git status
git add creative_arts tests\test_creative_arts.py README_CREATIVE_ARTS.md
git commit -m "Add accessible bilingual creative_arts package and tests"
git push origin main
```
