"""Section C: Urban Resilience Index, district vulnerability, and preventive investments."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List

from .adapters import EcologyPackagesBundle
from .models import D, DistrictState, clamp, q2


@dataclass
class PreventiveProject:
    project_id: str
    name: str
    district_id: str
    investment: Decimal
    resilience_boost: float
    drainage_boost: float = 0.0
    infra_boost: float = 0.0
    completed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "district_id": self.district_id,
            "investment": str(q2(self.investment)),
            "resilience_boost": round(self.resilience_boost, 2),
            "drainage_boost": round(self.drainage_boost, 2),
            "infra_boost": round(self.infra_boost, 2),
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PreventiveProject":
        return cls(
            project_id=str(data["project_id"]),
            name=str(data["name"]),
            district_id=str(data["district_id"]),
            investment=D(data["investment"]),
            resilience_boost=float(data["resilience_boost"]),
            drainage_boost=float(data.get("drainage_boost", 0.0)),
            infra_boost=float(data.get("infra_boost", 0.0)),
            completed=bool(data.get("completed", False)),
        )


@dataclass
class CityResilienceSnapshot:
    city_name: str
    resilience_index: float  # 0..100
    emergency_service_capacity: float  # 0..100
    water_reserve_score: float  # 0..100
    energy_reserve_score: float  # 0..100
    healthcare_capacity_score: float  # 0..100
    alternate_route_score: float  # 0..100
    evacuation_capacity_score: float  # 0..100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_name": self.city_name,
            "resilience_index": round(self.resilience_index, 2),
            "emergency_service_capacity": round(self.emergency_service_capacity, 2),
            "water_reserve_score": round(self.water_reserve_score, 2),
            "energy_reserve_score": round(self.energy_reserve_score, 2),
            "healthcare_capacity_score": round(self.healthcare_capacity_score, 2),
            "alternate_route_score": round(self.alternate_route_score, 2),
            "evacuation_capacity_score": round(self.evacuation_capacity_score, 2),
        }


class UrbanResilienceEngine:
    """Computes city resilience (0-100), district vulnerability, and preventive plans."""

    def __init__(self, city_name: str = "Paradise Metro") -> None:
        self.city_name = city_name
        self.emergency_service_capacity: float = 80.0
        self.preventive_projects: List[PreventiveProject] = []
        self.total_preparedness_investment: Decimal = D("0.00")
        self.strengthening_plans: List[str] = [
            "Reinforce underground stormwater conduits",
            "Expand solar + battery microgrid hubs for clinics",
            "Upgrade hillside retaining walls and sensor drains",
        ]

    def evaluate_district_vulnerability(self, districts: List[DistrictState]) -> Dict[str, float]:
        result: Dict[str, float] = {}
        for d in districts:
            low_elev_risk = 20.0 if d.elevation_m < 10.0 else (10.0 if d.elevation_m < 25.0 else 3.0)
            drainage_risk = (100.0 - d.drainage_quality) * 0.30
            infra_risk = (100.0 - d.infrastructure_health) * 0.35
            route_risk = max(0.0, (4 - d.alternate_routes) * 7.5)
            vuln = clamp(low_elev_risk + drainage_risk + infra_risk + route_risk)
            d.vulnerable_index = round(vuln, 2)
            result[d.district_id] = d.vulnerable_index
        return result

    def compute_snapshot(
        self,
        districts: List[DistrictState],
        packages: EcologyPackagesBundle,
    ) -> CityResilienceSnapshot:
        total_pop = max(1, sum(d.population for d in districts))
        total_hosp = sum(d.hospital_capacity for d in districts)
        total_routes = sum(d.alternate_routes for d in districts)
        avg_infra = sum(d.infrastructure_health for d in districts) / max(1, len(districts))

        water_score = clamp(packages.climate_water.water_reserve_pct())
        cap_mw = packages.energy_grid.operational_capacity_mw()
        demand_mw = packages.energy_grid.simulated_consumption_mw
        if cap_mw > 0:
            margin = float((cap_mw - demand_mw) / cap_mw) * 100.0
            energy_score = clamp(55.0 + margin * 1.1)
        else:
            energy_score = 0.0

        healthcare_score = clamp((total_hosp / (total_pop / 100.0)) * 22.0)
        route_score = clamp((total_routes / max(1, len(districts))) * 22.0)
        evac_score = clamp((route_score * 0.5) + (self.emergency_service_capacity * 0.5))

        bonus = min(12.0, sum(p.resilience_boost for p in self.preventive_projects if p.completed))
        composite = clamp(
            self.emergency_service_capacity * 0.20
            + water_score * 0.18
            + energy_score * 0.18
            + healthcare_score * 0.14
            + route_score * 0.12
            + avg_infra * 0.18
            + bonus
        )
        return CityResilienceSnapshot(
            city_name=self.city_name,
            resilience_index=round(composite, 2),
            emergency_service_capacity=round(self.emergency_service_capacity, 2),
            water_reserve_score=round(water_score, 2),
            energy_reserve_score=round(energy_score, 2),
            healthcare_capacity_score=round(healthcare_score, 2),
            alternate_route_score=round(route_score, 2),
            evacuation_capacity_score=round(evac_score, 2),
        )

    def invest_in_preventive_project(
        self,
        project: PreventiveProject,
        districts: List[DistrictState],
    ) -> PreventiveProject:
        project.completed = True
        self.preventive_projects.append(project)
        self.total_preparedness_investment = q2(self.total_preparedness_investment + project.investment)
        for d in districts:
            if d.district_id == project.district_id:
                d.drainage_quality = clamp(d.drainage_quality + project.drainage_boost)
                d.infrastructure_health = clamp(d.infrastructure_health + project.infra_boost)
        self.emergency_service_capacity = clamp(self.emergency_service_capacity + project.resilience_boost * 0.4)
        self.evaluate_district_vulnerability(districts)
        return project

    def compare_cities(
        self,
        local_snapshot: CityResilienceSnapshot,
        peer_scores: Dict[str, float],
    ) -> List[Dict[str, Any]]:
        rows = [{"city": local_snapshot.city_name, "resilience_index": local_snapshot.resilience_index, "is_current": True}]
        for name, score in peer_scores.items():
            rows.append({"city": name, "resilience_index": round(clamp(score), 2), "is_current": False})
        rows.sort(key=lambda r: r["resilience_index"], reverse=True)
        return rows

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_name": self.city_name,
            "emergency_service_capacity": round(self.emergency_service_capacity, 2),
            "total_preparedness_investment": str(q2(self.total_preparedness_investment)),
            "strengthening_plans": list(self.strengthening_plans),
            "preventive_projects": [p.to_dict() for p in self.preventive_projects],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.city_name = str(data.get("city_name", "Paradise Metro"))
        self.emergency_service_capacity = float(data.get("emergency_service_capacity", 80.0))
        self.total_preparedness_investment = D(data.get("total_preparedness_investment", "0"))
        self.strengthening_plans = list(data.get("strengthening_plans", []))
        self.preventive_projects = [PreventiveProject.from_dict(x) for x in data.get("preventive_projects", [])]
