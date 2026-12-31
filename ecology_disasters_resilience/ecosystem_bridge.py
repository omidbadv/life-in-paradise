"""Section G: Cross-System Integration Bridge — 13 explicit ecology-city links."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List

BRIDGE_LINK_NAMES: List[str] = [
    "nature_to_geography",
    "weather_to_agriculture",
    "water_to_cities",
    "energy_to_buildings",
    "consumption_to_economy",
    "waste_to_recycling",
    "resources_to_industry",
    "environment_to_laws",
    "green_projects_to_government_budget",
    "crisis_to_emergency_relief",
    "rebuild_to_construction",
    "environmental_report_to_media",
    "jobs_to_labor_market",
]


@dataclass
class BridgeLinkStatus:
    name: str
    source_system: str
    target_system: str
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "source_system": self.source_system,
            "target_system": self.target_system,
            "payload": self.payload,
        }


class CrossSystemEcosystemBridge:
    """Propagates structured signals across all 13 required cross-system links."""

    def __init__(self) -> None:
        self.last_sync: Dict[str, BridgeLinkStatus] = {}
        self.media_bulletins: List[str] = []
        self.jobs_created: int = 0
        self._listeners: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}

    def register_listener(self, link_name: str, callback: Callable[[Dict[str, Any]], None]) -> None:
        self._listeners.setdefault(link_name, []).append(callback)

    def _emit(self, name: str, source: str, target: str, payload: Dict[str, Any]) -> BridgeLinkStatus:
        status = BridgeLinkStatus(name=name, source_system=source, target_system=target, payload=payload)
        self.last_sync[name] = status
        for cb in self._listeners.get(name, []):
            cb(payload)
        return status

    def sync_all(self, sim_context: Dict[str, Any]) -> Dict[str, BridgeLinkStatus]:
        biomes = sim_context.get("biomes_count", 0)
        rainfall = sim_context.get("rainfall_mm", 0.0)
        water_pct = sim_context.get("water_reserve_pct", 0.0)
        power_deficit = sim_context.get("power_deficit_mw", "0.00")
        consumption_mw = sim_context.get("consumption_mw", "0.00")
        recycling_pct = sim_context.get("recycling_rate_pct", 0.0)
        env_quality = sim_context.get("env_quality_index", 0.0)
        laws_count = sim_context.get("laws_count", 0)
        green_budget = sim_context.get("green_budget", "0.00")
        active_crises = sim_context.get("active_crises", 0)
        recon_projects = sim_context.get("reconstruction_projects", 0)
        recon_budget = sim_context.get("reconstruction_budget", "0.00")

        self._emit("nature_to_geography", "ecology_natural_biomes", "geography", {"biomes_mapped": biomes})
        self._emit("weather_to_agriculture", "ecology_climate_water", "agriculture", {
            "rainfall_mm": rainfall,
            "crop_adaptation": "drought_tolerant" if water_pct < 50.0 else "standard",
        })
        self._emit("water_to_cities", "ecology_climate_water", "cities", {"water_reserve_pct": water_pct})
        self._emit("energy_to_buildings", "ecology_energy_grid", "buildings", {
            "power_deficit_mw": power_deficit,
            "load_shedding": float(power_deficit) > 0,
        })
        self._emit("consumption_to_economy", "cities", "economy", {"consumption_mw": consumption_mw})
        self._emit("waste_to_recycling", "waste_stream", "ecology_waste_circular", {"recycling_rate_pct": recycling_pct})
        self._emit("resources_to_industry", "natural_resources", "industry", {
            "resource_tier": "constrained" if water_pct < 50.0 or float(power_deficit) > 0 else "stable",
        })
        self._emit("environment_to_laws", "ecology_protection_policy", "law", {
            "active_environmental_laws": laws_count,
            "env_quality_index": env_quality,
        })
        self._emit("green_projects_to_government_budget", "conservation_projects", "government_budget", {
            "allocated_credits": green_budget,
        })
        self._emit("crisis_to_emergency_relief", "disasters", "crisis_management", {
            "active_crises": active_crises,
        })
        self._emit("rebuild_to_construction", "reconstruction", "construction", {
            "active_projects": recon_projects,
            "budget_credits": recon_budget,
        })

        bulletin = (
            f"Ecology Report: env={env_quality}/100, water={water_pct}%, "
            f"recycling={recycling_pct}%, active_crises={active_crises}."
        )
        self.media_bulletins.append(bulletin)
        self._emit("environmental_report_to_media", "metrics", "media", {"headline": bulletin})

        new_jobs = max(0, recon_projects * 18 + (4 if env_quality >= 75 else 2))
        self.jobs_created = new_jobs
        self._emit("jobs_to_labor_market", "green_and_rebuild_sector", "labor_market", {
            "green_and_recovery_jobs": new_jobs,
        })
        return dict(self.last_sync)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "jobs_created": self.jobs_created,
            "media_bulletins": list(self.media_bulletins[-25:]),
            "last_sync": {k: v.to_dict() for k, v in self.last_sync.items()},
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.jobs_created = int(data.get("jobs_created", 0))
        self.media_bulletins = list(data.get("media_bulletins", []))
