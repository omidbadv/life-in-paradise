"""Pytest-compatible unit tests for mission_gen package."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from character_creator import CharacterBuilder
from mission_gen import (
    SCHEMA_VERSION,
    MissionCategory,
    MissionGenerator,
    MissionStatus,
    MissionTracker,
    WorldContext,
    context_from_character,
    format_mission_briefing,
    load_daily_board,
    load_mission,
    load_story_arc,
    load_tracker,
    save_daily_board,
    save_mission,
    save_story_arc,
    save_tracker,
)


def _sample_context(weather: str = "clear", alert: bool = False) -> WorldContext:
    char = CharacterBuilder(lang="fa").apply_preset("city_courier", name="آرش").build()
    return context_from_character(
        character=char,
        weather_state={
            "time_of_day": "evening",
            "condition": weather,
            "alert_active": alert,
        },
        day_index=3,
    )


def test_generate_all_eight_categories() -> None:
    ctx = _sample_context(weather="rain", alert=True)
    gen = MissionGenerator(seed=777)

    for cat in MissionCategory:
        mission = gen.generate_mission(ctx, category=cat)
        assert mission.schema_version == SCHEMA_VERSION == 1
        assert mission.category == cat
        assert mission.title("fa") and mission.title("en")
        assert mission.briefing("fa") and mission.briefing("en")
        assert len(mission.objectives) >= 2
        assert "start" in mission.sound_keys and "complete" in mission.sound_keys
        brief_fa = format_mission_briefing(mission, lang="fa")
        brief_en = format_mission_briefing(mission, lang="en")
        assert mission.title_fa in brief_fa
        assert mission.title_en in brief_en


def test_deterministic_seed_reproducibility() -> None:
    ctx = _sample_context()
    m1 = MissionGenerator(seed=42).generate_mission(ctx, category=MissionCategory.DELIVERY, seed=99)
    m2 = MissionGenerator(seed=999).generate_mission(ctx, category=MissionCategory.DELIVERY, seed=99)
    assert m1.to_dict() == m2.to_dict()

    b1 = MissionGenerator(seed=555).generate_daily_board(ctx, count=5, seed=123)
    b2 = MissionGenerator(seed=111).generate_daily_board(ctx, count=5, seed=123)
    assert b1.to_dict() == b2.to_dict()


def test_weather_alert_prioritization_and_scaling() -> None:
    clear_ctx = _sample_context(weather="clear", alert=False)
    storm_ctx = _sample_context(weather="storm", alert=True)

    m_clear = MissionGenerator(seed=1).generate_mission(clear_ctx, category=MissionCategory.DELIVERY, seed=10)
    m_storm = MissionGenerator(seed=1).generate_mission(storm_ctx, category=MissionCategory.DELIVERY, seed=10)

    assert m_storm.rewards.xp > m_clear.rewards.xp
    assert m_storm.rewards.money > m_clear.rewards.money
    assert m_storm.time_limit_minutes >= m_clear.time_limit_minutes

    board = MissionGenerator(seed=1).generate_daily_board(storm_ctx, count=5, seed=88)
    assert board.missions[0].category == MissionCategory.WEATHER_RESPONSE


def test_story_arc_chaining() -> None:
    ctx = _sample_context()
    arc = MissionGenerator(seed=321).generate_story_arc(ctx, arc_index=0, seed=444)
    assert len(arc.missions) == 4
    for i in range(len(arc.missions) - 1):
        assert arc.missions[i].next_mission_id == arc.missions[i + 1].mission_id
        assert arc.missions[i].arc_id == arc.arc_id
        assert arc.missions[i].arc_step == i + 1
    assert arc.missions[-1].next_mission_id is None


def test_tracker_completion_and_branch_bonuses() -> None:
    ctx = _sample_context()
    mission = MissionGenerator(seed=10).generate_mission(ctx, category=MissionCategory.DELIVERY, seed=202)
    tracker = MissionTracker(lang="fa")
    start_ann = tracker.accept(mission)
    assert start_ann.politeness == "assertive"
    assert mission.status == MissionStatus.ACTIVE

    # Complete optional objective first so all_optional bonus triggers
    for obj in mission.objectives:
        if obj.optional:
            tracker.advance_objective(mission.mission_id, obj.objective_id, amount=obj.target_count)

    # Complete required objectives quickly with zero mistakes
    for obj in mission.objectives:
        if not obj.optional:
            tracker.advance_objective(mission.mission_id, obj.objective_id, amount=obj.target_count)

    assert mission.status == MissionStatus.COMPLETED
    unlocked = {b.trigger_key for b in mission.branch_bonuses if b.unlocked}
    assert "time_remaining_half" in unlocked
    assert "no_mistakes" in unlocked
    assert "all_optional" in unlocked
    assert tracker.total_rewards.xp > mission.rewards.xp


def test_tracker_expiry_and_mistake_failure() -> None:
    ctx = _sample_context()
    gen = MissionGenerator(seed=22)

    m_expire = gen.generate_mission(ctx, category=MissionCategory.EXPLORATION, seed=11)
    t1 = MissionTracker(lang="en")
    t1.accept(m_expire)
    fail_ann = t1.tick_time(m_expire.mission_id, m_expire.time_limit_minutes + 5)
    assert fail_ann is not None
    assert m_expire.status == MissionStatus.EXPIRED
    assert fail_ann.event_type == "mission_expired"

    m_fail = gen.generate_mission(ctx, category=MissionCategory.DRIVING_CHALLENGE, seed=12)
    t2 = MissionTracker(lang="fa")
    t2.accept(m_fail)
    threshold = next(c.threshold for c in m_fail.failure_conditions if c.rule_type == "too_many_mistakes")
    mistake_ann = t2.record_mistake(m_fail.mission_id, count=threshold)
    assert mistake_ann is not None
    assert m_fail.status == MissionStatus.FAILED
    assert mistake_ann.event_type == "mission_failed"


def test_storage_roundtrips_and_schema_guard() -> None:
    ctx = _sample_context(weather="snow", alert=True)
    gen = MissionGenerator(seed=900)
    mission = gen.generate_mission(ctx, category=MissionCategory.EMERGENCY, seed=101)
    board = gen.generate_daily_board(ctx, count=4, seed=102)
    arc = gen.generate_story_arc(ctx, arc_index=1, seed=103)
    tracker = MissionTracker(lang="fa")
    tracker.accept(mission)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        save_mission(mission, tmp_path / "mission.json")
        save_daily_board(board, tmp_path / "board.json")
        save_story_arc(arc, tmp_path / "arc.json")
        save_tracker(tracker, tmp_path / "tracker.json")

        assert load_mission(tmp_path / "mission.json").to_dict() == mission.to_dict()
        assert load_daily_board(tmp_path / "board.json").to_dict() == board.to_dict()
        assert load_story_arc(tmp_path / "arc.json").to_dict() == arc.to_dict()
        assert load_tracker(tmp_path / "tracker.json").to_dict() == tracker.to_dict()

        bad = json.loads((tmp_path / "mission.json").read_text(encoding="utf-8"))
        bad["schema_version"] = 7
        (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
        try:
            load_mission(tmp_path / "bad.json")
            assert False, "Expected ValueError for bad schema_version"
        except ValueError:
            pass
