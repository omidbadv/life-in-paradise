"""Public API for the Life in Paradise weather and time system."""

from .announcements import (
    announce_alerts,
    announce_snapshot,
    announce_time,
    announce_transit_impact,
    announce_transition,
    announce_weather,
    build_live_region_event,
    condition_label,
)
from .climate_profiles import (
    CLIMATE_PROFILES,
    AlertLevel,
    ClimateProfile,
    Season,
    SeasonalClimateRange,
    WeatherCondition,
    get_climate_profile,
)
from .integration import SCHEMA_VERSION, WeatherTimeManager
from .time_system import DayPhase, TimeSnapshot, TimeSystem
from .weather_system import (
    TransitActivityModifiers,
    WeatherAlert,
    WeatherState,
    WeatherSystem,
    compute_feels_like,
    compute_modifiers,
)

__all__ = [
    "AlertLevel",
    "CLIMATE_PROFILES",
    "ClimateProfile",
    "DayPhase",
    "SCHEMA_VERSION",
    "Season",
    "SeasonalClimateRange",
    "TimeSnapshot",
    "TimeSystem",
    "TransitActivityModifiers",
    "WeatherAlert",
    "WeatherCondition",
    "WeatherState",
    "WeatherSystem",
    "WeatherTimeManager",
    "announce_alerts",
    "announce_snapshot",
    "announce_time",
    "announce_transit_impact",
    "announce_transition",
    "announce_weather",
    "build_live_region_event",
    "compute_feels_like",
    "compute_modifiers",
    "condition_label",
    "get_climate_profile",
]
