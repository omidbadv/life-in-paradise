"""Road grip, weather/time modifiers, traffic lights, and obstacle events."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional


class TrafficSignal(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"

    @property
    def label_fa(self) -> str:
        return {
            TrafficSignal.GREEN: "سبز",
            TrafficSignal.YELLOW: "زرد",
            TrafficSignal.RED: "قرمز",
        }[self]

    @property
    def label_en(self) -> str:
        return self.value.capitalize()


@dataclass(frozen=True)
class RoadConditions:
    grip_factor: float  # 0.35 (ice/storm) to 1.0 (dry)
    visibility_km: float
    is_night: bool
    weather_code: str
    headlights_recommended: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grip_factor": round(self.grip_factor, 2),
            "visibility_km": round(self.visibility_km, 1),
            "is_night": self.is_night,
            "weather_code": self.weather_code,
            "headlights_recommended": self.headlights_recommended,
        }


@dataclass(frozen=True)
class RoadHazard:
    hazard_type: str  # pedestrian | obstacle | speed_bump | bus_stop
    lane: int
    distance_m: float
    description_fa: str
    description_en: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hazard_type": self.hazard_type,
            "lane": self.lane,
            "distance_m": round(self.distance_m, 1),
            "description_fa": self.description_fa,
            "description_en": self.description_en,
        }


_GRIP_BY_CONDITION: Dict[str, float] = {
    "clear": 1.0,
    "partly_cloudy": 1.0,
    "cloudy": 0.98,
    "windy": 0.92,
    "heatwave": 0.96,
    "fog": 0.85,
    "dust_storm": 0.72,
    "light_rain": 0.78,
    "heavy_rain": 0.58,
    "thunderstorm": 0.48,
    "snow": 0.38,
}


def compute_road_conditions(weather_time: Optional[Any] = None, zone_id: str = "urban_core") -> RoadConditions:
    """Pull live road grip & visibility from weather_time.WeatherTimeManager if provided."""
    if weather_time is None:
        return RoadConditions(
            grip_factor=1.0,
            visibility_km=16.0,
            is_night=False,
            weather_code="clear",
            headlights_recommended=False,
        )

    try:
        snap = weather_time.get_snapshot(zone_id=zone_id, include_announcement=False)
        w = snap.get("weather", {})
        t = snap.get("time", {})
        cond = str(w.get("condition", "clear"))
        vis = float(w.get("visibility_km", 15.0))
        is_night = not bool(t.get("is_daylight", True))
        grip = _GRIP_BY_CONDITION.get(cond, 0.9)
        return RoadConditions(
            grip_factor=grip,
            visibility_km=vis,
            is_night=is_night,
            weather_code=cond,
            headlights_recommended=is_night or vis <= 4.0,
        )
    except Exception:
        return RoadConditions(1.0, 16.0, False, "clear", False)
