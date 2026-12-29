"""Climate profiles and weather/time enums for Paradise (5,300 km² expansion)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Tuple


class Season(str, Enum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"

    @property
    def label_en(self) -> str:
        return self.value.capitalize()

    @property
    def label_fa(self) -> str:
        return {
            Season.SPRING: "بهار",
            Season.SUMMER: "تابستان",
            Season.AUTUMN: "پاییز",
            Season.WINTER: "زمستان",
        }[self]


class WeatherCondition(str, Enum):
    CLEAR = "clear"
    PARTLY_CLOUDY = "partly_cloudy"
    CLOUDY = "cloudy"
    LIGHT_RAIN = "light_rain"
    HEAVY_RAIN = "heavy_rain"
    THUNDERSTORM = "thunderstorm"
    FOG = "fog"
    DUST_STORM = "dust_storm"
    SNOW = "snow"
    HEATWAVE = "heatwave"
    WINDY = "windy"


class AlertLevel(str, Enum):
    NONE = "none"
    ADVISORY = "advisory"
    WATCH = "watch"
    WARNING = "warning"
    SEVERE = "severe"

    @property
    def priority(self) -> str:
        """Screen-reader live region priority."""
        return "assertive" if self in (AlertLevel.WARNING, AlertLevel.SEVERE) else "polite"


@dataclass(frozen=True)
class SeasonalClimateRange:
    temp_min_c: float
    temp_max_c: float
    humidity_min_pct: float
    humidity_max_pct: float
    wind_min_kmh: float
    wind_max_kmh: float
    condition_weights: Dict[WeatherCondition, float] = field(default_factory=dict)

    def normalized_weights(self) -> Tuple[Tuple[WeatherCondition, float], ...]:
        items = [(c, w) for c, w in self.condition_weights.items() if w > 0]
        total = sum(w for _, w in items)
        if total <= 0:
            return ((WeatherCondition.CLEAR, 1.0),)
        return tuple((c, w / total) for c, w in items)


@dataclass(frozen=True)
class ClimateProfile:
    zone_id: str
    name_en: str
    name_fa: str
    elevation_m: int
    diurnal_swing_c: float
    seasons: Dict[Season, SeasonalClimateRange]

    def for_season(self, season: Season) -> SeasonalClimateRange:
        return self.seasons[season]


def _default_seasons() -> Dict[Season, SeasonalClimateRange]:
    return {
        Season.SPRING: SeasonalClimateRange(
            temp_min_c=11.0,
            temp_max_c=24.0,
            humidity_min_pct=35.0,
            humidity_max_pct=70.0,
            wind_min_kmh=5.0,
            wind_max_kmh=24.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.30,
                WeatherCondition.PARTLY_CLOUDY: 0.28,
                WeatherCondition.CLOUDY: 0.14,
                WeatherCondition.LIGHT_RAIN: 0.14,
                WeatherCondition.HEAVY_RAIN: 0.04,
                WeatherCondition.THUNDERSTORM: 0.03,
                WeatherCondition.WINDY: 0.05,
                WeatherCondition.FOG: 0.02,
            },
        ),
        Season.SUMMER: SeasonalClimateRange(
            temp_min_c=21.0,
            temp_max_c=37.0,
            humidity_min_pct=20.0,
            humidity_max_pct=55.0,
            wind_min_kmh=4.0,
            wind_max_kmh=22.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.45,
                WeatherCondition.PARTLY_CLOUDY: 0.22,
                WeatherCondition.HEATWAVE: 0.14,
                WeatherCondition.WINDY: 0.08,
                WeatherCondition.DUST_STORM: 0.05,
                WeatherCondition.THUNDERSTORM: 0.03,
                WeatherCondition.CLOUDY: 0.03,
            },
        ),
        Season.AUTUMN: SeasonalClimateRange(
            temp_min_c=8.0,
            temp_max_c=20.0,
            humidity_min_pct=40.0,
            humidity_max_pct=78.0,
            wind_min_kmh=6.0,
            wind_max_kmh=28.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.20,
                WeatherCondition.PARTLY_CLOUDY: 0.24,
                WeatherCondition.CLOUDY: 0.20,
                WeatherCondition.LIGHT_RAIN: 0.16,
                WeatherCondition.HEAVY_RAIN: 0.06,
                WeatherCondition.FOG: 0.07,
                WeatherCondition.WINDY: 0.07,
            },
        ),
        Season.WINTER: SeasonalClimateRange(
            temp_min_c=-3.0,
            temp_max_c=9.0,
            humidity_min_pct=45.0,
            humidity_max_pct=85.0,
            wind_min_kmh=6.0,
            wind_max_kmh=30.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.18,
                WeatherCondition.PARTLY_CLOUDY: 0.18,
                WeatherCondition.CLOUDY: 0.22,
                WeatherCondition.LIGHT_RAIN: 0.12,
                WeatherCondition.SNOW: 0.15,
                WeatherCondition.FOG: 0.09,
                WeatherCondition.WINDY: 0.06,
            },
        ),
    }


def _coastal_seasons() -> Dict[Season, SeasonalClimateRange]:
    return {
        Season.SPRING: SeasonalClimateRange(
            temp_min_c=14.0,
            temp_max_c=23.0,
            humidity_min_pct=55.0,
            humidity_max_pct=82.0,
            wind_min_kmh=8.0,
            wind_max_kmh=28.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.24,
                WeatherCondition.PARTLY_CLOUDY: 0.30,
                WeatherCondition.CLOUDY: 0.16,
                WeatherCondition.LIGHT_RAIN: 0.12,
                WeatherCondition.FOG: 0.10,
                WeatherCondition.WINDY: 0.08,
            },
        ),
        Season.SUMMER: SeasonalClimateRange(
            temp_min_c=23.0,
            temp_max_c=33.0,
            humidity_min_pct=60.0,
            humidity_max_pct=88.0,
            wind_min_kmh=8.0,
            wind_max_kmh=30.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.30,
                WeatherCondition.PARTLY_CLOUDY: 0.28,
                WeatherCondition.CLOUDY: 0.10,
                WeatherCondition.LIGHT_RAIN: 0.08,
                WeatherCondition.THUNDERSTORM: 0.08,
                WeatherCondition.FOG: 0.06,
                WeatherCondition.WINDY: 0.10,
            },
        ),
        Season.AUTUMN: SeasonalClimateRange(
            temp_min_c=12.0,
            temp_max_c=21.0,
            humidity_min_pct=58.0,
            humidity_max_pct=86.0,
            wind_min_kmh=10.0,
            wind_max_kmh=35.0,
            condition_weights={
                WeatherCondition.PARTLY_CLOUDY: 0.22,
                WeatherCondition.CLOUDY: 0.22,
                WeatherCondition.LIGHT_RAIN: 0.18,
                WeatherCondition.HEAVY_RAIN: 0.10,
                WeatherCondition.THUNDERSTORM: 0.06,
                WeatherCondition.FOG: 0.10,
                WeatherCondition.WINDY: 0.12,
            },
        ),
        Season.WINTER: SeasonalClimateRange(
            temp_min_c=5.0,
            temp_max_c=13.0,
            humidity_min_pct=60.0,
            humidity_max_pct=90.0,
            wind_min_kmh=10.0,
            wind_max_kmh=38.0,
            condition_weights={
                WeatherCondition.CLOUDY: 0.26,
                WeatherCondition.LIGHT_RAIN: 0.24,
                WeatherCondition.HEAVY_RAIN: 0.12,
                WeatherCondition.FOG: 0.14,
                WeatherCondition.WINDY: 0.12,
                WeatherCondition.PARTLY_CLOUDY: 0.12,
            },
        ),
    }


def _mountain_seasons() -> Dict[Season, SeasonalClimateRange]:
    return {
        Season.SPRING: SeasonalClimateRange(
            temp_min_c=4.0,
            temp_max_c=17.0,
            humidity_min_pct=40.0,
            humidity_max_pct=78.0,
            wind_min_kmh=8.0,
            wind_max_kmh=32.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.22,
                WeatherCondition.PARTLY_CLOUDY: 0.25,
                WeatherCondition.CLOUDY: 0.18,
                WeatherCondition.LIGHT_RAIN: 0.14,
                WeatherCondition.SNOW: 0.06,
                WeatherCondition.FOG: 0.08,
                WeatherCondition.WINDY: 0.07,
            },
        ),
        Season.SUMMER: SeasonalClimateRange(
            temp_min_c=13.0,
            temp_max_c=27.0,
            humidity_min_pct=28.0,
            humidity_max_pct=60.0,
            wind_min_kmh=6.0,
            wind_max_kmh=26.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.42,
                WeatherCondition.PARTLY_CLOUDY: 0.26,
                WeatherCondition.CLOUDY: 0.08,
                WeatherCondition.THUNDERSTORM: 0.08,
                WeatherCondition.WINDY: 0.12,
                WeatherCondition.LIGHT_RAIN: 0.04,
            },
        ),
        Season.AUTUMN: SeasonalClimateRange(
            temp_min_c=1.0,
            temp_max_c=13.0,
            humidity_min_pct=45.0,
            humidity_max_pct=82.0,
            wind_min_kmh=10.0,
            wind_max_kmh=36.0,
            condition_weights={
                WeatherCondition.PARTLY_CLOUDY: 0.20,
                WeatherCondition.CLOUDY: 0.24,
                WeatherCondition.LIGHT_RAIN: 0.14,
                WeatherCondition.SNOW: 0.14,
                WeatherCondition.FOG: 0.14,
                WeatherCondition.WINDY: 0.14,
            },
        ),
        Season.WINTER: SeasonalClimateRange(
            temp_min_c=-12.0,
            temp_max_c=2.0,
            humidity_min_pct=50.0,
            humidity_max_pct=88.0,
            wind_min_kmh=10.0,
            wind_max_kmh=42.0,
            condition_weights={
                WeatherCondition.SNOW: 0.38,
                WeatherCondition.CLOUDY: 0.24,
                WeatherCondition.CLEAR: 0.14,
                WeatherCondition.FOG: 0.12,
                WeatherCondition.WINDY: 0.12,
            },
        ),
    }


def _desert_seasons() -> Dict[Season, SeasonalClimateRange]:
    return {
        Season.SPRING: SeasonalClimateRange(
            temp_min_c=15.0,
            temp_max_c=31.0,
            humidity_min_pct=15.0,
            humidity_max_pct=42.0,
            wind_min_kmh=8.0,
            wind_max_kmh=34.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.48,
                WeatherCondition.PARTLY_CLOUDY: 0.18,
                WeatherCondition.WINDY: 0.16,
                WeatherCondition.DUST_STORM: 0.12,
                WeatherCondition.HEATWAVE: 0.06,
            },
        ),
        Season.SUMMER: SeasonalClimateRange(
            temp_min_c=26.0,
            temp_max_c=45.0,
            humidity_min_pct=8.0,
            humidity_max_pct=28.0,
            wind_min_kmh=8.0,
            wind_max_kmh=38.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.40,
                WeatherCondition.HEATWAVE: 0.30,
                WeatherCondition.DUST_STORM: 0.18,
                WeatherCondition.WINDY: 0.12,
            },
        ),
        Season.AUTUMN: SeasonalClimateRange(
            temp_min_c=12.0,
            temp_max_c=27.0,
            humidity_min_pct=18.0,
            humidity_max_pct=45.0,
            wind_min_kmh=6.0,
            wind_max_kmh=28.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.50,
                WeatherCondition.PARTLY_CLOUDY: 0.22,
                WeatherCondition.WINDY: 0.14,
                WeatherCondition.DUST_STORM: 0.10,
                WeatherCondition.LIGHT_RAIN: 0.04,
            },
        ),
        Season.WINTER: SeasonalClimateRange(
            temp_min_c=1.0,
            temp_max_c=14.0,
            humidity_min_pct=25.0,
            humidity_max_pct=55.0,
            wind_min_kmh=6.0,
            wind_max_kmh=26.0,
            condition_weights={
                WeatherCondition.CLEAR: 0.48,
                WeatherCondition.PARTLY_CLOUDY: 0.26,
                WeatherCondition.CLOUDY: 0.10,
                WeatherCondition.WINDY: 0.10,
                WeatherCondition.LIGHT_RAIN: 0.06,
            },
        ),
    }


CLIMATE_PROFILES: Dict[str, ClimateProfile] = {
    "default": ClimateProfile(
        zone_id="default",
        name_en="Paradise Central",
        name_fa="مرکز پارادایس",
        elevation_m=120,
        diurnal_swing_c=9.0,
        seasons=_default_seasons(),
    ),
    "urban_core": ClimateProfile(
        zone_id="urban_core",
        name_en="Paradise Urban Core",
        name_fa="بافت مرکزی شهر پارادایس",
        elevation_m=95,
        diurnal_swing_c=7.5,
        seasons=_default_seasons(),
    ),
    "coastal": ClimateProfile(
        zone_id="coastal",
        name_en="Paradise Coastline",
        name_fa="نوار ساحلی پارادایس",
        elevation_m=12,
        diurnal_swing_c=5.5,
        seasons=_coastal_seasons(),
    ),
    "mountain_north": ClimateProfile(
        zone_id="mountain_north",
        name_en="Northern Highlands",
        name_fa="ارتفاعات شمالی",
        elevation_m=1850,
        diurnal_swing_c=11.0,
        seasons=_mountain_seasons(),
    ),
    "desert_east": ClimateProfile(
        zone_id="desert_east",
        name_en="Eastern Arid Basin",
        name_fa="حوضه خشک شرقی",
        elevation_m=420,
        diurnal_swing_c=14.0,
        seasons=_desert_seasons(),
    ),
}


def get_climate_profile(zone_id: str) -> ClimateProfile:
    """Return the climate profile for a zone, falling back to 'default'."""
    key = (zone_id or "default").strip().lower()
    return CLIMATE_PROFILES.get(key, CLIMATE_PROFILES["default"])
