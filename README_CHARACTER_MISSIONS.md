# Life in Paradise — Character Creator & Mission Generator

Two pure-Python, zero-dependency, accessible (`fa` / `en`, `aria-live` ready, `schema_version = 1`) packages built for `omidbadv/life-in-paradise`.

## Contents

- `character_creator/` — Accessible character creation flow, point-buy validation (9 skills), bilingual catalogs compatible with `country_map/`, `jobs_sim/`, and `driving_sim/`, presets, deterministic randomization, screen-reader summaries (`describe_character`), and JSON save/load.
- `mission_gen/` — Deterministic, seedable procedural mission generator covering all 8 categories (`delivery`, `transit_shift`, `emergency`, `career_task`, `exploration`, `driving_challenge`, `social_help`, `weather_response`), multi-step objectives, branching bonuses, deadlines/failure rules, daily mission boards, chained story arcs, `sound_gen/` event keys, and JSON save/load.
- `tests/test_character_creator.py` & `tests/test_mission_gen.py` — Pytest-compatible unit tests.

## Quick Integration Example

```python
from character_creator import CharacterBuilder, describe_character, save_character
from mission_gen import MissionGenerator, MissionTracker, context_from_character

# 1. Create an accessible character
char = (
    CharacterBuilder(lang="fa")
    .apply_preset("city_courier", name="آرش")
    .build()
)
print(describe_character(char, lang="fa"))
save_character(char, "saves/arash.json")

# 2. Connect to live game modules (dicts or module objects)
ctx = context_from_character(
    character=char,
    weather_state={"time_of_day": "evening", "condition": "rain", "alert_active": True},
    day_index=1,
)

# 3. Generate a daily board & track a mission
gen = MissionGenerator(seed=2026)
board = gen.generate_daily_board(ctx, count=5)
tracker = MissionTracker(lang="fa")
announcement = tracker.accept(board.missions[0])
print(announcement.politeness, announcement.sound_key, announcement.text)
```

## Running Tests

With `pytest`:

```bash
pytest -v tests/test_character_creator.py tests/test_mission_gen.py
```

Without `pytest` (pure Python fallback):

```bash
python3 - << 'EOF'
import importlib, inspect
for mod_name in ("tests.test_character_creator", "tests.test_mission_gen"):
    mod = importlib.import_module(mod_name)
    for name, fn in inspect.getmembers(mod, inspect.isfunction):
        if name.startswith("test_"):
            fn()
            print(f"PASS {mod_name}.{name}")
EOF
```

## Git Commands (Manual Push)

Copy `character_creator/`, `mission_gen/`, `tests/`, and `README_CHARACTER_MISSIONS.md` into your local clone of `omidbadv/life-in-paradise`, then run:

```bash
git checkout -b feat/character-creator-mission-gen
git add character_creator/ mission_gen/ tests/test_character_creator.py tests/test_mission_gen.py README_CHARACTER_MISSIONS.md
git commit -m "feat: add accessible character_creator and mission_gen packages"
git push -u origin feat/character-creator-mission-gen
```
