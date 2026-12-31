"""Section H: Investments, Fictional Sports Equities, Partnerships, Expansion & Decimal ROI."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping
import uuid

from .adapters import SportsAthleteDevAdapter, SportsInfrastructureAdapter
from .ledger import AccountingLedger, ZERO, money


class InvestmentType(str, Enum):
    BUY_CLUB = "buy_club"
    ACADEMY_INVESTMENT = "academy_investment"
    BUILD_STADIUM = "build_stadium"
    EXPAND_COMPLEX = "expand_complex"
    OPEN_BRANCH = "open_branch"
    EQUITY_SHARES = "equity_shares"
    COMMERCIAL_PARTNERSHIP = "commercial_partnership"


@dataclass
class EquitySecurity:
    """Strictly fictional in-world sports company equity."""

    ticker: str
    company_name: str
    sector: str
    share_price: Decimal

    def __post_init__(self) -> None:
        self.share_price = money(self.share_price)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "company_name": self.company_name,
            "sector": self.sector,
            "share_price": str(self.share_price),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EquitySecurity:
        return cls(
            ticker=str(data["ticker"]),
            company_name=str(data["company_name"]),
            sector=str(data["sector"]),
            share_price=money(data["share_price"]),
        )


@dataclass
class InvestmentRecord:
    investment_id: str
    investor_id: str
    investment_type: InvestmentType
    target_name: str
    cost_basis: Decimal
    current_value: Decimal
    shares: int = 0
    ticker: str = ""
    realized_income: Decimal = ZERO

    def __post_init__(self) -> None:
        self.cost_basis = money(self.cost_basis)
        self.current_value = money(self.current_value)
        self.realized_income = money(self.realized_income)

    @property
    def net_gain(self) -> Decimal:
        return money((self.current_value + self.realized_income) - self.cost_basis)

    @property
    def roi_pct(self) -> Decimal:
        if self.cost_basis == ZERO:
            return ZERO
        return money((self.net_gain / self.cost_basis) * Decimal("100"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "investment_id": self.investment_id,
            "investor_id": self.investor_id,
            "investment_type": self.investment_type.value,
            "target_name": self.target_name,
            "cost_basis": str(self.cost_basis),
            "current_value": str(self.current_value),
            "shares": self.shares,
            "ticker": self.ticker,
            "realized_income": str(self.realized_income),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> InvestmentRecord:
        return cls(
            investment_id=str(data["investment_id"]),
            investor_id=str(data["investor_id"]),
            investment_type=InvestmentType(data["investment_type"]),
            target_name=str(data["target_name"]),
            cost_basis=money(data["cost_basis"]),
            current_value=money(data["current_value"]),
            shares=int(data.get("shares", 0)),
            ticker=str(data.get("ticker", "")),
            realized_income=money(data.get("realized_income", "0.00")),
        )


@dataclass
class EconomicCompetitor:
    competitor_id: str
    name: str
    market_share_pct: Decimal
    pricing_aggressiveness: Decimal

    def __post_init__(self) -> None:
        self.market_share_pct = money(self.market_share_pct)
        self.pricing_aggressiveness = money(self.pricing_aggressiveness)

    def to_dict(self) -> dict[str, Any]:
        return {
            "competitor_id": self.competitor_id,
            "name": self.name,
            "market_share_pct": str(self.market_share_pct),
            "pricing_aggressiveness": str(self.pricing_aggressiveness),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EconomicCompetitor:
        return cls(
            competitor_id=str(data["competitor_id"]),
            name=str(data["name"]),
            market_share_pct=money(data["market_share_pct"]),
            pricing_aggressiveness=money(data["pricing_aggressiveness"]),
        )


class InvestmentEngine:
    """Manages capital investments, fictional sports equities, partnerships, competition, and ROI."""

    def __init__(
        self,
        ledger: AccountingLedger,
        infrastructure_adapter: SportsInfrastructureAdapter | None = None,
        athlete_dev_adapter: SportsAthleteDevAdapter | None = None,
    ) -> None:
        self.ledger = ledger
        self.infrastructure_adapter = infrastructure_adapter
        self.athlete_dev_adapter = athlete_dev_adapter
        self.equities: dict[str, EquitySecurity] = {}
        self.investments: dict[str, InvestmentRecord] = {}
        self.competitors: dict[str, EconomicCompetitor] = {}

    def seed_fictional_market(self) -> None:
        """Seed strictly fictional sports equity tickers and market competitors."""
        for ticker, name, sector, price in [
            ("KSPG", "KaspianGear Industries", "Equipment Manufacturing", "42.50"),
            ("PRSA", "Parsia Arena Holdings", "Stadiums & Complexes", "78.20"),
            ("ZVLT", "Zayandeh Volt Sports Media", "Sponsorship & Broadcast", "31.80"),
            ("NVRD", "NavaRide Mobility Labs", "Cycling & Outdoor Tech", "54.00"),
        ]:
            self.equities[ticker] = EquitySecurity(ticker=ticker, company_name=name, sector=sector, share_price=price)
        for cid, name, share, aggr in [
            ("CMP-01", "Atash Athletics Group", "28.50", "1.05"),
            ("CMP-02", "Sadaf Pro Gear Corp", "21.00", "0.98"),
            ("CMP-03", "Roodbar Sports Ventures", "16.50", "1.02"),
        ]:
            self.competitors[cid] = EconomicCompetitor(
                competitor_id=cid, name=name, market_share_pct=share, pricing_aggressiveness=aggr
            )

    def make_investment(
        self,
        *,
        investor_id: str,
        investment_type: InvestmentType,
        target_name: str,
        amount: Any,
        academy_id: str = "",
        stadium_capacity: int = 20000,
    ) -> InvestmentRecord:
        cost = money(amount)
        if cost <= ZERO:
            raise ValueError("Investment amount must be positive.")
        if investment_type == InvestmentType.ACADEMY_INVESTMENT and self.athlete_dev_adapter:
            self.athlete_dev_adapter.fund_academy(academy_id or target_name, cost)
        if investment_type == InvestmentType.BUILD_STADIUM and self.infrastructure_adapter:
            self.infrastructure_adapter.commission_stadium(target_name, stadium_capacity, cost)

        iid = f"INV-{uuid.uuid4().hex[:8].upper()}"
        record = InvestmentRecord(
            investment_id=iid,
            investor_id=investor_id,
            investment_type=investment_type,
            target_name=target_name,
            cost_basis=cost,
            current_value=cost,
        )
        self.investments[iid] = record
        self.ledger.record_asset_purchase(
            entity_id=investor_id,
            asset_account=f"investment_{investment_type.value}_asset",
            amount=cost,
            description=f"{investment_type.value}: {target_name}",
            reference_id=iid,
            category="investment",
        )
        return record

    def buy_shares(self, *, investor_id: str, ticker: str, shares: int) -> InvestmentRecord:
        if shares <= 0:
            raise ValueError("shares must be positive.")
        equity = self.equities[ticker]
        cost = money(equity.share_price * shares)
        iid = f"EQT-{uuid.uuid4().hex[:8].upper()}"
        record = InvestmentRecord(
            investment_id=iid,
            investor_id=investor_id,
            investment_type=InvestmentType.EQUITY_SHARES,
            target_name=equity.company_name,
            cost_basis=cost,
            current_value=cost,
            shares=shares,
            ticker=ticker,
        )
        self.investments[iid] = record
        self.ledger.record_asset_purchase(
            entity_id=investor_id,
            asset_account="equity_securities_asset",
            amount=cost,
            description=f"Bought {shares} shares of {ticker} ({equity.company_name})",
            reference_id=iid,
            category="equity_purchase",
        )
        return record

    def update_share_price(self, ticker: str, new_price: Any) -> Decimal:
        price = money(new_price)
        if price <= ZERO:
            raise ValueError("Share price must be positive.")
        self.equities[ticker].share_price = price
        for rec in self.investments.values():
            if rec.ticker == ticker:
                rec.current_value = money(price * rec.shares)
        return price

    def record_investment_return(self, investment_id: str, dividend_or_profit: Any, new_value: Any | None = None) -> Decimal:
        rec = self.investments[investment_id]
        gain = money(dividend_or_profit)
        if gain > ZERO:
            rec.realized_income = money(rec.realized_income + gain)
            self.ledger.record_cash_revenue(
                entity_id=rec.investor_id,
                revenue_account="investment_return_revenue",
                amount=gain,
                description=f"Return from {rec.target_name}",
                reference_id=investment_id,
                category="investment_return",
            )
        if new_value is not None:
            rec.current_value = money(new_value)
        return rec.roi_pct

    def calculate_portfolio_roi(self, investor_id: str) -> dict[str, Decimal]:
        records = [r for r in self.investments.values() if r.investor_id == investor_id]
        total_cost = money(sum((r.cost_basis for r in records), ZERO))
        total_value = money(sum((r.current_value for r in records), ZERO))
        total_income = money(sum((r.realized_income for r in records), ZERO))
        net_gain = money((total_value + total_income) - total_cost)
        roi_pct = money((net_gain / total_cost) * Decimal("100")) if total_cost > ZERO else ZERO
        return {
            "total_cost": total_cost,
            "total_value": total_value,
            "realized_income": total_income,
            "net_gain": net_gain,
            "roi_pct": roi_pct,
        }

    def simulate_competition_pressure(self, investor_base_price: Any) -> dict[str, Any]:
        price = money(investor_base_price)
        avg_aggr = (
            sum((c.pricing_aggressiveness for c in self.competitors.values()), ZERO)
            / Decimal(len(self.competitors))
            if self.competitors
            else Decimal("1.00")
        )
        recommended = money(price / avg_aggr) if avg_aggr > ZERO else price
        total_rival_share = money(sum((c.market_share_pct for c in self.competitors.values()), ZERO))
        return {
            "competitor_count": len(self.competitors),
            "total_rival_market_share_pct": total_rival_share,
            "avg_pricing_aggressiveness": money(avg_aggr),
            "recommended_competitive_price": recommended,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "equities": {k: v.to_dict() for k, v in self.equities.items()},
            "investments": {k: v.to_dict() for k, v in self.investments.items()},
            "competitors": {k: v.to_dict() for k, v in self.competitors.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.equities = {k: EquitySecurity.from_dict(v) for k, v in data.get("equities", {}).items()}
        self.investments = {k: InvestmentRecord.from_dict(v) for k, v in data.get("investments", {}).items()}
        self.competitors = {k: EconomicCompetitor.from_dict(v) for k, v in data.get("competitors", {}).items()}
