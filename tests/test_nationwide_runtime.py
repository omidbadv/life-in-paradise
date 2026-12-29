"""Unit tests for the ``nationwide_runtime`` package (pytest-compatible)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

from country_map import FacilityType, TransportMode
from nationwide_runtime import (
    AudioEvent,
    CountrySimulationEngine,
    RUNTIME_SCHEMA_VERSION,
)


def test_standalone_activation_and_snapshots() -> None:
    engine = CountrySimulationEngine(seed=42)
    assert len(engine.activated_systems) >= 7
    assert engine.current_node_id == "city_paradise"

    snap_fa = engine.get_accessible_snapshot("fa")
    snap_en = engine.get_accessible_snapshot("en")
    assert snap_fa["schema_version"] == RUNTIME_SCHEMA_VERSION
    assert "وضعیت کشور بهشت" in snap_fa["summary_text"]
    assert "Paradise status" in snap_en["summary_text"]
    assert len(snap_fa["aria_live_announcements"]) >= 1
    assert snap_fa["aria_live_announcements"][0]["aria-live"] in ("polite", "assertive")


def test_time_weather_and_audio_listener() -> None:
    engine = CountrySimulationEngine(seed=42)
    received: list[AudioEvent] = []
    engine.register_audio_listener(received.append)

    # Advance across several 3-hour weather buckets to guarantee weather transitions
    total_changes = 0
    for _ in range(10):
        res = engine.advance_time(180)
        total_changes += len(res["weather_changes"])

    assert total_changes >= 1
    assert any(ev.event_type in ("weather_change", "weather_alert") for ev in received)


def test_nationwide_trip_and_region_events() -> None:
    engine = CountrySimulationEngine(seed=42)
    report = engine.move_player("city_azure_port", modes=[TransportMode.CAR])
    assert report is not None
    assert engine.current_node_id == "city_azure_port"
    assert engine.current_province_id == "prov_coastal"
    assert engine.trips_completed == 1
    assert engine.total_distance_traveled_km > 100
    assert report.fuel_or_energy_used > 0

    event_types = {e.event_type for e in engine.audio_bus.events}
    assert "trip_start" in event_types
    assert "region_enter" in event_types
    assert "trip_complete" in event_types

    # Nearby facilities around new coastal city
    ports = engine.get_nearby_facilities(FacilityType.PORT, limit=2)
    assert len(ports) >= 1


def test_jobs_market_and_shift_lifecycle() -> None:
    engine = CountrySimulationEngine(seed=42)
    cap_jobs = engine.get_regional_jobs(settlement_id="city_paradise")
    town_jobs = engine.get_regional_jobs(settlement_id="town_sadaf")
    assert len(cap_jobs) == 6
    assert len(town_jobs) == 6

    # Capital wage multiplier should exceed satellite town for same base category
    cap_retail = [j for j in cap_jobs if j.category == "retail"][0]
    town_retail = [j for j in town_jobs if j.category == "retail"][0]
    assert cap_retail.effective_hourly_wage > town_retail.effective_hourly_wage

    initial_balance = engine.balance
    shift = engine.start_job_shift(cap_retail.job_id)
    assert engine.active_shift is not None
    assert shift.job_id == cap_retail.job_id

    outcome = engine.end_job_shift()
    assert engine.active_shift is None
    assert outcome["earnings"] > 0
    assert engine.balance == round(initial_balance + outcome["earnings"], 2)


def test_json_save_load_round_trip() -> None:
    engine = CountrySimulationEngine(seed=77)
    engine.move_player("city_alborz_view", modes=[TransportMode.RAIL])
    engine.advance_time(120)
    jobs = engine.get_regional_jobs(settlement_id="city_alborz_view")
    engine.start_job_shift(jobs[0].job_id)

    with tempfile.TemporaryDirectory() as tmp:
        save_path = Path(tmp) / "save_state.json"
        engine.save_json(save_path)
        raw = json.loads(save_path.read_text(encoding="utf-8"))
        assert raw["schema_version"] == 1

        restored = CountrySimulationEngine.load_json(save_path)
        assert restored.seed == engine.seed
        assert restored.current_node_id == engine.current_node_id
        assert restored.balance == engine.balance
        assert restored.trips_completed == engine.trips_completed
        assert restored.total_distance_traveled_km == engine.total_distance_traveled_km
        assert restored.weather_time.total_minutes == engine.weather_time.total_minutes
        assert restored.active_shift is not None
        assert restored.active_shift.job_id == jobs[0].job_id
