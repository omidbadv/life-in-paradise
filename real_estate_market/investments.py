"""Section G: Property Investment (portfolio, buy-to-let, renovation lift, co-investment, company, ROI, vacancy risk)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter
from .models import ZERO, decimal_to_str, quantize_money, quantize_rate, rate_to_str
from .property_types import get_property_type_spec
from .registry import PropertyRegistry


@dataclass
class InvestmentPosition:
    property_id: str
    investor_id: str
    purchase_cost: Decimal
    renovation_spent: Decimal = ZERO
    rental_income_total: Decimal = ZERO
    maintenance_paid_total: Decimal = ZERO
    other_expenses_total: Decimal = ZERO
    resale_proceeds: Decimal = ZERO
    vacancy_months: int = 0
    occupied_months: int = 0
    is_sold: bool = False
    partners: dict[str, Decimal] = field(default_factory=dict)  # partner_id -> ownership share (sum <= 1.0)

    def __post_init__(self) -> None:
        self.purchase_cost = quantize_money(self.purchase_cost)
        self.renovation_spent = quantize_money(self.renovation_spent)
        self.rental_income_total = quantize_money(self.rental_income_total)
        self.maintenance_paid_total = quantize_money(self.maintenance_paid_total)
        self.other_expenses_total = quantize_money(self.other_expenses_total)
        self.resale_proceeds = quantize_money(self.resale_proceeds)
        self.partners = {k: quantize_rate(v) for k, v in self.partners.items()}

    @property
    def total_invested(self) -> Decimal:
        return quantize_money(self.purchase_cost + self.renovation_spent)

    @property
    def total_expenses(self) -> Decimal:
        return quantize_money(self.maintenance_paid_total + self.other_expenses_total)

    @property
    def vacancy_rate(self) -> Decimal:
        total = self.vacancy_months + self.occupied_months
        if total == 0:
            return ZERO
        return quantize_rate(Decimal(self.vacancy_months) / Decimal(total))

    def calculate_net_profit(self, current_market_value: Decimal) -> Decimal:
        exit_value = self.resale_proceeds if self.is_sold else quantize_money(current_market_value)
        total_inflow = quantize_money(exit_value + self.rental_income_total)
        total_outflow = quantize_money(self.total_invested + self.total_expenses)
        return quantize_money(total_inflow - total_outflow)

    def calculate_roi_pct(self, current_market_value: Decimal) -> Decimal:
        invested = self.total_invested
        if invested <= ZERO:
            return ZERO
        net_profit = self.calculate_net_profit(current_market_value)
        return quantize_money((net_profit / invested) * Decimal("100.00"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "property_id": self.property_id,
            "investor_id": self.investor_id,
            "purchase_cost": decimal_to_str(self.purchase_cost),
            "renovation_spent": decimal_to_str(self.renovation_spent),
            "rental_income_total": decimal_to_str(self.rental_income_total),
            "maintenance_paid_total": decimal_to_str(self.maintenance_paid_total),
            "other_expenses_total": decimal_to_str(self.other_expenses_total),
            "resale_proceeds": decimal_to_str(self.resale_proceeds),
            "vacancy_months": self.vacancy_months,
            "occupied_months": self.occupied_months,
            "is_sold": self.is_sold,
            "partners": {k: rate_to_str(v) for k, v in self.partners.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InvestmentPosition":
        return cls(
            property_id=str(data["property_id"]),
            investor_id=str(data["investor_id"]),
            purchase_cost=quantize_money(data["purchase_cost"]),
            renovation_spent=quantize_money(data.get("renovation_spent", "0.00")),
            rental_income_total=quantize_money(data.get("rental_income_total", "0.00")),
            maintenance_paid_total=quantize_money(data.get("maintenance_paid_total", "0.00")),
            other_expenses_total=quantize_money(data.get("other_expenses_total", "0.00")),
            resale_proceeds=quantize_money(data.get("resale_proceeds", "0.00")),
            vacancy_months=int(data.get("vacancy_months", 0)),
            occupied_months=int(data.get("occupied_months", 0)),
            is_sold=bool(data.get("is_sold", False)),
            partners={k: quantize_rate(v) for k, v in data.get("partners", {}).items()},
        )


@dataclass
class InvestmentCompany:
    company_id: str
    name: str
    founder_id: str
    shareholders: dict[str, Decimal] = field(default_factory=dict)
    capital_pool: Decimal = ZERO

    def __post_init__(self) -> None:
        self.capital_pool = quantize_money(self.capital_pool)
        self.shareholders = {k: quantize_rate(v) for k, v in self.shareholders.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "founder_id": self.founder_id,
            "shareholders": {k: rate_to_str(v) for k, v in self.shareholders.items()},
            "capital_pool": decimal_to_str(self.capital_pool),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InvestmentCompany":
        return cls(
            company_id=str(data["company_id"]),
            name=str(data["name"]),
            founder_id=str(data["founder_id"]),
            shareholders={k: quantize_rate(v) for k, v in data.get("shareholders", {}).items()},
            capital_pool=quantize_money(data.get("capital_pool", "0.00")),
        )


class InvestmentManager:
    """Manages multi-property portfolios, renovations, co-investments, companies, ROI, and maintenance."""

    CONTRACTOR_POOL = "renovation_contractor_pool"
    MAINTENANCE_POOL = "maintenance_vendor_pool"

    def __init__(self, registry: PropertyRegistry, ledger: BankingLedgerAdapter) -> None:
        self.registry = registry
        self.ledger = ledger
        self.positions: dict[str, InvestmentPosition] = {}
        self.companies: dict[str, InvestmentCompany] = {}
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:05d}"

    def register_position(
        self,
        property_id: str,
        investor_id: str,
        purchase_cost: Decimal | int | str,
        partners: dict[str, Decimal | str] | None = None,
    ) -> InvestmentPosition:
        self.registry.require(property_id)
        partner_shares = {k: quantize_rate(v) for k, v in (partners or {}).items()}
        pos = InvestmentPosition(
            property_id=property_id,
            investor_id=investor_id,
            purchase_cost=quantize_money(purchase_cost),
            partners=partner_shares,
        )
        self.positions[property_id] = pos
        return pos

    def record_rental_income(self, property_id: str, amount: Decimal | int | str) -> InvestmentPosition:
        pos = self.positions[property_id]
        pos.rental_income_total = quantize_money(pos.rental_income_total + quantize_money(amount))
        pos.occupied_months += 1
        return pos

    def record_vacancy_month(self, property_id: str) -> InvestmentPosition:
        pos = self.positions[property_id]
        pos.vacancy_months += 1
        return pos

    def pay_recurring_maintenance(self, property_id: str, months: int = 1) -> Decimal:
        prop = self.registry.require(property_id)
        spec = get_property_type_spec(prop.property_type)
        monthly_cost = quantize_money((prop.appraised_value * spec.annual_maintenance_rate) / Decimal("12.00"))
        total_cost = quantize_money(monthly_cost * Decimal(months))
        if total_cost > ZERO:
            self.ledger.transfer(
                from_account=prop.owner_id,
                to_account=self.MAINTENANCE_POOL,
                amount=total_cost,
                category="recurring_maintenance",
                reference_id=property_id,
                description=f"Recurring maintenance ({months} mo) for {property_id}",
            )
        if property_id in self.positions:
            pos = self.positions[property_id]
            pos.maintenance_paid_total = quantize_money(pos.maintenance_paid_total + total_cost)
        return total_cost

    def renovate_property(
        self,
        property_id: str,
        budget: Decimal | int | str,
        value_lift_multiplier: Decimal | str = Decimal("1.3500"),
    ) -> dict[str, Decimal]:
        prop = self.registry.require(property_id)
        cost = quantize_money(budget)
        self.ledger.transfer(
            from_account=prop.owner_id,
            to_account=self.CONTRACTOR_POOL,
            amount=cost,
            category="renovation_capex",
            reference_id=property_id,
            description=f"Renovation/expansion for {property_id}",
        )
        value_lift = quantize_money(cost * quantize_rate(value_lift_multiplier))
        prop.appraised_value = quantize_money(prop.appraised_value + value_lift)
        prop.building_quality = quantize_money(min(prop.building_quality + Decimal("0.15"), Decimal("2.00")))
        prop.maintenance_state = "excellent"
        if property_id in self.positions:
            pos = self.positions[property_id]
            pos.renovation_spent = quantize_money(pos.renovation_spent + cost)
        return {"cost": cost, "value_lift": value_lift, "new_appraised_value": prop.appraised_value}

    def record_resale(self, property_id: str, resale_price: Decimal | int | str) -> InvestmentPosition:
        pos = self.positions[property_id]
        pos.resale_proceeds = quantize_money(resale_price)
        pos.is_sold = True
        return pos

    def create_investment_company(
        self,
        name: str,
        founder_id: str,
        initial_capital: Decimal | int | str,
        co_investors: dict[str, Decimal | str] | None = None,
    ) -> InvestmentCompany:
        company_id = self._next_id("REIC")
        cap = quantize_money(initial_capital)
        self.ledger.ensure_account(company_id, ZERO)
        if cap > ZERO:
            self.ledger.transfer(
                from_account=founder_id,
                to_account=company_id,
                amount=cap,
                category="company_capital",
                reference_id=company_id,
                description=f"Initial capital for {name}",
            )
        shares: dict[str, Decimal] = {}
        if co_investors:
            for pid, share in co_investors.items():
                shares[pid] = quantize_rate(share)
        founder_share = max(Decimal("0.0000"), Decimal("1.0000") - sum(shares.values(), Decimal("0.0000")))
        shares[founder_id] = quantize_rate(founder_share)
        comp = InvestmentCompany(
            company_id=company_id,
            name=name,
            founder_id=founder_id,
            shareholders=shares,
            capital_pool=cap,
        )
        self.companies[company_id] = comp
        return comp

    def get_portfolio_summary(self, investor_id: str) -> dict[str, Any]:
        positions = [p for p in self.positions.values() if p.investor_id == investor_id]
        total_invested = ZERO
        total_rental_income = ZERO
        total_expenses = ZERO
        total_net_profit = ZERO
        for pos in positions:
            prop = self.registry.get(pos.property_id)
            current_val = prop.appraised_value if prop else ZERO
            total_invested = quantize_money(total_invested + pos.total_invested)
            total_rental_income = quantize_money(total_rental_income + pos.rental_income_total)
            total_expenses = quantize_money(total_expenses + pos.total_expenses)
            total_net_profit = quantize_money(total_net_profit + pos.calculate_net_profit(current_val))

        roi_pct = (
            quantize_money((total_net_profit / total_invested) * Decimal("100.00"))
            if total_invested > ZERO
            else ZERO
        )
        return {
            "investor_id": investor_id,
            "property_count": len(positions),
            "total_invested": decimal_to_str(total_invested),
            "total_rental_income": decimal_to_str(total_rental_income),
            "total_expenses": decimal_to_str(total_expenses),
            "total_net_profit": decimal_to_str(total_net_profit),
            "roi_pct": decimal_to_str(roi_pct),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "positions": {k: v.to_dict() for k, v in self.positions.items()},
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "seq": self._seq,
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.positions = {k: InvestmentPosition.from_dict(v) for k, v in data.get("positions", {}).items()}
        self.companies = {k: InvestmentCompany.from_dict(v) for k, v in data.get("companies", {}).items()}
        self._seq = int(data.get("seq", 0))
