"""Section G: International Careers — 11 Global Citizen Roles."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal

CAREER_ROLES: Dict[str, Dict[str, Any]] = {
    "international_org_employee": {
        "title_en": "International Org Employee",
        "title_fa": "کارمند سازمان بین‌المللی",
        "base_salary": Decimal("68000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "global",
    },
    "diplomat": {
        "title_en": "Diplomat",
        "title_fa": "دیپلمات",
        "base_salary": Decimal("74000.00"),
        "required_languages": ["en", "fa"],
        "relocation_required": True,
        "mobility_tier": "diplomatic",
    },
    "translator": {
        "title_en": "Translator",
        "title_fa": "مترجم",
        "base_salary": Decimal("48000.00"),
        "required_languages": ["en", "fa"],
        "relocation_required": False,
        "mobility_tier": "flexible",
    },
    "foreign_branch_manager": {
        "title_en": "Foreign Branch Manager",
        "title_fa": "مدیر شعبه خارجی",
        "base_salary": Decimal("82000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "regional",
    },
    "foreign_trade_specialist": {
        "title_en": "Foreign Trade Specialist",
        "title_fa": "متخصص تجارت خارجی",
        "base_salary": Decimal("64000.00"),
        "required_languages": ["en"],
        "relocation_required": False,
        "mobility_tier": "regional",
    },
    "international_professor": {
        "title_en": "International Professor",
        "title_fa": "استاد بین‌المللی",
        "base_salary": Decimal("76000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "academic",
    },
    "visiting_researcher": {
        "title_en": "Visiting Researcher",
        "title_fa": "پژوهشگر مدعو",
        "base_salary": Decimal("58000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "academic",
    },
    "cross_border_project_manager": {
        "title_en": "Cross-Border Project Manager",
        "title_fa": "مدیر پروژه فرامرزی",
        "base_salary": Decimal("79000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "global",
    },
    "tourism_specialist": {
        "title_en": "Tourism Specialist",
        "title_fa": "متخصص گردشگری",
        "base_salary": Decimal("50000.00"),
        "required_languages": ["en"],
        "relocation_required": False,
        "mobility_tier": "regional",
    },
    "multinational_manager": {
        "title_en": "Multinational Manager",
        "title_fa": "مدیر چندملیتی",
        "base_salary": Decimal("92000.00"),
        "required_languages": ["en"],
        "relocation_required": True,
        "mobility_tier": "global",
    },
    "international_business_consultant": {
        "title_en": "International Business Consultant",
        "title_fa": "مشاور کسب‌وکار بین‌المللی",
        "base_salary": Decimal("86000.00"),
        "required_languages": ["en"],
        "relocation_required": False,
        "mobility_tier": "global",
    },
}


@dataclass
class CareerAssignment:
    assignment_id: str
    citizen_id: str
    role_key: str
    city_id: str
    country_id: str
    annual_salary: Decimal
    currency: str
    relocation_stipend: Decimal = field(default_factory=lambda: Decimal("0.00"))
    required_languages: List[str] = field(default_factory=list)
    mobility_tier: str = "global"
    start_day: int = 1

    def __post_init__(self) -> None:
        self.annual_salary = to_decimal(self.annual_salary)
        self.relocation_stipend = to_decimal(self.relocation_stipend)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assignment_id": self.assignment_id,
            "citizen_id": self.citizen_id,
            "role_key": self.role_key,
            "city_id": self.city_id,
            "country_id": self.country_id,
            "annual_salary": dec_str(self.annual_salary),
            "currency": self.currency,
            "relocation_stipend": dec_str(self.relocation_stipend),
            "required_languages": list(self.required_languages),
            "mobility_tier": self.mobility_tier,
            "start_day": self.start_day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CareerAssignment":
        return cls(
            assignment_id=str(data["assignment_id"]),
            citizen_id=str(data["citizen_id"]),
            role_key=str(data["role_key"]),
            city_id=str(data["city_id"]),
            country_id=str(data["country_id"]),
            annual_salary=to_decimal(data["annual_salary"]),
            currency=str(data["currency"]),
            relocation_stipend=to_decimal(data.get("relocation_stipend", "0.00")),
            required_languages=list(data.get("required_languages", [])),
            mobility_tier=str(data.get("mobility_tier", "global")),
            start_day=int(data.get("start_day", 1)),
        )


class InternationalCareerSystem:
    """Manages all 11 international career roles with Decimal salaries & relocation metadata."""

    def __init__(self, world: WorldCountriesAdapter) -> None:
        self.world = world
        self.assignments: Dict[str, CareerAssignment] = {}
        self._seq = 1

    def _next_id(self) -> str:
        val = f"JOB-{self._seq:04d}"
        self._seq += 1
        return val

    def list_roles(self, locale: str = "en") -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for key, spec in CAREER_ROLES.items():
            out.append({
                "role_key": key,
                "title": spec["title_fa"] if locale.startswith("fa") else spec["title_en"],
                "base_salary": dec_str(spec["base_salary"]),
                "required_languages": list(spec["required_languages"]),
                "relocation_required": bool(spec["relocation_required"]),
                "mobility_tier": spec["mobility_tier"],
            })
        return out

    def hire_citizen(
        self,
        citizen: CitizenProfile,
        role_key: str,
        city_id: str,
        start_day: int = 1,
    ) -> CareerAssignment:
        if role_key not in CAREER_ROLES:
            raise KeyError(f"Unknown international career role_key: {role_key}")
        spec = CAREER_ROLES[role_key]
        city = self.world.get_city(city_id)
        econ_mult = Decimal(str(round(0.85 + city.economic_index * 0.30, 2)))
        salary = to_decimal(spec["base_salary"] * econ_mult)
        stipend = to_decimal(Decimal("2500.00") if spec["relocation_required"] else Decimal("0.00"))
        if stipend > 0:
            citizen.funds = to_decimal(citizen.funds + stipend)
        assignment = CareerAssignment(
            assignment_id=self._next_id(),
            citizen_id=citizen.citizen_id,
            role_key=role_key,
            city_id=city_id,
            country_id=city.country_id,
            annual_salary=salary,
            currency=city.currency,
            relocation_stipend=stipend,
            required_languages=list(spec["required_languages"]),
            mobility_tier=str(spec["mobility_tier"]),
            start_day=start_day,
        )
        self.assignments[assignment.assignment_id] = assignment
        return assignment

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "assignments": {k: v.to_dict() for k, v in self.assignments.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], world: WorldCountriesAdapter) -> "InternationalCareerSystem":
        sys = cls(world)
        sys._seq = int(data.get("seq", 1))
        sys.assignments = {k: CareerAssignment.from_dict(v) for k, v in data.get("assignments", {}).items()}
        return sys
