"""Section A: Multinational Corporations.

Supports registration country, HQ office, foreign branches, regional managers,
org structure, shareholders, initial capital (Decimal), industry sector,
foreign assets, multinational employees, per-country revenue & per-branch
expenses (Decimal), consolidated financial report, market expansion, mergers,
acquisitions/sales, and branch closure.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DefaultTradeCustomsAdapter, DefaultWorldCountriesAdapter, TradeCustomsAdapter, WorldCountriesAdapter
from .core import D, dec_str, money, pct
from .sectors import get_sector


@dataclass
class Shareholder:
    shareholder_id: str
    name: str
    ownership_pct: Decimal
    country_code: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shareholder_id": self.shareholder_id,
            "name": self.name,
            "ownership_pct": dec_str(self.ownership_pct),
            "country_code": self.country_code,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Shareholder":
        return cls(
            shareholder_id=str(data["shareholder_id"]),
            name=str(data["name"]),
            ownership_pct=pct(data["ownership_pct"]),
            country_code=str(data["country_code"]),
        )


@dataclass
class EmployeeRecord:
    employee_id: str
    name: str
    nationality: str
    role: str
    department: str
    branch_id: str
    currency: str
    salary: Decimal
    is_blind: bool = False
    is_manager: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "employee_id": self.employee_id,
            "name": self.name,
            "nationality": self.nationality,
            "role": self.role,
            "department": self.department,
            "branch_id": self.branch_id,
            "currency": self.currency,
            "salary": dec_str(self.salary),
            "is_blind": self.is_blind,
            "is_manager": self.is_manager,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EmployeeRecord":
        return cls(
            employee_id=str(data["employee_id"]),
            name=str(data["name"]),
            nationality=str(data["nationality"]),
            role=str(data["role"]),
            department=str(data["department"]),
            branch_id=str(data["branch_id"]),
            currency=str(data["currency"]),
            salary=money(data["salary"]),
            is_blind=bool(data.get("is_blind", False)),
            is_manager=bool(data.get("is_manager", False)),
        )


@dataclass
class BranchOffice:
    branch_id: str
    country_code: str
    city: str
    currency: str
    is_hq: bool = False
    regional_manager_id: Optional[str] = None
    assets_local: Decimal = Decimal("0.00")
    revenue_local: Decimal = Decimal("0.00")
    expenses_local: Decimal = Decimal("0.00")
    active: bool = True
    closed_reason: Optional[str] = None

    def net_income_local(self) -> Decimal:
        return money(D(self.revenue_local) - D(self.expenses_local))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "country_code": self.country_code,
            "city": self.city,
            "currency": self.currency,
            "is_hq": self.is_hq,
            "regional_manager_id": self.regional_manager_id,
            "assets_local": dec_str(self.assets_local),
            "revenue_local": dec_str(self.revenue_local),
            "expenses_local": dec_str(self.expenses_local),
            "active": self.active,
            "closed_reason": self.closed_reason,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BranchOffice":
        return cls(
            branch_id=str(data["branch_id"]),
            country_code=str(data["country_code"]),
            city=str(data["city"]),
            currency=str(data["currency"]),
            is_hq=bool(data.get("is_hq", False)),
            regional_manager_id=data.get("regional_manager_id"),
            assets_local=money(data.get("assets_local", "0")),
            revenue_local=money(data.get("revenue_local", "0")),
            expenses_local=money(data.get("expenses_local", "0")),
            active=bool(data.get("active", True)),
            closed_reason=data.get("closed_reason"),
        )


@dataclass
class MultinationalCorp:
    corp_id: str
    name: str
    registration_country: str
    reporting_currency: str
    sector_id: str
    initial_capital: Decimal
    cash_balance: Decimal = Decimal("0.00")
    hq_branch_id: Optional[str] = None
    branches: Dict[str, BranchOffice] = field(default_factory=dict)
    shareholders: Dict[str, Shareholder] = field(default_factory=dict)
    employees: Dict[str, EmployeeRecord] = field(default_factory=dict)
    org_structure: Dict[str, List[str]] = field(
        default_factory=lambda: {
            "executive": ["CEO", "CFO", "COO"],
            "operations": ["Regional Operations", "Supply Chain"],
            "finance": ["Treasury", "Accounting", "FX Risk"],
            "hr": ["Global Talent", "Mobility"],
        }
    )
    merger_history: List[Dict[str, Any]] = field(default_factory=list)
    active: bool = True

    def __post_init__(self) -> None:
        get_sector(self.sector_id)
        self.initial_capital = money(self.initial_capital)
        if self.cash_balance == Decimal("0.00") and self.initial_capital > Decimal("0.00"):
            self.cash_balance = self.initial_capital
        else:
            self.cash_balance = money(self.cash_balance)

    def add_branch(
        self,
        branch_id: str,
        country_code: str,
        city: str,
        currency: str,
        is_hq: bool = False,
        initial_assets_local: Any = "0.00",
        regional_manager_id: Optional[str] = None,
    ) -> BranchOffice:
        if branch_id in self.branches:
            raise ValueError(f"Branch already exists: {branch_id}")
        branch = BranchOffice(
            branch_id=branch_id,
            country_code=country_code.upper(),
            city=city,
            currency=currency.upper(),
            is_hq=is_hq,
            regional_manager_id=regional_manager_id,
            assets_local=money(initial_assets_local),
        )
        self.branches[branch_id] = branch
        if is_hq or self.hq_branch_id is None:
            self.hq_branch_id = branch_id
        return branch

    def expand_to_market(
        self,
        branch_id: str,
        country_code: str,
        city: str,
        investment_reporting_ccy: Any,
        trade_adapter: Optional[TradeCustomsAdapter] = None,
        world_adapter: Optional[WorldCountriesAdapter] = None,
    ) -> BranchOffice:
        """Open a foreign branch using corporate cash converted to local currency."""
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        world = world_adapter or DefaultWorldCountriesAdapter()
        cost = money(investment_reporting_ccy)
        if cost <= Decimal("0.00"):
            raise ValueError("Expansion investment must be positive")
        if cost > self.cash_balance:
            raise ValueError("Insufficient cash balance for market expansion")

        local_ccy = world.get_country_currency(country_code)
        fx_rate = trade.get_fx_rate(self.reporting_currency, local_ccy)
        local_assets = money(cost * fx_rate)
        self.cash_balance = money(self.cash_balance - cost)
        return self.add_branch(
            branch_id=branch_id,
            country_code=country_code,
            city=city,
            currency=local_ccy,
            is_hq=False,
            initial_assets_local=local_assets,
        )

    def assign_shareholder(self, shareholder: Shareholder) -> None:
        total_other = sum(
            (s.ownership_pct for sid, s in self.shareholders.items() if sid != shareholder.shareholder_id),
            Decimal("0.0000"),
        )
        if total_other + pct(shareholder.ownership_pct) > Decimal("1.0000"):
            raise ValueError("Total shareholder ownership cannot exceed 100%")
        shareholder.ownership_pct = pct(shareholder.ownership_pct)
        self.shareholders[shareholder.shareholder_id] = shareholder

    def hire_employee(self, employee: EmployeeRecord) -> None:
        if employee.branch_id not in self.branches:
            raise KeyError(f"Unknown branch: {employee.branch_id}")
        employee.salary = money(employee.salary)
        self.employees[employee.employee_id] = employee
        if employee.is_manager:
            self.branches[employee.branch_id].regional_manager_id = employee.employee_id

    def record_branch_revenue(self, branch_id: str, amount_local: Any) -> None:
        branch = self.branches[branch_id]
        if not branch.active:
            raise ValueError(f"Cannot record revenue on closed branch: {branch_id}")
        amt = money(amount_local)
        if amt < Decimal("0.00"):
            raise ValueError("Revenue must be non-negative")
        branch.revenue_local = money(branch.revenue_local + amt)

    def record_branch_expense(self, branch_id: str, amount_local: Any) -> None:
        branch = self.branches[branch_id]
        if not branch.active:
            raise ValueError(f"Cannot record expense on closed branch: {branch_id}")
        amt = money(amount_local)
        if amt < Decimal("0.00"):
            raise ValueError("Expense must be non-negative")
        branch.expenses_local = money(branch.expenses_local + amt)

    def close_branch(
        self,
        branch_id: str,
        reason: str = "strategic_consolidation",
        trade_adapter: Optional[TradeCustomsAdapter] = None,
        salvage_ratio: Any = "0.75",
    ) -> Decimal:
        """Close a foreign branch and repatriate salvaged assets into reporting currency."""
        branch = self.branches[branch_id]
        if branch.is_hq:
            raise ValueError("Cannot close HQ branch directly")
        if not branch.active:
            return Decimal("0.00")
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        fx_rate = trade.get_fx_rate(branch.currency, self.reporting_currency)
        salvage_local = money(branch.assets_local * pct(salvage_ratio))
        salvage_rep = money(salvage_local * fx_rate)
        branch.active = False
        branch.closed_reason = reason
        branch.assets_local = Decimal("0.00")
        self.cash_balance = money(self.cash_balance + salvage_rep)
        return salvage_rep

    def merge_with(
        self,
        other: "MultinationalCorp",
        trade_adapter: Optional[TradeCustomsAdapter] = None,
    ) -> Dict[str, Any]:
        """Merge another multinational corporation into this one."""
        if not other.active or other.corp_id == self.corp_id:
            raise ValueError("Invalid merger target")
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        fx_rate = trade.get_fx_rate(other.reporting_currency, self.reporting_currency)
        cash_added = money(other.cash_balance * fx_rate)
        self.cash_balance = money(self.cash_balance + cash_added)
        moved_branches = 0
        for bid, branch in other.branches.items():
            new_bid = bid if bid not in self.branches else f"{other.corp_id}_{bid}"
            branch_copy = BranchOffice.from_dict(branch.to_dict())
            branch_copy.branch_id = new_bid
            branch_copy.is_hq = False
            self.branches[new_bid] = branch_copy
            moved_branches += 1
        moved_employees = 0
        for eid, emp in other.employees.items():
            new_eid = eid if eid not in self.employees else f"{other.corp_id}_{eid}"
            emp_copy = EmployeeRecord.from_dict(emp.to_dict())
            emp_copy.employee_id = new_eid
            if emp_copy.branch_id not in self.branches:
                emp_copy.branch_id = f"{other.corp_id}_{emp_copy.branch_id}"
            self.employees[new_eid] = emp_copy
            moved_employees += 1
        other.active = False
        other.cash_balance = Decimal("0.00")
        record = {
            "type": "merger",
            "target_corp_id": other.corp_id,
            "target_name": other.name,
            "cash_absorbed": dec_str(cash_added),
            "branches_absorbed": moved_branches,
            "employees_absorbed": moved_employees,
        }
        self.merger_history.append(record)
        return record

    def acquire_or_sell_branch(
        self,
        buyer: "MultinationalCorp",
        branch_id: str,
        sale_price_seller_ccy: Any,
        trade_adapter: Optional[TradeCustomsAdapter] = None,
    ) -> Dict[str, Any]:
        """Sell an active non-HQ branch from this corp to a buyer corp."""
        if branch_id not in self.branches:
            raise KeyError(f"Branch not found: {branch_id}")
        branch = self.branches[branch_id]
        if branch.is_hq or not branch.active:
            raise ValueError("Only active non-HQ branches can be sold")
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        price_seller = money(sale_price_seller_ccy)
        fx_b_to_s = trade.get_fx_rate(buyer.reporting_currency, self.reporting_currency)
        price_buyer = money(price_seller / fx_b_to_s)
        if buyer.cash_balance < price_buyer:
            raise ValueError("Buyer has insufficient cash for branch acquisition")
        buyer.cash_balance = money(buyer.cash_balance - price_buyer)
        self.cash_balance = money(self.cash_balance + price_seller)
        moved = self.branches.pop(branch_id)
        new_bid = branch_id if branch_id not in buyer.branches else f"{self.corp_id}_{branch_id}"
        moved.branch_id = new_bid
        moved.is_hq = False
        buyer.branches[new_bid] = moved
        event = {
            "type": "branch_sale",
            "seller_corp_id": self.corp_id,
            "buyer_corp_id": buyer.corp_id,
            "branch_id": new_bid,
            "price_seller_ccy": dec_str(price_seller),
            "price_buyer_ccy": dec_str(price_buyer),
        }
        self.merger_history.append(event)
        buyer.merger_history.append(event)
        return event

    def consolidated_financial_report(
        self,
        trade_adapter: Optional[TradeCustomsAdapter] = None,
        world_adapter: Optional[WorldCountriesAdapter] = None,
    ) -> Dict[str, Any]:
        """Produce a multi-currency consolidated P&L and balance-sheet summary."""
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        world = world_adapter or DefaultWorldCountriesAdapter()
        total_revenue = Decimal("0.00")
        total_expenses = Decimal("0.00")
        total_assets = Decimal("0.00")
        total_tax = Decimal("0.00")
        per_country: Dict[str, Dict[str, str]] = {}

        for branch in self.branches.values():
            fx = trade.get_fx_rate(branch.currency, self.reporting_currency)
            rev_rep = money(branch.revenue_local * fx)
            exp_rep = money(branch.expenses_local * fx)
            assets_rep = money(branch.assets_local * fx)
            ebt_rep = money(rev_rep - exp_rep)
            tax_rate = world.get_corporate_tax_rate(branch.country_code)
            tax_rep = money(ebt_rep * tax_rate) if ebt_rep > Decimal("0.00") else Decimal("0.00")

            total_revenue = money(total_revenue + rev_rep)
            total_expenses = money(total_expenses + exp_rep)
            total_assets = money(total_assets + assets_rep)
            total_tax = money(total_tax + tax_rep)

            cc = branch.country_code
            prev = per_country.get(cc)
            if prev is None:
                per_country[cc] = {
                    "revenue": dec_str(rev_rep),
                    "expenses": dec_str(exp_rep),
                    "assets": dec_str(assets_rep),
                    "tax": dec_str(tax_rep),
                    "net_income": dec_str(money(ebt_rep - tax_rep)),
                }
            else:
                per_country[cc] = {
                    "revenue": dec_str(money(D(prev["revenue"]) + rev_rep)),
                    "expenses": dec_str(money(D(prev["expenses"]) + exp_rep)),
                    "assets": dec_str(money(D(prev["assets"]) + assets_rep)),
                    "tax": dec_str(money(D(prev["tax"]) + tax_rep)),
                    "net_income": dec_str(money(D(prev["net_income"]) + (ebt_rep - tax_rep))),
                }

        ebt_total = money(total_revenue - total_expenses)
        net_income = money(ebt_total - total_tax)
        return {
            "corp_id": self.corp_id,
            "name": self.name,
            "registration_country": self.registration_country,
            "reporting_currency": self.reporting_currency,
            "sector_id": self.sector_id,
            "active_branches": sum(1 for b in self.branches.values() if b.active),
            "closed_branches": sum(1 for b in self.branches.values() if not b.active),
            "employee_count": len(self.employees),
            "cash_balance": dec_str(self.cash_balance),
            "foreign_assets": dec_str(total_assets),
            "total_revenue": dec_str(total_revenue),
            "total_expenses": dec_str(total_expenses),
            "ebt": dec_str(ebt_total),
            "estimated_tax": dec_str(total_tax),
            "net_income": dec_str(net_income),
            "per_country": per_country,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "corp_id": self.corp_id,
            "name": self.name,
            "registration_country": self.registration_country,
            "reporting_currency": self.reporting_currency,
            "sector_id": self.sector_id,
            "initial_capital": dec_str(self.initial_capital),
            "cash_balance": dec_str(self.cash_balance),
            "hq_branch_id": self.hq_branch_id,
            "branches": {k: v.to_dict() for k, v in self.branches.items()},
            "shareholders": {k: v.to_dict() for k, v in self.shareholders.items()},
            "employees": {k: v.to_dict() for k, v in self.employees.items()},
            "org_structure": self.org_structure,
            "merger_history": self.merger_history,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MultinationalCorp":
        corp = cls(
            corp_id=str(data["corp_id"]),
            name=str(data["name"]),
            registration_country=str(data["registration_country"]),
            reporting_currency=str(data["reporting_currency"]),
            sector_id=str(data["sector_id"]),
            initial_capital=money(data["initial_capital"]),
            cash_balance=money(data.get("cash_balance", data["initial_capital"])),
            hq_branch_id=data.get("hq_branch_id"),
            org_structure={k: list(v) for k, v in data.get("org_structure", {}).items()},
            merger_history=list(data.get("merger_history", [])),
            active=bool(data.get("active", True)),
        )
        for bid, bdata in data.get("branches", {}).items():
            corp.branches[bid] = BranchOffice.from_dict(bdata)
        for sid, sdata in data.get("shareholders", {}).items():
            corp.shareholders[sid] = Shareholder.from_dict(sdata)
        for eid, edata in data.get("employees", {}).items():
            corp.employees[eid] = EmployeeRecord.from_dict(edata)
        return corp


@dataclass
class MNCRegistry:
    """Registry managing all multinational corporations in the simulation."""

    corporations: Dict[str, MultinationalCorp] = field(default_factory=dict)

    def register(self, corp: MultinationalCorp) -> None:
        if corp.corp_id in self.corporations:
            raise ValueError(f"Corporation already registered: {corp.corp_id}")
        self.corporations[corp.corp_id] = corp

    def get(self, corp_id: str) -> MultinationalCorp:
        return self.corporations[corp_id]

    def to_dict(self) -> Dict[str, Any]:
        return {cid: c.to_dict() for cid, c in self.corporations.items()}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MNCRegistry":
        reg = cls()
        for cid, cdata in data.items():
            reg.corporations[cid] = MultinationalCorp.from_dict(cdata)
        return reg
