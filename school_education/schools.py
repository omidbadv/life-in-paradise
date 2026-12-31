"""Section B: School Types & School Registry.

Supports all 12 school types with independent attributes and Decimal costs/tuition.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal


class SchoolType(str, Enum):
    ELEMENTARY = "elementary"
    LOWER_SECONDARY = "lower_secondary"
    UPPER_SECONDARY = "upper_secondary"
    THEORETICAL_HIGH_SCHOOL = "theoretical_high_school"
    TECHNICAL_CONSERVATORY = "technical_conservatory"  # Honarestan
    ARTS_CONSERVATORY = "arts_conservatory"
    PUBLIC_SCHOOL = "public_school"
    PRIVATE_SCHOOL = "private_school"
    NIGHT_SCHOOL = "night_school"
    ADULT_EDUCATION_CENTER = "adult_education_center"
    SPECIALIZED_SCHOOL = "specialized_school"
    VOCATIONAL_TRAINING_CENTER = "vocational_training_center"


@dataclass
class School:
    id: str
    name: BilingualText
    school_type: SchoolType
    district_id: str
    address: BilingualText
    capacity: int
    classroom_count: int
    tuition_fee: Decimal = Decimal("0.00")
    annual_operating_cost: Decimal = Decimal("0.00")
    operating_hours: str = "07:30-14:00"
    active: bool = True
    principal_id: str | None = None
    vice_principal_ids: list[str] = field(default_factory=list)
    staff_ids: list[str] = field(default_factory=list)
    facility_ids: list[str] = field(default_factory=list)
    class_ids: list[str] = field(default_factory=list)
    student_ids: list[str] = field(default_factory=list)
    secondary_types: list[SchoolType] = field(default_factory=list)
    accreditation_id: str | None = None

    def __post_init__(self) -> None:
        self.tuition_fee = to_decimal(self.tuition_fee, "0.01")
        self.annual_operating_cost = to_decimal(self.annual_operating_cost, "0.01")
        if self.capacity < 0:
            raise ValueError("School capacity cannot be negative")

    @property
    def is_full(self) -> bool:
        return len(self.student_ids) >= self.capacity

    def enroll_student_id(self, student_id: str) -> None:
        if student_id in self.student_ids:
            return
        if self.is_full:
            raise ValueError(f"School {self.id} is at full capacity ({self.capacity})")
        self.student_ids.append(student_id)

    def remove_student_id(self, student_id: str) -> None:
        if student_id in self.student_ids:
            self.student_ids.remove(student_id)

    def add_staff_id(self, staff_id: str) -> None:
        if staff_id not in self.staff_ids:
            self.staff_ids.append(staff_id)

    def remove_staff_id(self, staff_id: str) -> None:
        if staff_id in self.staff_ids:
            self.staff_ids.remove(staff_id)
        if self.principal_id == staff_id:
            self.principal_id = None
        if staff_id in self.vice_principal_ids:
            self.vice_principal_ids.remove(staff_id)

    def matches_type(self, school_type: SchoolType) -> bool:
        return self.school_type == school_type or school_type in self.secondary_types

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name.to_dict(),
            "school_type": self.school_type.value,
            "secondary_types": [t.value for t in self.secondary_types],
            "district_id": self.district_id,
            "address": self.address.to_dict(),
            "capacity": self.capacity,
            "classroom_count": self.classroom_count,
            "tuition_fee": decimal_to_str(self.tuition_fee),
            "annual_operating_cost": decimal_to_str(self.annual_operating_cost),
            "operating_hours": self.operating_hours,
            "active": self.active,
            "principal_id": self.principal_id,
            "vice_principal_ids": list(self.vice_principal_ids),
            "staff_ids": list(self.staff_ids),
            "facility_ids": list(self.facility_ids),
            "class_ids": list(self.class_ids),
            "student_ids": list(self.student_ids),
            "accreditation_id": self.accreditation_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "School":
        return cls(
            id=data["id"],
            name=BilingualText.from_dict(data["name"]),
            school_type=SchoolType(data["school_type"]),
            secondary_types=[SchoolType(t) for t in data.get("secondary_types", [])],
            district_id=data["district_id"],
            address=BilingualText.from_dict(data["address"]),
            capacity=int(data["capacity"]),
            classroom_count=int(data["classroom_count"]),
            tuition_fee=to_decimal(data.get("tuition_fee", "0.00"), "0.01"),
            annual_operating_cost=to_decimal(data.get("annual_operating_cost", "0.00"), "0.01"),
            operating_hours=data.get("operating_hours", "07:30-14:00"),
            active=bool(data.get("active", True)),
            principal_id=data.get("principal_id"),
            vice_principal_ids=list(data.get("vice_principal_ids", [])),
            staff_ids=list(data.get("staff_ids", [])),
            facility_ids=list(data.get("facility_ids", [])),
            class_ids=list(data.get("class_ids", [])),
            student_ids=list(data.get("student_ids", [])),
            accreditation_id=data.get("accreditation_id"),
        )


class SchoolRegistry:
    """Registry managing all schools across types and districts."""

    def __init__(self) -> None:
        self.schools: dict[str, School] = {}

    def register(self, school: School) -> School:
        self.schools[school.id] = school
        return school

    def get(self, school_id: str) -> School:
        if school_id not in self.schools:
            raise KeyError(f"School not found: {school_id}")
        return self.schools[school_id]

    def list_by_type(self, school_type: SchoolType) -> list[School]:
        return [s for s in self.schools.values() if s.matches_type(school_type)]

    def list_by_district(self, district_id: str) -> list[School]:
        return [s for s in self.schools.values() if s.district_id == district_id]

    def to_dict(self) -> dict[str, Any]:
        return {k: v.to_dict() for k, v in self.schools.items()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SchoolRegistry":
        reg = cls()
        reg.schools = {k: School.from_dict(v) for k, v in data.items()}
        return reg
