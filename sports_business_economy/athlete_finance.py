"""Section F: Athlete Finances — contracts, salaries, bonuses, prizes, endorsements, merch, expenses."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping
import uuid

from .adapters import SportsAthleteDevAdapter, SportsLeaguesProAdapter
from .ledger import AccountingLedger, ZERO, money


@dataclass
class AthleteProfile:
    """In-world pro athlete financial profile. Sighted by default (is_blind=False)."""

    athlete_id: str
    name: str
    sport: str
    club_id: str = ""
    schedule_id: str = ""
    is_blind: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "athlete_id": self.athlete_id,
            "name": self.name,
            "sport": self.sport,
            "club_id": self.club_id,
            "schedule_id": self.schedule_id,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AthleteProfile:
        return cls(
            athlete_id=str(data["athlete_id"]),
            name=str(data["name"]),
            sport=str(data["sport"]),
            club_id=str(data.get("club_id", "")),
            schedule_id=str(data.get("schedule_id", "")),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class ProContract:
    contract_id: str
    athlete_id: str
    club_id: str
    annual_fixed_salary: Decimal
    performance_bonus_cap: Decimal
    duration_years: int
    active: bool = True

    def __post_init__(self) -> None:
        self.annual_fixed_salary = money(self.annual_fixed_salary)
        self.performance_bonus_cap = money(self.performance_bonus_cap)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "athlete_id": self.athlete_id,
            "club_id": self.club_id,
            "annual_fixed_salary": str(self.annual_fixed_salary),
            "performance_bonus_cap": str(self.performance_bonus_cap),
            "duration_years": self.duration_years,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProContract:
        return cls(
            contract_id=str(data["contract_id"]),
            athlete_id=str(data["athlete_id"]),
            club_id=str(data["club_id"]),
            annual_fixed_salary=money(data["annual_fixed_salary"]),
            performance_bonus_cap=money(data["performance_bonus_cap"]),
            duration_years=int(data["duration_years"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class AthleteFinancialStatement:
    athlete_id: str
    athlete_name: str
    revenues: dict[str, Decimal]
    expenses: dict[str, Decimal]
    total_income: Decimal
    total_expenses: Decimal
    net_savings: Decimal
    cash_balance: Decimal
    schedule_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "athlete_id": self.athlete_id,
            "athlete_name": self.athlete_name,
            "revenues": {k: str(v) for k, v in self.revenues.items()},
            "expenses": {k: str(v) for k, v in self.expenses.items()},
            "total_income": str(self.total_income),
            "total_expenses": str(self.total_expenses),
            "net_savings": str(self.net_savings),
            "cash_balance": str(self.cash_balance),
            "schedule_id": self.schedule_id,
        }


class AthleteFinanceEngine:
    """Manages pro athlete contracts, earnings, endorsements, merch, expenses, and schedules."""

    def __init__(
        self,
        ledger: AccountingLedger,
        athlete_dev_adapter: SportsAthleteDevAdapter | None = None,
        leagues_adapter: SportsLeaguesProAdapter | None = None,
    ) -> None:
        self.ledger = ledger
        self.athlete_dev_adapter = athlete_dev_adapter
        self.leagues_adapter = leagues_adapter
        self.athletes: dict[str, AthleteProfile] = {}
        self.contracts: dict[str, ProContract] = {}

    def register_athlete(
        self,
        *,
        name: str,
        sport: str,
        is_blind: bool = False,
        schedule_id: str = "",
        athlete_id: str | None = None,
    ) -> AthleteProfile:
        aid = athlete_id or f"ATH-{uuid.uuid4().hex[:8].upper()}"
        profile = AthleteProfile(
            athlete_id=aid,
            name=name,
            sport=sport,
            schedule_id=schedule_id,
            is_blind=is_blind,
        )
        self.athletes[aid] = profile
        if schedule_id and self.athlete_dev_adapter:
            self.athlete_dev_adapter.link_athlete_schedule(aid, schedule_id)
        return profile

    def link_schedule(self, athlete_id: str, schedule_id: str) -> dict[str, Any]:
        athlete = self.athletes[athlete_id]
        athlete.schedule_id = schedule_id
        if self.athlete_dev_adapter:
            return self.athlete_dev_adapter.link_athlete_schedule(athlete_id, schedule_id)
        return {"athlete_id": athlete_id, "schedule_id": schedule_id, "status": "linked"}

    def sign_pro_contract(
        self,
        *,
        athlete_id: str,
        club_id: str,
        annual_fixed_salary: Any,
        performance_bonus_cap: Any = "25000.00",
        duration_years: int = 2,
    ) -> ProContract:
        athlete = self.athletes[athlete_id]
        athlete.club_id = club_id
        cid = f"PRC-{uuid.uuid4().hex[:8].upper()}"
        contract = ProContract(
            contract_id=cid,
            athlete_id=athlete_id,
            club_id=club_id,
            annual_fixed_salary=money(annual_fixed_salary),
            performance_bonus_cap=money(performance_bonus_cap),
            duration_years=duration_years,
        )
        self.contracts[cid] = contract
        return contract

    def pay_salary(self, contract_id: str, amount: Any | None = None) -> Decimal:
        contract = self.contracts[contract_id]
        amt = money(amount) if amount is not None else contract.annual_fixed_salary
        self.ledger.record_cash_revenue(
            entity_id=contract.athlete_id,
            revenue_account="fixed_salary_income",
            amount=amt,
            description=f"Pro salary under contract {contract_id}",
            reference_id=contract_id,
            category="athlete_salary",
        )
        self.ledger.record_cash_expense(
            entity_id=contract.club_id,
            expense_account="player_salaries_expense",
            amount=amt,
            description=f"Salary paid to {self.athletes[contract.athlete_id].name}",
            reference_id=contract_id,
            category="payroll",
        )
        return amt

    def record_performance_bonus(self, contract_id: str, amount: Any, reason: str = "Performance milestone") -> Decimal:
        contract = self.contracts[contract_id]
        amt = money(amount)
        if amt > contract.performance_bonus_cap:
            raise ValueError(
                f"Bonus {amt} exceeds contract cap {contract.performance_bonus_cap}"
            )
        self.ledger.record_cash_revenue(
            entity_id=contract.athlete_id,
            revenue_account="performance_bonus_income",
            amount=amt,
            description=reason,
            reference_id=contract_id,
            category="athlete_bonus",
        )
        self.ledger.record_cash_expense(
            entity_id=contract.club_id,
            expense_account="player_bonus_expense",
            amount=amt,
            description=f"Bonus paid: {reason}",
            reference_id=contract_id,
            category="payroll_bonus",
        )
        return amt

    def record_competition_prize(self, athlete_id: str, competition_id: str, amount: Any) -> Decimal:
        amt = money(amount)
        if self.leagues_adapter:
            self.leagues_adapter.record_competition_prize(athlete_id, competition_id, amt)
        self.ledger.record_cash_revenue(
            entity_id=athlete_id,
            revenue_account="competition_prize_income",
            amount=amt,
            description=f"Competition prize ({competition_id})",
            reference_id=competition_id,
            category="prize",
        )
        return amt

    def record_endorsement_income(self, athlete_id: str, amount: Any, sponsor_name: str) -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=athlete_id,
            revenue_account="endorsement_revenue",
            amount=amt,
            description=f"Endorsement deal with {sponsor_name}",
            category="endorsement",
        )
        return amt

    def record_signature_merch_sales(self, athlete_id: str, amount: Any, line_name: str) -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_revenue(
            entity_id=athlete_id,
            revenue_account="signature_merch_income",
            amount=amt,
            description=f"Signature merch royalty: {line_name}",
            category="signature_merch",
        )
        return amt

    def record_personal_coach_expense(self, athlete_id: str, amount: Any, coach_name: str = "Personal Coach") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=athlete_id,
            expense_account="personal_coach_expense",
            amount=amt,
            description=f"Personal coaching fee ({coach_name})",
            category="athlete_coaching",
        )
        return amt

    def record_gear_expense(self, athlete_id: str, amount: Any, description: str = "Training & match gear") -> Decimal:
        amt = money(amount)
        self.ledger.record_cash_expense(
            entity_id=athlete_id,
            expense_account="athlete_gear_expense",
            amount=amt,
            description=description,
            category="athlete_gear",
        )
        return amt

    def generate_financial_statement(self, athlete_id: str) -> AthleteFinancialStatement:
        athlete = self.athletes[athlete_id]
        pnl = self.ledger.profit_and_loss(athlete_id)
        cash = self.ledger.account_balance(athlete_id, "cash")
        return AthleteFinancialStatement(
            athlete_id=athlete_id,
            athlete_name=athlete.name,
            revenues=pnl["revenues"],
            expenses=pnl["expenses"],
            total_income=pnl["total_revenue"],
            total_expenses=pnl["total_expense"],
            net_savings=pnl["net_income"],
            cash_balance=cash,
            schedule_id=athlete.schedule_id,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "athletes": {k: v.to_dict() for k, v in self.athletes.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.athletes = {k: AthleteProfile.from_dict(v) for k, v in data.get("athletes", {}).items()}
        self.contracts = {k: ProContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
