"""Shared domain types, Decimal helpers, and bilingual i18n utilities for Package 06."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Literal

SCHEMA_VERSION: int = 1
DEFAULT_LANG: Literal["en", "fa"] = "en"

Locale = Literal["en", "fa"]
TWO_DP = Decimal("0.01")


def money(value: Any) -> Decimal:
    """Coerce numeric or string input to a quantized 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, int):
        d = Decimal(value)
    elif isinstance(value, float):
        d = Decimal(str(value))
    else:
        d = Decimal(str(value))
    return d.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def direction_for(lang: str) -> str:
    """Return HTML text direction attribute value for the active locale."""
    return "rtl" if lang == "fa" else "ltr"


def tr(en: str, fa: str, lang: str = DEFAULT_LANG) -> str:
    """Select localized text in English or Persian."""
    return fa if lang == "fa" else en


def decimal_to_str(value: Decimal) -> str:
    return str(money(value))


@dataclass
class CharacterState:
    """Lightweight shared character representation (sighted by default)."""

    character_id: str
    name: str
    age: int = 20
    is_blind: bool = False
    locale: Locale = "en"
    health: int = 80
    energy: int = 80
    stress: int = 20
    cash: Decimal = field(default_factory=lambda: money("1000.00"))
    skills: Dict[str, int] = field(default_factory=dict)
    degrees: list[str] = field(default_factory=list)
    education_level: str = "high_school"
    current_job: str | None = None
    monthly_income: Decimal = field(default_factory=lambda: money("0.00"))
    insurance_active: bool = False
    insurance_plan: str | None = None
    health_records: list[dict[str, Any]] = field(default_factory=list)
    research_projects: list[str] = field(default_factory=list)
    patents: list[str] = field(default_factory=list)
    companies: list[str] = field(default_factory=list)
    sports_activities: list[dict[str, Any]] = field(default_factory=list)

    def clamp_vitals(self) -> None:
        self.health = max(0, min(100, int(self.health)))
        self.energy = max(0, min(100, int(self.energy)))
        self.stress = max(0, min(100, int(self.stress)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "age": self.age,
            "is_blind": self.is_blind,
            "locale": self.locale,
            "health": self.health,
            "energy": self.energy,
            "stress": self.stress,
            "cash": decimal_to_str(self.cash),
            "skills": dict(self.skills),
            "degrees": list(self.degrees),
            "education_level": self.education_level,
            "current_job": self.current_job,
            "monthly_income": decimal_to_str(self.monthly_income),
            "insurance_active": self.insurance_active,
            "insurance_plan": self.insurance_plan,
            "health_records": list(self.health_records),
            "research_projects": list(self.research_projects),
            "patents": list(self.patents),
            "companies": list(self.companies),
            "sports_activities": list(self.sports_activities),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CharacterState":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            age=int(data.get("age", 20)),
            is_blind=bool(data.get("is_blind", False)),
            locale="fa" if data.get("locale") == "fa" else "en",
            health=int(data.get("health", 80)),
            energy=int(data.get("energy", 80)),
            stress=int(data.get("stress", 20)),
            cash=money(data.get("cash", "0.00")),
            skills={str(k): int(v) for k, v in data.get("skills", {}).items()},
            degrees=[str(d) for d in data.get("degrees", [])],
            education_level=str(data.get("education_level", "high_school")),
            current_job=data.get("current_job"),
            monthly_income=money(data.get("monthly_income", "0.00")),
            insurance_active=bool(data.get("insurance_active", False)),
            insurance_plan=data.get("insurance_plan"),
            health_records=list(data.get("health_records", [])),
            research_projects=[str(p) for p in data.get("research_projects", [])],
            patents=[str(p) for p in data.get("patents", [])],
            companies=[str(c) for c in data.get("companies", [])],
            sports_activities=list(data.get("sports_activities", [])),
        )
