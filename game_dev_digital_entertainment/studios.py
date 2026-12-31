"""Section A: Game Development Studios.

Covers studio entity, company name, studio director, initial capital (Decimal),
office, 6 specialist teams (programming, game design, art, audio, QA testing,
project management), hiring, employee salaries (Decimal), studio history,
branch offices, and P&L tracking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .core import Character, D, d_from_str, d_to_str

SPECIALIST_TEAMS: Tuple[str, ...] = (
    "programming",
    "game_design",
    "art",
    "audio",
    "qa_testing",
    "project_management",
)

TEAM_LABELS: Dict[str, Dict[str, str]] = {
    "programming": {"en": "Programming", "fa": "برنامه‌نویسی"},
    "game_design": {"en": "Game Design", "fa": "طراحی بازی"},
    "art": {"en": "Art", "fa": "هنر و تصویرسازی"},
    "audio": {"en": "Audio", "fa": "صدا و موسیقی"},
    "qa_testing": {"en": "QA Testing", "fa": "آزمون و تضمین کیفیت"},
    "project_management": {"en": "Project Management", "fa": "مدیریت پروژه"},
}


@dataclass
class Employee(Character):
    """Studio employee (sighted by default: is_blind=False)."""

    role_id: str = "game_programmer"
    team: str = "programming"
    monthly_salary: Decimal = field(default_factory=lambda: D("4000.00"))
    skill: int = 50  # 1..100
    level: int = 1
    branch_id: str = "hq"

    def __post_init__(self) -> None:
        if self.team not in SPECIALIST_TEAMS:
            raise ValueError(f"Unknown specialist team: {self.team!r}")
        self.monthly_salary = D(self.monthly_salary)

    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update(
            {
                "role_id": self.role_id,
                "team": self.team,
                "monthly_salary": d_to_str(self.monthly_salary),
                "skill": self.skill,
                "level": self.level,
                "branch_id": self.branch_id,
            }
        )
        return base

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Employee":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            accessibility_notes=data.get("accessibility_notes", ""),
            role_id=data["role_id"],
            team=data["team"],
            monthly_salary=d_from_str(data["monthly_salary"]),
            skill=int(data["skill"]),
            level=int(data.get("level", 1)),
            branch_id=data.get("branch_id", "hq"),
        )


@dataclass
class BranchOffice:
    """Studio office or regional branch office."""

    branch_id: str
    name: str
    city: str
    monthly_rent: Decimal
    capacity: int = 20
    is_headquarters: bool = False

    def __post_init__(self) -> None:
        self.monthly_rent = D(self.monthly_rent)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "name": self.name,
            "city": self.city,
            "monthly_rent": d_to_str(self.monthly_rent),
            "capacity": self.capacity,
            "is_headquarters": self.is_headquarters,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BranchOffice":
        return cls(
            branch_id=data["branch_id"],
            name=data["name"],
            city=data["city"],
            monthly_rent=d_from_str(data["monthly_rent"]),
            capacity=int(data.get("capacity", 20)),
            is_headquarters=bool(data.get("is_headquarters", False)),
        )


@dataclass
class LedgerEntry:
    """Single Decimal revenue/expense record for studio history and P&L."""

    entry_id: str
    category: str
    amount: Decimal  # positive = revenue, negative = expense
    description: str
    period: str = "Y1-M1"

    def __post_init__(self) -> None:
        self.amount = D(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "category": self.category,
            "amount": d_to_str(self.amount),
            "description": self.description,
            "period": self.period,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=data["entry_id"],
            category=data["category"],
            amount=d_from_str(data["amount"]),
            description=data["description"],
            period=data.get("period", "Y1-M1"),
        )


@dataclass
class GameStudio:
    """Game development studio with 6 specialist teams, branches, and Decimal P&L."""

    studio_id: str
    company_name: str
    director_name: str
    initial_capital: Decimal
    capital: Decimal = field(init=False)
    office: BranchOffice = field(
        default_factory=lambda: BranchOffice(
            branch_id="hq",
            name="Main Studio Loft",
            city="Tehran Design District",
            monthly_rent=D("5000.00"),
            capacity=30,
            is_headquarters=True,
        )
    )
    branches: List[BranchOffice] = field(default_factory=list)
    employees: Dict[str, Employee] = field(default_factory=dict)
    teams: Dict[str, List[str]] = field(
        default_factory=lambda: {name: [] for name in SPECIALIST_TEAMS}
    )
    history: List[str] = field(default_factory=list)
    ledger: List[LedgerEntry] = field(default_factory=list)
    _ledger_seq: int = 0

    def __post_init__(self) -> None:
        self.initial_capital = D(self.initial_capital)
        self.capital = D(self.initial_capital)
        for team_name in SPECIALIST_TEAMS:
            self.teams.setdefault(team_name, [])
        if not self.branches:
            self.branches.append(self.office)
        if not self.history:
            self.history.append(
                f"Studio '{self.company_name}' founded by {self.director_name} "
                f"with capital {d_to_str(self.initial_capital)}."
            )

    def _record_ledger(
        self,
        category: str,
        amount: Decimal,
        description: str,
        period: str = "Y1-M1",
    ) -> LedgerEntry:
        self._ledger_seq += 1
        entry = LedgerEntry(
            entry_id=f"led_{self._ledger_seq:04d}",
            category=category,
            amount=D(amount),
            description=description,
            period=period,
        )
        self.ledger.append(entry)
        self.capital = D(self.capital + entry.amount)
        return entry

    def record_revenue(
        self,
        category: str,
        amount: Decimal,
        description: str,
        period: str = "Y1-M1",
    ) -> LedgerEntry:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Revenue amount must be non-negative.")
        entry = self._record_ledger(category, amt, description, period)
        self.history.append(f"[{period}] Revenue ({category}): +{d_to_str(amt)} — {description}")
        return entry

    def record_expense(
        self,
        category: str,
        amount: Decimal,
        description: str,
        period: str = "Y1-M1",
    ) -> LedgerEntry:
        amt = D(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Expense amount must be non-negative.")
        entry = self._record_ledger(category, -amt, description, period)
        self.history.append(f"[{period}] Expense ({category}): -{d_to_str(amt)} — {description}")
        return entry

    def hire(self, employee: Employee) -> Employee:
        if employee.character_id in self.employees:
            raise ValueError(f"Employee {employee.character_id!r} already employed.")
        valid_branch_ids = {b.branch_id for b in self.branches}
        if employee.branch_id not in valid_branch_ids:
            raise ValueError(f"Branch {employee.branch_id!r} does not exist.")
        self.employees[employee.character_id] = employee
        self.teams[employee.team].append(employee.character_id)
        self.history.append(
            f"Hired {employee.name} ({employee.role_id}) into {employee.team} "
            f"at salary {d_to_str(employee.monthly_salary)}/mo."
        )
        return employee

    def open_branch(self, branch: BranchOffice, setup_cost: Decimal = Decimal("0.00"), period: str = "Y1-M1") -> BranchOffice:
        if any(b.branch_id == branch.branch_id for b in self.branches):
            raise ValueError(f"Branch {branch.branch_id!r} already exists.")
        self.branches.append(branch)
        cost = D(setup_cost)
        if cost > Decimal("0.00"):
            self.record_expense("branch_setup", cost, f"Opened branch {branch.name} in {branch.city}", period)
        self.history.append(f"Opened branch office '{branch.name}' in {branch.city}.")
        return branch

    def monthly_payroll(self) -> Decimal:
        total = Decimal("0.00")
        for emp in self.employees.values():
            total += emp.monthly_salary
        return D(total)

    def monthly_rent(self) -> Decimal:
        total = Decimal("0.00")
        for br in self.branches:
            total += br.monthly_rent
        return D(total)

    def run_monthly_payroll(self, period: str = "Y1-M1") -> Decimal:
        payroll = self.monthly_payroll()
        rent = self.monthly_rent()
        if payroll > Decimal("0.00"):
            self.record_expense("payroll", payroll, f"Monthly payroll ({len(self.employees)} staff)", period)
        if rent > Decimal("0.00"):
            self.record_expense("rent", rent, f"Office rent ({len(self.branches)} offices)", period)
        return D(payroll + rent)

    def team_average_skill(self, team_name: str) -> int:
        ids = self.teams.get(team_name, [])
        if not ids:
            return 0
        return sum(self.employees[eid].skill for eid in ids) // len(ids)

    def profit_and_loss(self) -> Dict[str, Decimal]:
        revenue = Decimal("0.00")
        expenses = Decimal("0.00")
        for entry in self.ledger:
            if entry.amount >= Decimal("0.00"):
                revenue += entry.amount
            else:
                expenses += abs(entry.amount)
        net = D(revenue - expenses)
        return {
            "total_revenue": D(revenue),
            "total_expenses": D(expenses),
            "net_profit": net,
            "ending_capital": D(self.capital),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "studio_id": self.studio_id,
            "company_name": self.company_name,
            "director_name": self.director_name,
            "initial_capital": d_to_str(self.initial_capital),
            "capital": d_to_str(self.capital),
            "office": self.office.to_dict(),
            "branches": [b.to_dict() for b in self.branches],
            "employees": {eid: e.to_dict() for eid, e in self.employees.items()},
            "teams": {k: list(v) for k, v in self.teams.items()},
            "history": list(self.history),
            "ledger": [entry.to_dict() for entry in self.ledger],
            "ledger_seq": self._ledger_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameStudio":
        office = BranchOffice.from_dict(data["office"])
        studio = cls(
            studio_id=data["studio_id"],
            company_name=data["company_name"],
            director_name=data["director_name"],
            initial_capital=d_from_str(data["initial_capital"]),
            office=office,
            branches=[BranchOffice.from_dict(b) for b in data.get("branches", [])],
            employees={eid: Employee.from_dict(e) for eid, e in data.get("employees", {}).items()},
            teams={k: list(v) for k, v in data.get("teams", {}).items()},
            history=list(data.get("history", [])),
            ledger=[LedgerEntry.from_dict(entry) for entry in data.get("ledger", [])],
        )
        studio.capital = d_from_str(data["capital"])
        studio._ledger_seq = int(data.get("ledger_seq", len(studio.ledger)))
        return studio
