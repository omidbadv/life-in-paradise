"""Unit tests for npc_gen package (pytest-compatible, zero external dependencies)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from npc_gen import (
    SCHEMA_VERSION,
    DialogueEngine,
    NPCDecisionEngine,
    NPCGenerator,
    NPCProfile,
    PopulationManager,
    VALID_MOODS,
    VALID_VEHICLES,
    WeatherState,
)


def test_deterministic_generation() -> None:
    g1 = NPCGenerator(seed=12345)
    g2 = NPCGenerator(seed=12345)
    g3 = NPCGenerator(seed=99999)

    npc1 = g1.generate_npc(province_id="tehran", city_id="tehran_city")
    npc2 = g2.generate_npc(province_id="tehran", city_id="tehran_city")
    npc3 = g3.generate_npc(province_id="tehran", city_id="tehran_city")

    assert npc1.to_dict() == npc2.to_dict()
    assert npc1.full_name_en != npc3.full_name_en or npc1.age != npc3.age


def test_complete_profile_fields() -> None:
    gen = NPCGenerator(seed=7)
    npc = gen.generate_npc(
        province_id="isfahan",
        city_id="isfahan_city",
        district_id="jolfa",
        job_id="software_engineer",
    )

    assert npc.schema_version == SCHEMA_VERSION
    assert npc.full_name_fa and npc.full_name_en
    assert 20 <= npc.age <= 62
    assert npc.pronouns in ("he/him", "she/her", "they/them")
    assert npc.home_location.province_id == "isfahan"
    assert npc.home_location.city_id == "isfahan_city"
    assert npc.home_location.district_id == "jolfa"
    assert npc.job_id == "software_engineer"
    assert npc.mood in VALID_MOODS
    assert npc.preferred_vehicle in VALID_VEHICLES
    assert len(npc.daily_schedule) >= 5
    assert len(npc.goals) >= 1
    assert npc.finances["cash"] > 0
    assert npc.inventory_count("food") >= 1

    ann_fa = npc.announce(lang="fa")
    ann_en = npc.announce(lang="en")
    assert ann_fa["aria_live"] == "polite"
    assert npc.full_name_fa in ann_fa["text"]
    assert npc.full_name_en in ann_en["text"]


def test_bilingual_dialogue_and_reactions() -> None:
    gen = NPCGenerator(seed=42)
    npc = gen.generate_npc(province_id="fars", city_id="shiraz", job_id="teacher")
    engine = DialogueEngine()

    resp_greet_fa = engine.respond(
        npc, player_id="player_1", intent="greeting", tone="friendly", lang="fa", current_hour=9.0
    )
    assert resp_greet_fa.aria_live == "polite"
    assert resp_greet_fa.sound_event == "ui_dialogue_greet"
    assert "صبح بخیر" in resp_greet_fa.text_fa
    assert "Good morning" in resp_greet_fa.text_en
    assert resp_greet_fa.trust_delta > 0

    resp_job_en = engine.respond(
        npc, player_id="player_1", intent="ask_job", tone="polite", lang="en", current_hour=14.0
    )
    assert "Teacher" in resp_job_en.text
    assert resp_job_en.choices

    # Rude tone lowers trust
    trust_before = npc.get_relationship("player_1").trust
    resp_rude = engine.respond(
        npc, player_id="player_1", intent="small_talk", tone="rude", lang="fa", current_hour=18.0
    )
    assert resp_rude.sound_event == "npc_trust_down"
    assert npc.get_relationship("player_1").trust < trust_before

    # Severe weather triggers assertive aria-live warning
    storm = WeatherState(condition="storm", temperature_c=9.0, severity=3, alert_level="emergency")
    resp_alert = engine.respond(
        npc, player_id="player_1", intent="ask_weather", tone="concerned", lang="fa", weather_state=storm
    )
    assert resp_alert.aria_live == "assertive"
    assert resp_alert.sound_event == "alert_weather_warning"


def test_autonomous_decision_normal_and_severe_weather() -> None:
    gen = NPCGenerator(seed=101)
    citizen = gen.generate_npc(province_id="tehran", city_id="tehran_city", job_id="teacher")
    responder = gen.generate_npc(province_id="tehran", city_id="tehran_city", job_id="firefighter")
    ai = NPCDecisionEngine()

    # Hungry citizen chooses to eat during normal weather
    citizen.needs.hunger = 12.0
    citizen.needs.energy = 85.0
    event_eat = ai.tick(citizen, hours=1.0, current_hour=15.0, weather_state=WeatherState(), lang="fa")
    assert event_eat["action"] == "eating"
    assert citizen.needs.hunger > 12.0
    assert citizen.activity_log

    # Tired citizen at night sleeps
    citizen.needs.hunger = 80.0
    citizen.needs.energy = 10.0
    citizen.current_action_remaining_hours = 0.0
    event_sleep = ai.tick(citizen, hours=1.0, current_hour=23.5, weather_state=WeatherState(), lang="en")
    assert event_sleep["action"] == "sleeping"
    assert citizen.needs.energy > 10.0

    # Severe weather interrupts regular citizen -> seeking_shelter
    flood = WeatherState(condition="flood", temperature_c=14.0, severity=3, alert_level="emergency")
    event_shelter = ai.tick(citizen, hours=1.0, current_hour=11.0, weather_state=flood, lang="fa")
    assert event_shelter["action"] == "seeking_shelter"
    assert event_shelter["interrupted_by_weather"] is True
    assert event_shelter["aria_live"] == "assertive"
    assert event_shelter["sound_event"] == "alert_weather_warning"

    # Severe weather interrupts firefighter -> helping_citizens
    event_help = ai.tick(responder, hours=1.0, current_hour=11.0, weather_state=flood, lang="fa")
    assert event_help["action"] == "helping_citizens"
    assert event_help["aria_live"] == "assertive"
    assert event_help["sound_event"] == "alert_emergency_help"


def test_working_earns_cash() -> None:
    gen = NPCGenerator(seed=55)
    npc = gen.generate_npc(province_id="yazd", city_id="yazd_city", job_id="software_engineer")
    npc.needs.hunger = 85.0
    npc.needs.energy = 85.0
    npc.needs.money = 30.0
    cash_before = npc.finances["cash"]

    ai = NPCDecisionEngine()
    event = ai.tick(npc, hours=1.0, current_hour=10.0, weather_state=WeatherState(), lang="en")
    assert event["action"] == "working"
    assert npc.finances["cash"] > cash_before


def test_population_manager_and_json_roundtrip() -> None:
    manager = PopulationManager(seed=2026, current_hour=9.0)
    tehran_npcs = manager.spawn_city_population("tehran", "tehran_city", count=4)
    gilan_npcs = manager.spawn_province_population("gilan", per_city=2)

    assert len(tehran_npcs) == 4
    assert len(gilan_npcs) == 2
    assert len(manager.find_by_location(province_id="tehran")) == 4

    target = tehran_npcs[0]
    reply = manager.interact("player", target.npc_id, intent="greeting", tone="friendly", lang="fa")
    assert reply.speaker_id == target.npc_id
    assert target.get_relationship("player").interaction_count == 1

    events = manager.tick(hours=1.0, lang="fa")
    assert len(events) == 6
    assert manager.current_hour == 10.0

    with tempfile.TemporaryDirectory() as tmpdir:
        save_path = Path(tmpdir) / "population.json"
        manager.save_json(save_path)
        raw = json.loads(save_path.read_text(encoding="utf-8"))
        assert raw["schema_version"] == SCHEMA_VERSION

        loaded = PopulationManager.load_json(save_path)
        assert loaded.to_dict() == manager.to_dict()
        assert loaded.get_npc(target.npc_id) is not None

        # Verify invalid schema_version raises ValueError
        bad = dict(raw)
        bad["schema_version"] = 999
        try:
            PopulationManager.from_dict(bad)
            raise AssertionError("Expected ValueError for unsupported schema_version")
        except ValueError:
            pass

    # Verify single NPC profile round-trip
    restored_npc = NPCProfile.from_dict(target.to_dict())
    assert restored_npc.to_dict() == target.to_dict()


def _run_all() -> None:
    tests = [
        test_deterministic_generation,
        test_complete_profile_fields,
        test_bilingual_dialogue_and_reactions,
        test_autonomous_decision_normal_and_severe_weather,
        test_working_earns_cash,
        test_population_manager_and_json_roundtrip,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"\nAll {len(tests)} tests passed successfully.")


if __name__ == "__main__":
    _run_all()
