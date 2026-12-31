"""Section A: National Education Infrastructure.

Supports Ministry of Education, provincial & municipal offices (scalable to
500 provinces + 500 states + Paradise Province), districts, regulations,
academic calendar, budgets (Decimal), inspections, accreditation, and stats.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal


class OfficeLevel(str, Enum):
    PROVINCIAL = "provincial"
    STATE = "state"
    MUNICIPAL = "municipal"


class HolidayType(str, Enum):
    OFFICIAL = "official"
    EDUCATIONAL = "educational"


class AccreditationLevel(str, Enum):
    EXEMPLARY = "exemplary"
    ACCREDITED = "accredited"
    CONDITIONAL = "conditional"
    PROBATION = "probation"


@dataclass
class EducationRegulation:
    id: str
    code: str
    title: BilingualText
    category: str
    summary: BilingualText
    effective_date: str
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "title": self.title.to_dict(),
            "category": self.category,
            "summary": self.summary.to_dict(),
            "effective_date": self.effective_date,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EducationRegulation":
        return cls(
            id=data["id"],
            code=data["code"],
            title=BilingualText.from_dict(data["title"]),
            category=data["category"],
            summary=BilingualText.from_dict(data["summary"]),
            effective_date=data["effective_date"],
            active=bool(data.get("active", True)),
        )


@dataclass
class AcademicHoliday:
    id: str
    name: BilingualText
    date_str: str
    holiday_type: HolidayType

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name.to_dict(),
            "date_str": self.date_str,
            "holiday_type": self.holiday_type.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcademicHoliday":
        return cls(
            id=data["id"],
            name=BilingualText.from_dict(data["name"]),
            date_str=data["date_str"],
            holiday_type=HolidayType(data["holiday_type"]),
        )


@dataclass
class AcademicSemester:
    number: int
    name: BilingualText
    start_date: str
    end_date: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "name": self.name.to_dict(),
            "start_date": self.start_date,
            "end_date": self.end_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcademicSemester":
        return cls(
            number=int(data["number"]),
            name=BilingualText.from_dict(data["name"]),
            start_date=data["start_date"],
            end_date=data["end_date"],
        )


@dataclass
class AcademicCalendar:
    academic_year: str
    semesters: list[AcademicSemester] = field(default_factory=list)
    holidays: list[AcademicHoliday] = field(default_factory=list)
    weekend_weekdays: list[int] = field(default_factory=lambda: [3, 4])  # Thu/Fri default or configurable

    def is_holiday(self, iso_date: str) -> bool:
        return any(h.date_str == iso_date for h in self.holidays)

    def is_school_day(self, iso_date: str) -> bool:
        if self.is_holiday(iso_date):
            return False
        parsed = date.fromisoformat(iso_date)
        if parsed.weekday() in self.weekend_weekdays:
            return False
        return any(s.start_date <= iso_date <= s.end_date for s in self.semesters)

    def to_dict(self) -> dict[str, Any]:
        return {
            "academic_year": self.academic_year,
            "semesters": [s.to_dict() for s in self.semesters],
            "holidays": [h.to_dict() for h in self.holidays],
            "weekend_weekdays": list(self.weekend_weekdays),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcademicCalendar":
        return cls(
            academic_year=data["academic_year"],
            semesters=[AcademicSemester.from_dict(s) for s in data.get("semesters", [])],
            holidays=[AcademicHoliday.from_dict(h) for h in data.get("holidays", [])],
            weekend_weekdays=[int(d) for d in data.get("weekend_weekdays", [3, 4])],
        )


@dataclass
class BudgetAllocation:
    id: str
    fiscal_year: str
    category: str
    allocated_amount: Decimal
    spent_amount: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.allocated_amount = to_decimal(self.allocated_amount, "0.01")
        self.spent_amount = to_decimal(self.spent_amount, "0.01")

    @property
    def remaining(self) -> Decimal:
        return (self.allocated_amount - self.spent_amount).quantize(Decimal("0.01"))

    def spend(self, amount: Decimal | str | int | float) -> Decimal:
        dec = to_decimal(amount, "0.01")
        if dec < Decimal("0.00"):
            raise ValueError("Spend amount cannot be negative")
        if dec > self.remaining:
            raise ValueError(f"Insufficient budget in {self.category}: remaining {self.remaining}, requested {dec}")
        self.spent_amount = (self.spent_amount + dec).quantize(Decimal("0.01"))
        return self.remaining

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "fiscal_year": self.fiscal_year,
            "category": self.category,
            "allocated_amount": decimal_to_str(self.allocated_amount),
            "spent_amount": decimal_to_str(self.spent_amount),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BudgetAllocation":
        return cls(
            id=data["id"],
            fiscal_year=data["fiscal_year"],
            category=data["category"],
            allocated_amount=to_decimal(data["allocated_amount"], "0.01"),
            spent_amount=to_decimal(data.get("spent_amount", "0.00"), "0.01"),
        )


@dataclass
class InspectionReport:
    id: str
    school_id: str
    inspector_name: str
    inspection_date: str
    academic_score: Decimal
    facilities_score: Decimal
    safety_score: Decimal
    findings: str
    recommendations: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.academic_score = to_decimal(self.academic_score, "0.01")
        self.facilities_score = to_decimal(self.facilities_score, "0.01")
        self.safety_score = to_decimal(self.safety_score, "0.01")

    @property
    def overall_score(self) -> Decimal:
        return ((self.academic_score + self.facilities_score + self.safety_score) / Decimal("3")).quantize(
            Decimal("0.01")
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "inspector_name": self.inspector_name,
            "inspection_date": self.inspection_date,
            "academic_score": decimal_to_str(self.academic_score),
            "facilities_score": decimal_to_str(self.facilities_score),
            "safety_score": decimal_to_str(self.safety_score),
            "findings": self.findings,
            "recommendations": list(self.recommendations),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InspectionReport":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            inspector_name=data["inspector_name"],
            inspection_date=data["inspection_date"],
            academic_score=to_decimal(data["academic_score"], "0.01"),
            facilities_score=to_decimal(data["facilities_score"], "0.01"),
            safety_score=to_decimal(data["safety_score"], "0.01"),
            findings=data["findings"],
            recommendations=list(data.get("recommendations", [])),
        )


@dataclass
class AccreditationRecord:
    id: str
    school_id: str
    level: AccreditationLevel
    score: Decimal
    evaluated_date: str
    valid_until: str
    evaluator_office_id: str

    def __post_init__(self) -> None:
        self.score = to_decimal(self.score, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "level": self.level.value,
            "score": decimal_to_str(self.score),
            "evaluated_date": self.evaluated_date,
            "valid_until": self.valid_until,
            "evaluator_office_id": self.evaluator_office_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AccreditationRecord":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            level=AccreditationLevel(data["level"]),
            score=to_decimal(data["score"], "0.01"),
            evaluated_date=data["evaluated_date"],
            valid_until=data["valid_until"],
            evaluator_office_id=data["evaluator_office_id"],
        )


@dataclass
class EducationDistrict:
    id: str
    name: BilingualText
    office_id: str
    max_schools: int
    student_capacity: int
    annual_budget: Decimal
    school_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.annual_budget = to_decimal(self.annual_budget, "0.01")

    def register_school(self, school_id: str) -> None:
        if school_id in self.school_ids:
            return
        if len(self.school_ids) >= self.max_schools:
            raise ValueError(f"District {self.id} has reached max school capacity ({self.max_schools})")
        self.school_ids.append(school_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name.to_dict(),
            "office_id": self.office_id,
            "max_schools": self.max_schools,
            "student_capacity": self.student_capacity,
            "annual_budget": decimal_to_str(self.annual_budget),
            "school_ids": list(self.school_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EducationDistrict":
        return cls(
            id=data["id"],
            name=BilingualText.from_dict(data["name"]),
            office_id=data["office_id"],
            max_schools=int(data["max_schools"]),
            student_capacity=int(data["student_capacity"]),
            annual_budget=to_decimal(data["annual_budget"], "0.01"),
            school_ids=list(data.get("school_ids", [])),
        )


@dataclass
class EducationOffice:
    id: str
    name: BilingualText
    level: OfficeLevel
    region_code: str
    parent_office_id: str | None = None
    district_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name.to_dict(),
            "level": self.level.value,
            "region_code": self.region_code,
            "parent_office_id": self.parent_office_id,
            "district_ids": list(self.district_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EducationOffice":
        return cls(
            id=data["id"],
            name=BilingualText.from_dict(data["name"]),
            level=OfficeLevel(data["level"]),
            region_code=data["region_code"],
            parent_office_id=data.get("parent_office_id"),
            district_ids=list(data.get("district_ids", [])),
        )


class NationalEducationInfrastructure:
    """Top-level Ministry of Education and scalable regional hierarchy."""

    def __init__(
        self,
        ministry_name: BilingualText | None = None,
        calendar: AcademicCalendar | None = None,
        province_scale: int = 500,
        state_scale: int = 500,
    ) -> None:
        self.ministry_name = ministry_name or BilingualText(
            en="Ministry of Education", fa="وزارت آموزش و پرورش"
        )
        self.calendar = calendar or AcademicCalendar(academic_year="2026-2027")
        self.province_scale = province_scale
        self.state_scale = state_scale
        self.offices: dict[str, EducationOffice] = {}
        self.districts: dict[str, EducationDistrict] = {}
        self.regulations: dict[str, EducationRegulation] = {}
        self.budgets: dict[str, BudgetAllocation] = {}
        self.inspections: dict[str, InspectionReport] = {}
        self.accreditations: dict[str, AccreditationRecord] = {}

    def add_office(self, office: EducationOffice) -> None:
        self.offices[office.id] = office

    def add_district(self, district: EducationDistrict) -> None:
        self.districts[district.id] = district
        office = self.offices.get(district.office_id)
        if office and district.id not in office.district_ids:
            office.district_ids.append(district.id)

    def add_regulation(self, regulation: EducationRegulation) -> None:
        self.regulations[regulation.id] = regulation

    def add_budget(self, allocation: BudgetAllocation) -> None:
        self.budgets[allocation.id] = allocation

    def total_budget_allocated(self) -> Decimal:
        total = sum((b.allocated_amount for b in self.budgets.values()), Decimal("0.00"))
        return total.quantize(Decimal("0.01"))

    def total_budget_spent(self) -> Decimal:
        total = sum((b.spent_amount for b in self.budgets.values()), Decimal("0.00"))
        return total.quantize(Decimal("0.01"))

    def record_inspection(self, report: InspectionReport) -> None:
        self.inspections[report.id] = report

    def evaluate_accreditation(
        self,
        record_id: str,
        school_id: str,
        score: Decimal | str | int | float,
        evaluated_date: str,
        valid_until: str,
        evaluator_office_id: str,
    ) -> AccreditationRecord:
        dec_score = to_decimal(score, "0.01")
        if dec_score >= Decimal("90.00"):
            level = AccreditationLevel.EXEMPLARY
        elif dec_score >= Decimal("75.00"):
            level = AccreditationLevel.ACCREDITED
        elif dec_score >= Decimal("60.00"):
            level = AccreditationLevel.CONDITIONAL
        else:
            level = AccreditationLevel.PROBATION
        record = AccreditationRecord(
            id=record_id,
            school_id=school_id,
            level=level,
            score=dec_score,
            evaluated_date=evaluated_date,
            valid_until=valid_until,
            evaluator_office_id=evaluator_office_id,
        )
        self.accreditations[record.id] = record
        return record

    def generate_scale_region_id(self, region_kind: str, index: int) -> str:
        """Generate deterministic IDs compatible with 500 provinces + 500 states."""
        if region_kind == "province":
            if not (1 <= index <= self.province_scale):
                raise ValueError(f"Province index out of range (1..{self.province_scale})")
            return f"prov_{index:03d}"
        if region_kind == "state":
            if not (1 <= index <= self.state_scale):
                raise ValueError(f"State index out of range (1..{self.state_scale})")
            return f"state_{index:03d}"
        raise ValueError(f"Unknown region_kind: {region_kind}")

    def generate_student_statistics(
        self, schools: dict[str, Any], students: dict[str, Any]
    ) -> dict[str, Any]:
        """Compute live statistical report across schools, districts, and grades."""
        by_grade: dict[int, int] = {}
        by_track: dict[str, int] = {}
        by_district: dict[str, int] = {}
        active_students = 0
        total_capacity = sum(int(s.capacity) for s in schools.values())

        for student in students.values():
            if not getattr(student, "active", True):
                continue
            active_students += 1
            by_grade[student.grade_level] = by_grade.get(student.grade_level, 0) + 1
            track_key = str(getattr(student, "track", "general"))
            by_track[track_key] = by_track.get(track_key, 0) + 1
            school = schools.get(student.school_id)
            if school:
                by_district[school.district_id] = by_district.get(school.district_id, 0) + 1

        utilization = (
            (Decimal(active_students) * Decimal("100") / Decimal(total_capacity)).quantize(Decimal("0.01"))
            if total_capacity > 0
            else Decimal("0.00")
        )
        return {
            "total_schools": len(schools),
            "active_students": active_students,
            "total_capacity": total_capacity,
            "capacity_utilization_percent": decimal_to_str(utilization),
            "by_grade": by_grade,
            "by_track": by_track,
            "by_district": by_district,
            "province_scale": self.province_scale,
            "state_scale": self.state_scale,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "ministry_name": self.ministry_name.to_dict(),
            "calendar": self.calendar.to_dict(),
            "province_scale": self.province_scale,
            "state_scale": self.state_scale,
            "offices": {k: v.to_dict() for k, v in self.offices.items()},
            "districts": {k: v.to_dict() for k, v in self.districts.items()},
            "regulations": {k: v.to_dict() for k, v in self.regulations.items()},
            "budgets": {k: v.to_dict() for k, v in self.budgets.items()},
            "inspections": {k: v.to_dict() for k, v in self.inspections.items()},
            "accreditations": {k: v.to_dict() for k, v in self.accreditations.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NationalEducationInfrastructure":
        infra = cls(
            ministry_name=BilingualText.from_dict(data["ministry_name"]),
            calendar=AcademicCalendar.from_dict(data["calendar"]),
            province_scale=int(data.get("province_scale", 500)),
            state_scale=int(data.get("state_scale", 500)),
        )
        infra.offices = {k: EducationOffice.from_dict(v) for k, v in data.get("offices", {}).items()}
        infra.districts = {k: EducationDistrict.from_dict(v) for k, v in data.get("districts", {}).items()}
        infra.regulations = {
            k: EducationRegulation.from_dict(v) for k, v in data.get("regulations", {}).items()
        }
        infra.budgets = {k: BudgetAllocation.from_dict(v) for k, v in data.get("budgets", {}).items()}
        infra.inspections = {
            k: InspectionReport.from_dict(v) for k, v in data.get("inspections", {}).items()
        }
        infra.accreditations = {
            k: AccreditationRecord.from_dict(v) for k, v in data.get("accreditations", {}).items()
        }
        return infra
