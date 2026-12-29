# `npc_gen/` — Bilingual Accessible NPC Generator & Autonomous AI

Pure-Python, zero-dependency, screen-reader-ready (`aria-live`, Persian `fa` & English `en`) NPC generation, dialogue, autonomous utility AI, and population persistence (`schema_version = 1`) for `omidbadv/life-in-paradise`.

## Package Structure

- `npc_gen/profiles.py`: `NPCProfile`, `LocationRef`, `Needs`, `ScheduleSlot`, `RelationshipState`, `ActivityLogEntry`, `SCHEMA_VERSION = 1`, JSON serialization & validation.
- `npc_gen/generator.py`: `NPCGenerator` (deterministic seedable generator), `LOCATIONS_CATALOG` (compatible with `country_map/`), `JOBS_CATALOG` (compatible with `jobs_sim/`), vehicle preference weights (compatible with `driving_sim/`).
- `npc_gen/dialogue.py`: `DialogueEngine` & `DialogueResponse` (bilingual `fa`/`en` replies, player tone/trust/mood/time/weather reactions, `aria-live` priority, `sound_gen/` event keys).
- `npc_gen/ai.py`: `NPCDecisionEngine`, `WeatherState`, `Decision` (utility-based autonomous decisions, severe weather interruption, emergency worker response, step-by-step `tick()`, bilingual decision logs).
- `npc_gen/manager.py`: `PopulationManager` (bulk city/province spawning, location/job/availability queries, world tick loop, player-NPC interaction helper, JSON save/load).
- `tests/test_npc_gen.py`: pytest-compatible unit test suite with built-in standalone Python runner.

## Quick Start

```python
from npc_gen import PopulationManager, WeatherState

pop = PopulationManager(seed=42, current_hour=9.0)
npcs = pop.spawn_city_population("tehran", "tehran_city", count=5)

# Talk to an NPC (screen-reader-ready bilingual output)
reply = pop.interact(
    player_id="player",
    npc_id=npcs[0].npc_id,
    intent="greeting",
    tone="friendly",
    lang="fa",
)
print(reply.text, reply.aria_live, reply.sound_event)

# Advance simulation tick under severe weather
storm = WeatherState(condition="flood", temperature_c=14.0, severity=3, alert_level="emergency")
events = pop.tick(hours=1.0, weather_state=storm, lang="fa")
for ev in events:
    print(ev["aria_live"], ev["sound_event"], ev["message"])

# Persist state (schema_version = 1)
pop.save_json("saves/npcs.json")
restored = PopulationManager.load_json("saves/npcs.json")
```

## Integration Notes

- **`country_map/`**: `LocationRef` matches `province_id` / `city_id` / `district_id` plus bilingual display names.
- **`jobs_sim/`**: `job_id`, `work_shift`, `skills`, and `finances["daily_wage"]` align with shift/income loops.
- **`driving_sim/`**: `preferred_vehicle` uses `"none" | "bicycle" | "motorcycle" | "car"`.
- **`sound_gen/`**: `DialogueResponse.sound_event` and AI tick `sound_event` return symbolic event keys (e.g., `ui_dialogue_greet`, `alert_weather_warning`, `alert_emergency_help`, `npc_trust_up`, `npc_trust_down`).

## Running Tests

```bash
pytest tests/test_npc_gen.py
# or without pytest:
python3 tests/test_npc_gen.py
```

## Git Commands (Run Locally in Your Repo)

```bash
unzip life_in_paradise_npc_system.zip -d .
git add npc_gen tests/test_npc_gen.py README_NPC_GEN.md
git commit -m "feat(npc_gen): add bilingual accessible NPC generator and autonomous AI"
git push origin main
```
