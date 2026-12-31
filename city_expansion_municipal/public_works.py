"""Section C: Public Works Projects — All 16 Municipal Infrastructure Types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from .types import LocalizedText, decimal_to_str, money, quantize_pct


class PublicWorkType(str, Enum):
    """Exact 16 required public works project types."""

    NEW_STREET = "new_street"
    STREET_WIDENING = "street_widening"
    BRIDGE = "bridge"
    TUNNEL = "tunnel"
    SIDEWALK_EXPANSION = "sidewalk_expansion"
    BIKE_LANE = "bike_lane"
    PARK = "park"
    PUBLIC_SQUARE = "public_square"
    TERMINAL = "terminal"
    TRANSIT_STATION_EXPANSION = "transit_station_expansion"
    SCHOOL = "school"
    CLINIC_HEALTHCARE_CENTER = "clinic_healthcare_center"
    LIBRARY = "library"
    SPORTS_COMPLEX = "sports_complex"
    CULTURAL_CENTER = "cultural_center"
    GREEN_SPACE_EXPANSION = "green_space_expansion"


class ProjectStatus(str, Enum):
    PLANNED = "planned"
    TENDERING = "tendering"
    CONTRACTED = "contracted"
    IN_PROGRESS = "in_progress"
    DELAYED = "delayed"
    COMPLETED = "completed"
    HANDED_OVER = "handed_over"
    ARCHIVED = "archived"


# Default catalog metadata for all 16 types: (bilingual name, base budget Decimal, duration days, materials, workforce)
PUBLIC_WORKS_CATALOG: Dict[PublicWorkType, Tuple[LocalizedText, Decimal, int, Dict[str, int], int]] = {
    PublicWorkType.NEW_STREET: (
        LocalizedText("New Street", "خیابان جدید"),
        Decimal("250000.00"), 90, {"asphalt": 120, "concrete": 80, "steel": 20}, 24,
    ),
    PublicWorkType.STREET_WIDENING: (
        LocalizedText("Street Widening", "تعریض خیابان"),
        Decimal("180000.00"), 60, {"asphalt": 90, "concrete": 50}, 18,
    ),
    PublicWorkType.BRIDGE: (
        LocalizedText("Bridge", "پل"),
        Decimal("1200000.00"), 240, {"steel": 300, "concrete": 400}, 60,
    ),
    PublicWorkType.TUNNEL: (
        LocalizedText("Tunnel", "تونل"),
        Decimal("2400000.00"), 360, {"steel": 450, "concrete": 650}, 85,
    ),
    PublicWorkType.SIDEWALK_EXPANSION: (
        LocalizedText("Sidewalk Expansion", "گسترش پیاده‌رو"),
        Decimal("95000.00"), 40, {"concrete": 60, "stone": 40}, 12,
    ),
    PublicWorkType.BIKE_LANE: (
        LocalizedText("Bike Lane", "مسیر دوچرخه‌سواری"),
        Decimal("75000.00"), 30, {"asphalt": 40, "paint": 20}, 10,
    ),
    PublicWorkType.PARK: (
        LocalizedText("Park", "پارک"),
        Decimal("220000.00"), 75, {"soil": 100, "concrete": 35, "timber": 30}, 20,
    ),
    PublicWorkType.PUBLIC_SQUARE: (
        LocalizedText("Public Square", "میدان عمومی"),
        Decimal("310000.00"), 95, {"stone": 140, "concrete": 80, "steel": 25}, 25,
    ),
    PublicWorkType.TERMINAL: (
        LocalizedText("Terminal", "پایانه"),
        Decimal("950000.00"), 200, {"steel": 220, "concrete": 320, "glass": 80}, 50,
    ),
    PublicWorkType.TRANSIT_STATION_EXPANSION: (
        LocalizedText("Transit Station Expansion", "توسعه ایستگاه حمل‌ونقل"),
        Decimal("780000.00"), 180, {"steel": 180, "concrete": 260, "glass": 60}, 45,
    ),
    PublicWorkType.SCHOOL: (
        LocalizedText("School", "مدرسه"),
        Decimal("680000.00"), 160, {"concrete": 250, "steel": 120, "brick": 150}, 40,
    ),
    PublicWorkType.CLINIC_HEALTHCARE_CENTER: (
        LocalizedText("Clinic / Healthcare Center", "درمانگاه / مرکز سلامت"),
        Decimal("560000.00"), 140, {"concrete": 200, "steel": 100, "glass": 40}, 35,
    ),
    PublicWorkType.LIBRARY: (
        LocalizedText("Library", "کتابخانه"),
        Decimal("340000.00"), 110, {"concrete": 130, "timber": 80, "glass": 45}, 22,
    ),
    PublicWorkType.SPORTS_COMPLEX: (
        LocalizedText("Sports Complex", "مجموعه ورزشی"),
        Decimal("890000.00"), 190, {"steel": 210, "concrete": 280, "turf": 90}, 48,
    ),
    PublicWorkType.CULTURAL_CENTER: (
        LocalizedText("Cultural Center", "فرهنگسرا / مرکز فرهنگی"),
        Decimal("520000.00"), 150, {"concrete": 180, "timber": 90, "glass": 50}, 30,
    ),
    PublicWorkType.GREEN_SPACE_EXPANSION: (
        LocalizedText("Green Space Expansion", "توسعه فضای سبز"),
        Decimal("140000.00"), 50, {"soil": 140, "trees": 80, "stone": 20}, 15,
    ),
}


@dataclass
class PublicWorksProject:
    """Single municipal public works project with full Decimal budget and resource tracking."""

    project_id: str
    work_type: PublicWorkType
    name: LocalizedText
    neighborhood_id: str
    budget: Decimal
    duration_days: int
    resources: Dict[str, int] = field(default_factory=dict)
    workforce: int = 0
    contractor_id: Optional[str] = None
    progress_pct: Decimal = Decimal("0.00")
    spent_budget: Decimal = Decimal("0.00")
    status: ProjectStatus = ProjectStatus.PLANNED
    priority: int = 3  # 1 (highest) .. 5 (lowest)

    def __post_init__(self) -> None:
        self.budget = money(self.budget)
        self.progress_pct = quantize_pct(self.progress_pct)
        self.spent_budget = money(self.spent_budget)

    def advance_progress(self, delta_pct: Decimal) -> None:
        new_pct = quantize_pct(min(Decimal("100.00"), max(Decimal("0.00"), self.progress_pct + quantize_pct(delta_pct))))
        self.progress_pct = new_pct
        if new_pct >= Decimal("100.00"):
            self.status = ProjectStatus.COMPLETED
        elif new_pct > Decimal("0.00") and self.status in (
            ProjectStatus.PLANNED,
            ProjectStatus.CONTRACTED,
            ProjectStatus.DELAYED,
        ):
            self.status = ProjectStatus.IN_PROGRESS

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "work_type": self.work_type.value,
            "name": self.name.to_dict(),
            "neighborhood_id": self.neighborhood_id,
            "budget": decimal_to_str(self.budget),
            "duration_days": self.duration_days,
            "resources": dict(self.resources),
            "workforce": self.workforce,
            "contractor_id": self.contractor_id,
            "progress_pct": decimal_to_str(self.progress_pct),
            "spent_budget": decimal_to_str(self.spent_budget),
            "status": self.status.value,
            "priority": self.priority,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublicWorksProject":
        return cls(
            project_id=str(data["project_id"]),
            work_type=PublicWorkType(data["work_type"]),
            name=LocalizedText.from_dict(data["name"]),
            neighborhood_id=str(data["neighborhood_id"]),
            budget=money(data["budget"]),
            duration_days=int(data["duration_days"]),
            resources={str(k): int(v) for k, v in data.get("resources", {}).items()},
            workforce=int(data.get("workforce", 0)),
            contractor_id=data.get("contractor_id"),
            progress_pct=quantize_pct(data.get("progress_pct", "0.00")),
            spent_budget=money(data.get("spent_budget", "0.00")),
            status=ProjectStatus(data.get("status", "planned")),
            priority=int(data.get("priority", 3)),
        )


def create_public_work(
    project_id: str,
    work_type: PublicWorkType,
    neighborhood_id: str,
    name: Optional[LocalizedText] = None,
    budget: Optional[Decimal] = None,
    duration_days: Optional[int] = None,
    resources: Optional[Dict[str, int]] = None,
    workforce: Optional[int] = None,
    contractor_id: Optional[str] = None,
    priority: int = 3,
) -> PublicWorksProject:
    """Factory creating a PublicWorksProject seeded from the 16-type catalog defaults."""
    cat_name, cat_budget, cat_days, cat_res, cat_wf = PUBLIC_WORKS_CATALOG[work_type]
    return PublicWorksProject(
        project_id=project_id,
        work_type=work_type,
        name=name if name is not None else LocalizedText(cat_name.en, cat_name.fa),
        neighborhood_id=neighborhood_id,
        budget=money(budget if budget is not None else cat_budget),
        duration_days=duration_days if duration_days is not None else cat_days,
        resources=dict(resources if resources is not None else cat_res),
        workforce=workforce if workforce is not None else cat_wf,
        contractor_id=contractor_id,
        priority=priority,
    )
