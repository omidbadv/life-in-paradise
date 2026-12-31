"""Core types, Decimal helpers, and bilingual text primitives for Package 06."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, Literal

SCHEMA_VERSION: int = 1
FICTIONAL_SIMULATION_NOTICE = (
    "Strictly fictional in-world game simulation. All disasters, alerts, "
    "grants, insurance impacts, and recovery actions are synthetic gameplay "
    "mechanics and do not constitute real-world emergency, medical, or legal advice."
)

Language = Literal["en", "fa"]
AriaLive = Literal["polite", "assertive"]


def D(value: Any) -> Decimal:
    """Convert numeric or string values safely into Decimal."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("Boolean cannot be converted to Decimal")
    return Decimal(str(value))


def q2(value: Any) -> Decimal:
    """Quantize a Decimal to 2 decimal places using ROUND_HALF_UP."""
    return D(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a numeric value into [low, high]."""
    return max(low, min(high, value))


def direction_for_lang(lang: str) -> Literal["ltr", "rtl"]:
    """Return HTML/accessibility text direction for the selected language."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass(frozen=True)
class LocalizedText:
    """Bilingual English / Persian message container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))


class DisasterType(str, Enum):
    FLOOD = "flood"
    DROUGHT = "drought"
    STORM = "storm"
    HEATWAVE = "heatwave"
    EXTREME_COLD = "extreme_cold"
    HEAVY_PRECIPITATION = "heavy_precipitation"
    WILDFIRE = "wildfire"
    URBAN_SUBSIDENCE = "urban_ground_subsidence"
    LANDSLIDE = "landslide"
    WATER_SOURCE_DISRUPTION = "water_source_disruption"
    POWER_GRID_DISRUPTION = "power_grid_disruption"


class CrisisStatus(str, Enum):
    MONITORING = "monitoring"
    ACTIVE = "active"
    RECOVERY = "recovery"
    CLOSED = "closed"


class AlertSeverity(str, Enum):
    ADVISORY = "advisory"
    WATCH = "watch"
    WARNING = "warning"
    CRITICAL = "critical"

    @property
    def aria_live(self) -> AriaLive:
        if self in (AlertSeverity.WARNING, AlertSeverity.CRITICAL):
            return "assertive"
        return "polite"


@dataclass
class DistrictState:
    """Minimal representation of a fictional city district."""

    district_id: str
    name: LocalizedText
    population: int
    elevation_m: float
    drainage_quality: float  # 0..100
    infrastructure_health: float  # 0..100
    green_cover_pct: float  # 0..100
    hospital_capacity: int
    power_demand_mw: Decimal
    water_demand_m3_day: Decimal
    alternate_routes: int
    vulnerable_index: float = 50.0  # computed dynamically 0..100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "district_id": self.district_id,
            "name": self.name.to_dict(),
            "population": self.population,
            "elevation_m": self.elevation_m,
            "drainage_quality": round(self.drainage_quality, 2),
            "infrastructure_health": round(self.infrastructure_health, 2),
            "green_cover_pct": round(self.green_cover_pct, 2),
            "hospital_capacity": self.hospital_capacity,
            "power_demand_mw": str(q2(self.power_demand_mw)),
            "water_demand_m3_day": str(q2(self.water_demand_m3_day)),
            "alternate_routes": self.alternate_routes,
            "vulnerable_index": round(self.vulnerable_index, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DistrictState":
        return cls(
            district_id=str(data["district_id"]),
            name=LocalizedText.from_dict(data["name"]),
            population=int(data["population"]),
            elevation_m=float(data["elevation_m"]),
            drainage_quality=float(data["drainage_quality"]),
            infrastructure_health=float(data["infrastructure_health"]),
            green_cover_pct=float(data["green_cover_pct"]),
            hospital_capacity=int(data["hospital_capacity"]),
            power_demand_mw=D(data["power_demand_mw"]),
            water_demand_m3_day=D(data["water_demand_m3_day"]),
            alternate_routes=int(data["alternate_routes"]),
            vulnerable_index=float(data.get("vulnerable_index", 50.0)),
        )


@dataclass
class SimulationEventRecord:
    """Generic persisted event history entry."""

    event_id: str
    tick: int
    category: str
    summary: LocalizedText
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "tick": self.tick,
            "category": self.category,
            "summary": self.summary.to_dict(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SimulationEventRecord":
        return cls(
            event_id=str(data["event_id"]),
            tick=int(data["tick"]),
            category=str(data["category"]),
            summary=LocalizedText.from_dict(data["summary"]),
            metadata=dict(data.get("metadata", {})),
        )
