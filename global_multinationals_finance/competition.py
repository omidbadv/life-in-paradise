"""Section H: Global Competition.

Covers foreign competitor dynamics, price vs quality comparison, customer
competition, market expansion, cross-border advertising, international brand
reputation, shifting market share (Decimal), business failure, bankruptcy,
financial restructuring, and M&A.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .core import D, dec_str, money, pct


@dataclass
class CompetitorProfile:
    company_id: str
    name: str
    country_code: str
    sector_id: str
    price_index: Decimal  # lower is cheaper (e.g. 0.80 - 1.50)
    quality_index: Decimal  # higher is better (e.g. 0.50 - 1.50)
    brand_reputation: Decimal  # 0.0000 - 1.0000
    market_share: Decimal = Decimal("0.0000")
    debt_usd: Decimal = Decimal("0.00")
    equity_usd: Decimal = Decimal("1000000.00")
    status: str = "active"  # "active", "restructuring", "bankrupt", "acquired"

    def attractiveness_score(self) -> Decimal:
        safe_price = max(Decimal("0.10"), D(self.price_index))
        raw = (D(self.quality_index) * Decimal("0.50") + D(self.brand_reputation) * Decimal("0.50")) / safe_price
        return pct(max(Decimal("0.0100"), raw))

    def debt_to_equity(self) -> Decimal:
        if self.equity_usd <= Decimal("0.00"):
            return Decimal("99.9999")
        return pct(self.debt_usd / self.equity_usd)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "country_code": self.country_code,
            "sector_id": self.sector_id,
            "price_index": dec_str(self.price_index),
            "quality_index": dec_str(self.quality_index),
            "brand_reputation": dec_str(self.brand_reputation),
            "market_share": dec_str(self.market_share),
            "debt_usd": dec_str(self.debt_usd),
            "equity_usd": dec_str(self.equity_usd),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CompetitorProfile":
        return cls(
            company_id=str(data["company_id"]),
            name=str(data["name"]),
            country_code=str(data["country_code"]),
            sector_id=str(data["sector_id"]),
            price_index=pct(data["price_index"]),
            quality_index=pct(data["quality_index"]),
            brand_reputation=pct(data["brand_reputation"]),
            market_share=pct(data.get("market_share", "0")),
            debt_usd=money(data.get("debt_usd", "0")),
            equity_usd=money(data.get("equity_usd", "1000000")),
            status=str(data.get("status", "active")),
        )


@dataclass
class AdCampaign:
    campaign_id: str
    company_id: str
    target_countries: List[str]
    budget_usd: Decimal
    reputation_gain: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "campaign_id": self.campaign_id,
            "company_id": self.company_id,
            "target_countries": list(self.target_countries),
            "budget_usd": dec_str(self.budget_usd),
            "reputation_gain": dec_str(self.reputation_gain),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AdCampaign":
        return cls(
            campaign_id=str(data["campaign_id"]),
            company_id=str(data["company_id"]),
            target_countries=list(data.get("target_countries", [])),
            budget_usd=money(data["budget_usd"]),
            reputation_gain=pct(data["reputation_gain"]),
        )


@dataclass
class CompetitionEngine:
    competitors: Dict[str, CompetitorProfile] = field(default_factory=dict)
    campaigns: List[AdCampaign] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)

    def add_competitor(self, profile: CompetitorProfile) -> None:
        self.competitors[profile.company_id] = profile

    def run_ad_campaign(
        self,
        campaign_id: str,
        company_id: str,
        target_countries: List[str],
        budget_usd: Any,
    ) -> AdCampaign:
        comp = self.competitors[company_id]
        budget = money(budget_usd)
        gain = min(Decimal("0.1500"), pct(budget / Decimal("1000000.00")))
        comp.brand_reputation = min(Decimal("1.0000"), pct(comp.brand_reputation + gain))
        campaign = AdCampaign(
            campaign_id=campaign_id,
            company_id=company_id,
            target_countries=[c.upper() for c in target_countries],
            budget_usd=budget,
            reputation_gain=gain,
        )
        self.campaigns.append(campaign)
        return campaign

    def recalculate_market_shares(self) -> Dict[str, str]:
        """Recompute market shares proportionally based on price vs quality & brand."""
        active = [c for c in self.competitors.values() if c.status in {"active", "restructuring"}]
        if not active:
            return {}
        scores = {c.company_id: c.attractiveness_score() for c in active}
        total = sum(scores.values(), Decimal("0.0000"))
        result: Dict[str, str] = {}
        for comp in self.competitors.values():
            if comp.company_id in scores and total > Decimal("0.0000"):
                comp.market_share = pct(scores[comp.company_id] / total)
            else:
                comp.market_share = Decimal("0.0000")
            result[comp.company_id] = dec_str(comp.market_share)
        return result

    def assess_solvency(self, company_id: str) -> Dict[str, Any]:
        comp = self.competitors[company_id]
        dte = comp.debt_to_equity()
        if comp.equity_usd <= Decimal("0.00"):
            comp.status = "bankrupt"
            comp.market_share = Decimal("0.0000")
        elif dte > Decimal("3.0000"):
            comp.status = "restructuring"
        event = {
            "type": "solvency_check",
            "company_id": company_id,
            "debt_to_equity": dec_str(dte),
            "status": comp.status,
        }
        self.events.append(event)
        return event

    def restructure_debt(
        self,
        company_id: str,
        debt_writeoff_pct: Any = "0.4000",
        equity_injection_usd: Any = "250000.00",
    ) -> Dict[str, Any]:
        comp = self.competitors[company_id]
        writeoff = money(comp.debt_usd * pct(debt_writeoff_pct))
        comp.debt_usd = max(Decimal("0.00"), money(comp.debt_usd - writeoff))
        comp.equity_usd = money(comp.equity_usd + money(equity_injection_usd))
        comp.status = "active" if comp.debt_to_equity() <= Decimal("2.5000") else "restructuring"
        event = {
            "type": "restructuring",
            "company_id": company_id,
            "debt_writeoff_usd": dec_str(writeoff),
            "equity_injection_usd": dec_str(money(equity_injection_usd)),
            "new_status": comp.status,
        }
        self.events.append(event)
        return event

    def acquire_competitor(self, acquirer_id: str, target_id: str) -> Dict[str, Any]:
        acquirer = self.competitors[acquirer_id]
        target = self.competitors[target_id]
        acquirer.market_share = min(Decimal("1.0000"), pct(acquirer.market_share + target.market_share))
        acquirer.brand_reputation = min(Decimal("1.0000"), pct(acquirer.brand_reputation + Decimal("0.0500")))
        target.market_share = Decimal("0.0000")
        target.status = "acquired"
        event = {
            "type": "acquisition",
            "acquirer_id": acquirer_id,
            "target_id": target_id,
            "acquirer_new_share": dec_str(acquirer.market_share),
        }
        self.events.append(event)
        return event

    def to_dict(self) -> Dict[str, Any]:
        return {
            "competitors": {k: v.to_dict() for k, v in self.competitors.items()},
            "campaigns": [c.to_dict() for c in self.campaigns],
            "events": list(self.events),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CompetitionEngine":
        eng = cls()
        for k, v in data.get("competitors", {}).items():
            eng.competitors[k] = CompetitorProfile.from_dict(v)
        eng.campaigns = [AdCampaign.from_dict(x) for x in data.get("campaigns", [])]
        eng.events = list(data.get("events", []))
        return eng
