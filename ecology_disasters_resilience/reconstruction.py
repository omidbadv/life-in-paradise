"""Section E: Reconstruction & Recovery lifecycle management."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import EcologyPackagesBundle
from .disaster_economy import DisasterEconomicImpact
from .disasters import DisasterEvent
from .models import D, DistrictState, clamp, q2


REBUILD_PHASES: List[str] = [
    "zone_damage_assessment",
    "materials_supply",
    "power_grid_repair",
    "water_network_repair",
    "street_rebuild",
    "public_facilities_rebuild",
    "damaged_habitat_restoration",
    "quality_check",
]


@dataclass
class ReconstructionProject:
    project_id: str
    event_id: str
    zones: List[str]
    budget: Decimal
    contractor_name: str
    materials_supply_pct: float = 100.0
    progress_pct: float = 0.0
    phase_status: Dict[str, bool] = field(default_factory=lambda: {p: False for p in REBUILD_PHASES})
    quality_score: float = 0.0
    closed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "event_id": self.event_id,
            "zones": list(self.zones),
            "budget": str(q2(self.budget)),
            "contractor_name": self.contractor_name,
            "materials_supply_pct": round(self.materials_supply_pct, 2),
            "progress_pct": round(self.progress_pct, 2),
            "phase_status": dict(self.phase_status),
            "quality_score": round(self.quality_score, 2),
            "closed": self.closed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReconstructionProject":
        return cls(
            project_id=str(data["project_id"]),
            event_id=str(data["event_id"]),
            zones=list(data.get("zones", [])),
            budget=D(data["budget"]),
            contractor_name=str(data["contractor_name"]),
            materials_supply_pct=float(data.get("materials_supply_pct", 100.0)),
            progress_pct=float(data.get("progress_pct", 0.0)),
            phase_status=dict(data.get("phase_status", {p: False for p in REBUILD_PHASES})),
            quality_score=float(data.get("quality_score", 0.0)),
            closed=bool(data.get("closed", False)),
        )


class ReconstructionEngine:
    """Manages post-disaster zone repair, contractors, milestones, and closure."""

    CONTRACTORS: List[str] = [
        "CivicBuild Consortium",
        "GreenGrid Infrastructure Ltd",
        "MetroWorks Engineering",
    ]

    def __init__(self) -> None:
        self.projects: List[ReconstructionProject] = []
        self.archive: List[ReconstructionProject] = []
        self._seq: int = 0

    def create_recovery_plan(
        self,
        event: DisasterEvent,
        impact: DisasterEconomicImpact,
        contractor_index: int = 0,
    ) -> ReconstructionProject:
        self._seq += 1
        contractor = self.CONTRACTORS[contractor_index % len(self.CONTRACTORS)]
        project = ReconstructionProject(
            project_id=f"rec_{self._seq}_{event.event_id}",
            event_id=event.event_id,
            zones=list(event.affected_zones),
            budget=q2(impact.reconstruction_budget),
            contractor_name=contractor,
            materials_supply_pct=92.0,
            progress_pct=0.0,
        )
        self.projects.append(project)
        return project

    def advance_project(
        self,
        project_id: str,
        step_pct: float,
        districts: List[DistrictState],
        packages: EcologyPackagesBundle,
    ) -> Optional[ReconstructionProject]:
        target = next((p for p in self.projects if p.project_id == project_id and not p.closed), None)
        if target is None:
            return None

        target.progress_pct = clamp(target.progress_pct + step_pct)
        completed_count = int((target.progress_pct / 100.0) * len(REBUILD_PHASES))
        for idx, phase in enumerate(REBUILD_PHASES):
            if idx < completed_count and not target.phase_status.get(phase, False):
                target.phase_status[phase] = True
                self._apply_phase_effect(phase, target, districts, packages)

        if target.progress_pct >= 100.0:
            target.quality_score = round(clamp(82.0 + target.materials_supply_pct * 0.14), 2)
            target.closed = True
            self.archive.append(target)
        return target

    def _apply_phase_effect(
        self,
        phase: str,
        project: ReconstructionProject,
        districts: List[DistrictState],
        packages: EcologyPackagesBundle,
    ) -> None:
        if phase == "power_grid_repair":
            packages.energy_grid.restore_grid()
        elif phase == "water_network_repair":
            for s in packages.climate_water.sources:
                s.operational = True
                s.quality_index = clamp(s.quality_index + 3.0)
        elif phase in ("street_rebuild", "public_facilities_rebuild"):
            for d in districts:
                if d.district_id in project.zones:
                    d.infrastructure_health = clamp(d.infrastructure_health + 6.0)
                    d.drainage_quality = clamp(d.drainage_quality + 4.0)
        elif phase == "damaged_habitat_restoration":
            for b in packages.biomes.get_biomes()[:2]:
                packages.biomes.apply_habitat_impact(b.biome_id, 4.0, 1)
            packages.protection_policy.air_quality_index = clamp(packages.protection_policy.air_quality_index + 2.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "projects": [p.to_dict() for p in self.projects],
            "archive": [p.to_dict() for p in self.archive],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self._seq = int(data.get("seq", 0))
        self.projects = [ReconstructionProject.from_dict(x) for x in data.get("projects", [])]
        self.archive = [ReconstructionProject.from_dict(x) for x in data.get("archive", [])]
