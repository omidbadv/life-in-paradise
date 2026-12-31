"""Section G: Tech Company Founding & Growth.

Covers idea selection, team building, company registration, domain selection,
initial capital (Decimal), investor fundraising, office leasing, hiring,
product development, testing, market launch, feedback collection, product
redesign, service expansion, branch expansion, acquisition/sale, bankruptcy,
and Decimal profit/loss accounting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, money_from, money_str


@dataclass
class TechProduct:
    product_id: str
    name: str
    tech_domain_id: str
    stage: str = "development"  # development, testing, launched, redesigned
    version: str = "1.0"
    unit_price: Decimal = field(default_factory=lambda: D("100.00"))
    unit_cost: Decimal = field(default_factory=lambda: D("40.00"))
    units_sold: int = 0
    feedback_notes: List[str] = field(default_factory=list)
    licensed_ip_ids: List[str] = field(default_factory=list)
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "product_id": self.product_id,
            "name": self.name,
            "tech_domain_id": self.tech_domain_id,
            "stage": self.stage,
            "version": self.version,
            "unit_price": money_str(self.unit_price),
            "unit_cost": money_str(self.unit_cost),
            "units_sold": self.units_sold,
            "feedback_notes": list(self.feedback_notes),
            "licensed_ip_ids": list(self.licensed_ip_ids),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechProduct":
        return cls(
            product_id=str(data["product_id"]),
            name=str(data["name"]),
            tech_domain_id=str(data["tech_domain_id"]),
            stage=str(data.get("stage", "development")),
            version=str(data.get("version", "1.0")),
            unit_price=money_from(data.get("unit_price", "100.00")),
            unit_cost=money_from(data.get("unit_cost", "40.00")),
            units_sold=int(data.get("units_sold", 0)),
            feedback_notes=list(data.get("feedback_notes", [])),
            licensed_ip_ids=list(data.get("licensed_ip_ids", [])),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class TechCompany:
    company_id: str
    name: str
    idea_summary: str
    tech_domain_id: str
    founder_ids: List[str]
    registration_number: str
    cash_balance: Decimal = field(default_factory=lambda: D("0.00"))
    initial_capital: Decimal = field(default_factory=lambda: D("0.00"))
    investor_funding_total: Decimal = field(default_factory=lambda: D("0.00"))
    total_revenue: Decimal = field(default_factory=lambda: D("0.00"))
    total_expenses: Decimal = field(default_factory=lambda: D("0.00"))
    office_location: str = ""
    monthly_lease_cost: Decimal = field(default_factory=lambda: D("0.00"))
    employees: List[str] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    branches: List[str] = field(default_factory=list)
    products: Dict[str, TechProduct] = field(default_factory=dict)
    status: str = "active"  # active, acquired, bankrupt
    acquirer_name: Optional[str] = None
    sale_price: Optional[Decimal] = None
    is_fictional: bool = True

    def __post_init__(self) -> None:
        self.cash_balance = D(self.cash_balance)
        self.initial_capital = D(self.initial_capital)
        if self.cash_balance == Decimal("0.00") and self.initial_capital > Decimal("0.00"):
            self.cash_balance = self.initial_capital

    @property
    def net_profit_loss(self) -> Decimal:
        """Exact Decimal profit (positive) or loss (negative)."""
        return D(self.total_revenue - self.total_expenses)

    def _require_active(self) -> None:
        if self.status != "active":
            raise ValueError(f"Company '{self.company_id}' is not active (status={self.status}).")

    def raise_investment(self, amount: Decimal, investor_name: str = "Fictional Ventures") -> Decimal:
        self._require_active()
        amt = D(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Investment amount must be positive.")
        self.investor_funding_total = D(self.investor_funding_total + amt)
        self.cash_balance = D(self.cash_balance + amt)
        return self.cash_balance

    def record_expense(self, amount: Decimal) -> Decimal:
        self._require_active()
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Expense amount cannot be negative.")
        self.total_expenses = D(self.total_expenses + amt)
        self.cash_balance = D(self.cash_balance - amt)
        if self.cash_balance < Decimal("0.00"):
            self.status = "bankrupt"
        return self.cash_balance

    def lease_office(self, location: str, monthly_cost: Decimal) -> None:
        self._require_active()
        self.office_location = location
        self.monthly_lease_cost = D(monthly_cost)
        self.record_expense(self.monthly_lease_cost)

    def hire_employee(self, employee_id: str, onboarding_cost: Decimal = D("0.00")) -> None:
        self._require_active()
        if employee_id not in self.employees:
            self.employees.append(employee_id)
        if D(onboarding_cost) > Decimal("0.00"):
            self.record_expense(onboarding_cost)

    def develop_product(self, product: TechProduct, dev_cost: Decimal = D("0.00")) -> TechProduct:
        self._require_active()
        self.products[product.product_id] = product
        if D(dev_cost) > Decimal("0.00"):
            self.record_expense(dev_cost)
        return product

    def test_product(self, product_id: str) -> TechProduct:
        self._require_active()
        prod = self.products[product_id]
        prod.stage = "testing"
        return prod

    def launch_product(self, product_id: str, units_sold: int = 0) -> Dict[str, Decimal]:
        self._require_active()
        prod = self.products[product_id]
        prod.stage = "launched"
        rev = D("0.00")
        cost = D("0.00")
        if units_sold > 0:
            prod.units_sold += units_sold
            rev = D(prod.unit_price * Decimal(units_sold))
            cost = D(prod.unit_cost * Decimal(units_sold))
            self.total_revenue = D(self.total_revenue + rev)
            self.cash_balance = D(self.cash_balance + rev)
            self.record_expense(cost)
        return {"revenue": rev, "cogs": cost, "net_profit_loss": self.net_profit_loss}

    def collect_feedback(self, product_id: str, note: str) -> None:
        self.products[product_id].feedback_notes.append(note)

    def redesign_product(self, product_id: str, new_version: str, redesign_cost: Decimal = D("0.00")) -> TechProduct:
        self._require_active()
        prod = self.products[product_id]
        prod.version = new_version
        prod.stage = "redesigned"
        if D(redesign_cost) > Decimal("0.00"):
            self.record_expense(redesign_cost)
        return prod

    def expand_service(self, service_name: str) -> None:
        self._require_active()
        if service_name not in self.services:
            self.services.append(service_name)

    def open_branch(self, branch_name: str, setup_cost: Decimal = D("0.00")) -> None:
        self._require_active()
        if branch_name not in self.branches:
            self.branches.append(branch_name)
        if D(setup_cost) > Decimal("0.00"):
            self.record_expense(setup_cost)

    def sell_company(self, acquirer_name: str, sale_price: Decimal) -> None:
        self._require_active()
        self.status = "acquired"
        self.acquirer_name = acquirer_name
        self.sale_price = D(sale_price)
        self.cash_balance = D(self.cash_balance + self.sale_price)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "idea_summary": self.idea_summary,
            "tech_domain_id": self.tech_domain_id,
            "founder_ids": list(self.founder_ids),
            "registration_number": self.registration_number,
            "cash_balance": money_str(self.cash_balance),
            "initial_capital": money_str(self.initial_capital),
            "investor_funding_total": money_str(self.investor_funding_total),
            "total_revenue": money_str(self.total_revenue),
            "total_expenses": money_str(self.total_expenses),
            "net_profit_loss": money_str(self.net_profit_loss),
            "office_location": self.office_location,
            "monthly_lease_cost": money_str(self.monthly_lease_cost),
            "employees": list(self.employees),
            "services": list(self.services),
            "branches": list(self.branches),
            "products": {k: v.to_dict() for k, v in self.products.items()},
            "status": self.status,
            "acquirer_name": self.acquirer_name,
            "sale_price": money_str(self.sale_price) if self.sale_price is not None else None,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechCompany":
        sale = data.get("sale_price")
        return cls(
            company_id=str(data["company_id"]),
            name=str(data["name"]),
            idea_summary=str(data.get("idea_summary", "")),
            tech_domain_id=str(data["tech_domain_id"]),
            founder_ids=list(data.get("founder_ids", [])),
            registration_number=str(data.get("registration_number", "")),
            cash_balance=money_from(data.get("cash_balance", "0.00")),
            initial_capital=money_from(data.get("initial_capital", "0.00")),
            investor_funding_total=money_from(data.get("investor_funding_total", "0.00")),
            total_revenue=money_from(data.get("total_revenue", "0.00")),
            total_expenses=money_from(data.get("total_expenses", "0.00")),
            office_location=str(data.get("office_location", "")),
            monthly_lease_cost=money_from(data.get("monthly_lease_cost", "0.00")),
            employees=list(data.get("employees", [])),
            services=list(data.get("services", [])),
            branches=list(data.get("branches", [])),
            products={k: TechProduct.from_dict(v) for k, v in data.get("products", {}).items()},
            status=str(data.get("status", "active")),
            acquirer_name=data.get("acquirer_name"),
            sale_price=money_from(sale) if sale is not None else None,
            is_fictional=bool(data.get("is_fictional", True)),
        )


class TechCompanyRegistry:
    """Registry managing all in-world tech companies."""

    def __init__(self) -> None:
        self.companies: Dict[str, TechCompany] = {}

    def register_company(self, company: TechCompany) -> TechCompany:
        self.companies[company.company_id] = company
        return company

    def get(self, company_id: str) -> Optional[TechCompany]:
        return self.companies.get(company_id)

    def to_dict(self) -> Dict[str, Any]:
        return {cid: c.to_dict() for cid, c in self.companies.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechCompanyRegistry":
        reg = cls()
        for cid, cdata in data.items():
            reg.companies[cid] = TechCompany.from_dict(cdata)
        return reg
