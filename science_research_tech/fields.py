"""Section C: Scientific Fields — 18 Independent In-World Domains.

ALL budgets, outputs, and researcher stats are fictional simulation data only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import BilingualText, D, money_from, money_str

EIGHTEEN_FIELD_DEFS: List[Dict[str, str]] = [
    {"id": "basic_sciences", "en": "Basic Sciences", "fa": "علوم پایه"},
    {"id": "biology", "en": "Biology", "fa": "زیست‌شناسی"},
    {"id": "chemistry", "en": "Chemistry", "fa": "شیمی"},
    {"id": "physics", "en": "Physics", "fa": "فیزیک"},
    {"id": "mathematics", "en": "Mathematics", "fa": "ریاضیات"},
    {"id": "computer_science", "en": "Computer Science", "fa": "علوم کامپیوتر"},
    {"id": "ai", "en": "Artificial Intelligence", "fa": "هوش مصنوعی"},
    {"id": "social_sciences", "en": "Social Sciences", "fa": "علوم اجتماعی"},
    {"id": "psychology", "en": "Psychology", "fa": "روان‌شناسی"},
    {"id": "economics", "en": "Economics", "fa": "اقتصاد"},
    {"id": "environment", "en": "Environment", "fa": "محیط‌زیست"},
    {"id": "agriculture", "en": "Agriculture", "fa": "کشاورزی"},
    {"id": "engineering", "en": "Engineering", "fa": "مهندسی"},
    {"id": "medical_technology", "en": "Medical Technology", "fa": "فناوری پزشکی"},
    {"id": "energy", "en": "Energy", "fa": "انرژی"},
    {"id": "transportation_sciences", "en": "Transportation Sciences", "fa": "علوم حمل‌ونقل"},
    {"id": "humanities", "en": "Humanities", "fa": "علوم انسانی"},
    {"id": "linguistics", "en": "Linguistics", "fa": "زبان‌شناسی"},
]


@dataclass
class ScientificField:
    """Represents one of the 18 independent in-world scientific domains."""

    field_id: str
    name: BilingualText
    budget: Decimal = field(default_factory=lambda: D("0.00"))
    centers: List[str] = field(default_factory=list)
    researchers: List[str] = field(default_factory=list)
    projects: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def allocate_budget(self, amount: Decimal) -> Decimal:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Budget allocation cannot be negative.")
        self.budget = D(self.budget + amt)
        return self.budget

    def deduct_budget(self, amount: Decimal) -> Decimal:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Deduction amount cannot be negative.")
        if amt > self.budget:
            raise ValueError(
                f"Insufficient budget in field '{self.field_id}': "
                f"requested {money_str(amt)}, available {money_str(self.budget)}."
            )
        self.budget = D(self.budget - amt)
        return self.budget

    def register_center(self, center_id: str) -> None:
        if center_id not in self.centers:
            self.centers.append(center_id)

    def register_researcher(self, researcher_id: str) -> None:
        if researcher_id not in self.researchers:
            self.researchers.append(researcher_id)

    def register_project(self, project_id: str) -> None:
        if project_id not in self.projects:
            self.projects.append(project_id)

    def record_output(self, output_id: str) -> None:
        if output_id not in self.outputs:
            self.outputs.append(output_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "field_id": self.field_id,
            "name": self.name.to_dict(),
            "budget": money_str(self.budget),
            "centers": list(self.centers),
            "researchers": list(self.researchers),
            "projects": list(self.projects),
            "outputs": list(self.outputs),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScientificField":
        return cls(
            field_id=str(data["field_id"]),
            name=BilingualText.from_dict(data["name"]),
            budget=money_from(data.get("budget", "0.00")),
            centers=list(data.get("centers", [])),
            researchers=list(data.get("researchers", [])),
            projects=list(data.get("projects", [])),
            outputs=list(data.get("outputs", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class ScientificFieldRegistry:
    """Registry holding all 18 independent scientific domains."""

    def __init__(self, populate_defaults: bool = True) -> None:
        self.fields: Dict[str, ScientificField] = {}
        if populate_defaults:
            for item in EIGHTEEN_FIELD_DEFS:
                self.fields[item["id"]] = ScientificField(
                    field_id=item["id"],
                    name=BilingualText(en=item["en"], fa=item["fa"]),
                    budget=D("250000.00"),
                )

    def get(self, field_id: str) -> Optional[ScientificField]:
        return self.fields.get(field_id)

    def require(self, field_id: str) -> ScientificField:
        if field_id not in self.fields:
            raise KeyError(f"Unknown scientific field: {field_id!r}")
        return self.fields[field_id]

    def total_budget(self) -> Decimal:
        total = D("0.00")
        for f in self.fields.values():
            total = D(total + f.budget)
        return total

    def total_outputs(self) -> int:
        return sum(len(f.outputs) for f in self.fields.values())

    def to_dict(self) -> Dict[str, Any]:
        return {fid: f.to_dict() for fid, f in self.fields.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScientificFieldRegistry":
        reg = cls(populate_defaults=False)
        for fid, fdata in data.items():
            reg.fields[fid] = ScientificField.from_dict(fdata)
        return reg
