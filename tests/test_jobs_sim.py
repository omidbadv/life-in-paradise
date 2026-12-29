"""Unit tests for jobs_sim package."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from jobs_sim import CAREER_CATALOG, JobSimulator, get_career


class _DummyWeatherTime:
    def __init__(self, comfort: int = 30, rush: bool = True, daylight: bool = False) -> None:
        self._snap = {
            "modifiers": {"outdoor_comfort_score": comfort},
            "time": {"is_rush_hour": rush, "is_daylight": daylight},
        }

    def get_snapshot(self, include_announcement: bool = False):
        return self._snap


class TestJobsSim:
    def test_catalog_contains_eight_careers(self) -> None:
        expected = {
            "transit_driver",
            "doctor_paramedic",
            "firefighter",
            "chef",
            "engineer_mechanic",
            "software_developer",
            "teacher",
            "shopkeeper",
        }
        assert expected.issubset(set(CAREER_CATALOG.keys()))
        assert len(JobSimulator.list_careers(lang="fa")) == len(CAREER_CATALOG)
        with pytest.raises(KeyError):
            get_career("astronaut")

    def test_full_shift_lifecycle_and_leveling(self) -> None:
        sim = JobSimulator(energy=100.0, stress=5.0, balance=100.0, seed=7)
        start = sim.start_shift("transit_driver", lang="fa")
        assert start["started"] is True
        assert "راننده متروباس" in start["announcement"]["text"]

        tick = sim.tick_shift(hours=2.0, lang="fa")
        assert tick["hours_elapsed"] == 2.0
        assert sim.energy < 100.0

        # Perform tasks until level up
        leveled_any = False
        for _ in range(6):
            res = sim.perform_task(quality=1.3, lang="fa")
            leveled_any = leveled_any or res["leveled_up"]
        assert leveled_any is True
        assert sim.get_progress("transit_driver").level >= 2

        summary = sim.end_shift(lang="fa")
        assert summary["tasks_completed"] == 6
        assert summary["total_pay"] > 0
        assert sim.balance > 100.0
        assert "پایان شیفت" in summary["announcement"]["text"]

    def test_weather_and_night_pay_modifiers(self) -> None:
        sim_clear = JobSimulator(seed=10)
        sim_clear.start_shift("firefighter", lang="en")
        r_clear = sim_clear.perform_task(quality=1.0, weather_time=None, lang="en")

        sim_storm = JobSimulator(seed=10)
        sim_storm.start_shift("firefighter", lang="en")
        r_storm = sim_storm.perform_task(
            quality=1.0, weather_time=_DummyWeatherTime(comfort=20, rush=False, daylight=False), lang="en"
        )
        assert r_storm["earned_pay"] > r_clear["earned_pay"]
        assert r_storm["stress"] >= r_clear["stress"]

    def test_rest_and_low_energy_gate(self) -> None:
        sim = JobSimulator(energy=10.0, stress=80.0)
        blocked = sim.start_shift("chef", lang="fa")
        assert blocked["started"] is False
        assert blocked["announcement"]["priority"] == "assertive"

        sim.rest(hours=6.0)
        assert sim.energy > 60.0
        assert sim.stress < 40.0
        assert sim.start_shift("chef", lang="en")["started"] is True

    def test_json_save_and_load(self, tmp_path: Path) -> None:
        sim = JobSimulator(seed=33, balance=250.0)
        sim.start_shift("software_developer", lang="fa")
        sim.tick_shift(hours=1.5)
        sim.perform_task(quality=1.1)

        out = tmp_path / "jobs_save.json"
        sim.save_to_json(out)
        assert json.loads(out.read_text(encoding="utf-8"))["schema_version"] == 1

        loaded = JobSimulator.load_from_json(out)
        assert loaded.balance == sim.balance
        assert loaded.active_shift is not None
        assert loaded.active_shift.career_id == "software_developer"

        with pytest.raises(ValueError, match="schema_version"):
            JobSimulator.from_dict({"schema_version": 99})
