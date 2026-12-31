"""Section C: Foreign Direct Investment (FDI).

Covers investment request, target country, industry selection, economic
opportunity check, required capital (Decimal), local partner, joint-venture
agreement, foreign share purchase, foreign factory setup, commercial hub,
branch opening, attracting foreign investors, investment income & foreign
expenses (Decimal), profit/loss, and ROI report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DefaultWorldCountriesAdapter, WorldCountriesAdapter
from .core import D, dec_str, money, pct
from .sectors import get_sector


@dataclass
class LocalPartner:
    partner_id: str
    name: str
    country_code: str
    equity_share: Decimal
    capital_contribution: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "partner_id": self.partner_id,
            "name": self.name,
            "country_code": self.country_code,
            "equity_share": dec_str(self.equity_share),
            "capital_contribution": dec_str(self.capital_contribution),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LocalPartner":
        return cls(
            partner_id=str(data["partner_id"]),
            name=str(data["name"]),
            country_code=str(data["country_code"]),
            equity_share=pct(data["equity_share"]),
            capital_contribution=money(data["capital_contribution"]),
        )


@dataclass
class ForeignInvestor:
    investor_id: str
    name: str
    origin_country: str
    committed_capital: Decimal
    equity_share: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "investor_id": self.investor_id,
            "name": self.name,
            "origin_country": self.origin_country,
            "committed_capital": dec_str(self.committed_capital),
            "equity_share": dec_str(self.equity_share),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ForeignInvestor":
        return cls(
            investor_id=str(data["investor_id"]),
            name=str(data["name"]),
            origin_country=str(data["origin_country"]),
            committed_capital=money(data["committed_capital"]),
            equity_share=pct(data["equity_share"]),
        )


@dataclass
class FDIProject:
    project_id: str
    investor_corp_id: str
    target_country: str
    sector_id: str
    project_type: str  # "factory", "commercial_hub", "branch", "share_purchase", "joint_venture"
    required_capital: Decimal
    committed_capital: Decimal = Decimal("0.00")
    status: str = "requested"  # "requested", "approved", "active", "rejected", "exited"
    local_partner: Optional[LocalPartner] = None
    foreign_investors: List[ForeignInvestor] = field(default_factory=list)
    investment_income: Decimal = Decimal("0.00")
    foreign_expenses: Decimal = Decimal("0.00")
    opportunity_score: Decimal = Decimal("0.0000")
    facilities: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        get_sector(self.sector_id)
        self.required_capital = money(self.required_capital)
        self.committed_capital = money(self.committed_capital)
        self.investment_income = money(self.investment_income)
        self.foreign_expenses = money(self.foreign_expenses)
        self.opportunity_score = pct(self.opportunity_score)

    def net_profit(self) -> Decimal:
        return money(self.investment_income - self.foreign_expenses)

    def roi_ratio(self) -> Decimal:
        base = self.committed_capital if self.committed_capital > Decimal("0.00") else self.required_capital
        if base <= Decimal("0.00"):
            return Decimal("0.0000")
        return pct(self.net_profit() / base)

    def roi_report(self) -> Dict[str, Any]:
        net = self.net_profit()
        roi = self.roi_ratio()
        return {
            "project_id": self.project_id,
            "target_country": self.target_country,
            "sector_id": self.sector_id,
            "project_type": self.project_type,
            "status": self.status,
            "required_capital": dec_str(self.required_capital),
            "committed_capital": dec_str(self.committed_capital),
            "investment_income": dec_str(self.investment_income),
            "foreign_expenses": dec_str(self.foreign_expenses),
            "net_profit": dec_str(net),
            "roi_ratio": dec_str(roi),
            "roi_percent": dec_str(money(roi * Decimal("100"))),
            "has_joint_venture": self.local_partner is not None,
            "foreign_investor_count": len(self.foreign_investors),
            "facilities": list(self.facilities),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "investor_corp_id": self.investor_corp_id,
            "target_country": self.target_country,
            "sector_id": self.sector_id,
            "project_type": self.project_type,
            "required_capital": dec_str(self.required_capital),
            "committed_capital": dec_str(self.committed_capital),
            "status": self.status,
            "local_partner": self.local_partner.to_dict() if self.local_partner else None,
            "foreign_investors": [fi.to_dict() for fi in self.foreign_investors],
            "investment_income": dec_str(self.investment_income),
            "foreign_expenses": dec_str(self.foreign_expenses),
            "opportunity_score": dec_str(self.opportunity_score),
            "facilities": list(self.facilities),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FDIProject":
        lp = LocalPartner.from_dict(data["local_partner"]) if data.get("local_partner") else None
        fis = [ForeignInvestor.from_dict(x) for x in data.get("foreign_investors", [])]
        return cls(
            project_id=str(data["project_id"]),
            investor_corp_id=str(data["investor_corp_id"]),
            target_country=str(data["target_country"]),
            sector_id=str(data["sector_id"]),
            project_type=str(data["project_type"]),
            required_capital=money(data["required_capital"]),
            committed_capital=money(data.get("committed_capital", "0")),
            status=str(data.get("status", "requested")),
            local_partner=lp,
            foreign_investors=fis,
            investment_income=money(data.get("investment_income", "0")),
            foreign_expenses=money(data.get("foreign_expenses", "0")),
            opportunity_score=pct(data.get("opportunity_score", "0")),
            facilities=list(data.get("facilities", [])),
        )


@dataclass
class FDIManager:
    projects: Dict[str, FDIProject] = field(default_factory=dict)

    def check_economic_opportunity(
        self,
        target_country: str,
        sector_id: str,
        world_adapter: Optional[WorldCountriesAdapter] = None,
    ) -> Dict[str, Any]:
        """Evaluate country economic index, sector margin, and tax burden."""
        world = world_adapter or DefaultWorldCountriesAdapter()
        sector = get_sector(sector_id)
        econ_idx = world.get_country_economic_index(target_country)
        tax_rate = world.get_corporate_tax_rate(target_country)
        score = pct(
            (econ_idx * Decimal("0.55"))
            + (sector.base_profit_margin * Decimal("2.0"))
            - (tax_rate * Decimal("0.50"))
            - (sector.regulatory_level * Decimal("0.20"))
        )
        recommended = score >= Decimal("0.4500")
        return {
            "target_country": target_country.upper(),
            "sector_id": sector_id,
            "economic_index": dec_str(econ_idx),
            "tax_rate": dec_str(tax_rate),
            "opportunity_score": dec_str(score),
            "recommended": recommended,
        }

    def request_investment(
        self,
        project_id: str,
        investor_corp_id: str,
        target_country: str,
        sector_id: str,
        project_type: str,
        required_capital: Any,
        world_adapter: Optional[WorldCountriesAdapter] = None,
    ) -> FDIProject:
        if project_id in self.projects:
            raise ValueError(f"FDI project already exists: {project_id}")
        opp = self.check_economic_opportunity(target_country, sector_id, world_adapter=world_adapter)
        project = FDIProject(
            project_id=project_id,
            investor_corp_id=investor_corp_id,
            target_country=target_country.upper(),
            sector_id=sector_id,
            project_type=project_type,
            required_capital=money(required_capital),
            status="approved" if opp["recommended"] else "requested",
            opportunity_score=pct(opp["opportunity_score"]),
        )
        self.projects[project_id] = project
        return project

    def form_joint_venture(
        self,
        project_id: str,
        partner: LocalPartner,
    ) -> FDIProject:
        project = self.projects[project_id]
        project.local_partner = partner
        project.project_type = "joint_venture"
        project.committed_capital = money(project.committed_capital + partner.capital_contribution)
        if project.committed_capital >= project.required_capital:
            project.status = "active"
        return project

    def commit_capital(self, project_id: str, amount: Any) -> FDIProject:
        project = self.projects[project_id]
        amt = money(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Committed capital must be positive")
        project.committed_capital = money(project.committed_capital + amt)
        if project.committed_capital >= project.required_capital:
            project.status = "active"
        return project

    def attract_foreign_investor(self, project_id: str, investor: ForeignInvestor) -> FDIProject:
        project = self.projects[project_id]
        project.foreign_investors.append(investor)
        project.committed_capital = money(project.committed_capital + investor.committed_capital)
        if project.committed_capital >= project.required_capital:
            project.status = "active"
        return project

    def setup_facility(self, project_id: str, facility_type: str) -> FDIProject:
        """Record setup of factory, commercial_hub, branch, or share_purchase."""
        project = self.projects[project_id]
        project.facilities.append(facility_type)
        if project.status in {"requested", "approved"} and project.committed_capital >= project.required_capital:
            project.status = "active"
        return project

    def record_cashflows(
        self,
        project_id: str,
        income: Any = "0.00",
        expenses: Any = "0.00",
    ) -> Dict[str, Any]:
        project = self.projects[project_id]
        project.investment_income = money(project.investment_income + money(income))
        project.foreign_expenses = money(project.foreign_expenses + money(expenses))
        return project.roi_report()

    def to_dict(self) -> Dict[str, Any]:
        return {pid: p.to_dict() for pid, p in self.projects.items()}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FDIManager":
        mgr = cls()
        for pid, pdata in data.items():
            mgr.projects[pid] = FDIProject.from_dict(pdata)
        return mgr
