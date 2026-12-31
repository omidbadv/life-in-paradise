"""Section A: Environmental Institutions (fictional / in-world).

Models environmental protection agencies, provincial departments, wildlife
protection centers, natural resources organizations, monitoring centers,
specialists, conservation officers, Decimal conservation budgets, national
programs, and regional performance reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import ZERO, d2s, dec, money, s2d


class InstitutionType(str, Enum):
    PROTECTION_AGENCY = "environmental_protection_agency"
    PROVINCIAL_DEPARTMENT = "provincial_environmental_department"
    WILDLIFE_CENTER = "wildlife_protection_center"
    NATURAL_RESOURCES_ORG = "natural_resources_organization"
    MONITORING_CENTER = "environmental_monitoring_center"


@dataclass
class NationalProgram:
    program_id: str
    title_en: str
    title_fa: str
    allocated_budget: Decimal
    spent_budget: Decimal = ZERO
    target_region: str = "national"
    progress_pct: Decimal = ZERO
    active: bool = True

    def spend(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < ZERO:
            raise ValueError("Spend amount cannot be negative.")
        if self.spent_budget + amt > self.allocated_budget:
            raise ValueError(
                f"Program '{self.program_id}' budget exceeded: "
                f"{self.spent_budget + amt} > {self.allocated_budget}."
            )
        self.spent_budget = money(self.spent_budget + amt)
        return self.remaining_budget()

    def remaining_budget(self) -> Decimal:
        return money(self.allocated_budget - self.spent_budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "program_id": self.program_id,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "allocated_budget": d2s(self.allocated_budget),
            "spent_budget": d2s(self.spent_budget),
            "target_region": self.target_region,
            "progress_pct": d2s(self.progress_pct),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NationalProgram":
        return cls(
            program_id=str(data["program_id"]),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            allocated_budget=s2d(data["allocated_budget"]),
            spent_budget=s2d(data.get("spent_budget", "0.00")),
            target_region=str(data.get("target_region", "national")),
            progress_pct=s2d(data.get("progress_pct", "0.00")),
            active=bool(data.get("active", True)),
        )


@dataclass
class RegionalPerformanceReport:
    region: str
    tick: int
    compliance_score: Decimal
    conservation_score: Decimal
    monitoring_coverage_pct: Decimal
    budget_utilization_pct: Decimal
    notes_en: str = ""
    notes_fa: str = ""

    def overall_score(self) -> Decimal:
        return dec(
            (
                self.compliance_score
                + self.conservation_score
                + self.monitoring_coverage_pct
            )
            / Decimal("3")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region": self.region,
            "tick": self.tick,
            "compliance_score": d2s(self.compliance_score),
            "conservation_score": d2s(self.conservation_score),
            "monitoring_coverage_pct": d2s(self.monitoring_coverage_pct),
            "budget_utilization_pct": d2s(self.budget_utilization_pct),
            "notes_en": self.notes_en,
            "notes_fa": self.notes_fa,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RegionalPerformanceReport":
        return cls(
            region=str(data["region"]),
            tick=int(data["tick"]),
            compliance_score=s2d(data["compliance_score"]),
            conservation_score=s2d(data["conservation_score"]),
            monitoring_coverage_pct=s2d(data["monitoring_coverage_pct"]),
            budget_utilization_pct=s2d(data["budget_utilization_pct"]),
            notes_en=str(data.get("notes_en", "")),
            notes_fa=str(data.get("notes_fa", "")),
        )


@dataclass
class EnvironmentalInstitution:
    institution_id: str
    name_en: str
    name_fa: str
    institution_type: InstitutionType
    region: str
    conservation_budget: Decimal
    spent_budget: Decimal = ZERO
    specialists_count: int = 0
    conservation_officers_count: int = 0
    programs: Dict[str, NationalProgram] = field(default_factory=dict)

    def remaining_budget(self) -> Decimal:
        return money(self.conservation_budget - self.spent_budget)

    def allocate_funds(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < ZERO:
            raise ValueError("Allocation cannot be negative.")
        if self.spent_budget + amt > self.conservation_budget:
            raise ValueError(
                f"Insufficient budget at '{self.institution_id}': "
                f"need {amt}, remaining {self.remaining_budget()}."
            )
        self.spent_budget = money(self.spent_budget + amt)
        return self.remaining_budget()

    def add_revenue(self, amount: Decimal) -> Decimal:
        """Add collected green taxes or fines to the conservation budget."""
        amt = money(amount)
        if amt < ZERO:
            raise ValueError("Revenue cannot be negative.")
        self.conservation_budget = money(self.conservation_budget + amt)
        return self.conservation_budget

    def register_program(self, program: NationalProgram) -> None:
        self.programs[program.program_id] = program

    def utilization_pct(self) -> Decimal:
        if self.conservation_budget <= ZERO:
            return ZERO
        return dec((self.spent_budget / self.conservation_budget) * Decimal("100"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "institution_id": self.institution_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "institution_type": self.institution_type.value,
            "region": self.region,
            "conservation_budget": d2s(self.conservation_budget),
            "spent_budget": d2s(self.spent_budget),
            "specialists_count": self.specialists_count,
            "conservation_officers_count": self.conservation_officers_count,
            "programs": {k: v.to_dict() for k, v in self.programs.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvironmentalInstitution":
        return cls(
            institution_id=str(data["institution_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            institution_type=InstitutionType(data["institution_type"]),
            region=str(data["region"]),
            conservation_budget=s2d(data["conservation_budget"]),
            spent_budget=s2d(data.get("spent_budget", "0.00")),
            specialists_count=int(data.get("specialists_count", 0)),
            conservation_officers_count=int(data.get("conservation_officers_count", 0)),
            programs={
                k: NationalProgram.from_dict(v)
                for k, v in data.get("programs", {}).items()
            },
        )


@dataclass
class InstitutionRegistry:
    """Manages all five institutional tiers plus regional performance reports."""

    institutions: Dict[str, EnvironmentalInstitution] = field(default_factory=dict)
    reports: List[RegionalPerformanceReport] = field(default_factory=list)

    def register(self, institution: EnvironmentalInstitution) -> None:
        self.institutions[institution.institution_id] = institution

    def get(self, institution_id: str) -> Optional[EnvironmentalInstitution]:
        return self.institutions.get(institution_id)

    def total_budget(self) -> Decimal:
        total = ZERO
        for inst in self.institutions.values():
            total += inst.conservation_budget
        return money(total)

    def total_spent(self) -> Decimal:
        total = ZERO
        for inst in self.institutions.values():
            total += inst.spent_budget
        return money(total)

    def total_remaining(self) -> Decimal:
        return money(self.total_budget() - self.total_spent())

    def total_staff(self) -> int:
        return sum(
            inst.specialists_count + inst.conservation_officers_count
            for inst in self.institutions.values()
        )

    def generate_regional_report(
        self,
        region: str,
        tick: int,
        compliance_score: Decimal,
        conservation_score: Decimal,
        monitoring_coverage_pct: Decimal,
        notes_en: str = "",
        notes_fa: str = "",
    ) -> RegionalPerformanceReport:
        regional_insts = [i for i in self.institutions.values() if i.region == region]
        if regional_insts:
            budget_sum = sum((i.conservation_budget for i in regional_insts), ZERO)
            spent_sum = sum((i.spent_budget for i in regional_insts), ZERO)
            util = (
                dec((spent_sum / budget_sum) * Decimal("100"))
                if budget_sum > ZERO
                else ZERO
            )
        else:
            util = ZERO
        report = RegionalPerformanceReport(
            region=region,
            tick=tick,
            compliance_score=dec(compliance_score),
            conservation_score=dec(conservation_score),
            monitoring_coverage_pct=dec(monitoring_coverage_pct),
            budget_utilization_pct=util,
            notes_en=notes_en,
            notes_fa=notes_fa,
        )
        self.reports.append(report)
        return report

    def to_dict(self) -> Dict[str, Any]:
        return {
            "institutions": {k: v.to_dict() for k, v in self.institutions.items()},
            "reports": [r.to_dict() for r in self.reports],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InstitutionRegistry":
        return cls(
            institutions={
                k: EnvironmentalInstitution.from_dict(v)
                for k, v in data.get("institutions", {}).items()
            },
            reports=[
                RegionalPerformanceReport.from_dict(r)
                for r in data.get("reports", [])
            ],
        )


def build_default_institutions() -> InstitutionRegistry:
    """Create the five canonical fictional environmental institutions."""
    reg = InstitutionRegistry()
    reg.register(
        EnvironmentalInstitution(
            institution_id="epa_national",
            name_en="Paradise Environmental Protection Agency",
            name_fa="آژانس حفاظت از محیط زیست پارادایس",
            institution_type=InstitutionType.PROTECTION_AGENCY,
            region="national",
            conservation_budget=money("2500000.00"),
            specialists_count=45,
            conservation_officers_count=30,
        )
    )
    reg.register(
        EnvironmentalInstitution(
            institution_id="dept_north",
            name_en="North Valley Provincial Environmental Department",
            name_fa="اداره محیط زیست استان دره شمالی",
            institution_type=InstitutionType.PROVINCIAL_DEPARTMENT,
            region="north_valley",
            conservation_budget=money("800000.00"),
            specialists_count=18,
            conservation_officers_count=22,
        )
    )
    reg.register(
        EnvironmentalInstitution(
            institution_id="wildlife_hq",
            name_en="National Wildlife Protection Center",
            name_fa="مرکز ملی حفاظت از حیات وحش",
            institution_type=InstitutionType.WILDLIFE_CENTER,
            region="highlands",
            conservation_budget=money("650000.00"),
            specialists_count=20,
            conservation_officers_count=35,
        )
    )
    reg.register(
        EnvironmentalInstitution(
            institution_id="nat_res_org",
            name_en="Natural Resources Stewardship Organization",
            name_fa="سازمان مدیریت منابع طبیعی",
            institution_type=InstitutionType.NATURAL_RESOURCES_ORG,
            region="national",
            conservation_budget=money("1200000.00"),
            specialists_count=30,
            conservation_officers_count=25,
        )
    )
    reg.register(
        EnvironmentalInstitution(
            institution_id="mon_center_central",
            name_en="Central Environmental Monitoring Center",
            name_fa="مرکز مرکزی پایش محیط زیست",
            institution_type=InstitutionType.MONITORING_CENTER,
            region="central_basin",
            conservation_budget=money("550000.00"),
            specialists_count=28,
            conservation_officers_count=10,
        )
    )
    epa = reg.get("epa_national")
    assert epa is not None
    epa.register_program(
        NationalProgram(
            program_id="prog_green_horizon",
            title_en="Green Horizon National Shield",
            title_fa="طرح ملی سپر افق سبز",
            allocated_budget=money("500000.00"),
            target_region="national",
            progress_pct=dec("15.00"),
        )
    )
    return reg
