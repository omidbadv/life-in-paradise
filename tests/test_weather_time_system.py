"""Comprehensive pytest suite for the Life in Paradise weather & time system."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Ensure package root is importable when running pytest from any cwd
PKG_ROOT = Path(__file__).resolve().parents[1]
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from weather_time import (
    CLIMATE_PROFILES,
    AlertLevel,
    DayPhase,
    Season,
    TimeSystem,
    WeatherCondition,
    WeatherSystem,
    WeatherTimeManager,
    announce_alerts,
    announce_snapshot,
    announce_time,
    announce_transit_impact,
    announce_transition,
    announce_weather,
    build_live_region_event,
    compute_feels_like,
    compute_modifiers,
    get_climate_profile,
)


class TestClimateProfiles:
    def test_all_default_zones_exist_and_normalize(self) -> None:
        expected = {"default", "urban_core", "coastal", "mountain_north", "desert_east"}
        assert expected.issubset(set(CLIMATE_PROFILES.keys()))

        for zone_id in expected:
            profile = get_climate_profile(zone_id)
            for season in Season:
                sr = profile.for_season(season)
                assert sr.temp_min_c < sr.temp_max_c
                assert 0.0 <= sr.humidity_min_pct <= sr.humidity_max_pct <= 100.0
                weights = sr.normalized_weights()
                assert abs(sum(w for _, w in weights) - 1.0) < 1e-6

    def test_unknown_zone_falls_back_to_default(self) -> None:
        assert get_climate_profile("nonexistent_district").zone_id == "default"
        assert get_climate_profile("  COASTAL ").zone_id == "coastal"


class TestTimeSystem:
    def test_initial_state_and_validation(self) -> None:
        ts = TimeSystem(year=2, month=4, day=15, hour=12, minute=30)
        assert (ts.year, ts.month, ts.day, ts.hour, ts.minute) == (2, 4, 15, 12, 30)
        assert ts.season == Season.SUMMER
        assert ts.day_phase == DayPhase.NOON
        assert ts.is_daylight is True

        with pytest.raises(ValueError):
            TimeSystem(year=0)
        with pytest.raises(ValueError):
            TimeSystem(month=13)
        with pytest.raises(ValueError):
            TimeSystem(day=31)
        with pytest.raises(ValueError):
            TimeSystem(hour=24)
        with pytest.raises(ValueError):
            TimeSystem(minute=60)

    def test_rollover_and_hooks_across_multi_day_jump(self) -> None:
        ts = TimeSystem(year=1, month=3, day=30, hour=22, minute=0)
        counts = {"hour": 0, "day": 0, "season": 0, "year": 0, "phase": 0}

        ts.on_hour(lambda _: counts.__setitem__("hour", counts["hour"] + 1))
        ts.on_day(lambda _: counts.__setitem__("day", counts["day"] + 1))
        ts.on_season(lambda _: counts.__setitem__("season", counts["season"] + 1))
        ts.on_year(lambda _: counts.__setitem__("year", counts["year"] + 1))
        ts.on_phase_change(lambda _: counts.__setitem__("phase", counts["phase"] + 1))

        # Jump 26 hours -> crosses midnight into Spring->Summer (Month 4 Day 1) and Month 4 Day 2
        ts.advance(26 * 60)
        assert (ts.year, ts.month, ts.day, ts.hour) == (1, 4, 2, 0)
        assert ts.season == Season.SUMMER
        assert counts["hour"] == 26
        assert counts["day"] == 2
        assert counts["season"] == 1
        assert counts["year"] == 0
        assert counts["phase"] >= 4

    def test_year_rollover(self) -> None:
        ts = TimeSystem(year=1, month=12, day=30, hour=23, minute=30)
        years = []
        ts.on_year(lambda t: years.append(t.year))
        ts.advance(30)
        assert (ts.year, ts.month, ts.day, ts.hour, ts.minute) == (2, 1, 1, 0, 0)
        assert ts.season == Season.SPRING
        assert years == [2]

    def test_pause_resume_and_time_scale(self) -> None:
        ts = TimeSystem(hour=8, minute=0, time_scale=60.0)
        ts.pause()
        assert ts.update(120.0) == []
        assert ts.hour == 8

        ts.resume()
        ts.update(120.0)  # 120s * 60 / 60 = 120 game minutes = 2 hours
        assert ts.hour == 10

    def test_rush_hour_and_weekend(self) -> None:
        # Year 1, Month 1, Day 1 is weekday_index 0 (Saturday)
        ts = TimeSystem(year=1, month=1, day=1, hour=8, minute=0)
        assert ts.weekday_name("fa") == "شنبه"
        assert ts.is_rush_hour is True

        # Advance to Friday (weekday_index 6)
        ts.advance(6 * 24 * 60)
        assert ts.weekday_index == 6
        assert ts.weekday_name("fa") == "جمعه"
        assert ts.is_rush_hour is False

    def test_unsubscribe_and_json_round_trip(self) -> None:
        ts = TimeSystem(year=1, month=2, day=10, hour=14, minute=15, time_scale=30.0)
        seen = []
        cb = lambda t: seen.append(t.hour)
        ts.on_hour(cb)
        ts.advance(60)
        assert len(seen) == 1
        ts.unsubscribe(cb)
        ts.advance(60)
        assert len(seen) == 1

        restored = TimeSystem.from_dict(ts.to_dict())
        assert restored.total_minutes == ts.total_minutes
        assert restored.time_scale == ts.time_scale
        assert restored.formatted_date("fa") == ts.formatted_date("fa")


class TestWeatherSystem:
    def test_deterministic_with_seed(self) -> None:
        t1 = TimeSystem()
        w1 = WeatherSystem(seed=12345)
        w1.initialize(t1)

        t2 = TimeSystem()
        w2 = WeatherSystem(seed=12345)
        w2.initialize(t2)

        assert w1.get_state("urban_core").to_dict() == w2.get_state("urban_core").to_dict()

    def test_nighttime_uv_is_zero(self) -> None:
        ts = TimeSystem(month=5, day=10, hour=2, minute=0)
        ws = WeatherSystem(seed=7)
        ws.initialize(ts)
        for z in ws.zones:
            assert ws.get_state(z).uv_index == 0.0

    def test_feels_like_wind_chill_and_heat_index(self) -> None:
        assert compute_feels_like(2.0, 50.0, 25.0) < 2.0
        assert compute_feels_like(34.0, 70.0, 5.0) > 34.0
        assert compute_feels_like(20.0, 45.0, 8.0) == 20.0

    def test_forced_weather_and_alerts(self) -> None:
        ts = TimeSystem(month=5, day=1, hour=14, minute=0)
        ws = WeatherSystem(seed=99)
        ws.initialize(ts)

        st = ws.force_weather("urban_core", WeatherCondition.THUNDERSTORM, ts, duration_hours=2)
        assert st.condition == WeatherCondition.THUNDERSTORM
        assert st.precipitation_mm_h > 0
        assert any(a.level == AlertLevel.WARNING for a in st.alerts)

        mods = compute_modifiers(st)
        assert mods.outdoor_activity_allowed is False
        assert mods.road_traffic_multiplier > 1.3
        assert "waterproof_coat" in mods.recommended_gear

        # Override persists after 1 hour
        ts.advance(60)
        ws.step_hour(ts)
        assert ws.get_state("urban_core").condition == WeatherCondition.THUNDERSTORM

        # Dust storm produces severe alert
        dust = ws.force_weather("desert_east", WeatherCondition.DUST_STORM, ts, duration_hours=2)
        assert any(a.level == AlertLevel.SEVERE for a in dust.alerts)
        assert dust.visibility_km < 1.5

    def test_forecast_is_non_mutating(self) -> None:
        ts = TimeSystem()
        ws = WeatherSystem(seed=42)
        ws.initialize(ts)
        rng_before = ws._rng.getstate()
        fc = ws.get_forecast("urban_core", ts, hours=5)
        assert len(fc) == 5
        assert ws._rng.getstate() == rng_before

    def test_weather_json_round_trip(self) -> None:
        ts = TimeSystem(month=10, day=5, hour=9)
        ws = WeatherSystem(seed=101)
        ws.initialize(ts)
        ws.force_weather("mountain_north", WeatherCondition.SNOW, ts, duration_hours=4)

        data = ws.to_dict()
        restored = WeatherSystem.from_dict(data)
        assert restored.get_state("mountain_north").to_dict() == ws.get_state("mountain_north").to_dict()


class TestAnnouncements:
    def test_persian_and_english_screen_reader_output(self) -> None:
        ts = TimeSystem(year=1, month=1, day=1, hour=8, minute=30)
        ws = WeatherSystem(seed=1)
        ws.initialize(ts)
        st = ws.force_weather("urban_core", WeatherCondition.HEAVY_RAIN, ts)

        t_fa = announce_time(ts, lang="fa")
        assert "08:30" in t_fa and "بهار" in t_fa
        t_en = announce_time(ts, lang="en", concise=True)
        assert "08:30" in t_en and "Morning" in t_en

        w_fa = announce_weather(st, lang="fa")
        assert "باران شدید" in w_fa and "دما" in w_fa
        w_en = announce_weather(st, lang="en", concise=True)
        assert "heavy rain" in w_en

        alerts_fa = announce_alerts(st.alerts, lang="fa")
        assert len(alerts_fa) == 1 and "باران شدید" in alerts_fa[0]

        snap_fa = announce_snapshot(ts, st, lang="fa")
        assert "ساعت" in snap_fa and "وضعیت هوای" in snap_fa

    def test_transition_and_transit_announcements(self) -> None:
        ts = TimeSystem()
        ws = WeatherSystem(seed=5)
        ws.initialize(ts)
        clear_st = ws.force_weather("default", WeatherCondition.CLEAR, ts)
        rain_st = ws.force_weather("default", WeatherCondition.HEAVY_RAIN, ts)

        assert announce_transition(clear_st, clear_st, lang="fa") is None
        tr_fa = announce_transition(clear_st, rain_st, lang="fa")
        assert tr_fa is not None and "آسمان صاف" in tr_fa and "باران شدید" in tr_fa

        mods = compute_modifiers(rain_st)
        msg_fa = announce_transit_impact(mods, route_label="METB01", lang="fa")
        assert "METB01" in msg_fa and "درصد" in msg_fa

        ev = build_live_region_event(msg_fa, lang="fa", alert_level=AlertLevel.WARNING)
        assert ev["priority"] == "assertive"
        assert ev["lang"] == "fa"


class TestWeatherTimeManager:
    def test_end_to_end_manager_and_routing_penalties(self) -> None:
        mgr = WeatherTimeManager(seed=2026, year=1, month=1, day=1, hour=8, minute=0)
        mgr.force_weather(WeatherCondition.CLEAR, zone_id="urban_core", duration_hours=2)
        assert mgr.get_routing_penalty("urban_core", mode="metrobus") == 1.0

        mgr.force_weather(WeatherCondition.THUNDERSTORM, zone_id="urban_core", duration_hours=2)
        assert mgr.get_routing_penalty("urban_core", mode="metrobus") >= 1.4
        assert mgr.get_routing_penalty("urban_core", mode="walk") >= 1.5
        assert mgr.get_routing_penalty("urban_core", mode="rail") >= 1.2

        transit_ev = mgr.get_transit_announcement(zone_id="urban_core", route_label="METB05", lang="fa")
        assert "METB05" in transit_ev["text"]

        snap = mgr.get_snapshot(zone_id="urban_core", lang="fa")
        assert snap["announcement"]["priority"] == "assertive"
        assert snap["time"]["hour"] == 8

    def test_save_and_load_json_file(self, tmp_path: Path) -> None:
        save_path = tmp_path / "weather_time_save.json"
        mgr = WeatherTimeManager(seed=77, year=2, month=7, day=12, hour=16, minute=45)
        mgr.advance_days(2)
        mgr.force_weather(WeatherCondition.FOG, zone_id="coastal", duration_hours=5)
        mgr.save_to_json(save_path)

        raw = json.loads(save_path.read_text(encoding="utf-8"))
        assert raw["schema_version"] == 1

        loaded = WeatherTimeManager.load_from_json(save_path)
        assert loaded.time.total_minutes == mgr.time.total_minutes
        assert loaded.weather.get_state("coastal").condition == WeatherCondition.FOG

        # Advancing loaded manager triggers hooked hourly weather update seamlessly
        loaded.advance_hours(6)
        assert loaded.time.total_minutes == mgr.time.total_minutes + 360

    def test_rejects_unsupported_schema_version(self) -> None:
        with pytest.raises(ValueError, match="schema_version"):
            WeatherTimeManager.from_dict({"schema_version": 999, "time": {}, "weather": {}})
