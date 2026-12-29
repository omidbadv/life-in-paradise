"""Dynamic weather simulation, alerts, forecasts, and transit modifiers."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .climate_profiles import (
    AlertLevel,
    ClimateProfile,
    Season,
    WeatherCondition,
    get_climate_profile,
)
from .time_system import TimeSystem

# Relative stability: probability of staying in the same weather condition next hour.
_PERSISTENCE_BY_CONDITION: Dict[WeatherCondition, float] = {
    WeatherCondition.CLEAR: 0.72,
    WeatherCondition.PARTLY_CLOUDY: 0.60,
    WeatherCondition.CLOUDY: 0.58,
    WeatherCondition.LIGHT_RAIN: 0.52,
    WeatherCondition.HEAVY_RAIN: 0.42,
    WeatherCondition.THUNDERSTORM: 0.35,
    WeatherCondition.FOG: 0.45,
    WeatherCondition.DUST_STORM: 0.38,
    WeatherCondition.SNOW: 0.55,
    WeatherCondition.HEATWAVE: 0.65,
    WeatherCondition.WINDY: 0.50,
}

_TEMP_OFFSET_C: Dict[WeatherCondition, float] = {
    WeatherCondition.CLEAR: 1.5,
    WeatherCondition.PARTLY_CLOUDY: 0.5,
    WeatherCondition.CLOUDY: -1.0,
    WeatherCondition.LIGHT_RAIN: -2.5,
    WeatherCondition.HEAVY_RAIN: -4.0,
    WeatherCondition.THUNDERSTORM: -4.5,
    WeatherCondition.FOG: -1.5,
    WeatherCondition.DUST_STORM: 2.0,
    WeatherCondition.SNOW: -4.5,
    WeatherCondition.HEATWAVE: 6.5,
    WeatherCondition.WINDY: -0.5,
}

_VISIBILITY_KM: Dict[WeatherCondition, float] = {
    WeatherCondition.CLEAR: 18.0,
    WeatherCondition.PARTLY_CLOUDY: 16.0,
    WeatherCondition.CLOUDY: 12.0,
    WeatherCondition.LIGHT_RAIN: 8.0,
    WeatherCondition.HEAVY_RAIN: 3.5,
    WeatherCondition.THUNDERSTORM: 2.5,
    WeatherCondition.FOG: 0.8,
    WeatherCondition.DUST_STORM: 0.6,
    WeatherCondition.SNOW: 2.2,
    WeatherCondition.HEATWAVE: 14.0,
    WeatherCondition.WINDY: 11.0,
}


@dataclass(frozen=True)
class WeatherAlert:
    code: str
    level: AlertLevel
    title_en: str
    title_fa: str
    message_en: str
    message_fa: str
    expires_at_minutes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "level": self.level.value,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "expires_at_minutes": self.expires_at_minutes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherAlert":
        return cls(
            code=str(data["code"]),
            level=AlertLevel(str(data["level"])),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            message_en=str(data["message_en"]),
            message_fa=str(data["message_fa"]),
            expires_at_minutes=int(data["expires_at_minutes"]),
        )


@dataclass
class WeatherState:
    zone_id: str
    condition: WeatherCondition
    temperature_c: float
    feels_like_c: float
    humidity_pct: float
    wind_speed_kmh: float
    visibility_km: float
    precipitation_mm_h: float
    uv_index: float
    pressure_hpa: float
    alerts: List[WeatherAlert] = field(default_factory=list)
    override_until_minutes: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "condition": self.condition.value,
            "temperature_c": self.temperature_c,
            "feels_like_c": self.feels_like_c,
            "humidity_pct": self.humidity_pct,
            "wind_speed_kmh": self.wind_speed_kmh,
            "visibility_km": self.visibility_km,
            "precipitation_mm_h": self.precipitation_mm_h,
            "uv_index": self.uv_index,
            "pressure_hpa": self.pressure_hpa,
            "alerts": [a.to_dict() for a in self.alerts],
            "override_until_minutes": self.override_until_minutes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherState":
        return cls(
            zone_id=str(data["zone_id"]),
            condition=WeatherCondition(str(data["condition"])),
            temperature_c=float(data["temperature_c"]),
            feels_like_c=float(data["feels_like_c"]),
            humidity_pct=float(data["humidity_pct"]),
            wind_speed_kmh=float(data["wind_speed_kmh"]),
            visibility_km=float(data["visibility_km"]),
            precipitation_mm_h=float(data["precipitation_mm_h"]),
            uv_index=float(data["uv_index"]),
            pressure_hpa=float(data["pressure_hpa"]),
            alerts=[WeatherAlert.from_dict(a) for a in data.get("alerts", [])],
            override_until_minutes=data.get("override_until_minutes"),
        )


@dataclass(frozen=True)
class TransitActivityModifiers:
    walking_speed_multiplier: float
    road_traffic_multiplier: float
    rail_delay_factor: float
    outdoor_comfort_score: int
    outdoor_activity_allowed: bool
    recommended_gear: Tuple[str, ...]


def compute_feels_like(temp_c: float, humidity_pct: float, wind_kmh: float) -> float:
    """Simplified wind-chill (cold) and heat-index (hot) apparent temperature in Celsius."""
    if temp_c <= 10.0 and wind_kmh > 4.8:
        v_pow = wind_kmh ** 0.16
        wc = 13.12 + 0.6215 * temp_c - 11.37 * v_pow + 0.3965 * temp_c * v_pow
        return round(wc, 1)
    if temp_c >= 27.0 and humidity_pct >= 40.0:
        hi = temp_c + 0.055 * (humidity_pct - 40.0) * (temp_c - 22.0) * 0.25
        return round(hi, 1)
    return round(temp_c, 1)


def compute_modifiers(state: WeatherState) -> TransitActivityModifiers:
    """Translate current weather into transit delays and player comfort modifiers."""
    cond = state.condition
    walk_mult = 1.0
    road_mult = 1.0
    rail_mult = 1.0
    comfort = 85
    allowed = True
    gear: List[str] = []

    if cond == WeatherCondition.LIGHT_RAIN:
        walk_mult, road_mult, rail_mult, comfort = 0.90, 1.12, 1.03, 62
        gear.append("umbrella")
    elif cond == WeatherCondition.HEAVY_RAIN:
        walk_mult, road_mult, rail_mult, comfort = 0.72, 1.35, 1.12, 35
        gear.extend(["umbrella", "waterproof_coat"])
    elif cond == WeatherCondition.THUNDERSTORM:
        walk_mult, road_mult, rail_mult, comfort = 0.60, 1.50, 1.25, 18
        allowed = False
        gear.extend(["waterproof_coat"])
    elif cond == WeatherCondition.SNOW:
        walk_mult, road_mult, rail_mult, comfort = 0.70, 1.45, 1.20, 32
        gear.extend(["winter_coat", "gloves"])
    elif cond == WeatherCondition.FOG:
        walk_mult, road_mult, rail_mult, comfort = 0.92, 1.28, 1.10, 58
    elif cond == WeatherCondition.DUST_STORM:
        walk_mult, road_mult, rail_mult, comfort = 0.65, 1.48, 1.18, 15
        allowed = False
        gear.append("mask")
    elif cond == WeatherCondition.HEATWAVE:
        walk_mult, road_mult, rail_mult, comfort = 0.80, 1.08, 1.05, 25
        gear.extend(["sunscreen", "water_bottle"])
    elif cond == WeatherCondition.WINDY:
        walk_mult, road_mult, rail_mult, comfort = 0.88, 1.10, 1.02, 55
        gear.append("windbreaker")
    elif cond == WeatherCondition.CLOUDY:
        comfort = 75
    elif cond == WeatherCondition.PARTLY_CLOUDY:
        comfort = 88

    if state.temperature_c <= 3.0 and "winter_coat" not in gear:
        gear.append("winter_coat")
        comfort = max(0, comfort - 15)
    if state.temperature_c >= 34.0 and "water_bottle" not in gear:
        gear.append("water_bottle")
        comfort = max(0, comfort - 20)

    return TransitActivityModifiers(
        walking_speed_multiplier=round(walk_mult, 2),
        road_traffic_multiplier=round(road_mult, 2),
        rail_delay_factor=round(rail_mult, 2),
        outdoor_comfort_score=int(max(0, min(100, comfort))),
        outdoor_activity_allowed=allowed,
        recommended_gear=tuple(gear),
    )


def _generate_alerts(state: WeatherState, current_minutes: int) -> List[WeatherAlert]:
    expires = current_minutes + 180
    alerts: List[WeatherAlert] = []
    cond = state.condition

    if cond == WeatherCondition.THUNDERSTORM:
        alerts.append(
            WeatherAlert(
                code="thunderstorm_warning",
                level=AlertLevel.WARNING,
                title_en="Thunderstorm Warning",
                title_fa="هشدار رگبار و رعدوبرق",
                message_en="Seek indoor shelter and expect bus and Metrobus delays.",
                message_fa="در فضای سرپوشیده بمانید؛ احتمال تاخیر اتوبوس و متروباس وجود دارد.",
                expires_at_minutes=expires,
            )
        )
    elif cond == WeatherCondition.DUST_STORM:
        alerts.append(
            WeatherAlert(
                code="dust_storm_severe",
                level=AlertLevel.SEVERE,
                title_en="Severe Dust Storm Alert",
                title_fa="هشدار شدید طوفان گردوخاک",
                message_en="Visibility is very low. Wear a mask and avoid unnecessary outdoor travel.",
                message_fa="دید افقی بسیار کم است. از ماسک استفاده کنید و از تردد غیرضروری در فضای باز خودداری کنید.",
                expires_at_minutes=expires,
            )
        )
    elif cond == WeatherCondition.HEAVY_RAIN:
        alerts.append(
            WeatherAlert(
                code="heavy_rain_watch",
                level=AlertLevel.WATCH,
                title_en="Heavy Rain Watch",
                title_fa="پایش باران شدید",
                message_en="Roads may be slick and congested. Allow extra travel time.",
                message_fa="معابر ممکن است لغزنده و پرترافیک باشند. زمان بیشتری برای سفر در نظر بگیرید.",
                expires_at_minutes=expires,
            )
        )
    elif cond == WeatherCondition.SNOW:
        alerts.append(
            WeatherAlert(
                code="snow_advisory",
                level=AlertLevel.ADVISORY,
                title_en="Snow Advisory",
                title_fa="اطلاعیه بارش برف",
                message_en="Cold conditions and slower road transit expected.",
                message_fa="هوا سرد است و حرکت حمل‌ونقل جاده‌ای کندتر خواهد بود.",
                expires_at_minutes=expires,
            )
        )
    elif cond == WeatherCondition.HEATWAVE or state.feels_like_c >= 40.0:
        alerts.append(
            WeatherAlert(
                code="heatwave_warning",
                level=AlertLevel.WARNING,
                title_en="Extreme Heat Warning",
                title_fa="هشدار گرمای شدید",
                message_en="Stay hydrated and limit direct sun exposure.",
                message_fa="آب کافی بنوشید و قرار گرفتن مستقیم در آفتاب را محدود کنید.",
                expires_at_minutes=expires,
            )
        )
    elif cond == WeatherCondition.FOG or state.visibility_km <= 1.0:
        alerts.append(
            WeatherAlert(
                code="fog_advisory",
                level=AlertLevel.ADVISORY,
                title_en="Dense Fog Advisory",
                title_fa="اطلاعیه مه غلیظ",
                message_en="Reduced visibility on roadways; expect slightly slower transit.",
                message_fa="کاهش دید در مسیرهای شهری؛ احتمال تاخیر جزئی در حمل‌ونقل وجود دارد.",
                expires_at_minutes=expires,
            )
        )

    return alerts


class WeatherSystem:
    """Multi-zone dynamic weather engine for Paradise's 5,300 km² map."""

    def __init__(
        self,
        zones: Optional[List[str]] = None,
        seed: Optional[int] = None,
    ) -> None:
        self._rng = random.Random(seed)
        self._zones: Dict[str, ClimateProfile] = {}
        self._states: Dict[str, WeatherState] = {}

        initial_zones = zones or ["default", "urban_core", "coastal", "mountain_north", "desert_east"]
        for z in initial_zones:
            self.register_zone(z)

    @property
    def zones(self) -> List[str]:
        return list(self._zones.keys())

    def register_zone(self, zone_id: str) -> ClimateProfile:
        profile = get_climate_profile(zone_id)
        key = zone_id.strip().lower()
        self._zones[key] = profile
        if key not in self._states:
            self._states[key] = self._generate_state(
                zone_id=key,
                profile=profile,
                season=Season.SPRING,
                hour=8,
                sun_progress=0.15,
                current_minutes=0,
                previous=None,
            )
        return profile

    def _pick_condition(
        self,
        profile: ClimateProfile,
        season: Season,
        previous: Optional[WeatherCondition],
    ) -> WeatherCondition:
        if previous is not None:
            stay_prob = _PERSISTENCE_BY_CONDITION.get(previous, 0.5)
            if self._rng.random() < stay_prob:
                return previous

        weights = profile.for_season(season).normalized_weights()
        roll = self._rng.random()
        acc = 0.0
        for cond, weight in weights:
            acc += weight
            if roll <= acc:
                return cond
        return weights[-1][0]

    def _generate_state(
        self,
        zone_id: str,
        profile: ClimateProfile,
        season: Season,
        hour: int,
        sun_progress: float,
        current_minutes: int,
        previous: Optional[WeatherState],
        forced_condition: Optional[WeatherCondition] = None,
    ) -> WeatherState:
        sr = profile.for_season(season)
        cond = forced_condition or self._pick_condition(
            profile, season, previous.condition if previous else None
        )

        # Diurnal temperature wave: coolest near 05:00, warmest near 15:00
        diurnal_factor = 0.5 + 0.5 * math.sin((hour - 9) * math.pi / 12.0)
        base_temp = sr.temp_min_c + (sr.temp_max_c - sr.temp_min_c) * diurnal_factor
        noise = self._rng.uniform(-1.5, 1.5)
        temp_c = round(base_temp + _TEMP_OFFSET_C.get(cond, 0.0) + noise, 1)

        if cond == WeatherCondition.SNOW:
            temp_c = min(temp_c, 1.5)

        humidity = self._rng.uniform(sr.humidity_min_pct, sr.humidity_max_pct)
        if cond in (WeatherCondition.LIGHT_RAIN, WeatherCondition.HEAVY_RAIN, WeatherCondition.THUNDERSTORM, WeatherCondition.FOG):
            humidity = max(humidity, 76.0)
        elif cond in (WeatherCondition.DUST_STORM, WeatherCondition.HEATWAVE):
            humidity = min(humidity, 32.0)
        humidity = round(max(5.0, min(100.0, humidity)), 1)

        wind = self._rng.uniform(sr.wind_min_kmh, sr.wind_max_kmh)
        if cond == WeatherCondition.WINDY:
            wind = max(wind, 32.0) + self._rng.uniform(0.0, 12.0)
        elif cond in (WeatherCondition.THUNDERSTORM, WeatherCondition.DUST_STORM):
            wind = max(wind, 40.0) + self._rng.uniform(0.0, 18.0)
        wind = round(wind, 1)

        vis = _VISIBILITY_KM.get(cond, 12.0) + self._rng.uniform(-0.3, 0.3)
        vis = round(max(0.2, vis), 1)

        precip = 0.0
        if cond == WeatherCondition.LIGHT_RAIN:
            precip = round(self._rng.uniform(0.8, 3.5), 1)
        elif cond == WeatherCondition.HEAVY_RAIN:
            precip = round(self._rng.uniform(6.0, 18.0), 1)
        elif cond == WeatherCondition.THUNDERSTORM:
            precip = round(self._rng.uniform(10.0, 26.0), 1)
        elif cond == WeatherCondition.SNOW:
            precip = round(self._rng.uniform(1.0, 7.0), 1)

        uv = 0.0
        if 6 <= hour < 19:
            solar_arc = math.sin(max(0.0, min(1.0, sun_progress)) * math.pi)
            season_uv_peak = {
                Season.SPRING: 7.5,
                Season.SUMMER: 10.5,
                Season.AUTUMN: 5.5,
                Season.WINTER: 3.2,
            }[season]
            cloud_atten = {
                WeatherCondition.CLEAR: 1.0,
                WeatherCondition.HEATWAVE: 1.05,
                WeatherCondition.PARTLY_CLOUDY: 0.78,
                WeatherCondition.WINDY: 0.90,
                WeatherCondition.CLOUDY: 0.45,
                WeatherCondition.LIGHT_RAIN: 0.32,
                WeatherCondition.HEAVY_RAIN: 0.20,
                WeatherCondition.THUNDERSTORM: 0.15,
                WeatherCondition.FOG: 0.30,
                WeatherCondition.DUST_STORM: 0.28,
                WeatherCondition.SNOW: 0.40,
            }.get(cond, 0.7)
            uv = round(max(0.0, solar_arc * season_uv_peak * cloud_atten), 1)

        pressure = 1014.0 + self._rng.uniform(-3.0, 3.0)
        if cond in (WeatherCondition.THUNDERSTORM, WeatherCondition.HEAVY_RAIN):
            pressure -= 11.0
        elif cond in (WeatherCondition.LIGHT_RAIN, WeatherCondition.SNOW, WeatherCondition.CLOUDY):
            pressure -= 5.0
        elif cond == WeatherCondition.CLEAR:
            pressure += 4.0
        pressure = round(pressure, 1)

        feels_like = compute_feels_like(temp_c, humidity, wind)

        state = WeatherState(
            zone_id=zone_id,
            condition=cond,
            temperature_c=temp_c,
            feels_like_c=feels_like,
            humidity_pct=humidity,
            wind_speed_kmh=wind,
            visibility_km=vis,
            precipitation_mm_h=precip,
            uv_index=uv,
            pressure_hpa=pressure,
            alerts=[],
            override_until_minutes=None,
        )
        state.alerts = _generate_alerts(state, current_minutes)
        return state

    def initialize(self, time_system: TimeSystem) -> None:
        """Generate initial season- and hour-aligned weather for all zones."""
        for zone_id, profile in self._zones.items():
            self._states[zone_id] = self._generate_state(
                zone_id=zone_id,
                profile=profile,
                season=time_system.season,
                hour=time_system.hour,
                sun_progress=time_system.sun_progress,
                current_minutes=time_system.total_minutes,
                previous=None,
            )

    def step_hour(self, time_system: TimeSystem) -> Dict[str, WeatherState]:
        """Update every zone for the new hour."""
        now = time_system.total_minutes
        for zone_id, profile in self._zones.items():
            prev = self._states.get(zone_id)
            if prev and prev.override_until_minutes is not None and now < prev.override_until_minutes:
                # Keep forced condition active while updating alerts expiration
                prev.alerts = _generate_alerts(prev, now)
                continue
            self._states[zone_id] = self._generate_state(
                zone_id=zone_id,
                profile=profile,
                season=time_system.season,
                hour=time_system.hour,
                sun_progress=time_system.sun_progress,
                current_minutes=now,
                previous=prev,
            )
        return dict(self._states)

    def force_weather(
        self,
        zone_id: str,
        condition: WeatherCondition,
        time_system: TimeSystem,
        duration_hours: Optional[int] = 3,
    ) -> WeatherState:
        """Force a specific weather condition (for events, missions, or tests)."""
        key = zone_id.strip().lower()
        if key not in self._zones:
            self.register_zone(key)
        profile = self._zones[key]
        state = self._generate_state(
            zone_id=key,
            profile=profile,
            season=time_system.season,
            hour=time_system.hour,
            sun_progress=time_system.sun_progress,
            current_minutes=time_system.total_minutes,
            previous=self._states.get(key),
            forced_condition=condition,
        )
        if duration_hours is not None and duration_hours > 0:
            state.override_until_minutes = time_system.total_minutes + duration_hours * 60
        self._states[key] = state
        return state

    def get_state(self, zone_id: str = "default") -> WeatherState:
        key = zone_id.strip().lower()
        if key not in self._states:
            self.register_zone(key)
        return self._states[key]

    def get_modifiers(self, zone_id: str = "default") -> TransitActivityModifiers:
        return compute_modifiers(self.get_state(zone_id))

    def get_forecast(
        self,
        zone_id: str,
        time_system: TimeSystem,
        hours: int = 6,
    ) -> List[Dict[str, Any]]:
        """Non-mutating lookahead forecast using a cloned RNG state."""
        if hours <= 0:
            return []
        key = zone_id.strip().lower()
        if key not in self._zones:
            self.register_zone(key)
        profile = self._zones[key]

        temp_rng = random.Random()
        temp_rng.setstate(self._rng.getstate())
        orig_rng = self._rng
        self._rng = temp_rng
        try:
            sim_time = TimeSystem.from_dict(time_system.to_dict())
            prev = self._states.get(key)
            results: List[Dict[str, Any]] = []
            for _ in range(hours):
                sim_time.advance(60)
                st = self._generate_state(
                    zone_id=key,
                    profile=profile,
                    season=sim_time.season,
                    hour=sim_time.hour,
                    sun_progress=sim_time.sun_progress,
                    current_minutes=sim_time.total_minutes,
                    previous=prev,
                )
                prev = st
                results.append(
                    {
                        "time": sim_time.formatted_time("en"),
                        "hour": sim_time.hour,
                        "condition": st.condition.value,
                        "temperature_c": st.temperature_c,
                        "precipitation_mm_h": st.precipitation_mm_h,
                    }
                )
            return results
        finally:
            self._rng = orig_rng

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zones": list(self._zones.keys()),
            "states": {k: v.to_dict() for k, v in self._states.items()},
            "rng_state": repr(self._rng.getstate()),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherSystem":
        import ast

        zones = list(data.get("zones", ["default"]))
        obj = cls(zones=zones)
        obj._states = {k: WeatherState.from_dict(v) for k, v in data.get("states", {}).items()}
        rng_raw = data.get("rng_state")
        if rng_raw:
            obj._rng.setstate(ast.literal_eval(rng_raw))
        return obj
