"""Section C: Energy Companies (Generation Firm, Distribution Utility, ESCO).

All companies, tariffs, contracts, and financial figures are strictly fictional in-world game data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .types_and_decimal import dec_str, q_energy, q_money, q_ratio, to_decimal


class CompanyType(str, Enum):
    GENERATION = "generation"
    DISTRIBUTION = "distribution"
    ESCO = "esco"  # Energy Services Company


@dataclass
class PowerPurchaseContract:
    contract_id: str
    seller_company_id: str
    buyer_company_id: str
    contracted_mw: Decimal
    price_per_mwh: Decimal
    term_months: int = 12
    active: bool = True

    def monthly_value(self, hours: int = 720) -> Decimal:
        if not self.active:
            return Decimal("0.00")
        return q_money(self.contracted_mw * Decimal(hours) * self.price_per_mwh)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "seller_company_id": self.seller_company_id,
            "buyer_company_id": self.buyer_company_id,
            "contracted_mw": dec_str(self.contracted_mw),
            "price_per_mwh": dec_str(self.price_per_mwh),
            "term_months": self.term_months,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PowerPurchaseContract":
        return cls(
            contract_id=str(data["contract_id"]),
            seller_company_id=str(data["seller_company_id"]),
            buyer_company_id=str(data["buyer_company_id"]),
            contracted_mw=q_energy(data["contracted_mw"]),
            price_per_mwh=q_money(data["price_per_mwh"]),
            term_months=int(data.get("term_months", 12)),
            active=bool(data.get("active", True)),
        )


@dataclass
class EnergyCompany:
    company_id: str
    name: str
    company_type: CompanyType
    cash_balance: Decimal
    tariff_per_kwh: Decimal = Decimal("0.14")
    is_player_founded: bool = False
    founder_character_id: Optional[str] = None
    staff: Dict[str, Dict[str, str]] = field(default_factory=dict)  # char_id -> {role_id, salary}
    plant_managers: Dict[str, str] = field(default_factory=dict)     # plant_id -> char_id
    revenue_total: Decimal = Decimal("0.00")
    expense_total: Decimal = Decimal("0.00")
    investment_total: Decimal = Decimal("0.00")
    incentives_received: Decimal = Decimal("0.00")
    energy_sold_mwh: Decimal = Decimal("0.000")
    market_share_percent: Decimal = Decimal("0.0000")

    @property
    def net_profit(self) -> Decimal:
        return q_money(self.revenue_total + self.incentives_received - self.expense_total)

    def hire_staff(self, character_id: str, role_id: str, monthly_salary: Any) -> None:
        self.staff[character_id] = {
            "role_id": role_id,
            "salary": dec_str(q_money(monthly_salary)),
        }

    def assign_plant_manager(self, plant_id: str, character_id: str) -> None:
        self.plant_managers[plant_id] = character_id

    def monthly_payroll(self) -> Decimal:
        return q_money(
            sum((to_decimal(info["salary"]) for info in self.staff.values()), Decimal("0"))
        )

    def record_energy_sale(self, mwh: Any, tariff_per_kwh: Optional[Any] = None) -> Decimal:
        mwh_dec = q_energy(mwh)
        rate = q_money(tariff_per_kwh) if tariff_per_kwh is not None else self.tariff_per_kwh
        # 1 MWh = 1,000 kWh
        revenue = q_money(mwh_dec * Decimal("1000") * rate)
        self.energy_sold_mwh = q_energy(self.energy_sold_mwh + mwh_dec)
        self.revenue_total = q_money(self.revenue_total + revenue)
        self.cash_balance = q_money(self.cash_balance + revenue)
        return revenue

    def record_expense(self, amount: Any) -> Decimal:
        exp = q_money(amount)
        self.expense_total = q_money(self.expense_total + exp)
        self.cash_balance = q_money(self.cash_balance - exp)
        return exp

    def record_incentive(self, amount: Any) -> Decimal:
        inc = q_money(amount)
        self.incentives_received = q_money(self.incentives_received + inc)
        self.cash_balance = q_money(self.cash_balance + inc)
        return inc

    def make_investment(self, amount: Any) -> Decimal:
        cap = q_money(amount)
        if cap <= Decimal("0"):
            raise ValueError("Investment amount must be positive")
        self.investment_total = q_money(self.investment_total + cap)
        self.cash_balance = q_money(self.cash_balance - cap)
        return cap

    def pnl_report(self) -> Dict[str, str]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "type": self.company_type.value,
            "is_player_founded": str(self.is_player_founded),
            "energy_sold_mwh": dec_str(self.energy_sold_mwh),
            "revenue_total": dec_str(self.revenue_total),
            "incentives_received": dec_str(self.incentives_received),
            "expense_total": dec_str(self.expense_total),
            "net_profit": dec_str(self.net_profit),
            "investment_total": dec_str(self.investment_total),
            "cash_balance": dec_str(self.cash_balance),
            "market_share_percent": dec_str(self.market_share_percent),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "company_type": self.company_type.value,
            "cash_balance": dec_str(self.cash_balance),
            "tariff_per_kwh": dec_str(self.tariff_per_kwh),
            "is_player_founded": self.is_player_founded,
            "founder_character_id": self.founder_character_id,
            "staff": dict(self.staff),
            "plant_managers": dict(self.plant_managers),
            "revenue_total": dec_str(self.revenue_total),
            "expense_total": dec_str(self.expense_total),
            "investment_total": dec_str(self.investment_total),
            "incentives_received": dec_str(self.incentives_received),
            "energy_sold_mwh": dec_str(self.energy_sold_mwh),
            "market_share_percent": dec_str(self.market_share_percent),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnergyCompany":
        return cls(
            company_id=str(data["company_id"]),
            name=str(data["name"]),
            company_type=CompanyType(data["company_type"]),
            cash_balance=q_money(data["cash_balance"]),
            tariff_per_kwh=q_money(data.get("tariff_per_kwh", "0.14")),
            is_player_founded=bool(data.get("is_player_founded", False)),
            founder_character_id=data.get("founder_character_id"),
            staff={k: dict(v) for k, v in data.get("staff", {}).items()},
            plant_managers=dict(data.get("plant_managers", {})),
            revenue_total=q_money(data.get("revenue_total", "0")),
            expense_total=q_money(data.get("expense_total", "0")),
            investment_total=q_money(data.get("investment_total", "0")),
            incentives_received=q_money(data.get("incentives_received", "0")),
            energy_sold_mwh=q_energy(data.get("energy_sold_mwh", "0")),
            market_share_percent=q_ratio(data.get("market_share_percent", "0")),
        )


def found_player_company(
    company_id: str,
    name: str,
    company_type: CompanyType,
    initial_capital: Any,
    founder_character_id: str,
    tariff_per_kwh: Any = "0.13",
) -> EnergyCompany:
    """Allow a player character to found their own fictional energy company."""
    capital = q_money(initial_capital)
    if capital < Decimal("100000.00"):
        raise ValueError("Initial capital must be at least 100000.00 game currency")
    return EnergyCompany(
        company_id=company_id,
        name=name,
        company_type=company_type,
        cash_balance=capital,
        tariff_per_kwh=q_money(tariff_per_kwh),
        is_player_founded=True,
        founder_character_id=founder_character_id,
    )


def update_market_competition(companies: Dict[str, EnergyCompany]) -> Dict[str, Decimal]:
    """Recompute market share % based on energy sold (with competitive tariff bonus)."""
    total_sold = sum((c.energy_sold_mwh for c in companies.values()), Decimal("0"))
    shares: Dict[str, Decimal] = {}
    if total_sold <= Decimal("0"):
        for cid, comp in companies.items():
            comp.market_share_percent = Decimal("0.0000")
            shares[cid] = comp.market_share_percent
        return shares
    for cid, comp in companies.items():
        share = q_ratio((comp.energy_sold_mwh / total_sold) * Decimal("100"))
        comp.market_share_percent = share
        shares[cid] = share
    return shares
