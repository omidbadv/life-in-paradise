"""Section A: Urban Development Planning (Master Plan, Zones, Boundary, Satellite Towns, Forecasts)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
import math
from typing import Any, Dict, List, Optional

from .types import (
    D,
    LocalizedText,
    UrbanPlanningAdapter,
    decimal_to_str,
    money,
    parse_iso_date,
)


class PlanHorizon(str, Enum):
    SHORT = "short_term"    # 1-3 years
    MEDIUM = "medium_term"  # 3-7 years
    LONG = "long_term"      # 7-20 years


class ZoneType(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    MIXED = "mixed"
    GREEN = "green"
    CIVIC = "civic"


@dataclass
class ExpansionBoundary:
    """Urban expansion boundary (UGB) governing legal city growth area."""

    boundary_id: str
    name: LocalizedText
    area_hectares: Decimal
    max_buildable_hectares: Decimal
    effective_date: date
    fringe_buffer_meters: int = 500

    def __post_init__(self) -> None:
        self.area_hectares = money(self.area_hectares)
        self.max_buildable_hectares = money(self.max_buildable_hectares)

    def can_accommodate(self, additional_hectares: Decimal) -> bool:
        return (self.area_hectares + money(additional_hectares)) <= self.max_buildable_hectares

    def expand(self, additional_hectares: Decimal) -> None:
        add = money(additional_hectares)
        if not self.can_accommodate(add):
            raise ValueError(
                f"Expansion of {add} ha exceeds urban boundary cap {self.max_buildable_hectares} ha"
            )
        self.area_hectares = money(self.area_hectares + add)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "boundary_id": self.boundary_id,
            "name": self.name.to_dict(),
            "area_hectares": decimal_to_str(self.area_hectares),
            "max_buildable_hectares": decimal_to_str(self.max_buildable_hectares),
            "effective_date": self.effective_date.isoformat(),
            "fringe_buffer_meters": self.fringe_buffer_meters,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExpansionBoundary":
        return cls(
            boundary_id=str(data["boundary_id"]),
            name=LocalizedText.from_dict(data["name"]),
            area_hectares=money(data["area_hectares"]),
            max_buildable_hectares=money(data["max_buildable_hectares"]),
            effective_date=parse_iso_date(data["effective_date"]),
            fringe_buffer_meters=int(data.get("fringe_buffer_meters", 500)),
        )


@dataclass
class GrowthZone:
    """Planned residential, commercial, industrial, green, or fringe growth zone."""

    zone_id: str
    name: LocalizedText
    zone_type: ZoneType
    horizon: PlanHorizon
    area_hectares: Decimal
    target_population: int
    is_fringe: bool = False
    linked_transit_ids: List[str] = field(default_factory=list)
    linked_service_ids: List[str] = field(default_factory=list)
    parcel_ids: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.area_hectares = money(self.area_hectares)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "name": self.name.to_dict(),
            "zone_type": self.zone_type.value,
            "horizon": self.horizon.value,
            "area_hectares": decimal_to_str(self.area_hectares),
            "target_population": self.target_population,
            "is_fringe": self.is_fringe,
            "linked_transit_ids": list(self.linked_transit_ids),
            "linked_service_ids": list(self.linked_service_ids),
            "parcel_ids": list(self.parcel_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GrowthZone":
        return cls(
            zone_id=str(data["zone_id"]),
            name=LocalizedText.from_dict(data["name"]),
            zone_type=ZoneType(data["zone_type"]),
            horizon=PlanHorizon(data["horizon"]),
            area_hectares=money(data["area_hectares"]),
            target_population=int(data["target_population"]),
            is_fringe=bool(data.get("is_fringe", False)),
            linked_transit_ids=list(data.get("linked_transit_ids", [])),
            linked_service_ids=list(data.get("linked_service_ids", [])),
            parcel_ids=list(data.get("parcel_ids", [])),
        )


@dataclass
class SatelliteTownship:
    """Satellite town/township development connected to the main city."""

    township_id: str
    name: LocalizedText
    distance_km: Decimal
    target_population: int
    horizon: PlanHorizon
    transit_corridor_id: Optional[str] = None
    estimated_budget: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.distance_km = money(self.distance_km)
        self.estimated_budget = money(self.estimated_budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "township_id": self.township_id,
            "name": self.name.to_dict(),
            "distance_km": decimal_to_str(self.distance_km),
            "target_population": self.target_population,
            "horizon": self.horizon.value,
            "transit_corridor_id": self.transit_corridor_id,
            "estimated_budget": decimal_to_str(self.estimated_budget),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SatelliteTownship":
        return cls(
            township_id=str(data["township_id"]),
            name=LocalizedText.from_dict(data["name"]),
            distance_km=money(data["distance_km"]),
            target_population=int(data["target_population"]),
            horizon=PlanHorizon(data["horizon"]),
            transit_corridor_id=data.get("transit_corridor_id"),
            estimated_budget=money(data.get("estimated_budget", "0.00")),
        )


@dataclass
class TransitLinkage:
    """Links growth zones or satellite townships to transit and public service nodes."""

    linkage_id: str
    name: LocalizedText
    source_zone_id: str
    transit_mode: str  # "metro", "brt", "bus", "commuter_rail", "bike_corridor"
    capacity_per_hour: int
    linked_services: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "linkage_id": self.linkage_id,
            "name": self.name.to_dict(),
            "source_zone_id": self.source_zone_id,
            "transit_mode": self.transit_mode,
            "capacity_per_hour": self.capacity_per_hour,
            "linked_services": list(self.linked_services),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransitLinkage":
        return cls(
            linkage_id=str(data["linkage_id"]),
            name=LocalizedText.from_dict(data["name"]),
            source_zone_id=str(data["source_zone_id"]),
            transit_mode=str(data["transit_mode"]),
            capacity_per_hour=int(data["capacity_per_hour"]),
            linked_services=list(data.get("linked_services", [])),
        )


@dataclass
class PopulationForecast:
    """Population-driven requirements for housing, schools, hospitals, and public services."""

    horizon: PlanHorizon
    current_population: int
    projected_population: int
    housing_units_needed: int
    schools_needed: int
    hospitals_needed: int
    clinics_needed: int
    parks_needed: int
    libraries_needed: int
    transit_capacity_per_hour_needed: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "horizon": self.horizon.value,
            "current_population": self.current_population,
            "projected_population": self.projected_population,
            "housing_units_needed": self.housing_units_needed,
            "schools_needed": self.schools_needed,
            "hospitals_needed": self.hospitals_needed,
            "clinics_needed": self.clinics_needed,
            "parks_needed": self.parks_needed,
            "libraries_needed": self.libraries_needed,
            "transit_capacity_per_hour_needed": self.transit_capacity_per_hour_needed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PopulationForecast":
        return cls(
            horizon=PlanHorizon(data["horizon"]),
            current_population=int(data["current_population"]),
            projected_population=int(data["projected_population"]),
            housing_units_needed=int(data["housing_units_needed"]),
            schools_needed=int(data["schools_needed"]),
            hospitals_needed=int(data["hospitals_needed"]),
            clinics_needed=int(data["clinics_needed"]),
            parks_needed=int(data["parks_needed"]),
            libraries_needed=int(data["libraries_needed"]),
            transit_capacity_per_hour_needed=int(data["transit_capacity_per_hour_needed"]),
        )


class MasterPlan:
    """City master plan coordinating short/medium/long-term expansion, zones, boundary & forecasts."""

    def __init__(
        self,
        plan_id: str,
        city_name: LocalizedText,
        boundary: ExpansionBoundary,
        base_population: int,
    ) -> None:
        self.plan_id = plan_id
        self.city_name = city_name
        self.boundary = boundary
        self.base_population = base_population
        self.growth_zones: Dict[str, GrowthZone] = {}
        self.satellite_townships: Dict[str, SatelliteTownship] = {}
        self.transit_linkages: Dict[str, TransitLinkage] = {}
        self.forecasts: Dict[str, PopulationForecast] = {}

    def add_growth_zone(
        self,
        zone: GrowthZone,
        planning_adapter: Optional[UrbanPlanningAdapter] = None,
    ) -> GrowthZone:
        if not zone.is_fringe:
            self.boundary.expand(zone.area_hectares)
        self.growth_zones[zone.zone_id] = zone
        if planning_adapter is not None:
            for pid in zone.parcel_ids:
                planning_adapter.update_parcel_zone(pid, zone.zone_type.value)
        return zone

    def add_satellite_township(self, township: SatelliteTownship) -> SatelliteTownship:
        self.satellite_townships[township.township_id] = township
        return township

    def add_transit_linkage(self, linkage: TransitLinkage) -> TransitLinkage:
        self.transit_linkages[linkage.linkage_id] = linkage
        zone = self.growth_zones.get(linkage.source_zone_id)
        if zone is not None:
            if linkage.linkage_id not in zone.linked_transit_ids:
                zone.linked_transit_ids.append(linkage.linkage_id)
            for svc in linkage.linked_services:
                if svc not in zone.linked_service_ids:
                    zone.linked_service_ids.append(svc)
        return linkage

    def list_zones_by_horizon(self, horizon: PlanHorizon) -> List[GrowthZone]:
        return [z for z in self.growth_zones.values() if z.horizon == horizon]

    def list_fringe_zones(self) -> List[GrowthZone]:
        return [z for z in self.growth_zones.values() if z.is_fringe]

    def forecast_population_needs(
        self,
        horizon: PlanHorizon,
        annual_growth_rate: Decimal,
        years: int,
        avg_household_size: Decimal = Decimal("2.8"),
    ) -> PopulationForecast:
        """Compute housing, school, hospital, clinic, park, library & transit demand."""
        rate = D(annual_growth_rate)
        growth_factor = (Decimal("1") + rate) ** years
        projected = int((D(self.base_population) * growth_factor).to_integral_value())
        delta_pop = max(0, projected - self.base_population)
        zone_pop = sum(
            z.target_population for z in self.growth_zones.values() if z.horizon == horizon
        )
        effective_delta = max(delta_pop, zone_pop)
        effective_projected = self.base_population + effective_delta

        housing_units = math.ceil(effective_delta / float(avg_household_size)) if effective_delta > 0 else 0
        schools = math.ceil(effective_delta / 2500) if effective_delta > 0 else 0
        hospitals = math.ceil(effective_delta / 25000) if effective_delta > 0 else 0
        clinics = math.ceil(effective_delta / 5000) if effective_delta > 0 else 0
        parks = math.ceil(effective_delta / 2000) if effective_delta > 0 else 0
        libraries = math.ceil(effective_delta / 10000) if effective_delta > 0 else 0
        transit_per_hour = math.ceil(effective_delta * 0.15) if effective_delta > 0 else 0

        forecast = PopulationForecast(
            horizon=horizon,
            current_population=self.base_population,
            projected_population=effective_projected,
            housing_units_needed=housing_units,
            schools_needed=schools,
            hospitals_needed=hospitals,
            clinics_needed=clinics,
            parks_needed=parks,
            libraries_needed=libraries,
            transit_capacity_per_hour_needed=transit_per_hour,
        )
        self.forecasts[horizon.value] = forecast
        return forecast

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "city_name": self.city_name.to_dict(),
            "boundary": self.boundary.to_dict(),
            "base_population": self.base_population,
            "growth_zones": {k: v.to_dict() for k, v in self.growth_zones.items()},
            "satellite_townships": {k: v.to_dict() for k, v in self.satellite_townships.items()},
            "transit_linkages": {k: v.to_dict() for k, v in self.transit_linkages.items()},
            "forecasts": {k: v.to_dict() for k, v in self.forecasts.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MasterPlan":
        mp = cls(
            plan_id=str(data["plan_id"]),
            city_name=LocalizedText.from_dict(data["city_name"]),
            boundary=ExpansionBoundary.from_dict(data["boundary"]),
            base_population=int(data["base_population"]),
        )
        for k, v in data.get("growth_zones", {}).items():
            mp.growth_zones[k] = GrowthZone.from_dict(v)
        for k, v in data.get("satellite_townships", {}).items():
            mp.satellite_townships[k] = SatelliteTownship.from_dict(v)
        for k, v in data.get("transit_linkages", {}).items():
            mp.transit_linkages[k] = TransitLinkage.from_dict(v)
        for k, v in data.get("forecasts", {}).items():
            mp.forecasts[k] = PopulationForecast.from_dict(v)
        return mp
