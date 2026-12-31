# Package F: `npc_ai_engine/` (Chapter 13, Sections 38–40)

Advanced Utility AI, Group Collaboration & 3-Tier LOD Optimization for **`omidbadv/life-in-paradise`**.

- Pure Python standard library, zero external dependencies
- `schema_version = 1` with deterministic delta JSON save/load
- Bilingual `fa` / `en` localization with `dir="rtl"` / `dir="ltr"` and `aria-live` HTML helpers
- Text-first, NVDA-friendly CLI (`python3 -m npc_ai_engine.cli`)
- Characters are **sighted by default** (`is_blind=False`, no auto-blindness)

## Modules

1. **`npc_ai_engine/models.py`**: Core dataclasses (`NPCState`, `PersonalityTraits`, `NeedsState`, `WorldContext`, `Goal`, `MemoryEntry`, `Relationship`), `SCHEMA_VERSION = 1`, and deterministic delta JSON serialization (`compute_delta`, `apply_delta_json`, `DeltaSaveManager`, `save_state_json`, `load_state_json`).
2. **`npc_ai_engine/utility_ai.py`** (Section 38): `UtilityAIEngine` combining needs urgency, personality traits (`extraversion`, `conscientiousness`, `risk`, `ambition`, `trust`), economic/urban/relationship context, short/long-term goals, recency-weighted memory modifiers, multi-step `BehaviorTree` (`SequenceNode`, `SelectorNode`, `FallbackNode`), plan failure + fallback recovery, and `AntiContradictionGuard`.
3. **`npc_ai_engine/group_coop.py`** (Section 39): `GroupManager`, `WorkTeam`, skill-aware `divide_tasks`, weighted `group_decide`, commercial/social `Partnership`, `detect_conflicts`, `negotiate` (agreement / failed cooperation), and goal-based group progression.
4. **`npc_ai_engine/lod_scheduler.py`** (Section 40): 3-tier distance `LODScheduler` (`FULL`, `SUMMARY`, `COHORT`), `DecisionCache`, deterministic staggered throttling, `perf_counter` + `tracemalloc` benchmark reporting (`LODPerformanceReport`), and deterministic save/load consistency.
5. **`npc_ai_engine/i18n.py`**: Bilingual `fa`/`en` dictionary, `get_dir()`, `format_aria_live()`, and `build_accessible_html_document()`.
6. **`npc_ai_engine/cli.py`**: Accessible text-first CLI supporting `demo`, `benchmark`, and `html` commands.

## Usage

```cmd
python -m unittest discover -s tests -v
python -m npc_ai_engine.cli --lang en demo
python -m npc_ai_engine.cli --lang fa demo
python -m npc_ai_engine.cli --lang en benchmark --count 1200 --ticks 10
python -m npc_ai_engine.cli --lang fa html --out lod_report_fa.html --count 1200 --ticks 10
```
