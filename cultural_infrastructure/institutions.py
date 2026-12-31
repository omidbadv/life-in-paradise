"""Section A: Cultural Institutions, Budgets, Grants, Plans, Reports & Calendar."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .i18n import LocalizedText
from .serialization import SCHEMA_VERSION, decimal_to_str, money, to_decimal


class InstitutionType(str, Enum):
    """Canonical cultural institution categories."""

    CULTURE_ARTS_ORG = "culture_arts_organization"
    CITY_CULTURAL_MGMT = "city_cultural_management"
    LOCAL_CULTURAL_CENTER = "local_cultural_center"
    CULTURE_HOUSE = "culture_house"
    COMMUNITY_CULTURE_CENTER = "community_culture_center"  # فرهنگسرا
    ART_CENTER = "art_center"
    ARTISTIC_ASSOCIATION = "artistic_association"
    ARTIST_SUPPORT_ORG = "artist_support_organization"


INSTITUTION_LABELS: Dict[InstitutionType, LocalizedText] = {
    InstitutionType.CULTURE_ARTS_ORG: LocalizedText(
        en="Culture & Arts Organization", fa="سازمان فرهنگ و هنر"
    ),
    InstitutionType.CITY_CULTURAL_MGMT: LocalizedText(
        en="City Cultural Management", fa="مدیریت فرهنگی شهر"
    ),
    InstitutionType.LOCAL_CULTURAL_CENTER: LocalizedText(
        en="Local Cultural Center", fa="مرکز فرهنگی محلی"
    ),
    InstitutionType.CULTURE_HOUSE: LocalizedText(
        en="Culture House", fa="خانه فرهنگ"
    ),
    InstitutionType.COMMUNITY_CULTURE_CENTER: LocalizedText(
        en="Community Culture Center (Farhangsara)", fa="فرهنگسرا"
    ),
    InstitutionType.ART_CENTER: LocalizedText(
        en="Art Center", fa="مرکز هنری"
    ),
    InstitutionType.ARTISTIC_ASSOCIATION: LocalizedText(
        en="Artistic Association", fa="انجمن هنری"
    ),
    InstitutionType.ARTIST_SUPPORT_ORG: LocalizedText(
        en="Artist Support Organization", fa="نهاد حمایت از هنرمندان"
    ),
}


@dataclass
class CulturalGrant:
    """A Decimal-tracked grant awarded by an institution to a venue, artist, or event."""

    grant_id: str
    institution_id: str
    recipient_id: str
    recipient_type: str  # "venue" | "artist" | "event" | "group"
    title: LocalizedText
    amount: Decimal
    fiscal_year: int
    status: str = "awarded"  # "proposed" | "awarded" | "disbursed" | "closed"
    purpose: str = ""

    def __post_init__(self) -> None:
        self.amount = money(self.amount)
        if self.amount < Decimal("0.00"):
            raise ValueError("Grant amount cannot be negative.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "grant_id": self.grant_id,
            "institution_id": self.institution_id,
            "recipient_id": self.recipient_id,
            "recipient_type": self.recipient_type,
            "title": self.title.to_dict(),
            "amount": decimal_to_str(self.amount),
            "fiscal_year": self.fiscal_year,
            "status": self.status,
            "purpose": self.purpose,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalGrant":
        return cls(
            grant_id=data["grant_id"],
            institution_id=data["institution_id"],
            recipient_id=data["recipient_id"],
            recipient_type=data["recipient_type"],
            title=LocalizedText.from_dict(data["title"]),
            amount=to_decimal(data["amount"]),
            fiscal_year=int(data["fiscal_year"]),
            status=data.get("status", "awarded"),
            purpose=data.get("purpose", ""),
        )


@dataclass
class DevelopmentGoal:
    """A measurable objective inside a CulturalDevelopmentPlan."""

    goal_id: str
    title: LocalizedText
    target_metric: str
    target_value: int
    current_value: int = 0
    allocated_budget: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.allocated_budget = money(self.allocated_budget)

    @property
    def completion_ratio(self) -> Decimal:
        if self.target_value <= 0:
            return Decimal("1.00")
        ratio = Decimal(self.current_value) / Decimal(self.target_value)
        return min(Decimal("1.00"), ratio.quantize(Decimal("0.01")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal_id": self.goal_id,
            "title": self.title.to_dict(),
            "target_metric": self.target_metric,
            "target_value": self.target_value,
            "current_value": self.current_value,
            "allocated_budget": decimal_to_str(self.allocated_budget),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DevelopmentGoal":
        return cls(
            goal_id=data["goal_id"],
            title=LocalizedText.from_dict(data["title"]),
            target_metric=data["target_metric"],
            target_value=int(data["target_value"]),
            current_value=int(data.get("current_value", 0)),
            allocated_budget=to_decimal(data.get("allocated_budget", "0.00")),
        )


@dataclass
class CulturalDevelopmentPlan:
    """Multi-goal strategic plan for a district or institution."""

    plan_id: str
    title: LocalizedText
    fiscal_year_start: int
    fiscal_year_end: int
    goals: List[DevelopmentGoal] = field(default_factory=list)

    @property
    def total_allocated(self) -> Decimal:
        return money(sum((g.allocated_budget for g in self.goals), Decimal("0.00")))

    @property
    def average_completion(self) -> Decimal:
        if not self.goals:
            return Decimal("0.00")
        total = sum((g.completion_ratio for g in self.goals), Decimal("0.00"))
        return (total / Decimal(len(self.goals))).quantize(Decimal("0.01"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "plan_id": self.plan_id,
            "title": self.title.to_dict(),
            "fiscal_year_start": self.fiscal_year_start,
            "fiscal_year_end": self.fiscal_year_end,
            "goals": [g.to_dict() for g in self.goals],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalDevelopmentPlan":
        return cls(
            plan_id=data["plan_id"],
            title=LocalizedText.from_dict(data["title"]),
            fiscal_year_start=int(data["fiscal_year_start"]),
            fiscal_year_end=int(data["fiscal_year_end"]),
            goals=[DevelopmentGoal.from_dict(g) for g in data.get("goals", [])],
        )


@dataclass
class CenterPerformanceReport:
    """Performance report summarizing a cultural center's period metrics."""

    report_id: str
    institution_id: str
    period_label: str
    events_hosted: int
    total_attendance: int
    revenue: Decimal
    expenses: Decimal
    grants_distributed: Decimal
    avg_satisfaction: Decimal  # 0.00 - 5.00
    notes: LocalizedText = field(default_factory=lambda: LocalizedText(en="", fa=""))

    def __post_init__(self) -> None:
        self.revenue = money(self.revenue)
        self.expenses = money(self.expenses)
        self.grants_distributed = money(self.grants_distributed)
        self.avg_satisfaction = money(self.avg_satisfaction)

    @property
    def net_balance(self) -> Decimal:
        return money(self.revenue - self.expenses - self.grants_distributed)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "report_id": self.report_id,
            "institution_id": self.institution_id,
            "period_label": self.period_label,
            "events_hosted": self.events_hosted,
            "total_attendance": self.total_attendance,
            "revenue": decimal_to_str(self.revenue),
            "expenses": decimal_to_str(self.expenses),
            "grants_distributed": decimal_to_str(self.grants_distributed),
            "avg_satisfaction": decimal_to_str(self.avg_satisfaction),
            "net_balance": decimal_to_str(self.net_balance),
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CenterPerformanceReport":
        return cls(
            report_id=data["report_id"],
            institution_id=data["institution_id"],
            period_label=data["period_label"],
            events_hosted=int(data["events_hosted"]),
            total_attendance=int(data["total_attendance"]),
            revenue=to_decimal(data["revenue"]),
            expenses=to_decimal(data["expenses"]),
            grants_distributed=to_decimal(data.get("grants_distributed", "0.00")),
            avg_satisfaction=to_decimal(data.get("avg_satisfaction", "0.00")),
            notes=LocalizedText.from_dict(data.get("notes", "")),
        )


@dataclass
class CalendarEntry:
    """Single entry in the City Cultural Calendar."""

    entry_id: str
    title: LocalizedText
    date: str  # ISO YYYY-MM-DD
    venue_id: str
    institution_id: str
    category: str
    start_time: str = "18:00"
    end_time: str = "20:00"
    is_public: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "title": self.title.to_dict(),
            "date": self.date,
            "venue_id": self.venue_id,
            "institution_id": self.institution_id,
            "category": self.category,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "is_public": self.is_public,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CalendarEntry":
        return cls(
            entry_id=data["entry_id"],
            title=LocalizedText.from_dict(data["title"]),
            date=data["date"],
            venue_id=data["venue_id"],
            institution_id=data["institution_id"],
            category=data["category"],
            start_time=data.get("start_time", "18:00"),
            end_time=data.get("end_time", "20:00"),
            is_public=bool(data.get("is_public", True)),
        )


@dataclass
class CulturalCalendar:
    """City-wide cultural calendar indexing scheduled public/private events."""

    calendar_id: str
    title: LocalizedText
    entries: List[CalendarEntry] = field(default_factory=list)

    def add_entry(self, entry: CalendarEntry) -> None:
        self.entries.append(entry)
        self.entries.sort(key=lambda e: (e.date, e.start_time, e.entry_id))

    def entries_for_date(self, date_iso: str) -> List[CalendarEntry]:
        return [e for e in self.entries if e.date == date_iso]

    def entries_for_venue(self, venue_id: str) -> List[CalendarEntry]:
        return [e for e in self.entries if e.venue_id == venue_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "calendar_id": self.calendar_id,
            "title": self.title.to_dict(),
            "entries": [e.to_dict() for e in self.entries],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalCalendar":
        return cls(
            calendar_id=data["calendar_id"],
            title=LocalizedText.from_dict(data["title"]),
            entries=[CalendarEntry.from_dict(e) for e in data.get("entries", [])],
        )


@dataclass
class CulturalInstitution:
    """An institutional body overseeing cultural programs, venues, and grants."""

    institution_id: str
    name: LocalizedText
    institution_type: InstitutionType
    district_id: str
    annual_budget: Decimal
    committed_grants: Decimal = Decimal("0.00")
    managed_venue_ids: List[str] = field(default_factory=list)
    grants: List[CulturalGrant] = field(default_factory=list)
    development_plan: Optional[CulturalDevelopmentPlan] = None
    reports: List[CenterPerformanceReport] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.annual_budget = money(self.annual_budget)
        self.committed_grants = money(self.committed_grants)

    @property
    def remaining_budget(self) -> Decimal:
        return money(self.annual_budget - self.committed_grants)

    def award_grant(self, grant: CulturalGrant) -> CulturalGrant:
        """Validate available budget and record a Decimal grant award."""
        if grant.institution_id != self.institution_id:
            raise ValueError("Grant institution_id does not match this institution.")
        if grant.amount > self.remaining_budget:
            raise ValueError(
                f"Insufficient budget: requested {grant.amount}, available {self.remaining_budget}."
            )
        self.grants.append(grant)
        self.committed_grants = money(self.committed_grants + grant.amount)
        return grant

    def disburse_grant(self, grant_id: str) -> CulturalGrant:
        """Mark an awarded grant as disbursed."""
        for grant in self.grants:
            if grant.grant_id == grant_id:
                if grant.status not in ("awarded", "proposed"):
                    raise ValueError(f"Grant {grant_id} cannot be disbursed from status {grant.status!r}.")
                grant.status = "disbursed"
                return grant
        raise KeyError(f"Grant {grant_id!r} not found.")

    def add_report(self, report: CenterPerformanceReport) -> None:
        self.reports.append(report)

    def label(self, lang: str = "en") -> str:
        return INSTITUTION_LABELS[self.institution_type].get(lang)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "institution_id": self.institution_id,
            "name": self.name.to_dict(),
            "institution_type": self.institution_type.value,
            "district_id": self.district_id,
            "annual_budget": decimal_to_str(self.annual_budget),
            "committed_grants": decimal_to_str(self.committed_grants),
            "managed_venue_ids": list(self.managed_venue_ids),
            "grants": [g.to_dict() for g in self.grants],
            "development_plan": self.development_plan.to_dict() if self.development_plan else None,
            "reports": [r.to_dict() for r in self.reports],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalInstitution":
        plan_data = data.get("development_plan")
        return cls(
            institution_id=data["institution_id"],
            name=LocalizedText.from_dict(data["name"]),
            institution_type=InstitutionType(data["institution_type"]),
            district_id=data["district_id"],
            annual_budget=to_decimal(data["annual_budget"]),
            committed_grants=to_decimal(data.get("committed_grants", "0.00")),
            managed_venue_ids=list(data.get("managed_venue_ids", [])),
            grants=[CulturalGrant.from_dict(g) for g in data.get("grants", [])],
            development_plan=CulturalDevelopmentPlan.from_dict(plan_data) if plan_data else None,
            reports=[CenterPerformanceReport.from_dict(r) for r in data.get("reports", [])],
        )
