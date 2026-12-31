"""Package 02: Climate, Weather & Water Resource Management for Life in Paradise."""

from .adapters import EcologyAdapterHub
from .agriculture_climate import AgricultureClimateSystem, CropProfile, create_default_agriculture
from .climate import RegionalClimate, WeatherSnapshot, create_default_regions
from .demo import run_drought_cascade_demo
from .schema import (
    AccessibleMessage,
    CharacterProfile,
    LocalizedText,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    lang_dir,
)
from .simulation import EcologyClimateWaterSimulation
from .urban_water import PipeRepairTicket, TreatmentPlant, UrbanWaterAuthority, create_default_urban_authority
from .water_quality import FictionalPollutantIncident, WaterQualityMonitor, create_default_water_quality
from .water_resources import WaterBody, WaterResourceNetwork, create_default_water_resources
from .weather_events import WEATHER_EVENT_TYPES, WeatherEvent, WeatherEventManager
from .world_impacts import WorldImpactReport, compute_world_impacts

__all__ = [
    "SCHEMA_VERSION",
    "WEATHER_EVENT_TYPES",
    "AccessibleMessage",
    "AgricultureClimateSystem",
    "CharacterProfile",
    "CropProfile",
    "EcologyAdapterHub",
    "EcologyClimateWaterSimulation",
    "FictionalPollutantIncident",
    "LocalizedText",
    "PipeRepairTicket",
    "RegionalClimate",
    "TreatmentPlant",
    "UrbanWaterAuthority",
    "WaterBody",
    "WaterQualityMonitor",
    "WaterResourceNetwork",
    "WeatherEvent",
    "WeatherEventManager",
    "WeatherSnapshot",
    "WorldImpactReport",
    "apply_delta",
    "compute_delta",
    "compute_world_impacts",
    "create_default_agriculture",
    "create_default_regions",
    "create_default_urban_authority",
    "create_default_water_quality",
    "create_default_water_resources",
    "lang_dir",
    "run_drought_cascade_demo",
]
