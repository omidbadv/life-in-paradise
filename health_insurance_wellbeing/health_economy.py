"""Section E: Health Economics, Decimal Ledger Integration, Subsidies & Equity Index."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .models import ZERO, clamp_score, decimal_to_str, to_decimal


@dataclass
class LedgerTransaction:
    """Single Decimal transaction in the integrated banking/household ledger."""

    tx_id: str
    account_id: str
    tx_type: str  # "deposit" or "withdraw"
    amount: Decimal
    category: str
    description: str
    day: int
    balance_after: Decimal

    def __post_init__(self) -> None:
        self.amount = to_decimal(self.amount)
        self.balance_after = to_decimal(self.balance_after)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "account_id": self.account_id,
            "tx_type": self.tx_type,
            "amount": decimal_to_str(self.amount),
            "category": self.category,
            "description": self.description,
            "day": self.day,
            "balance_after": decimal_to_str(self.balance_after),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LedgerTransaction":
        return cls(
            tx_id=str(data["tx_id"]),
            account_id=str(data["account_id"]),
            tx_type=str(data["tx_type"]),
            amount=to_decimal(data["amount"]),
            category=str(data["category"]),
            description=str(data["description"]),
            day=int(data["day"]),
            balance_after=to_decimal(data["balance_after"]),
        )


class BankingLedgerAdapter:
    """Decimal-safe banking ledger adapter (deposit / withdraw / balance_of)."""

    def __init__(self) -> None:
        self.balances: Dict[str, Decimal] = {}
        self.transactions: List[LedgerTransaction] = []
        self._tx_seq = 0

    def ensure_account(self, account_id: str, opening_balance: Decimal = ZERO) -> Decimal:
        if account_id not in self.balances:
            self.balances[account_id] = to_decimal(opening_balance)
        return self.balances[account_id]

    def balance_of(self, account_id: str) -> Decimal:
        return to_decimal(self.balances.get(account_id, ZERO))

    def deposit(
        self,
        account_id: str,
        amount: Decimal,
        category: str,
        description: str,
        day: int = 1,
    ) -> LedgerTransaction:
        amt = to_decimal(amount)
        if amt <= ZERO:
            raise ValueError("Deposit amount must be positive")
        current = self.balance_of(account_id)
        updated = to_decimal(current + amt)
        self.balances[account_id] = updated
        self._tx_seq += 1
        tx = LedgerTransaction(
            tx_id=f"tx-{self._tx_seq:04d}",
            account_id=account_id,
            tx_type="deposit",
            amount=amt,
            category=category,
            description=description,
            day=day,
            balance_after=updated,
        )
        self.transactions.append(tx)
        return tx

    def withdraw(
        self,
        account_id: str,
        amount: Decimal,
        category: str,
        description: str,
        day: int = 1,
        allow_overdraft: bool = False,
    ) -> LedgerTransaction:
        amt = to_decimal(amount)
        if amt <= ZERO:
            raise ValueError("Withdrawal amount must be positive")
        current = self.balance_of(account_id)
        if not allow_overdraft and current < amt:
            raise ValueError(f"Insufficient balance in '{account_id}': {current} < {amt}")
        updated = to_decimal(current - amt)
        self.balances[account_id] = updated
        self._tx_seq += 1
        tx = LedgerTransaction(
            tx_id=f"tx-{self._tx_seq:04d}",
            account_id=account_id,
            tx_type="withdraw",
            amount=amt,
            category=category,
            description=description,
            day=day,
            balance_after=updated,
        )
        self.transactions.append(tx)
        return tx

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tx_seq": self._tx_seq,
            "balances": {k: decimal_to_str(v) for k, v in self.balances.items()},
            "transactions": [t.to_dict() for t in self.transactions],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BankingLedgerAdapter":
        b = cls()
        b._tx_seq = int(data.get("tx_seq", 0))
        b.balances = {k: to_decimal(v) for k, v in data.get("balances", {}).items()}
        b.transactions = [LedgerTransaction.from_dict(t) for t in data.get("transactions", [])]
        return b


@dataclass
class HouseholdHealthBudget:
    """Tracks household health budget and recurring health expenses."""

    household_id: str
    monthly_budget: Decimal
    recurring_premium_expense: Decimal = ZERO
    spent_to_date: Decimal = ZERO
    reimbursed_to_date: Decimal = ZERO

    def __post_init__(self) -> None:
        self.monthly_budget = to_decimal(self.monthly_budget)
        self.recurring_premium_expense = to_decimal(self.recurring_premium_expense)
        self.spent_to_date = to_decimal(self.spent_to_date)
        self.reimbursed_to_date = to_decimal(self.reimbursed_to_date)

    @property
    def net_expenditure(self) -> Decimal:
        return to_decimal(self.spent_to_date - self.reimbursed_to_date)

    @property
    def remaining_budget(self) -> Decimal:
        return to_decimal(self.monthly_budget - self.net_expenditure)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "household_id": self.household_id,
            "monthly_budget": decimal_to_str(self.monthly_budget),
            "recurring_premium_expense": decimal_to_str(self.recurring_premium_expense),
            "spent_to_date": decimal_to_str(self.spent_to_date),
            "reimbursed_to_date": decimal_to_str(self.reimbursed_to_date),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HouseholdHealthBudget":
        return cls(
            household_id=str(data["household_id"]),
            monthly_budget=to_decimal(data["monthly_budget"]),
            recurring_premium_expense=to_decimal(data.get("recurring_premium_expense", ZERO)),
            spent_to_date=to_decimal(data.get("spent_to_date", ZERO)),
            reimbursed_to_date=to_decimal(data.get("reimbursed_to_date", ZERO)),
        )


@dataclass
class RegionalAccessMetric:
    """Regional economic access disparity and service availability snapshot."""

    district_id: str
    median_income: Decimal
    avg_visit_distance_km: Decimal
    facility_count: int
    subsidy_rate: Decimal  # 0.00 to 0.80

    def __post_init__(self) -> None:
        self.median_income = to_decimal(self.median_income)
        self.avg_visit_distance_km = to_decimal(self.avg_visit_distance_km)
        self.subsidy_rate = to_decimal(self.subsidy_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "district_id": self.district_id,
            "median_income": decimal_to_str(self.median_income),
            "avg_visit_distance_km": decimal_to_str(self.avg_visit_distance_km),
            "facility_count": self.facility_count,
            "subsidy_rate": decimal_to_str(self.subsidy_rate),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RegionalAccessMetric":
        return cls(
            district_id=str(data["district_id"]),
            median_income=to_decimal(data["median_income"]),
            avg_visit_distance_km=to_decimal(data["avg_visit_distance_km"]),
            facility_count=int(data["facility_count"]),
            subsidy_rate=to_decimal(data.get("subsidy_rate", ZERO)),
        )


class HealthEconomy:
    """Manages service pricing (economy-level only), budgets, subsidies, equity, and ledger."""

    def __init__(self, ledger: Optional[BankingLedgerAdapter] = None) -> None:
        self.ledger = ledger or BankingLedgerAdapter()
        self.service_prices: Dict[str, Decimal] = {
            "general_visit": Decimal("120.00"),
            "diagnostic": Decimal("90.00"),
            "inpatient": Decimal("650.00"),
            "medicine": Decimal("45.00"),  # Economy-level fictional item cost only
            "preventive_checkup": Decimal("60.00"),
            "sports_service": Decimal("85.00"),
            "occupational_service": Decimal("80.00"),
            "elder_health_service": Decimal("70.00"),
            "child_health_service": Decimal("55.00"),
        }
        self.households: Dict[str, HouseholdHealthBudget] = {}
        self.districts: Dict[str, RegionalAccessMetric] = {
            "central": RegionalAccessMetric(
                district_id="central",
                median_income=Decimal("2400.00"),
                avg_visit_distance_km=Decimal("1.80"),
                facility_count=5,
                subsidy_rate=Decimal("0.05"),
            ),
            "harbor": RegionalAccessMetric(
                district_id="harbor",
                median_income=Decimal("1650.00"),
                avg_visit_distance_km=Decimal("4.20"),
                facility_count=2,
                subsidy_rate=Decimal("0.20"),
            ),
            "east_hills": RegionalAccessMetric(
                district_id="east_hills",
                median_income=Decimal("1200.00"),
                avg_visit_distance_km=Decimal("6.80"),
                facility_count=1,
                subsidy_rate=Decimal("0.35"),
            ),
        }

    def price_for(self, service_type: str, district_id: Optional[str] = None, apply_subsidy: bool = False) -> Decimal:
        base = to_decimal(self.service_prices.get(service_type, Decimal("100.00")))
        if apply_subsidy and district_id and district_id in self.districts:
            rate = self.districts[district_id].subsidy_rate
            return to_decimal(base * (Decimal("1.00") - rate))
        return base

    def register_household(self, household_id: str, monthly_budget: Decimal, opening_bank_balance: Decimal) -> HouseholdHealthBudget:
        hh = HouseholdHealthBudget(household_id=household_id, monthly_budget=to_decimal(monthly_budget))
        self.households[household_id] = hh
        self.ledger.ensure_account(household_id, opening_balance=to_decimal(opening_bank_balance))
        return hh

    def settle_service_payment(
        self,
        household_id: str,
        service_type: str,
        amount: Decimal,
        day: int,
        insurer_account_id: str = "insurer_pool",
        insurer_share: Decimal = ZERO,
    ) -> Dict[str, Decimal]:
        """Settle billed health service: withdraw patient share and record insurer share."""
        billed = to_decimal(amount)
        ins_share = min(billed, to_decimal(insurer_share))
        patient_share = to_decimal(billed - ins_share)

        self.ledger.ensure_account(household_id)
        self.ledger.ensure_account(insurer_account_id, opening_balance=Decimal("100000.00"))

        if patient_share > ZERO:
            self.ledger.withdraw(
                account_id=household_id,
                amount=patient_share,
                category="health_patient_share",
                description=f"Patient share for {service_type}",
                day=day,
            )
        if ins_share > ZERO:
            self.ledger.withdraw(
                account_id=insurer_account_id,
                amount=ins_share,
                category="insurance_payout",
                description=f"Insurer share for {service_type}",
                day=day,
            )

        if household_id in self.households:
            self.households[household_id].spent_to_date = to_decimal(
                self.households[household_id].spent_to_date + patient_share
            )

        return {
            "billed": billed,
            "insurer_share": ins_share,
            "patient_share": patient_share,
        }

    def pay_premium(self, household_id: str, amount: Decimal, day: int, insurer_account_id: str = "insurer_pool") -> LedgerTransaction:
        amt = to_decimal(amount)
        self.ledger.ensure_account(household_id)
        self.ledger.ensure_account(insurer_account_id, opening_balance=Decimal("100000.00"))
        tx = self.ledger.withdraw(
            account_id=household_id,
            amount=amt,
            category="insurance_premium",
            description="Monthly insurance premium",
            day=day,
        )
        self.ledger.deposit(
            account_id=insurer_account_id,
            amount=amt,
            category="insurance_premium_income",
            description=f"Premium received from {household_id}",
            day=day,
        )
        if household_id in self.households:
            hh = self.households[household_id]
            hh.recurring_premium_expense = to_decimal(hh.recurring_premium_expense + amt)
            hh.spent_to_date = to_decimal(hh.spent_to_date + amt)
        return tx

    def deposit_reimbursement(
        self,
        household_id: str,
        amount: Decimal,
        claim_id: str,
        day: int,
        insurer_account_id: str = "insurer_pool",
    ) -> LedgerTransaction:
        amt = to_decimal(amount)
        self.ledger.ensure_account(household_id)
        self.ledger.ensure_account(insurer_account_id, opening_balance=Decimal("100000.00"))
        self.ledger.withdraw(
            account_id=insurer_account_id,
            amount=amt,
            category="insurance_reimbursement_out",
            description=f"Reimbursement payout for {claim_id}",
            day=day,
        )
        tx = self.ledger.deposit(
            account_id=household_id,
            amount=amt,
            category="insurance_reimbursement",
            description=f"Reimbursement received for {claim_id}",
            day=day,
        )
        if household_id in self.households:
            self.households[household_id].reimbursed_to_date = to_decimal(
                self.households[household_id].reimbursed_to_date + amt
            )
        return tx

    def compute_health_equity_index(self) -> float:
        """Return a 0-100 city-wide equity index based on regional facility/distance balance."""
        if not self.districts:
            return 100.0
        distances = [float(d.avg_visit_distance_km) for d in self.districts.values()]
        facilities = [d.facility_count for d in self.districts.values()]
        max_dist = max(distances)
        min_dist = min(distances)
        dist_spread = max_dist - min_dist
        fac_spread = max(facilities) - min(facilities)
        subsidy_boost = sum(float(d.subsidy_rate) for d in self.districts.values()) * 15.0
        score = 100.0 - dist_spread * 6.5 - fac_spread * 4.0 + subsidy_boost
        return clamp_score(score)

    def citizen_expenditure_report(self, household_id: str) -> Dict[str, Any]:
        hh = self.households.get(household_id)
        bal = self.ledger.balance_of(household_id)
        if not hh:
            return {
                "household_id": household_id,
                "bank_balance": decimal_to_str(bal),
                "net_expenditure": "0.00",
                "remaining_budget": "0.00",
            }
        return {
            "household_id": household_id,
            "monthly_budget": decimal_to_str(hh.monthly_budget),
            "recurring_premium_expense": decimal_to_str(hh.recurring_premium_expense),
            "spent_to_date": decimal_to_str(hh.spent_to_date),
            "reimbursed_to_date": decimal_to_str(hh.reimbursed_to_date),
            "net_expenditure": decimal_to_str(hh.net_expenditure),
            "remaining_budget": decimal_to_str(hh.remaining_budget),
            "bank_balance": decimal_to_str(bal),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_prices": {k: decimal_to_str(v) for k, v in self.service_prices.items()},
            "households": {k: v.to_dict() for k, v in self.households.items()},
            "districts": {k: v.to_dict() for k, v in self.districts.items()},
            "ledger": self.ledger.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthEconomy":
        ledger = BankingLedgerAdapter.from_dict(data.get("ledger", {}))
        econ = cls(ledger=ledger)
        if data.get("service_prices"):
            econ.service_prices = {k: to_decimal(v) for k, v in data["service_prices"].items()}
        econ.households = {k: HouseholdHealthBudget.from_dict(v) for k, v in data.get("households", {}).items()}
        if data.get("districts"):
            econ.districts = {k: RegionalAccessMetric.from_dict(v) for k, v in data["districts"].items()}
        return econ
