"""Unit tests for driving_sim package."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from driving_sim import DrivingSimulator, RoadHazard, TrafficSignal, VehicleClass


class _DummyStormWeather:
    def get_snapshot(self, zone_id: str = "urban_core", include_announcement: bool = False):
        return {
            "weather": {"condition": "snow", "visibility_km": 1.8},
            "time": {"is_daylight": False},
        }


class TestDrivingSim:
    def test_three_vehicle_classes_distinct_behavior(self) -> None:
        car = DrivingSimulator(VehicleClass.CAR)
        moto = DrivingSimulator(VehicleClass.MOTORCYCLE)
        bike = DrivingSimulator(VehicleClass.BICYCLE)

        assert car.honk_or_bell(lang="fa")["sound_event"] == "car_horn"
        assert moto.set_turn_signal("left") == "left"
        assert bike.honk_or_bell(lang="fa")["sound_event"] == "bicycle_bell"
        assert bike.set_turn_signal("left") == "off"

        car.step(dt_seconds=2.0, throttle=1.0)
        moto.step(dt_seconds=2.0, throttle=1.0)
        bike.step(dt_seconds=2.0, throttle=1.0)
        assert moto.state.speed_kmh > car.state.speed_kmh > bike.state.speed_kmh

    def test_gear_lane_braking_and_telemetry(self) -> None:
        sim = DrivingSimulator(VehicleClass.CAR, seed=5)
        assert sim.shift_gear(1) == 2
        assert sim.change_lane(-1, lang="fa")["lane"] == 0
        assert sim.change_lane(-1, lang="fa")["moved"] is False

        for _ in range(4):
            sim.step(dt_seconds=1.0, throttle=1.0)
        speed_before = sim.state.speed_kmh
        step_brake = sim.step(dt_seconds=1.0, brake=0.9, lang="fa")
        assert sim.state.speed_kmh < speed_before
        assert "brake_screech" in step_brake["sound_events"]
        assert "کیلومتر بر ساعت" in step_brake["telemetry"]["text"]

        cue = sim.navigation_cue("به راست بپیچید", 120, lang="fa")
        assert "120" in cue["text"]

    def test_weather_grip_and_hazard_collision(self) -> None:
        sim = DrivingSimulator(VehicleClass.CAR)
        sim.spawn_hazard(
            RoadHazard("pedestrian", lane=1, distance_m=10.0, description_fa="عابر پیاده", description_en="Pedestrian")
        )
        res = sim.step(dt_seconds=2.0, throttle=1.0, weather_time=_DummyStormWeather(), lang="fa")
        assert res["conditions"]["grip_factor"] < 0.5
        assert res["conditions"]["headlights_recommended"] is True
        assert any("چراغ‌ها" in a["text"] for a in res["alerts"])

        # Continue driving through the pedestrian in lane 1
        sim.step(dt_seconds=3.0, throttle=1.0, weather_time=_DummyStormWeather())
        assert sim.collisions >= 1

    def test_red_light_alert(self) -> None:
        sim = DrivingSimulator(VehicleClass.CAR)
        sim.signal = TrafficSignal.RED
        sim.state.speed_kmh = 40.0
        res = sim.step(dt_seconds=1.0, throttle=0.5, lang="fa")
        assert sim.red_light_violations >= 1
        assert any(a["priority"] == "assertive" for a in res["alerts"])

    def test_json_save_and_load(self, tmp_path: Path) -> None:
        sim = DrivingSimulator(VehicleClass.MOTORCYCLE)
        sim.step(dt_seconds=2.0, throttle=0.8)
        sim.toggle_headlights(True)
        out = tmp_path / "driving_save.json"
        sim.save_to_json(out)

        assert json.loads(out.read_text(encoding="utf-8"))["schema_version"] == 1
        loaded = DrivingSimulator.load_from_json(out)
        assert loaded.state.vehicle_class == VehicleClass.MOTORCYCLE
        assert loaded.state.headlights_on is True
        assert abs(loaded.state.speed_kmh - sim.state.speed_kmh) < 0.05

        with pytest.raises(ValueError, match="schema_version"):
            DrivingSimulator.from_dict({"schema_version": 42})
