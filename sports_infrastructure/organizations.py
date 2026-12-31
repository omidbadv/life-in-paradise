"""Section A: Sports Organizations & Regional Hierarchy (fictional / in-world).

Supports all 10 organization types, the 500 provinces + 500 states + Paradise Province
hierarchy, Decimal sports budgets, directors & staff, performance reports, and annual
sports calendars.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import SportsAdapters
from .models import (
    CalendarEvent,
    OrganizationType,
    PerformanceReport,
    RegionKind,
    StaffMember,
    money,
    parse_decimal,
)


@dataclass
class AdminRegion:
    """Represents a node in the 500 provinces + 500 states + Paradise Province hierarchy."""

    region_id: str
    name: str
    kind: RegionKind
    parent_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region_id": self.region_id,
            "name": self.name,
            "kind": self.kind.value,
            "parent_id": self.parent_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AdminRegion":
        return cls(
            region_id=data["region_id"],
            name=data["name"],
            kind=RegionKind(data["kind"]),
            parent_id=data.get("parent_id"),
        )


def build_region_hierarchy_counts() -> Dict[str, int]:
    """Return canonical capacity counts for the world administrative hierarchy."""
    return {
        "provinces": 500,
        "states": 500,
        "paradise_province": 1,
        "total_top_level_regions": 1001,
    }


def generate_canonical_regions(
    province_count: int = 500,
    state_count: int = 500,
    include_paradise: bool = True,
) -> Dict[str, AdminRegion]:
    """Generate the fictional administrative region map (500 provinces + 500 states + Paradise Province)."""
    regions: Dict[str, AdminRegion] = {
        "NAT-001": AdminRegion(region_id="NAT-001", name="Republic of Paradise", kind=RegionKind.NATIONAL)
    }
    if include_paradise:
        regions["PRV-PARADISE"] = AdminRegion(
            region_id="PRV-PARADISE",
            name="Paradise Province",
            kind=RegionKind.PARADISE_PROVINCE,
            parent_id="NAT-001",
        )
    for idx in range(1, province_count + 1):
        rid = f"PRV-{idx:03d}"
        regions[rid] = AdminRegion(
            region_id=rid,
            name=f"Aurelia Province {idx:03d}",
            kind=RegionKind.PROVINCE,
            parent_id="NAT-001",
        )
    for idx in range(1, state_count + 1):
        rid = f"STA-{idx:03d}"
        regions[rid] = AdminRegion(
            region_id=rid,
            name=f"Solis State {idx:03d}",
            kind=RegionKind.STATE,
            parent_id="NAT-001",
        )
    return regions


@dataclass
class SportsOrganization:
    """Represents a fictional national, provincial, city, federation, or committee org."""

    org_id: str
    name: str
    org_type: OrganizationType
    region_id: str
    parent_org_id: Optional[str] = None
    sport_focus: Optional[str] = None
    director: Optional[StaffMember] = None
    staff: List[StaffMember] = field(default_factory=list)
    budget_allocated: Decimal = field(default_factory=lambda: money("0.00"))
    budget_spent: Decimal = field(default_factory=lambda: money("0.00"))
    annual_calendar: List[CalendarEvent] = field(default_factory=list)
    performance_reports: List[PerformanceReport] = field(default_factory=list)

    @property
    def budget_remaining(self) -> Decimal:
        return money(self.budget_allocated - self.budget_spent)

    def allocate_budget(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Budget allocation must be non-negative.")
        self.budget_allocated = money(self.budget_allocated + amt)
        return self.budget_allocated

    def spend_budget(self, amount: Decimal, reason: str = "") -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Budget expenditure must be non-negative.")
        if amt > self.budget_remaining:
            raise ValueError(
                f"Insufficient budget in {self.org_id}: need {amt}, remaining {self.budget_remaining} ({reason})"
            )
        self.budget_spent = money(self.budget_spent + amt)
        return self.budget_remaining

    def assign_director(self, director: StaffMember, adapters: Optional[SportsAdapters] = None) -> None:
        director.assigned_unit_id = self.org_id
        self.director = director
        if adapters is not None:
            adapters.jobs.register_position(director.staff_id, self.org_id, director.role, director.salary)

    def add_staff(self, member: StaffMember, adapters: Optional[SportsAdapters] = None) -> None:
        member.assigned_unit_id = self.org_id
        self.staff.append(member)
        if adapters is not None:
            adapters.jobs.register_position(member.staff_id, self.org_id, member.role, member.salary)

    def add_calendar_event(self, event: CalendarEvent) -> None:
        self.annual_calendar.append(event)

    def total_payroll(self) -> Decimal:
        total = self.director.salary if self.director else Decimal("0.00")
        for member in self.staff:
            total += member.salary
        return money(total)

    def generate_performance_report(
        self,
        report_id: str,
        period: str,
        participation_count: int,
        summary: str = "",
    ) -> PerformanceReport:
        report = PerformanceReport(
            report_id=report_id,
            org_id=self.org_id,
            period=period,
            events_delivered=len(self.annual_calendar),
            budget_spent=self.budget_spent,
            budget_remaining=self.budget_remaining,
            participation_count=participation_count,
            summary=summary or f"{self.name} delivered {len(self.annual_calendar)} events in {period}.",
        )
        self.performance_reports.append(report)
        return report

    def to_dict(self) -> Dict[str, Any]:
        return {
            "org_id": self.org_id,
            "name": self.name,
            "org_type": self.org_type.value,
            "region_id": self.region_id,
            "parent_org_id": self.parent_org_id,
            "sport_focus": self.sport_focus,
            "director": self.director.to_dict() if self.director else None,
            "staff": [m.to_dict() for m in self.staff],
            "budget_allocated": str(money(self.budget_allocated)),
            "budget_spent": str(money(self.budget_spent)),
            "annual_calendar": [e.to_dict() for e in self.annual_calendar],
            "performance_reports": [r.to_dict() for r in self.performance_reports],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SportsOrganization":
        return cls(
            org_id=data["org_id"],
            name=data["name"],
            org_type=OrganizationType(data["org_type"]),
            region_id=data["region_id"],
            parent_org_id=data.get("parent_org_id"),
            sport_focus=data.get("sport_focus"),
            director=StaffMember.from_dict(data["director"]) if data.get("director") else None,
            staff=[StaffMember.from_dict(m) for m in data.get("staff", [])],
            budget_allocated=parse_decimal(data.get("budget_allocated", "0.00")),
            budget_spent=parse_decimal(data.get("budget_spent", "0.00")),
            annual_calendar=[CalendarEvent.from_dict(e) for e in data.get("annual_calendar", [])],
            performance_reports=[PerformanceReport.from_dict(r) for r in data.get("performance_reports", [])],
        )


class OrganizationRegistry:
    """Registry managing all fictional sports organizations and regional hierarchy."""

    def __init__(self, adapters: Optional[SportsAdapters] = None) -> None:
        self.adapters = adapters or SportsAdapters.default()
        self.regions: Dict[str, AdminRegion] = {}
        self.organizations: Dict[str, SportsOrganization] = {}

    def register_region(self, region: AdminRegion) -> None:
        self.regions[region.region_id] = region

    def register_organization(self, org: SportsOrganization) -> None:
        self.organizations[org.org_id] = org
        self.adapters.qa.emit_event(
            "organization_registered",
            {"org_id": org.org_id, "org_type": org.org_type.value, "region_id": org.region_id},
        )

    def get(self, org_id: str) -> Optional[SportsOrganization]:
        return self.organizations.get(org_id)

    def list_by_type(self, org_type: OrganizationType) -> List[SportsOrganization]:
        return [org for org in self.organizations.values() if org.org_type == org_type]

    def list_by_region(self, region_id: str) -> List[SportsOrganization]:
        return [org for org in self.organizations.values() if org.region_id == region_id]

    def transfer_budget(self, from_org_id: str, to_org_id: str, amount: Decimal, reason: str = "transfer") -> None:
        src = self.organizations[from_org_id]
        dst = self.organizations[to_org_id]
        amt = money(amount)
        src.spend_budget(amt, reason=reason)
        dst.allocate_budget(amt)
        self.adapters.economy.credit(to_org_id, amt, f"Budget transfer from {from_org_id}: {reason}")

    def total_allocated_budget(self) -> Decimal:
        return money(sum((o.budget_allocated for o in self.organizations.values()), Decimal("0.00")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "regions": {k: v.to_dict() for k, v in self.regions.items()},
            "organizations": {k: v.to_dict() for k, v in self.organizations.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], adapters: Optional[SportsAdapters] = None) -> "OrganizationRegistry":
        reg = cls(adapters=adapters)
        for k, v in data.get("regions", {}).items():
            reg.regions[k] = AdminRegion.from_dict(v)
        for k, v in data.get("organizations", {}).items():
            reg.organizations[k] = SportsOrganization.from_dict(v)
        return reg
