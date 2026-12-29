"""High-level facade integrating TimeSystem, WeatherSystem, and announcements."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .announcements import (
    announce_snapshot,
    announce_transit_impact,
    build_live_region_event,
)
from .climate_profiles import AlertLevel, WeatherCondition
from .time_system import TimeSystem
from .weather_system import WeatherState, WeatherSystem

SCHEMA_VERSION = 1


class WeatherTimeManager:
    """Unified entry point for integrating weather & time into Life in Paradise."""

    def __init__(
        self,
        zones: Optional[List[str]] = None,
        seed: Optional[int] = None,
        year: int = 1,
        month: int = 1,
        day: int = 1,
        hour: int = 8,
        minute: int = 0,
        time_scale: float = 60.0,
    ) -> None:
        self.time = TimeSystem(
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            time_scale=time_scale,
        )
        self.weather = WeatherSystem(zones=zones, seed=seed)
        self.weather.initialize(self.time)
        self.time.on_hour(self._on_hour_tick)

    def _on_hour_tick(self, time_system: TimeSystem) -> None:
        self.weather.step_hour(time_system)

    def advance_minutes(self, minutes: int) -> List[str]:
        return self.time.advance(minutes)

    def advance_hours(self, hours: int) -> List[str]:
        if hours < 0:
            raise ValueError("hours must be >= 0")
        return self.time.advance(hours * 60)

    def advance_days(self, days: int) -> List[str]:
        if days < 0:
            raise ValueError("days must be >= 0")
        return self.time.advance(days * 24 * 60)

    def update(self, real_seconds: float) -> List[str]:
        return self.time.update(real_seconds)

    def force_weather(
        self,
        condition: WeatherCondition,
        zone_id: str = "default",
        duration_hours: Optional[int] = 3,
    ) -> WeatherState:
        return self.weather.force_weather(
            zone_id=zone_id,
            condition=condition,
            time_system=self.time,
            duration_hours=duration_hours,
        )

    def get_routing_penalty(self, zone_id: str = "default", mode: str = "metrobus") -> float:
        """Return travel-time multiplier for multimodal routing integration.

        Supported modes: 'walk', 'bus', 'metrobus', 'car', 'taxi', 'rail', 'metro'.
        """
        mods = self.weather.get_modifiers(zone_id)
        normalized = mode.strip().lower()
        if normalized in ("walk", "walking", "foot"):
            return round(1.0 / max(0.2, mods.walking_speed_multiplier), 2)
        if normalized in ("rail", "metro", "train", "tram"):
            return mods.rail_delay_factor
        # bus, metrobus (e.g., METB01-METB12), car, taxi
        return mods.road_traffic_multiplier

    def get_transit_announcement(
        self,
        zone_id: str = "default",
        route_label: str = "METB01",
        lang: str = "fa",
    ) -> Dict[str, Any]:
        mods = self.weather.get_modifiers(zone_id)
        text = announce_transit_impact(mods, route_label=route_label, lang=lang)
        level = AlertLevel.ADVISORY if mods.road_traffic_multiplier > 1.15 else AlertLevel.NONE
        return build_live_region_event(text, lang=lang, alert_level=level)

    def get_snapshot(
        self,
        zone_id: str = "default",
        lang: str = "fa",
        concise: bool = False,
        include_announcement: bool = True,
    ) -> Dict[str, Any]:
        state = self.weather.get_state(zone_id)
        mods = self.weather.get_modifiers(zone_id)
        highest_alert = AlertLevel.NONE
        severity_order = [
            AlertLevel.NONE,
            AlertLevel.ADVISORY,
            AlertLevel.WATCH,
            AlertLevel.WARNING,
            AlertLevel.SEVERE,
        ]
        for alert in state.alerts:
            if severity_order.index(alert.level) > severity_order.index(highest_alert):
                highest_alert = alert.level

        payload: Dict[str, Any] = {
            "time": {
                "year": self.time.year,
                "month": self.time.month,
                "day": self.time.day,
                "hour": self.time.hour,
                "minute": self.time.minute,
                "season": self.time.season.value,
                "day_phase": self.time.day_phase.value,
                "is_daylight": self.time.is_daylight,
                "is_rush_hour": self.time.is_rush_hour,
            },
            "weather": state.to_dict(),
            "modifiers": {
                "walking_speed_multiplier": mods.walking_speed_multiplier,
                "road_traffic_multiplier": mods.road_traffic_multiplier,
                "rail_delay_factor": mods.rail_delay_factor,
                "outdoor_comfort_score": mods.outdoor_comfort_score,
                "outdoor_activity_allowed": mods.outdoor_activity_allowed,
                "recommended_gear": list(mods.recommended_gear),
            },
        }
        if include_announcement:
            text = announce_snapshot(self.time, state, lang=lang, concise=concise)
            payload["announcement"] = build_live_region_event(
                text=text,
                lang=lang,
                alert_level=highest_alert,
            )
        return payload

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "time": self.time.to_dict(),
            "weather": self.weather.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherTimeManager":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported weather/time schema_version: {version!r}")
        manager = cls.__new__(cls)
        manager.time = TimeSystem.from_dict(data["time"])
        manager.weather = WeatherSystem.from_dict(data["weather"])
        manager.time.on_hour(manager._on_hour_tick)
        return manager

    def save_to_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_from_json(cls, path: Union[str, Path]) -> "WeatherTimeManager":
        raw = Path(path).read_text(encoding="utf-8")
        return cls.from_dict(json.loads(raw))
