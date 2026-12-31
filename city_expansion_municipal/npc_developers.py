"""Section G: Autonomous NPC Development (Companies, Investors, Competition, Bankruptcy, District Growth)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .types import D, LocalizedText, decimal_to_str, money, parse_iso_date, quantize_pct


class PrivateProjectKind(str, Enum):
    RESIDENTIAL_COMPLEX = "residential_complex"
    COMMERCIAL_CENTER = "commercial_center"
    MIXED_USE = "mixed_use"


class PrivateProjectStatus(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    COMPLETED = "completed"
    BANKRUPT = "bankrupt"


@dataclass
class NPCDeveloperCompany:
    company_id: str
    name: LocalizedText
    capital: Decimal
    debt: Decimal = Decimal("0.00")
    reputation: Decimal = Decimal("70.00")  # 0..100
    is_investor: bool = False
    bankrupt: bool = False
    owned_parcels: List[str] = field(default_factory=list)
    completed_projects: int = 0

    def __post_init__(self) -> None:
        self.capital = money(self.capital)
        self.debt = money(self.debt)
        self.reputation = quantize_pct(self.reputation)

    @property
    def equity(self) -> Decimal:
        return money(self.capital - self.debt)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name.to_dict(),
            "capital": decimal_to_str(self.capital),
            "debt": decimal_to_str(self.debt),
            "reputation": decimal_to_str(self.reputation),
            "is_investor": self.is_investor,
            "bankrupt": self.bankrupt,
            "owned_parcels": list(self.owned_parcels),
            "completed_projects": self.completed_projects,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCDeveloperCompany":
        return cls(
            company_id=str(data["company_id"]),
            name=LocalizedText.from_dict(data["name"]),
            capital=money(data["capital"]),
            debt=money(data.get("debt", "0.00")),
            reputation=quantize_pct(data.get("reputation", "70.00")),
            is_investor=bool(data.get("is_investor", False)),
            bankrupt=bool(data.get("bankrupt", False)),
            owned_parcels=list(data.get("owned_parcels", [])),
            completed_projects=int(data.get("completed_projects", 0)),
        )


@dataclass
class PrivateProject:
    project_id: str
    company_id: str
    neighborhood_id: str
    parcel_id: str
    kind: PrivateProjectKind
    name: LocalizedText
    land_cost: Decimal
    build_cost: Decimal
    expected_revenue: Decimal
    units: int
    progress_pct: Decimal = Decimal("0.00")
    spent: Decimal = Decimal("0.00")
    status: PrivateProjectStatus = PrivateProjectStatus.PROPOSED
    start_date: Optional[date] = None

    def __post_init__(self) -> None:
        self.land_cost = money(self.land_cost)
        self.build_cost = money(self.build_cost)
        self.expected_revenue = money(self.expected_revenue)
        self.progress_pct = quantize_pct(self.progress_pct)
        self.spent = money(self.spent)

    @property
    def total_cost(self) -> Decimal:
        return money(self.land_cost + self.build_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "company_id": self.company_id,
            "neighborhood_id": self.neighborhood_id,
            "parcel_id": self.parcel_id,
            "kind": self.kind.value,
            "name": self.name.to_dict(),
            "land_cost": decimal_to_str(self.land_cost),
            "build_cost": decimal_to_str(self.build_cost),
            "expected_revenue": decimal_to_str(self.expected_revenue),
            "units": self.units,
            "progress_pct": decimal_to_str(self.progress_pct),
            "spent": decimal_to_str(self.spent),
            "status": self.status.value,
            "start_date": self.start_date.isoformat() if self.start_date else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrivateProject":
        return cls(
            project_id=str(data["project_id"]),
            company_id=str(data["company_id"]),
            neighborhood_id=str(data["neighborhood_id"]),
            parcel_id=str(data["parcel_id"]),
            kind=PrivateProjectKind(data["kind"]),
            name=LocalizedText.from_dict(data["name"]),
            land_cost=money(data["land_cost"]),
            build_cost=money(data["build_cost"]),
            expected_revenue=money(data["expected_revenue"]),
            units=int(data["units"]),
            progress_pct=quantize_pct(data.get("progress_pct", "0.00")),
            spent=money(data.get("spent", "0.00")),
            status=PrivateProjectStatus(data.get("status", "proposed")),
            start_date=parse_iso_date(data["start_date"]) if data.get("start_date") else None,
        )


@dataclass
class DeveloperCompetitionResult:
    parcel_id: str
    winning_company_id: str
    winning_offer: Decimal
    competing_company_ids: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parcel_id": self.parcel_id,
            "winning_company_id": self.winning_company_id,
            "winning_offer": decimal_to_str(self.winning_offer),
            "competing_company_ids": list(self.competing_company_ids),
        }


class NPCDeveloperEngine:
    """Autonomous NPC developer simulation with competition, success & bankruptcy."""

    def __init__(self) -> None:
        self.companies: Dict[str, NPCDeveloperCompany] = {}
        self.projects: Dict[str, PrivateProject] = {}
        self.competition_history: List[DeveloperCompetitionResult] = []
        self.district_log: List[LocalizedText] = []

    def register_company(self, company: NPCDeveloperCompany) -> NPCDeveloperCompany:
        self.companies[company.company_id] = company
        return company

    def run_land_competition(
        self,
        parcel_id: str,
        offers: Dict[str, Decimal],
    ) -> DeveloperCompetitionResult:
        """Select highest-reputation-adjusted offer among non-bankrupt developers."""
        eligible = {
            cid: money(amt)
            for cid, amt in offers.items()
            if cid in self.companies and not self.companies[cid].bankrupt
        }
        if not eligible:
            raise ValueError(f"No eligible NPC developers for parcel {parcel_id}")
        winner_id = max(
            eligible.keys(),
            key=lambda cid: eligible[cid] * (D("1") + self.companies[cid].reputation / D("500")),
        )
        winning_offer = eligible[winner_id]
        winner = self.companies[winner_id]
        winner.capital = money(winner.capital - winning_offer)
        winner.owned_parcels.append(parcel_id)

        result = DeveloperCompetitionResult(
            parcel_id=parcel_id,
            winning_company_id=winner_id,
            winning_offer=winning_offer,
            competing_company_ids=list(eligible.keys()),
        )
        self.competition_history.append(result)
        return result

    def launch_project(self, project: PrivateProject, start_date: date) -> PrivateProject:
        company = self.companies[project.company_id]
        project.start_date = start_date
        if company.bankrupt:
            project.status = PrivateProjectStatus.BANKRUPT
        else:
            project.status = PrivateProjectStatus.ACTIVE
            if project.parcel_id not in company.owned_parcels:
                company.owned_parcels.append(project.parcel_id)
        self.projects[project.project_id] = project
        return project

    def advance_autonomous_tick(self, progress_step_pct: Decimal = Decimal("50.00")) -> Dict[str, str]:
        """Advance all active private projects autonomously without player intervention."""
        outcomes: Dict[str, str] = {}
        step = quantize_pct(progress_step_pct)
        for project in self.projects.values():
            if project.status != PrivateProjectStatus.ACTIVE:
                continue
            company = self.companies[project.company_id]
            tranche_cost = money(project.build_cost * (step / D("100")))
            if company.capital < tranche_cost:
                # Underfunded project triggers bankruptcy
                project.status = PrivateProjectStatus.BANKRUPT
                company.bankrupt = True
                company.debt = money(company.debt + (tranche_cost - company.capital))
                company.capital = Decimal("0.00")
                company.reputation = quantize_pct(max(D("10.00"), company.reputation - D("30.00")))
                outcomes[project.project_id] = PrivateProjectStatus.BANKRUPT.value
                self.district_log.append(
                    LocalizedText(
                        en=f"Developer '{company.name.en}' went bankrupt on '{project.name.en}'.",
                        fa=f"شرکت «{company.name.fa}» در پروژه «{project.name.fa}» ورشکست شد.",
                    )
                )
            else:
                company.capital = money(company.capital - tranche_cost)
                project.spent = money(project.spent + tranche_cost)
                project.progress_pct = quantize_pct(min(D("100.00"), project.progress_pct + step))
                if project.progress_pct >= Decimal("100.00"):
                    project.status = PrivateProjectStatus.COMPLETED
                    company.capital = money(company.capital + project.expected_revenue)
                    company.completed_projects += 1
                    company.reputation = quantize_pct(min(D("100.00"), company.reputation + D("8.00")))
                    outcomes[project.project_id] = PrivateProjectStatus.COMPLETED.value
                    self.district_log.append(
                        LocalizedText(
                            en=f"Autonomous project '{project.name.en}' completed by '{company.name.en}'.",
                            fa=f"پروژه خودگردان «{project.name.fa}» توسط «{company.name.fa}» تکمیل شد.",
                        )
                    )
                else:
                    outcomes[project.project_id] = PrivateProjectStatus.ACTIVE.value
        return outcomes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
            "competition_history": [r.to_dict() for r in self.competition_history],
            "district_log": [e.to_dict() for e in self.district_log],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCDeveloperEngine":
        eng = cls()
        for k, v in data.get("companies", {}).items():
            eng.companies[k] = NPCDeveloperCompany.from_dict(v)
        for k, v in data.get("projects", {}).items():
            eng.projects[k] = PrivateProject.from_dict(v)
        for r in data.get("competition_history", []):
            eng.competition_history.append(
                DeveloperCompetitionResult(
                    parcel_id=str(r["parcel_id"]),
                    winning_company_id=str(r["winning_company_id"]),
                    winning_offer=money(r["winning_offer"]),
                    competing_company_ids=list(r["competing_company_ids"]),
                )
            )
        eng.district_log = [LocalizedText.from_dict(e) for e in data.get("district_log", [])]
        return eng
