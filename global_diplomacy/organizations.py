"""Section E: International Organizations — 7 types, governance, Decimal budget, joint projects, and performance reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .common import LocalizedText, SCHEMA_VERSION, decimal_to_str, to_decimal

ORGANIZATION_TYPES = (
    "economic",
    "cultural",
    "scientific",
    "educational",
    "environmental",
    "tourism",
    "transport",
)


@dataclass
class JointProject:
    """Multilateral joint project funded by an international organization."""

    project_id: str
    title: LocalizedText
    participating_countries: list[str]
    budget: Decimal
    status: str = "planned"  # planned, active, completed
    spent: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.budget = to_decimal(self.budget)
        self.spent = to_decimal(self.spent)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title": self.title.to_dict(),
            "participating_countries": list(self.participating_countries),
            "budget": decimal_to_str(self.budget),
            "spent": decimal_to_str(self.spent),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "JointProject":
        return cls(
            project_id=str(data["project_id"]),
            title=LocalizedText.from_dict(data["title"]),
            participating_countries=[str(c) for c in data.get("participating_countries", [])],
            budget=to_decimal(data.get("budget", "0.00")),
            spent=to_decimal(data.get("spent", "0.00")),
            status=str(data.get("status", "planned")),
        )


@dataclass
class FormalOrgMeeting:
    """Formal meeting held by an international organization."""

    meeting_id: str
    topic: LocalizedText
    meeting_date: str
    attendee_countries: list[str]
    resolution_summary: LocalizedText | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "meeting_id": self.meeting_id,
            "topic": self.topic.to_dict(),
            "meeting_date": self.meeting_date,
            "attendee_countries": list(self.attendee_countries),
            "resolution_summary": self.resolution_summary.to_dict() if self.resolution_summary else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FormalOrgMeeting":
        res = data.get("resolution_summary")
        return cls(
            meeting_id=str(data["meeting_id"]),
            topic=LocalizedText.from_dict(data["topic"]),
            meeting_date=str(data["meeting_date"]),
            attendee_countries=[str(c) for c in data.get("attendee_countries", [])],
            resolution_summary=LocalizedText.from_dict(res) if res else None,
        )


@dataclass
class InternationalOrganization:
    """Multilateral organization with member countries, secretariat, Decimal budget, and joint projects."""

    org_id: str
    org_type: str
    name: LocalizedText
    hq_country_id: str
    hq_city: LocalizedText
    secretariat_name: LocalizedText
    director_ids: list[str] = field(default_factory=list)
    member_countries: list[str] = field(default_factory=list)
    member_representatives: dict[str, str] = field(default_factory=dict)  # country_id -> official_id
    annual_budget: Decimal = field(default_factory=lambda: Decimal("0.00"))
    currency: str = "USD"
    meetings: list[FormalOrgMeeting] = field(default_factory=list)
    joint_projects: list[JointProject] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.org_type not in ORGANIZATION_TYPES:
            raise ValueError(f"Unsupported org_type: {self.org_type}")
        self.annual_budget = to_decimal(self.annual_budget)

    def add_member(self, country_id: str, representative_id: str | None = None) -> None:
        if country_id not in self.member_countries:
            self.member_countries.append(country_id)
        if representative_id:
            self.member_representatives[country_id] = representative_id

    def add_project(self, project: JointProject) -> None:
        self.joint_projects.append(project)

    def record_meeting(self, meeting: FormalOrgMeeting) -> None:
        self.meetings.append(meeting)

    def committed_project_budget(self) -> Decimal:
        total = Decimal("0.00")
        for p in self.joint_projects:
            total += p.budget
        return to_decimal(total)

    def remaining_budget(self) -> Decimal:
        return to_decimal(self.annual_budget - self.committed_project_budget())

    def performance_report(self) -> dict[str, Any]:
        completed = sum(1 for p in self.joint_projects if p.status == "completed")
        active = sum(1 for p in self.joint_projects if p.status == "active")
        return {
            "org_id": self.org_id,
            "org_type": self.org_type,
            "members_count": len(self.member_countries),
            "meetings_held": len(self.meetings),
            "projects_total": len(self.joint_projects),
            "projects_active": active,
            "projects_completed": completed,
            "annual_budget": decimal_to_str(self.annual_budget),
            "committed_project_budget": decimal_to_str(self.committed_project_budget()),
            "remaining_budget": decimal_to_str(self.remaining_budget()),
            "currency": self.currency,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "org_type": self.org_type,
            "name": self.name.to_dict(),
            "hq_country_id": self.hq_country_id,
            "hq_city": self.hq_city.to_dict(),
            "secretariat_name": self.secretariat_name.to_dict(),
            "director_ids": list(self.director_ids),
            "member_countries": list(self.member_countries),
            "member_representatives": dict(sorted(self.member_representatives.items())),
            "annual_budget": decimal_to_str(self.annual_budget),
            "currency": self.currency,
            "meetings": [m.to_dict() for m in self.meetings],
            "joint_projects": [p.to_dict() for p in self.joint_projects],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InternationalOrganization":
        return cls(
            org_id=str(data["org_id"]),
            org_type=str(data["org_type"]),
            name=LocalizedText.from_dict(data["name"]),
            hq_country_id=str(data["hq_country_id"]),
            hq_city=LocalizedText.from_dict(data["hq_city"]),
            secretariat_name=LocalizedText.from_dict(data["secretariat_name"]),
            director_ids=[str(x) for x in data.get("director_ids", [])],
            member_countries=[str(x) for x in data.get("member_countries", [])],
            member_representatives={str(k): str(v) for k, v in data.get("member_representatives", {}).items()},
            annual_budget=to_decimal(data.get("annual_budget", "0.00")),
            currency=str(data.get("currency", "USD")),
            meetings=[FormalOrgMeeting.from_dict(m) for m in data.get("meetings", [])],
            joint_projects=[JointProject.from_dict(p) for p in data.get("joint_projects", [])],
        )


class OrganizationsRegistry:
    """Registry managing all international organizations."""

    def __init__(self) -> None:
        self.organizations: dict[str, InternationalOrganization] = {}

    def register(self, org: InternationalOrganization) -> None:
        self.organizations[org.org_id] = org

    def get(self, org_id: str) -> InternationalOrganization:
        if org_id not in self.organizations:
            raise KeyError(f"Unknown org_id: {org_id}")
        return self.organizations[org_id]

    def by_type(self, org_type: str) -> list[InternationalOrganization]:
        return [o for o in self.organizations.values() if o.org_type == org_type]

    def total_annual_budgets(self) -> Decimal:
        total = Decimal("0.00")
        for o in self.organizations.values():
            total += o.annual_budget
        return to_decimal(total)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "organizations": {oid: o.to_dict() for oid, o in sorted(self.organizations.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "OrganizationsRegistry":
        reg = cls()
        for odata in data.get("organizations", {}).values():
            reg.register(InternationalOrganization.from_dict(odata))
        return reg
