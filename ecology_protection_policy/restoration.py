"""Section F: Nature Restoration Projects — 10 Types.

Types:
1. urban_tree_planting
2. reforestation
3. wetland_restoration
4. river_restoration
5. beach_cleanup
6. habitat_reconstruction
7. grassland_restoration
8. soil_restoration
9. urban_green_spaces
10. rare_species_support
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import ZERO, clamp_dec, d2s, dec, money, s2d


class RestorationType(str, Enum):
    URBAN_TREE_PLANTING = "urban_tree_planting"
    REFORESTATION = "reforestation"
    WETLAND_RESTORATION = "wetland_restoration"
    RIVER_RESTORATION = "river_restoration"
    BEACH_CLEANUP = "beach_cleanup"
    HABITAT_RECONSTRUCTION = "habitat_reconstruction"
    GRASSLAND_RESTORATION = "grassland_restoration"
    SOIL_RESTORATION = "soil_restoration"
    URBAN_GREEN_SPACES = "urban_green_spaces"
    RARE_SPECIES_SUPPORT = "rare_species_support"


# Per-tick ecological gain per restoration type when actively staffed
ECOLOGICAL_GAIN_PROFILES: Dict[RestorationType, Dict[str, Decimal]] = {
    RestorationType.URBAN_TREE_PLANTING: {"air": Decimal("1.50"), "water": Decimal("0.20"), "soil": Decimal("0.40"), "habitat": Decimal("0.80")},
    RestorationType.REFORESTATION: {"air": Decimal("2.00"), "water": Decimal("0.70"), "soil": Decimal("1.10"), "habitat": Decimal("1.80")},
    RestorationType.WETLAND_RESTORATION: {"air": Decimal("0.80"), "water": Decimal("2.20"), "soil": Decimal("1.20"), "habitat": Decimal("2.00")},
    RestorationType.RIVER_RESTORATION: {"air": Decimal("0.40"), "water": Decimal("2.50"), "soil": Decimal("0.80"), "habitat": Decimal("1.40")},
    RestorationType.BEACH_CLEANUP: {"air": Decimal("0.20"), "water": Decimal("1.80"), "soil": Decimal("1.10"), "habitat": Decimal("1.10")},
    RestorationType.HABITAT_RECONSTRUCTION: {"air": Decimal("0.70"), "water": Decimal("0.90"), "soil": Decimal("1.00"), "habitat": Decimal("2.50")},
    RestorationType.GRASSLAND_RESTORATION: {"air": Decimal("1.10"), "water": Decimal("0.60"), "soil": Decimal("1.60"), "habitat": Decimal("1.50")},
    RestorationType.SOIL_RESTORATION: {"air": Decimal("0.30"), "water": Decimal("0.80"), "soil": Decimal("2.60"), "habitat": Decimal("1.00")},
    RestorationType.URBAN_GREEN_SPACES: {"air": Decimal("1.40"), "water": Decimal("0.30"), "soil": Decimal("0.50"), "habitat": Decimal("0.70")},
    RestorationType.RARE_SPECIES_SUPPORT: {"air": Decimal("0.20"), "water": Decimal("0.40"), "soil": Decimal("0.30"), "habitat": Decimal("2.40")},
}


@dataclass
class RestorationProject:
    project_id: str
    name_en: str
    name_fa: str
    project_type: RestorationType
    zone_id: str
    budget: Decimal
    spent_budget: Decimal = ZERO
    hired_workers: int = 0
    target_workers: int = 10
    progress_pct: Decimal = ZERO
    linked_area_id: Optional[str] = None
    active: bool = True
    cumulative_air_gain: Decimal = ZERO
    cumulative_water_gain: Decimal = ZERO
    cumulative_soil_gain: Decimal = ZERO
    cumulative_habitat_gain: Decimal = ZERO

    def hire_workers(self, count: int) -> int:
        if count < 0:
            raise ValueError("Worker count cannot be negative.")
        self.hired_workers += count
        return self.hired_workers

    def is_complete(self) -> bool:
        return self.progress_pct >= Decimal("100.00")

    def tick(self) -> Dict[str, Decimal]:
        """Execute one tick of restoration progress and return ecological gains."""
        if not self.active or self.is_complete() or self.hired_workers <= 0:
            return {
                "air": ZERO,
                "water": ZERO,
                "soil": ZERO,
                "habitat": ZERO,
            }
        staffing_ratio = min(
            Decimal("1.50"),
            Decimal(self.hired_workers) / Decimal(max(1, self.target_workers)),
        )
        tick_cost = money(Decimal("1200.00") * staffing_ratio)
        if self.spent_budget + tick_cost > self.budget:
            remaining = money(self.budget - self.spent_budget)
            if remaining <= ZERO:
                self.active = False
                return {"air": ZERO, "water": ZERO, "soil": ZERO, "habitat": ZERO}
            staffing_ratio = dec(staffing_ratio * (remaining / tick_cost))
            tick_cost = remaining

        self.spent_budget = money(self.spent_budget + tick_cost)
        self.progress_pct = clamp_dec(self.progress_pct + Decimal("10.00") * staffing_ratio)
        profile = ECOLOGICAL_GAIN_PROFILES[self.project_type]
        gains = {
            "air": dec(profile["air"] * staffing_ratio),
            "water": dec(profile["water"] * staffing_ratio),
            "soil": dec(profile["soil"] * staffing_ratio),
            "habitat": dec(profile["habitat"] * staffing_ratio),
        }
        self.cumulative_air_gain = dec(self.cumulative_air_gain + gains["air"])
        self.cumulative_water_gain = dec(self.cumulative_water_gain + gains["water"])
        self.cumulative_soil_gain = dec(self.cumulative_soil_gain + gains["soil"])
        self.cumulative_habitat_gain = dec(self.cumulative_habitat_gain + gains["habitat"])
        return gains

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "project_type": self.project_type.value,
            "zone_id": self.zone_id,
            "budget": d2s(self.budget),
            "spent_budget": d2s(self.spent_budget),
            "hired_workers": self.hired_workers,
            "target_workers": self.target_workers,
            "progress_pct": d2s(self.progress_pct),
            "linked_area_id": self.linked_area_id,
            "active": self.active,
            "cumulative_air_gain": d2s(self.cumulative_air_gain),
            "cumulative_water_gain": d2s(self.cumulative_water_gain),
            "cumulative_soil_gain": d2s(self.cumulative_soil_gain),
            "cumulative_habitat_gain": d2s(self.cumulative_habitat_gain),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RestorationProject":
        return cls(
            project_id=str(data["project_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            project_type=RestorationType(data["project_type"]),
            zone_id=str(data["zone_id"]),
            budget=s2d(data["budget"]),
            spent_budget=s2d(data.get("spent_budget", "0.00")),
            hired_workers=int(data.get("hired_workers", 0)),
            target_workers=int(data.get("target_workers", 10)),
            progress_pct=s2d(data.get("progress_pct", "0.00")),
            linked_area_id=data.get("linked_area_id"),
            active=bool(data.get("active", True)),
            cumulative_air_gain=s2d(data.get("cumulative_air_gain", "0.00")),
            cumulative_water_gain=s2d(data.get("cumulative_water_gain", "0.00")),
            cumulative_soil_gain=s2d(data.get("cumulative_soil_gain", "0.00")),
            cumulative_habitat_gain=s2d(data.get("cumulative_habitat_gain", "0.00")),
        )


@dataclass
class RestorationRegistry:
    projects: Dict[str, RestorationProject] = field(default_factory=dict)

    def register(self, project: RestorationProject) -> None:
        self.projects[project.project_id] = project

    def get(self, project_id: str) -> Optional[RestorationProject]:
        return self.projects.get(project_id)

    def total_budget(self) -> Decimal:
        return money(sum((p.budget for p in self.projects.values()), ZERO))

    def to_dict(self) -> Dict[str, Any]:
        return {"projects": {k: v.to_dict() for k, v in self.projects.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RestorationRegistry":
        return cls(
            projects={
                k: RestorationProject.from_dict(v)
                for k, v in data.get("projects", {}).items()
            }
        )


def build_default_restoration_projects() -> RestorationRegistry:
    """Create one sample project for each of the 10 restoration types."""
    reg = RestorationRegistry()
    specs = [
        ("rest_urban_trees", "Metro Shade Canopy", "سایه‌بان سبز مترو", RestorationType.URBAN_TREE_PLANTING, "metro_corridor", "40000.00", None),
        ("rest_reforest", "Cedar Ridge Reforestation", "جنگل‌کاری مجدد سدر ریج", RestorationType.REFORESTATION, "north_valley", "120000.00", "pa_protected_forest"),
        ("rest_wetland", "Lotus Marsh Revival", "احیای تالاب مرداب نیلوفر", RestorationType.WETLAND_RESTORATION, "central_basin", "95000.00", "pa_protected_wetland"),
        ("rest_river", "Clearwater Riverbank", "احیای بستر رودخانه آب‌روشن", RestorationType.RIVER_RESTORATION, "north_valley", "110000.00", None),
        ("rest_beach", "Coral Bay Cleanup", "پاکسازی ساحل خلیج مرجان", RestorationType.BEACH_CLEANUP, "coastal_west", "35000.00", "pa_marine_area"),
        ("rest_habitat", "Silver Fox Habitat Rebuild", "بازسازی زیستگاه روباه نقره‌ای", RestorationType.HABITAT_RECONSTRUCTION, "north_valley", "85000.00", "pa_wildlife_sanctuary"),
        ("rest_grassland", "Highland Meadow Recovery", "احیای علفزارهای ارتفاعات", RestorationType.GRASSLAND_RESTORATION, "highlands", "60000.00", "pa_national_park"),
        ("rest_soil", "Basin Topsoil Renewal", "احیای خاک سطحی حوزه مرکزی", RestorationType.SOIL_RESTORATION, "central_basin", "75000.00", None),
        ("rest_green_space", "Neighborhood Pocket Parks", "پارک‌های محله‌ای سبز", RestorationType.URBAN_GREEN_SPACES, "metro_corridor", "55000.00", None),
        ("rest_rare_species", "Marsh Owl Sanctuary Program", "برنامه حمایت از جغد تالاب", RestorationType.RARE_SPECIES_SUPPORT, "north_valley", "70000.00", "pa_wildlife_sanctuary"),
    ]
    for pid, en, fa, rtype, zone, budget, area_id in specs:
        reg.register(
            RestorationProject(
                project_id=pid,
                name_en=en,
                name_fa=fa,
                project_type=rtype,
                zone_id=zone,
                budget=money(budget),
                linked_area_id=area_id,
            )
        )
    return reg
