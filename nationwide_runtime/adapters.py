"""Standalone adapters interoperable with ``weather_time``, ``jobs_sim``,
``driving_sim``, and ``sound_gen``.

Each adapter works immediately with zero external dependencies and can be
replaced or extended with the repository's full subsystem packages.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Any, Callable, Dict, List, Optional, Tuple

from country_map.models import (
    ClimateZone,
    CountryMap,
    LocalizedText,
    RouteSegment,
    Settlement,
    SettlementType,
    TransportMode,
)
from country_map.routing import RoutePlan


# ---------------------------------------------------------------------------
# 1. Time & Per-Region Weather/Climate (compatible with weather_time/)
# ---------------------------------------------------------------------------

_SEASON_NAMES: List[Tuple[str, str, str]] = [
    ("spring", "بهار", "Spring"),
    ("summer", "تابستان", "Summer"),
    ("autumn", "پاییز", "Autumn"),
    ("winter", "زمستان", "Winter"),
]

_WEATHER_SPECS: Dict[str, Tuple[str, str, float, float, Optional[Tuple[str, str]]]] = {
    # condition: (fa, en, visibility_factor, grip_factor, optional_alert_fa_en)
    "clear": ("صاف", "Clear", 1.0, 1.0, None),
    "wind": ("باد شدید", "Windy", 0.9, 0.92, None),
    "rain": ("بارانی", "Rain", 0.72, 0.74, None),
    "heavy_rain": (
        "باران شدید",
        "Heavy rain",
        0.52,
        0.58,
        ("هشدار لغزندگی و دید محدود بر اثر بارش شدید", "Alert: slippery roads and low visibility due to heavy rain"),
    ),
    "fog": (
        "مه‌آلود",
        "Fog",
        0.42,
        0.85,
        ("هشدار کاهش دید شدید بر اثر مه", "Alert: severely reduced visibility due to fog"),
    ),
    "snow": (
        "برفی",
        "Snow",
        0.5,
        0.45,
        ("هشدار یخبندان و لغزندگی شدید در محورهای کوهستانی", "Alert: icy roads and low grip in alpine routes"),
    ),
    "sandstorm": (
        "طوفان شن",
        "Sandstorm",
        0.35,
        0.72,
        ("هشدار طوفان شن و کاهش شدید دید در کویر", "Alert: sandstorm with severely reduced visibility"),
    ),
    "heatwave": (
        "موج گرما",
        "Heatwave",
        0.92,
        0.94,
        ("هشدار گرمای شدید؛ مصرف آب و احتیاط توصیه می‌شود", "Alert: extreme heatwave; stay hydrated and cautious"),
    ),
}

_ZONE_WEATHER_POOL: Dict[ClimateZone, List[str]] = {
    ClimateZone.URBAN_CORE: ["clear", "clear", "rain", "wind", "fog", "heavy_rain"],
    ClimateZone.COASTAL: ["clear", "rain", "heavy_rain", "fog", "wind", "clear"],
    ClimateZone.MOUNTAIN_NORTH: ["clear", "snow", "snow", "fog", "wind", "rain"],
    ClimateZone.DESERT_EAST: ["clear", "clear", "heatwave", "wind", "sandstorm", "clear"],
    ClimateZone.DEFAULT: ["clear", "clear", "rain", "wind", "fog", "clear"],
}

_ZONE_BASE_TEMP_C: Dict[ClimateZone, Dict[str, float]] = {
    ClimateZone.URBAN_CORE: {"spring": 19.0, "summer": 31.0, "autumn": 17.0, "winter": 6.0},
    ClimateZone.COASTAL: {"spring": 20.0, "summer": 29.0, "autumn": 19.0, "winter": 11.0},
    ClimateZone.MOUNTAIN_NORTH: {"spring": 10.0, "summer": 20.0, "autumn": 8.0, "winter": -4.0},
    ClimateZone.DESERT_EAST: {"spring": 25.0, "summer": 41.0, "autumn": 22.0, "winter": 9.0},
    ClimateZone.DEFAULT: {"spring": 18.0, "summer": 29.0, "autumn": 16.0, "winter": 5.0},
}


@dataclass
class RegionalWeather:
    """Weather snapshot for one province/climate zone."""

    province_id: str
    climate_zone: ClimateZone
    condition: str
    condition_label: LocalizedText
    temperature_c: float
    visibility_factor: float
    road_grip_factor: float
    alert: Optional[LocalizedText] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "climate_zone": self.climate_zone.value,
            "condition": self.condition,
            "condition_label": self.condition_label.to_dict(),
            "temperature_c": round(self.temperature_c, 1),
            "visibility_factor": round(self.visibility_factor, 2),
            "road_grip_factor": round(self.road_grip_factor, 2),
            "alert": self.alert.to_dict() if self.alert else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegionalWeather":
        alert_raw = data.get("alert")
        return cls(
            province_id=str(data["province_id"]),
            climate_zone=ClimateZone(data["climate_zone"]),
            condition=str(data["condition"]),
            condition_label=LocalizedText.from_dict(data["condition_label"]),
            temperature_c=float(data["temperature_c"]),
            visibility_factor=float(data["visibility_factor"]),
            road_grip_factor=float(data["road_grip_factor"]),
            alert=LocalizedText.from_dict(alert_raw) if alert_raw else None,
        )


class TimeWeatherAdapter:
    """Built-in deterministic clock & per-region weather simulator."""

    def __init__(self, country_map: CountryMap, seed: int = 42) -> None:
        self.country_map = country_map
        self.seed = seed
        self._rng = random.Random(seed + 101)
        self.tick: int = 0
        self.total_minutes: int = 8 * 60  # Day 1, 08:00
        self._last_weather_bucket: int = -1
        self.weather_by_province: Dict[str, RegionalWeather] = {}
        self.refresh_weather(force=True)

    @property
    def day(self) -> int:
        return (self.total_minutes // (24 * 60)) + 1

    @property
    def hour(self) -> int:
        return (self.total_minutes // 60) % 24

    @property
    def minute(self) -> int:
        return self.total_minutes % 60

    @property
    def season_index(self) -> int:
        return ((self.day - 1) // 30) % 4

    @property
    def season_code(self) -> str:
        return _SEASON_NAMES[self.season_index][0]

    @property
    def season_label(self) -> LocalizedText:
        _, fa, en = _SEASON_NAMES[self.season_index]
        return LocalizedText(fa=fa, en=en)

    @property
    def is_rush_hour(self) -> bool:
        return (7 <= self.hour <= 9) or (17 <= self.hour <= 19)

    def formatted_time(self, lang: str = "fa") -> str:
        if lang.lower().startswith("fa"):
            return f"روز {self.day}، {self.season_label.fa}، ساعت {self.hour:02d}:{self.minute:02d}"
        return f"Day {self.day}, {self.season_label.en}, {self.hour:02d}:{self.minute:02d}"

    def advance(self, minutes: int) -> List[Tuple[str, RegionalWeather, RegionalWeather]]:
        """Advance clock by ``minutes`` and return changed ``(province_id, old, new)`` entries."""
        if minutes < 0:
            raise ValueError("minutes must be non-negative")
        self.tick += 1
        self.total_minutes += minutes
        return self.refresh_weather(force=False)

    def refresh_weather(self, force: bool = False) -> List[Tuple[str, RegionalWeather, RegionalWeather]]:
        """Update per-province weather every 3 in-game hours (or when forced)."""
        bucket = self.total_minutes // 180
        if not force and bucket == self._last_weather_bucket:
            return []
        self._last_weather_bucket = bucket
        changes: List[Tuple[str, RegionalWeather, RegionalWeather]] = []
        season = self.season_code

        for pid, province in self.country_map.provinces.items():
            zone = province.climate_zone
            pool = _ZONE_WEATHER_POOL[zone]
            cond = self._rng.choice(pool)
            cond_fa, cond_en, vis, grip, alert_pair = _WEATHER_SPECS[cond]
            base_temp = _ZONE_BASE_TEMP_C[zone][season]
            diurnal = -4.0 if (self.hour < 6 or self.hour >= 21) else (3.5 if 12 <= self.hour <= 16 else 0.0)
            temp_c = base_temp + diurnal + self._rng.uniform(-2.0, 2.0)

            new_weather = RegionalWeather(
                province_id=pid,
                climate_zone=zone,
                condition=cond,
                condition_label=LocalizedText(fa=cond_fa, en=cond_en),
                temperature_c=round(temp_c, 1),
                visibility_factor=vis,
                road_grip_factor=grip,
                alert=LocalizedText(fa=alert_pair[0], en=alert_pair[1]) if alert_pair else None,
            )
            old_weather = self.weather_by_province.get(pid)
            self.weather_by_province[pid] = new_weather
            if old_weather and (
                old_weather.condition != new_weather.condition
                or (old_weather.alert is None) != (new_weather.alert is None)
            ):
                changes.append((pid, old_weather, new_weather))
        return changes

    def get_weather(self, province_id: str) -> RegionalWeather:
        return self.weather_by_province[province_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seed": self.seed,
            "tick": self.tick,
            "total_minutes": self.total_minutes,
            "last_weather_bucket": self._last_weather_bucket,
            "weather_by_province": {k: v.to_dict() for k, v in self.weather_by_province.items()},
        }

    @classmethod
    def from_dict(cls, country_map: CountryMap, data: Dict[str, Any]) -> "TimeWeatherAdapter":
        obj = cls(country_map, seed=int(data.get("seed", 42)))
        obj.tick = int(data.get("tick", 0))
        obj.total_minutes = int(data.get("total_minutes", 480))
        obj._last_weather_bucket = int(data.get("last_weather_bucket", -1))
        obj.weather_by_province = {
            k: RegionalWeather.from_dict(v)
            for k, v in data.get("weather_by_province", {}).items()
        }
        return obj


# ---------------------------------------------------------------------------
# 2. Nationwide Job Market & Shifts (compatible with jobs_sim/)
# ---------------------------------------------------------------------------

_JOB_TEMPLATES: List[Tuple[str, str, str, float, int]] = [
    # category, title_fa, title_en, base_hourly_wage, shift_hours
    ("transit", "راننده متروباس", "Metrobus Driver", 18.0, 6),
    ("delivery", "پیک شهری و بین‌شهری", "City & Intercity Courier", 16.0, 5),
    ("medical", "هماهنگ‌کننده پذیرش بیمارستان", "Hospital Intake Coordinator", 22.0, 8),
    ("retail", "مسئول فروش و پشتیبانی", "Retail Sales Associate", 13.5, 6),
    ("mechanical", "تکنسین تعمیرگاه", "Garage Technician", 20.0, 7),
    ("hospitality", "میزبان رستوران", "Restaurant Host", 14.0, 5),
]

_SETTLEMENT_WAGE_MULT: Dict[SettlementType, float] = {
    SettlementType.CAPITAL: 1.35,
    SettlementType.MAJOR_CITY: 1.18,
    SettlementType.CITY: 1.05,
    SettlementType.SATELLITE_TOWN: 0.95,
}


@dataclass
class JobListing:
    """Single regional job opening with dynamic demand & wage multiplier."""

    job_id: str
    province_id: str
    settlement_id: str
    category: str
    title: LocalizedText
    base_hourly_wage: float
    demand_multiplier: float
    effective_hourly_wage: float
    shift_hours: int
    weather_bonus_applied: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "province_id": self.province_id,
            "settlement_id": self.settlement_id,
            "category": self.category,
            "title": self.title.to_dict(),
            "base_hourly_wage": round(self.base_hourly_wage, 2),
            "demand_multiplier": round(self.demand_multiplier, 2),
            "effective_hourly_wage": round(self.effective_hourly_wage, 2),
            "shift_hours": self.shift_hours,
            "weather_bonus_applied": self.weather_bonus_applied,
        }


class JobsMarketAdapter:
    """Nationwide job board computing dynamic multipliers by city size, weather, and hour."""

    def __init__(self, country_map: CountryMap) -> None:
        self.country_map = country_map

    def list_jobs(
        self,
        weather_adapter: TimeWeatherAdapter,
        province_id: Optional[str] = None,
        settlement_id: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[JobListing]:
        listings: List[JobListing] = []
        hour = weather_adapter.hour
        is_night = hour >= 20 or hour < 6
        is_rush = weather_adapter.is_rush_hour

        for sid, settlement in self.country_map.settlements.items():
            if settlement_id and sid != settlement_id:
                continue
            if province_id and settlement.province_id != province_id:
                continue
            weather = weather_adapter.get_weather(settlement.province_id)
            city_mult = _SETTLEMENT_WAGE_MULT[settlement.settlement_type]
            adverse_weather = weather.condition in ("rain", "heavy_rain", "snow", "fog", "sandstorm", "heatwave")

            for idx, (cat, title_fa, title_en, base_wage, shift_h) in enumerate(_JOB_TEMPLATES):
                if category and cat != category:
                    continue
                mult = city_mult
                weather_bonus = False
                if adverse_weather and cat in ("delivery", "transit", "medical", "mechanical"):
                    mult += 0.18
                    weather_bonus = True
                if is_rush and cat in ("transit", "delivery", "hospitality"):
                    mult += 0.12
                if is_night and cat in ("medical", "transit", "delivery"):
                    mult += 0.15
                eff_wage = round(base_wage * mult, 2)
                listings.append(
                    JobListing(
                        job_id=f"job_{sid}_{cat}_{idx + 1}",
                        province_id=settlement.province_id,
                        settlement_id=sid,
                        category=cat,
                        title=LocalizedText(
                            fa=f"{title_fa} ({settlement.name.fa})",
                            en=f"{title_en} ({settlement.name.en})",
                        ),
                        base_hourly_wage=base_wage,
                        demand_multiplier=round(mult, 2),
                        effective_hourly_wage=eff_wage,
                        shift_hours=shift_h,
                        weather_bonus_applied=weather_bonus,
                    )
                )
        return listings


# ---------------------------------------------------------------------------
# 3. Driving & Transit Adapter (compatible with driving_sim/)
# ---------------------------------------------------------------------------

@dataclass
class TripReport:
    """Outcome of executing a route through :class:`DrivingTransitAdapter`."""

    route_plan: RoutePlan
    effective_minutes: float
    fuel_or_energy_used: float
    safety_warnings: List[LocalizedText] = field(default_factory=list)
    entered_provinces: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "route_plan": self.route_plan.to_dict(),
            "effective_minutes": round(self.effective_minutes, 1),
            "fuel_or_energy_used": round(self.fuel_or_energy_used, 2),
            "safety_warnings": [w.to_dict() for w in self.safety_warnings],
            "entered_provinces": list(self.entered_provinces),
        }


class DrivingTransitAdapter:
    """Computes weather/grip/rush-hour speed penalties and executes trips."""

    def __init__(self, country_map: CountryMap) -> None:
        self.country_map = country_map

    def speed_multiplier(
        self,
        segment: RouteSegment,
        mode: TransportMode,
        weather_adapter: TimeWeatherAdapter,
    ) -> float:
        """Compute live speed multiplier in [0.30, 1.0] for a segment & mode."""
        node = self.country_map.get_node(segment.from_node)
        weather = weather_adapter.get_weather(node.province_id)
        mult = 1.0

        # Weather visibility & grip impacts
        if mode in (TransportMode.CAR, TransportMode.MOTORCYCLE, TransportMode.INTERCITY_BUS):
            mult *= (0.55 * weather.road_grip_factor) + (0.45 * weather.visibility_factor)
        elif mode == TransportMode.BICYCLE:
            mult *= (0.45 * weather.road_grip_factor) + (0.55 * weather.visibility_factor)
        elif mode == TransportMode.AIR:
            mult *= 0.65 + (0.35 * weather.visibility_factor)
        elif mode in (TransportMode.METROBUS, TransportMode.METRO, TransportMode.RAIL):
            mult *= 0.85 + (0.15 * weather.visibility_factor)
        elif mode == TransportMode.FERRY:
            mult *= 0.7 + (0.3 * weather.visibility_factor)

        # Rush-hour congestion for road surface traffic
        if weather_adapter.is_rush_hour and mode in (
            TransportMode.CAR,
            TransportMode.MOTORCYCLE,
            TransportMode.INTERCITY_BUS,
            TransportMode.METROBUS,
        ):
            mult *= 0.78

        return max(0.30, min(1.0, mult))

    def execute_trip(
        self,
        route_plan: RoutePlan,
        weather_adapter: TimeWeatherAdapter,
    ) -> TripReport:
        warnings: List[LocalizedText] = []
        entered_provinces: List[str] = []
        fuel_used = 0.0
        seen_provs = set()

        for step in route_plan.steps:
            to_info = self.country_map.get_node(step.to_node)
            if to_info.province_id not in seen_provs:
                seen_provs.add(to_info.province_id)
                entered_provinces.append(to_info.province_id)
            weather = weather_adapter.get_weather(to_info.province_id)
            if weather.alert and weather.alert not in warnings:
                warnings.append(weather.alert)
            if step.mode == TransportMode.CAR:
                fuel_used += step.distance_km * 0.08
            elif step.mode == TransportMode.MOTORCYCLE:
                fuel_used += step.distance_km * 0.04
            elif step.mode == TransportMode.BICYCLE:
                fuel_used += step.distance_km * 0.02  # energy unit proxy

        if weather_adapter.is_rush_hour and any(
            m in (TransportMode.CAR, TransportMode.MOTORCYCLE, TransportMode.METROBUS, TransportMode.INTERCITY_BUS)
            for m in route_plan.modes_used
        ):
            warnings.append(
                LocalizedText(
                    fa="ترافیک ساعات اوج اعمال شده است.",
                    en="Rush-hour traffic penalty applied.",
                )
            )

        return TripReport(
            route_plan=route_plan,
            effective_minutes=round(route_plan.estimated_minutes, 1),
            fuel_or_energy_used=round(fuel_used, 2),
            safety_warnings=warnings,
            entered_provinces=entered_provinces,
        )


# ---------------------------------------------------------------------------
# 4. Procedural Audio Event Bus (compatible with sound_gen/)
# ---------------------------------------------------------------------------

DEFAULT_SOUND_KEYS: Dict[str, str] = {
    "region_enter": "sfx_region_transition_chime",
    "weather_change": "sfx_weather_ambient_shift",
    "weather_alert": "sfx_alert_weather_urgent",
    "trip_start": "sfx_engine_or_boarding_start",
    "transit_arrival": "sfx_transit_station_bell",
    "trip_complete": "sfx_trip_arrived_soft",
    "job_shift_start": "sfx_job_clock_in",
    "job_shift_end": "sfx_job_clock_out_cash",
    "system_alert": "sfx_system_notice",
}


@dataclass
class AudioEvent:
    """Published audio event ready for ``sound_gen`` consumers."""

    tick: int
    event_type: str
    sound_key: str
    province_id: Optional[str]
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "event_type": self.event_type,
            "sound_key": self.sound_key,
            "province_id": self.province_id,
            "payload": dict(self.payload),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioEvent":
        return cls(
            tick=int(data["tick"]),
            event_type=str(data["event_type"]),
            sound_key=str(data["sound_key"]),
            province_id=data.get("province_id"),
            payload=dict(data.get("payload", {})),
        )


class AudioEventBus:
    """Lightweight event bus mapping nationwide events to procedural sound keys."""

    def __init__(self, max_events: int = 200) -> None:
        self.max_events = max_events
        self._listeners: List[Callable[[AudioEvent], None]] = []
        self.events: List[AudioEvent] = []

    def subscribe(self, listener: Callable[[AudioEvent], None]) -> None:
        self._listeners.append(listener)

    def publish(
        self,
        tick: int,
        event_type: str,
        province_id: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        sound_key_override: Optional[str] = None,
    ) -> AudioEvent:
        sound_key = sound_key_override or DEFAULT_SOUND_KEYS.get(event_type, "sfx_generic_cue")
        event = AudioEvent(
            tick=tick,
            event_type=event_type,
            sound_key=sound_key,
            province_id=province_id,
            payload=dict(payload or {}),
        )
        self.events.append(event)
        if len(self.events) > self.max_events:
            self.events = self.events[-self.max_events :]
        for listener in self._listeners:
            listener(event)
        return event

    def to_dict(self) -> Dict[str, Any]:
        return {
            "max_events": self.max_events,
            "events": [e.to_dict() for e in self.events],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioEventBus":
        bus = cls(max_events=int(data.get("max_events", 200)))
        bus.events = [AudioEvent.from_dict(e) for e in data.get("events", [])]
        return bus
