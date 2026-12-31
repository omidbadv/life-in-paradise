"""Section A: National Science Structure.

Models the fictional in-world National Research Organization, Academy of Sciences,
specialized research centers, university labs, grant funding (`Decimal`),
institutional rankings, and inter-university collaborations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import BilingualText, D, money_from, money_str

CENTER_TYPES = (
    "research_center",
    "specialized_institute",
    "university_lab",
    "industrial",
    "social",
    "economic",
    "technology",
    "environmental",
    "medical",
)


@dataclass
class ResearchCenter:
    """In-world research center, specialized institute, or university lab."""

    center_id: str
    name: BilingualText
    center_type: str
    field_ids: List[str] = field(default_factory=list)
    university_id: Optional[str] = None
    annual_budget: Decimal = field(default_factory=lambda: D("0.00"))
    available_funds: Decimal = field(default_factory=lambda: D("0.00"))
    revenue: Decimal = field(default_factory=lambda: D("0.00"))
    ranking_score: Decimal = field(default_factory=lambda: D("50.00"))
    researcher_ids: List[str] = field(default_factory=list)
    active_project_ids: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.center_type not in CENTER_TYPES:
            raise ValueError(
                f"Invalid center_type {self.center_type!r}; expected one of {CENTER_TYPES}"
            )

    def credit_funds(self, amount: Decimal, as_revenue: bool = False) -> Decimal:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Credit amount cannot be negative.")
        self.available_funds = D(self.available_funds + amt)
        if as_revenue:
            self.revenue = D(self.revenue + amt)
        return self.available_funds

    def spend_funds(self, amount: Decimal) -> Decimal:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Spend amount cannot be negative.")
        if amt > self.available_funds:
            raise ValueError(
                f"Insufficient funds at center '{self.center_id}': "
                f"requested {money_str(amt)}, available {money_str(self.available_funds)}."
            )
        self.available_funds = D(self.available_funds - amt)
        return self.available_funds

    def update_ranking(self, delta_points: Decimal) -> Decimal:
        self.ranking_score = D(max(Decimal("0.00"), min(Decimal("100.00"), self.ranking_score + D(delta_points))))
        return self.ranking_score

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "center_type": self.center_type,
            "field_ids": list(self.field_ids),
            "university_id": self.university_id,
            "annual_budget": money_str(self.annual_budget),
            "available_funds": money_str(self.available_funds),
            "revenue": money_str(self.revenue),
            "ranking_score": money_str(self.ranking_score),
            "researcher_ids": list(self.researcher_ids),
            "active_project_ids": list(self.active_project_ids),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResearchCenter":
        return cls(
            center_id=str(data["center_id"]),
            name=BilingualText.from_dict(data["name"]),
            center_type=str(data["center_type"]),
            field_ids=list(data.get("field_ids", [])),
            university_id=data.get("university_id"),
            annual_budget=money_from(data.get("annual_budget", "0.00")),
            available_funds=money_from(data.get("available_funds", "0.00")),
            revenue=money_from(data.get("revenue", "0.00")),
            ranking_score=money_from(data.get("ranking_score", "50.00")),
            researcher_ids=list(data.get("researcher_ids", [])),
            active_project_ids=list(data.get("active_project_ids", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class GrantAward:
    """Record of a fictional national research grant disbursement."""

    grant_id: str
    title: str
    recipient_project_id: str
    center_id: str
    field_id: str
    amount: Decimal
    status: str = "disbursed"  # disbursed, completed, revoked
    disbursed_amount: Decimal = field(default_factory=lambda: D("0.00"))
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grant_id": self.grant_id,
            "title": self.title,
            "recipient_project_id": self.recipient_project_id,
            "center_id": self.center_id,
            "field_id": self.field_id,
            "amount": money_str(self.amount),
            "status": self.status,
            "disbursed_amount": money_str(self.disbursed_amount),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GrantAward":
        return cls(
            grant_id=str(data["grant_id"]),
            title=str(data["title"]),
            recipient_project_id=str(data["recipient_project_id"]),
            center_id=str(data["center_id"]),
            field_id=str(data["field_id"]),
            amount=money_from(data["amount"]),
            status=str(data.get("status", "disbursed")),
            disbursed_amount=money_from(data.get("disbursed_amount", "0.00")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class InterUniversityCollaboration:
    """Joint agreement linking two or more universities/research centers."""

    collab_id: str
    title: str
    partner_center_ids: List[str]
    field_id: str
    shared_budget: Decimal = field(default_factory=lambda: D("0.00"))
    status: str = "active"
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "collab_id": self.collab_id,
            "title": self.title,
            "partner_center_ids": list(self.partner_center_ids),
            "field_id": self.field_id,
            "shared_budget": money_str(self.shared_budget),
            "status": self.status,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InterUniversityCollaboration":
        return cls(
            collab_id=str(data["collab_id"]),
            title=str(data["title"]),
            partner_center_ids=list(data.get("partner_center_ids", [])),
            field_id=str(data["field_id"]),
            shared_budget=money_from(data.get("shared_budget", "0.00")),
            status=str(data.get("status", "active")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class AcademyOfSciences:
    """Fictional Academy of Sciences honoring fellows and reviewing excellence."""

    name: BilingualText = field(
        default_factory=lambda: BilingualText(
            en="Paradise Academy of Sciences (Fictional)",
            fa="فرهنگستان علوم پردیس (تخیلی)",
        )
    )
    fellows: List[str] = field(default_factory=list)
    endorsed_project_ids: List[str] = field(default_factory=list)

    def induct_fellow(self, researcher_id: str) -> None:
        if researcher_id not in self.fellows:
            self.fellows.append(researcher_id)

    def endorse_project(self, project_id: str) -> None:
        if project_id not in self.endorsed_project_ids:
            self.endorsed_project_ids.append(project_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name.to_dict(),
            "fellows": list(self.fellows),
            "endorsed_project_ids": list(self.endorsed_project_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AcademyOfSciences":
        return cls(
            name=BilingualText.from_dict(data["name"]),
            fellows=list(data.get("fellows", [])),
            endorsed_project_ids=list(data.get("endorsed_project_ids", [])),
        )


class NationalResearchOrganization:
    """Top-level fictional body overseeing national science budget, centers, and grants."""

    def __init__(
        self,
        name: Optional[BilingualText] = None,
        national_budget: Decimal = D("5000000.00"),
    ) -> None:
        self.name = name or BilingualText(
            en="Paradise National Research Organization (Fictional)",
            fa="سازمان ملی پژوهش پردیس (تخیلی)",
        )
        self.national_budget: Decimal = D(national_budget)
        self.allocated_grants_total: Decimal = D("0.00")
        self.academy: AcademyOfSciences = AcademyOfSciences()
        self.centers: Dict[str, ResearchCenter] = {}
        self.grants: Dict[str, GrantAward] = {}
        self.collaborations: Dict[str, InterUniversityCollaboration] = {}

    def register_center(self, center: ResearchCenter) -> ResearchCenter:
        self.centers[center.center_id] = center
        return center

    def award_grant(
        self,
        grant_id: str,
        title: str,
        recipient_project_id: str,
        center_id: str,
        field_id: str,
        amount: Decimal,
    ) -> GrantAward:
        amt = D(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Grant amount must be positive.")
        if amt > self.national_budget:
            raise ValueError(
                f"Insufficient national research budget: requested {money_str(amt)}, "
                f"available {money_str(self.national_budget)}."
            )
        if center_id not in self.centers:
            raise KeyError(f"Unknown center_id: {center_id!r}")
        self.national_budget = D(self.national_budget - amt)
        self.allocated_grants_total = D(self.allocated_grants_total + amt)
        self.centers[center_id].credit_funds(amt, as_revenue=True)
        award = GrantAward(
            grant_id=grant_id,
            title=title,
            recipient_project_id=recipient_project_id,
            center_id=center_id,
            field_id=field_id,
            amount=amt,
            status="disbursed",
            disbursed_amount=amt,
        )
        self.grants[grant_id] = award
        return award

    def create_collaboration(
        self,
        collab_id: str,
        title: str,
        partner_center_ids: List[str],
        field_id: str,
        shared_budget: Decimal = D("0.00"),
    ) -> InterUniversityCollaboration:
        if len(partner_center_ids) < 2:
            raise ValueError("Inter-university collaboration requires at least 2 centers.")
        for cid in partner_center_ids:
            if cid not in self.centers:
                raise KeyError(f"Unknown center_id in collaboration: {cid!r}")
        collab = InterUniversityCollaboration(
            collab_id=collab_id,
            title=title,
            partner_center_ids=list(partner_center_ids),
            field_id=field_id,
            shared_budget=D(shared_budget),
        )
        self.collaborations[collab_id] = collab
        return collab

    def institutional_rankings(self) -> List[Dict[str, Any]]:
        ranked = sorted(
            self.centers.values(),
            key=lambda c: (-c.ranking_score, c.center_id),
        )
        return [
            {
                "rank": idx + 1,
                "center_id": c.center_id,
                "name_en": c.name.en,
                "name_fa": c.name.fa,
                "center_type": c.center_type,
                "ranking_score": money_str(c.ranking_score),
            }
            for idx, c in enumerate(ranked)
        ]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name.to_dict(),
            "national_budget": money_str(self.national_budget),
            "allocated_grants_total": money_str(self.allocated_grants_total),
            "academy": self.academy.to_dict(),
            "centers": {cid: c.to_dict() for cid, c in self.centers.items()},
            "grants": {gid: g.to_dict() for gid, g in self.grants.items()},
            "collaborations": {k: v.to_dict() for k, v in self.collaborations.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NationalResearchOrganization":
        nro = cls(
            name=BilingualText.from_dict(data["name"]),
            national_budget=money_from(data["national_budget"]),
        )
        nro.allocated_grants_total = money_from(data.get("allocated_grants_total", "0.00"))
        nro.academy = AcademyOfSciences.from_dict(data["academy"])
        nro.centers = {
            cid: ResearchCenter.from_dict(cdata)
            for cid, cdata in data.get("centers", {}).items()
        }
        nro.grants = {
            gid: GrantAward.from_dict(gdata)
            for gid, gdata in data.get("grants", {}).items()
        }
        nro.collaborations = {
            k: InterUniversityCollaboration.from_dict(v)
            for k, v in data.get("collaborations", {}).items()
        }
        return nro
