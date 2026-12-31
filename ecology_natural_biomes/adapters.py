"""Adapter hooks connecting ecology_natural_biomes to city map, weather/time, tourism, and geography hierarchy."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional

from .models import (
    DEFAULT_PROVINCE_COUNT,
    DEFAULT_STATE_COUNT,
    PARADISE_PROVINCE_ID,
    Season,
    to_decimal,
)


@dataclass
class HierarchyRef:
    """Reference into the 500 provinces + 500 states + Paradise Province hierarchy."""

    province_id: str
    state_id: str
    is_paradise_province: bool = False
    province_index: int = 0
    state_index: int = 0

    def validate(
        self,
        max_provinces: int = DEFAULT_PROVINCE_COUNT,
        max_states: int = DEFAULT_STATE_COUNT,
    ) -> bool:
        if self.is_paradise_province or self.province_id == PARADISE_PROVINCE_ID:
            return True
        return (
            0 <= self.province_index < max_provinces
            and 0 <= self.state_index < max_states
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "state_id": self.state_id,
            "is_paradise_province": self.is_paradise_province,
            "province_index": self.province_index,
            "state_index": self.state_index,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HierarchyRef":
        return cls(
            province_id=str(data["province_id"]),
            state_id=str(data["state_id"]),
            is_paradise_province=bool(data.get("is_paradise_province", False)),
            province_index=int(data.get("province_index", 0)),
            state_index=int(data.get("state_index", 0)),
        )


@dataclass
class GeographyHierarchyIndex:
    """Lightweight validator preserving the 500/500/Paradise hierarchy."""

    province_count: int = DEFAULT_PROVINCE_COUNT
    state_count: int = DEFAULT_STATE_COUNT
    paradise_province_id: str = PARADISE_PROVINCE_ID

    def make_ref(
        self,
        province_index: int,
        state_index: int,
        *,
        is_paradise: bool = False,
    ) -> HierarchyRef:
        if is_paradise:
            return HierarchyRef(
                province_id=self.paradise_province_id,
                state_id=f"{self.paradise_province_id}-state-{state_index:03d}",
                is_paradise_province=True,
                province_index=province_index,
                state_index=state_index,
            )
        ref = HierarchyRef(
            province_id=f"prov-{province_index:03d}",
            state_id=f"state-{state_index:03d}",
            is_paradise_province=False,
            province_index=province_index,
            state_index=state_index,
        )
        if not ref.validate(self.province_count, self.state_count):
            raise ValueError(
                f"Hierarchy index out of range: province={province_index}, state={state_index}"
            )
        return ref

    def summary(self) -> Dict[str, Any]:
        return {
            "provinces": self.province_count,
            "states": self.state_count,
            "paradise_province": self.paradise_province_id,
            "total_top_level_regions": self.province_count + 1,
        }


class CityMapAdapter:
    """Hook linking natural geography features to city map nodes and transit corridors."""

    def __init__(self, resolver: Optional[Callable[[str], Dict[str, Any]]] = None) -> None:
        self._resolver = resolver
        self.linked_nodes: Dict[str, str] = {}

    def link_feature_to_city(self, feature_id: str, city_node_id: str) -> None:
        self.linked_nodes[feature_id] = city_node_id

    def get_city_context(self, feature_id: str) -> Optional[Dict[str, Any]]:
        city_id = self.linked_nodes.get(feature_id)
        if not city_id:
            return None
        if self._resolver:
            return self._resolver(city_id)
        return {"city_node_id": city_id, "feature_id": feature_id}

    def to_dict(self) -> Dict[str, Any]:
        return {"linked_nodes": dict(self.linked_nodes)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CityMapAdapter":
        adapter = cls()
        adapter.linked_nodes = dict(data.get("linked_nodes", {}))
        return adapter


@dataclass
class WeatherSnapshot:
    """Point-in-time weather/time snapshot supplied by the weather engine."""

    tick: int
    day_of_year: int
    season: Season
    rainfall_mm: float
    temperature_c: float
    humidity_pct: float
    is_drought: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "day_of_year": self.day_of_year,
            "season": self.season.value,
            "rainfall_mm": round(self.rainfall_mm, 3),
            "temperature_c": round(self.temperature_c, 2),
            "humidity_pct": round(self.humidity_pct, 2),
            "is_drought": self.is_drought,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherSnapshot":
        return cls(
            tick=int(data["tick"]),
            day_of_year=int(data["day_of_year"]),
            season=Season(data["season"]),
            rainfall_mm=float(data["rainfall_mm"]),
            temperature_c=float(data["temperature_c"]),
            humidity_pct=float(data["humidity_pct"]),
            is_drought=bool(data.get("is_drought", False)),
        )


class WeatherTimeAdapter:
    """Hook exposing seasonal weather signals and manual drought/rainfall overrides."""

    def __init__(self, provider: Optional[Callable[[int], WeatherSnapshot]] = None) -> None:
        self._provider = provider
        self.override_mode: str = "normal"  # "normal", "rain", "drought"

    def set_mode(self, mode: str) -> None:
        if mode not in ("normal", "rain", "drought"):
            raise ValueError(f"Unsupported weather mode: {mode}")
        self.override_mode = mode

    def sample(self, tick: int) -> WeatherSnapshot:
        day = tick % 360
        season = Season.from_day(day)
        if self._provider and self.override_mode == "normal":
            return self._provider(tick)

        seasonal_rain = {
            Season.SPRING: 12.0,
            Season.SUMMER: 5.0,
            Season.AUTUMN: 10.0,
            Season.WINTER: 14.0,
        }[season]
        seasonal_temp = {
            Season.SPRING: 16.0,
            Season.SUMMER: 28.0,
            Season.AUTUMN: 14.0,
            Season.WINTER: 5.0,
        }[season]
        seasonal_humidity = {
            Season.SPRING: 62.0,
            Season.SUMMER: 42.0,
            Season.AUTUMN: 60.0,
            Season.WINTER: 70.0,
        }[season]

        is_drought = False
        if self.override_mode == "drought":
            seasonal_rain *= 0.08
            seasonal_temp += 7.0
            seasonal_humidity = max(12.0, seasonal_humidity - 30.0)
            is_drought = True
        elif self.override_mode == "rain":
            seasonal_rain *= 2.8
            seasonal_temp -= 2.0
            seasonal_humidity = min(98.0, seasonal_humidity + 24.0)

        return WeatherSnapshot(
            tick=tick,
            day_of_year=day,
            season=season,
            rainfall_mm=round(seasonal_rain, 3),
            temperature_c=round(seasonal_temp, 2),
            humidity_pct=round(seasonal_humidity, 2),
            is_drought=is_drought,
        )


class TourismAdapter:
    """Hook bridging ecotourism revenue, conservation budgets, and visitor demand."""

    def __init__(self) -> None:
        self.recorded_revenue: Decimal = Decimal("0.00")
        self.conservation_fund: Decimal = Decimal("0.00")
        self.visitor_events: List[Dict[str, Any]] = []

    def record_visit(
        self,
        zone_id: str,
        visitors: int,
        fee_total: Decimal,
        conservation_share: Decimal,
    ) -> None:
        fee_d = to_decimal(fee_total)
        share_d = to_decimal(conservation_share)
        self.recorded_revenue = to_decimal(self.recorded_revenue + fee_d)
        self.conservation_fund = to_decimal(self.conservation_fund + share_d)
        self.visitor_events.append(
            {
                "zone_id": zone_id,
                "visitors": visitors,
                "fee_total": str(fee_d),
                "conservation_share": str(share_d),
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recorded_revenue": str(to_decimal(self.recorded_revenue)),
            "conservation_fund": str(to_decimal(self.conservation_fund)),
            "visitor_events": list(self.visitor_events),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TourismAdapter":
        adapter = cls()
        adapter.recorded_revenue = to_decimal(data.get("recorded_revenue", "0.00"))
        adapter.conservation_fund = to_decimal(data.get("conservation_fund", "0.00"))
        adapter.visitor_events = list(data.get("visitor_events", []))
        return adapter
