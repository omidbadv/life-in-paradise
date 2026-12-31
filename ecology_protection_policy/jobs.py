"""Section H: Environmental Jobs — 11 Roles.

All 11 roles include bilingual names, required skills, duties, Decimal
monthly salary, and career progression path.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import d2s, money, s2d


class EnvironmentalJobId(str, Enum):
    ENVIRONMENTAL_SPECIALIST = "environmental_specialist"
    WATER_RESOURCE_SPECIALIST = "water_resource_specialist"
    FORESTER = "forester"
    PARK_RANGER = "park_ranger"
    WILDLIFE_SPECIALIST = "wildlife_specialist"
    CLEAN_ENERGY_SPECIALIST = "clean_energy_specialist"
    RECYCLING_SPECIALIST = "recycling_specialist"
    ENVIRONMENTAL_ENGINEER = "environmental_engineer"
    NATIONAL_PARK_DIRECTOR = "national_park_director"
    CLIMATE_RESEARCHER = "climate_researcher"
    RESTORATION_PROJECT_MANAGER = "restoration_project_manager"


@dataclass
class EnvironmentalJobRole:
    role_id: EnvironmentalJobId
    title_en: str
    title_fa: str
    monthly_salary: Decimal
    skills: List[str]
    duties_en: List[str]
    duties_fa: List[str]
    career_next: Optional[str] = None
    tier: int = 1

    def salary_for_level(self, level: int) -> Decimal:
        """Compute Decimal monthly salary with 8% compound step per level above 1."""
        lvl = max(1, int(level))
        factor = Decimal("1.00") + Decimal("0.08") * Decimal(lvl - 1)
        return money(self.monthly_salary * factor)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role_id": self.role_id.value,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "monthly_salary": d2s(self.monthly_salary),
            "skills": list(self.skills),
            "duties_en": list(self.duties_en),
            "duties_fa": list(self.duties_fa),
            "career_next": self.career_next,
            "tier": self.tier,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvironmentalJobRole":
        return cls(
            role_id=EnvironmentalJobId(data["role_id"]),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            monthly_salary=s2d(data["monthly_salary"]),
            skills=list(data.get("skills", [])),
            duties_en=list(data.get("duties_en", [])),
            duties_fa=list(data.get("duties_fa", [])),
            career_next=data.get("career_next"),
            tier=int(data.get("tier", 1)),
        )


@dataclass
class JobCatalog:
    roles: Dict[str, EnvironmentalJobRole] = field(default_factory=dict)

    def register(self, role: EnvironmentalJobRole) -> None:
        self.roles[role.role_id.value] = role

    def get(self, role_id: str) -> Optional[EnvironmentalJobRole]:
        return self.roles.get(role_id)

    def list_roles(self) -> List[EnvironmentalJobRole]:
        return list(self.roles.values())

    def to_dict(self) -> Dict[str, Any]:
        return {"roles": {k: v.to_dict() for k, v in self.roles.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "JobCatalog":
        return cls(
            roles={
                k: EnvironmentalJobRole.from_dict(v)
                for k, v in data.get("roles", {}).items()
            }
        )


def build_default_jobs() -> JobCatalog:
    """Create all 11 canonical environmental roles."""
    cat = JobCatalog()
    specs = [
        (
            EnvironmentalJobId.ENVIRONMENTAL_SPECIALIST,
            "Environmental Specialist", "متخصص محیط زیست", "4200.00",
            ["ecology", "reporting", "inspection"],
            ["Conduct baseline environmental audits", "Draft policy briefs"],
            ["انجام ممیزی پایه محیط زیستی", "تهیه گزارش‌های سیاستی"],
            EnvironmentalJobId.ENVIRONMENTAL_ENGINEER.value, 1,
        ),
        (
            EnvironmentalJobId.WATER_RESOURCE_SPECIALIST,
            "Water Resource Specialist", "متخصص منابع آب", "4500.00",
            ["hydrology", "sampling", "analytics"],
            ["Monitor aquifer levels", "Evaluate watershed quality"],
            ["پایش سطح آبخوان‌ها", "ارزیابی کیفیت حوضه آبریز"],
            EnvironmentalJobId.ENVIRONMENTAL_ENGINEER.value, 2,
        ),
        (
            EnvironmentalJobId.FORESTER,
            "Forester", "جنگلبان / متخصص جنگلداری", "3900.00",
            ["forestry", "surveying", "fire_safety"],
            ["Manage timber quotas", "Lead canopy reforestation"],
            ["مدیریت سهمیه چوب", "هدایت جنگل‌کاری مجدد"],
            EnvironmentalJobId.NATIONAL_PARK_DIRECTOR.value, 1,
        ),
        (
            EnvironmentalJobId.PARK_RANGER,
            "Park Ranger", "محیط‌بان پارک", "3600.00",
            ["patrol", "first_aid", "visitor_management"],
            ["Patrol protected boundaries", "Enforce visitor limits"],
            ["گشت‌زنی در مرز مناطق حفاظت‌شده", "نظارت بر ظرفیت گردشگران"],
            EnvironmentalJobId.NATIONAL_PARK_DIRECTOR.value, 1,
        ),
        (
            EnvironmentalJobId.WILDLIFE_SPECIALIST,
            "Wildlife Specialist", "متخصص حیات وحش", "4400.00",
            ["zoology", "tracking", "conservation"],
            ["Track endangered populations", "Plan wildlife corridors"],
            ["پایش جمعیت گونه‌های در معرض خطر", "طراحی کریدورهای حیات وحش"],
            EnvironmentalJobId.RESTORATION_PROJECT_MANAGER.value, 2,
        ),
        (
            EnvironmentalJobId.CLEAN_ENERGY_SPECIALIST,
            "Clean Energy Specialist", "متخصص انرژی پاک", "4800.00",
            ["renewables", "policy", "grid_basics"],
            ["Evaluate solar/wind incentives", "Support clean transition"],
            ["ارزیابی مشوق‌های خورشیدی و بادی", "پشتیبانی از گذار به انرژی پاک"],
            EnvironmentalJobId.ENVIRONMENTAL_ENGINEER.value, 2,
        ),
        (
            EnvironmentalJobId.RECYCLING_SPECIALIST,
            "Recycling Specialist", "متخصص بازیافت", "3800.00",
            ["sorting", "logistics", "circular_economy"],
            ["Audit municipal recycling programs", "Reduce landfill flow"],
            ["ممیزی برنامه‌های بازیافت شهری", "کاهش جریان دفن پسماند"],
            EnvironmentalJobId.RESTORATION_PROJECT_MANAGER.value, 1,
        ),
        (
            EnvironmentalJobId.ENVIRONMENTAL_ENGINEER,
            "Environmental Engineer", "مهندس محیط زیست", "5800.00",
            ["engineering", "eia", "remediation"],
            ["Design industrial scrubbers", "Review EIA mitigation plans"],
            ["طراحی فیلترهای صنعتی", "بررسی طرح‌های کاهش اثرات زیست‌محیطی"],
            EnvironmentalJobId.RESTORATION_PROJECT_MANAGER.value, 3,
        ),
        (
            EnvironmentalJobId.NATIONAL_PARK_DIRECTOR,
            "National Park Director", "مدیر پارک ملی", "6500.00",
            ["leadership", "budgeting", "conservation"],
            ["Direct park rangers", "Allocate conservation budgets"],
            ["مدیریت محیط‌بانان پارک", "تخصیص بودجه‌های حفاظتی"],
            None, 4,
        ),
        (
            EnvironmentalJobId.CLIMATE_RESEARCHER,
            "Climate Researcher", "پژوهشگر اقلیم", "5600.00",
            ["modeling", "statistics", "climate_science"],
            ["Model regional pollution drift", "Publish annual sustainability data"],
            ["مدل‌سازی روند آلودگی منطقه‌ای", "انتشار داده‌های سالانه پایداری"],
            None, 3,
        ),
        (
            EnvironmentalJobId.RESTORATION_PROJECT_MANAGER,
            "Restoration Project Manager", "مدیر پروژه احیای طبیعت", "6200.00",
            ["project_management", "budgeting", "ecology"],
            ["Lead restoration crews", "Track measured ecological gains"],
            ["هدایت تیم‌های احیا", "پایش بهبودهای اندازه‌گیری‌شده زیست‌محیطی"],
            EnvironmentalJobId.NATIONAL_PARK_DIRECTOR.value, 4,
        ),
    ]
    for rid, en, fa, sal, skills, duties_en, duties_fa, nxt, tier in specs:
        cat.register(
            EnvironmentalJobRole(
                role_id=rid,
                title_en=en,
                title_fa=fa,
                monthly_salary=money(sal),
                skills=skills,
                duties_en=duties_en,
                duties_fa=duties_fa,
                career_next=nxt,
                tier=tier,
            )
        )
    return cat
