"""Section 1: Bank Structure (banks.py).

Supports commercial, specialized, development, and digital banks; branches in
city districts; tellers, branch managers, and organizational roles; opening,
closing, and merging banks; reserves, P&L, and monetary policy links.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .types import (
    BankError,
    BankStatus,
    BankType,
    ClosureBlockedError,
    InsufficientFundsError,
    MonetaryPolicyAdapter,
    StaffRole,
    d_money,
    d_rate,
    money_str,
    rate_str,
)


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: StaffRole
    branch_id: str
    is_blind: bool = False  # Characters are sighted by default

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role.value,
            "branch_id": self.branch_id,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffMember":
        return cls(
            staff_id=str(data["staff_id"]),
            name=str(data["name"]),
            role=StaffRole(data["role"]),
            branch_id=str(data["branch_id"]),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class Branch:
    branch_id: str
    bank_id: str
    district: str
    name: str
    open_hour: int = 8
    close_hour: int = 17
    capacity: int = 20
    current_crowd: int = 0
    is_open: bool = True
    staff: Dict[str, StaffMember] = field(default_factory=dict)

    def is_operating_at_hour(self, hour: int) -> bool:
        if not self.is_open:
            return False
        h = hour % 24
        return self.open_hour <= h < self.close_hour

    def wait_time_minutes(self) -> int:
        tellers = sum(1 for s in self.staff.values() if s.role == StaffRole.TELLER)
        active_tellers = max(1, tellers)
        return (self.current_crowd * 5) // active_tellers

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "bank_id": self.bank_id,
            "district": self.district,
            "name": self.name,
            "open_hour": self.open_hour,
            "close_hour": self.close_hour,
            "capacity": self.capacity,
            "current_crowd": self.current_crowd,
            "is_open": self.is_open,
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Branch":
        branch = cls(
            branch_id=str(data["branch_id"]),
            bank_id=str(data["bank_id"]),
            district=str(data["district"]),
            name=str(data["name"]),
            open_hour=int(data.get("open_hour", 8)),
            close_hour=int(data.get("close_hour", 17)),
            capacity=int(data.get("capacity", 20)),
            current_crowd=int(data.get("current_crowd", 0)),
            is_open=bool(data.get("is_open", True)),
        )
        for sid, sdata in data.get("staff", {}).items():
            branch.staff[sid] = StaffMember.from_dict(sdata)
        return branch


@dataclass
class Bank:
    bank_id: str
    name: str
    country: str
    bank_type: BankType
    base_currency: str = "PRD"
    reserves: Decimal = Decimal("100000.00")
    total_deposits: Decimal = Decimal("0.00")
    total_loans_outstanding: Decimal = Decimal("0.00")
    interest_income: Decimal = Decimal("0.00")
    interest_expense: Decimal = Decimal("0.00")
    fee_income: Decimal = Decimal("0.00")
    loss_provisions: Decimal = Decimal("0.00")
    reputation: Decimal = Decimal("0.7500")  # 0.0000 to 1.0000
    transfer_fee: Decimal = Decimal("1.50")
    spread_over_policy: Decimal = Decimal("0.0300")
    services: List[str] = field(
        default_factory=lambda: ["checking", "savings", "transfers", "loans"]
    )
    status: BankStatus = BankStatus.OPEN
    merged_into: Optional[str] = None
    branches: Dict[str, Branch] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.base_currency = self.base_currency.upper()
        self.reserves = d_money(self.reserves)
        self.total_deposits = d_money(self.total_deposits)
        self.total_loans_outstanding = d_money(self.total_loans_outstanding)
        self.interest_income = d_money(self.interest_income)
        self.interest_expense = d_money(self.interest_expense)
        self.fee_income = d_money(self.fee_income)
        self.loss_provisions = d_money(self.loss_provisions)
        self.reputation = d_rate(self.reputation)
        self.transfer_fee = d_money(self.transfer_fee)
        self.spread_over_policy = d_rate(self.spread_over_policy)

    def net_profit(self) -> Decimal:
        return d_money(
            self.interest_income
            + self.fee_income
            - self.interest_expense
            - self.loss_provisions
        )

    def required_reserves(self, policy: MonetaryPolicyAdapter) -> Decimal:
        return d_money(self.total_deposits * policy.get_reserve_ratio())

    def excess_liquidity(self, policy: MonetaryPolicyAdapter) -> Decimal:
        return d_money(self.reserves - self.required_reserves(policy))

    def base_lending_rate(self, policy: MonetaryPolicyAdapter) -> Decimal:
        return d_rate(policy.get_policy_rate() + self.spread_over_policy)

    def add_branch(
        self,
        branch_id: str,
        district: str,
        name: str,
        open_hour: int = 8,
        close_hour: int = 17,
        capacity: int = 20,
    ) -> Branch:
        if self.bank_type == BankType.DIGITAL and district.lower() != "online":
            raise BankError(f"Digital bank {self.bank_id} only supports online branches")
        if branch_id in self.branches:
            raise BankError(f"Branch {branch_id} already exists in bank {self.bank_id}")
        branch = Branch(
            branch_id=branch_id,
            bank_id=self.bank_id,
            district=district,
            name=name,
            open_hour=open_hour,
            close_hour=close_hour,
            capacity=capacity,
        )
        self.branches[branch_id] = branch
        return branch

    def hire_staff(
        self,
        branch_id: str,
        staff_id: str,
        name: str,
        role: StaffRole,
        is_blind: bool = False,
    ) -> StaffMember:
        if branch_id not in self.branches:
            raise BankError(f"Branch {branch_id} not found in bank {self.bank_id}")
        branch = self.branches[branch_id]
        if staff_id in branch.staff:
            raise BankError(f"Staff {staff_id} already assigned to branch {branch_id}")
        member = StaffMember(
            staff_id=staff_id,
            name=name,
            role=role,
            branch_id=branch_id,
            is_blind=is_blind,
        )
        branch.staff[staff_id] = member
        return member

    def record_fee_income(self, amount: Any) -> None:
        amt = d_money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Fee amount must be non-negative")
        self.fee_income = d_money(self.fee_income + amt)
        self.reserves = d_money(self.reserves + amt)

    def record_interest_income(self, amount: Any) -> None:
        amt = d_money(amount)
        self.interest_income = d_money(self.interest_income + amt)
        self.reserves = d_money(self.reserves + amt)

    def record_interest_expense(self, amount: Any) -> None:
        amt = d_money(amount)
        if self.reserves < amt:
            raise InsufficientFundsError(
                f"Bank {self.bank_id} lacks reserves for interest payout {amt}"
            )
        self.interest_expense = d_money(self.interest_expense + amt)
        self.reserves = d_money(self.reserves - amt)

    def record_loss_provision(self, amount: Any) -> None:
        amt = d_money(amount)
        self.loss_provisions = d_money(self.loss_provisions + amt)
        self.reserves = d_money(max(Decimal("0.00"), self.reserves - amt))
        self.reputation = d_rate(max(Decimal("0.1000"), self.reputation - Decimal("0.0200")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bank_id": self.bank_id,
            "name": self.name,
            "country": self.country,
            "bank_type": self.bank_type.value,
            "base_currency": self.base_currency,
            "reserves": money_str(self.reserves),
            "total_deposits": money_str(self.total_deposits),
            "total_loans_outstanding": money_str(self.total_loans_outstanding),
            "interest_income": money_str(self.interest_income),
            "interest_expense": money_str(self.interest_expense),
            "fee_income": money_str(self.fee_income),
            "loss_provisions": money_str(self.loss_provisions),
            "reputation": rate_str(self.reputation),
            "transfer_fee": money_str(self.transfer_fee),
            "spread_over_policy": rate_str(self.spread_over_policy),
            "services": list(self.services),
            "status": self.status.value,
            "merged_into": self.merged_into,
            "branches": {k: v.to_dict() for k, v in self.branches.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Bank":
        bank = cls(
            bank_id=str(data["bank_id"]),
            name=str(data["name"]),
            country=str(data["country"]),
            bank_type=BankType(data["bank_type"]),
            base_currency=str(data.get("base_currency", "PRD")),
            reserves=data.get("reserves", "0.00"),
            total_deposits=data.get("total_deposits", "0.00"),
            total_loans_outstanding=data.get("total_loans_outstanding", "0.00"),
            interest_income=data.get("interest_income", "0.00"),
            interest_expense=data.get("interest_expense", "0.00"),
            fee_income=data.get("fee_income", "0.00"),
            loss_provisions=data.get("loss_provisions", "0.00"),
            reputation=data.get("reputation", "0.7500"),
            transfer_fee=data.get("transfer_fee", "1.50"),
            spread_over_policy=data.get("spread_over_policy", "0.0300"),
            services=list(data.get("services", [])),
            status=BankStatus(data.get("status", "open")),
            merged_into=data.get("merged_into"),
        )
        for bid, bdata in data.get("branches", {}).items():
            bank.branches[bid] = Branch.from_dict(bdata)
        return bank


class BankRegistry:
    """Registry managing bank lifecycle: open, close, merge, and lookup."""

    def __init__(self, policy: MonetaryPolicyAdapter) -> None:
        self.policy = policy
        self.banks: Dict[str, Bank] = {}
        self.merge_log: List[Dict[str, str]] = []

    def open_bank(
        self,
        bank_id: str,
        name: str,
        country: str,
        bank_type: BankType,
        initial_reserves: Any = "100000.00",
        base_currency: str = "PRD",
        services: Optional[List[str]] = None,
        transfer_fee: Any = "1.50",
        spread_over_policy: Any = "0.0300",
        reputation: Any = "0.7500",
    ) -> Bank:
        if bank_id in self.banks:
            raise BankError(f"Bank {bank_id} already exists")
        if not self.policy.is_supported_currency(base_currency):
            raise BankError(f"Unsupported currency: {base_currency}")
        bank = Bank(
            bank_id=bank_id,
            name=name,
            country=country,
            bank_type=bank_type,
            base_currency=base_currency,
            reserves=d_money(initial_reserves),
            services=services
            or (
                ["checking", "savings", "transfers", "loans", "business"]
                if bank_type in (BankType.COMMERCIAL, BankType.DEVELOPMENT)
                else ["checking", "savings", "transfers", "loans"]
            ),
            transfer_fee=transfer_fee,
            spread_over_policy=spread_over_policy,
            reputation=reputation,
        )
        self.banks[bank_id] = bank
        return bank

    def get_bank(self, bank_id: str) -> Bank:
        if bank_id not in self.banks:
            raise BankError(f"Bank {bank_id} not found")
        return self.banks[bank_id]

    def resolve_active_bank(self, bank_id: str) -> Bank:
        bank = self.get_bank(bank_id)
        seen = set()
        while bank.status == BankStatus.MERGED and bank.merged_into:
            if bank.bank_id in seen:
                raise BankError(f"Circular merge detected for bank {bank_id}")
            seen.add(bank.bank_id)
            bank = self.get_bank(bank.merged_into)
        if bank.status != BankStatus.OPEN:
            raise BankError(f"Bank {bank.bank_id} is not open (status={bank.status.value})")
        return bank

    def close_bank(self, bank_id: str, force: bool = False) -> Bank:
        bank = self.get_bank(bank_id)
        if not force and (
            bank.total_deposits > Decimal("0.00")
            or bank.total_loans_outstanding > Decimal("0.00")
        ):
            raise ClosureBlockedError(
                f"Cannot close bank {bank_id} with active deposits ({bank.total_deposits}) "
                f"or loans ({bank.total_loans_outstanding})"
            )
        bank.status = BankStatus.CLOSED
        for branch in bank.branches.values():
            branch.is_open = False
        return bank

    def merge_banks(self, source_bank_id: str, target_bank_id: str) -> Dict[str, str]:
        if source_bank_id == target_bank_id:
            raise BankError("Cannot merge a bank into itself")
        src = self.get_bank(source_bank_id)
        tgt = self.get_bank(target_bank_id)
        if src.status != BankStatus.OPEN or tgt.status != BankStatus.OPEN:
            raise BankError("Both banks must be open to merge")

        # Convert reserves/totals if currencies differ
        src_reserves = self.policy.convert(src.reserves, src.base_currency, tgt.base_currency)
        src_deposits = self.policy.convert(
            src.total_deposits, src.base_currency, tgt.base_currency
        )
        src_loans = self.policy.convert(
            src.total_loans_outstanding, src.base_currency, tgt.base_currency
        )

        tgt.reserves = d_money(tgt.reserves + src_reserves)
        tgt.total_deposits = d_money(tgt.total_deposits + src_deposits)
        tgt.total_loans_outstanding = d_money(tgt.total_loans_outstanding + src_loans)
        tgt.interest_income = d_money(tgt.interest_income + src.interest_income)
        tgt.interest_expense = d_money(tgt.interest_expense + src.interest_expense)
        tgt.fee_income = d_money(tgt.fee_income + src.fee_income)
        tgt.loss_provisions = d_money(tgt.loss_provisions + src.loss_provisions)

        # Transfer branches
        for bid, branch in list(src.branches.items()):
            new_bid = bid if bid not in tgt.branches else f"{source_bank_id}_{bid}"
            branch.branch_id = new_bid
            branch.bank_id = tgt.bank_id
            for member in branch.staff.values():
                member.branch_id = new_bid
            tgt.branches[new_bid] = branch
        src.branches.clear()

        # Union services
        for svc in src.services:
            if svc not in tgt.services:
                tgt.services.append(svc)

        src.reserves = Decimal("0.00")
        src.total_deposits = Decimal("0.00")
        src.total_loans_outstanding = Decimal("0.00")
        src.status = BankStatus.MERGED
        src.merged_into = tgt.bank_id

        record = {"source": source_bank_id, "target": target_bank_id}
        self.merge_log.append(record)
        return record

    def to_dict(self) -> Dict[str, Any]:
        return {
            "banks": {k: v.to_dict() for k, v in self.banks.items()},
            "merge_log": list(self.merge_log),
        }

    @classmethod
    def from_dict(
        cls, data: Dict[str, Any], policy: MonetaryPolicyAdapter
    ) -> "BankRegistry":
        reg = cls(policy=policy)
        for bid, bdata in data.get("banks", {}).items():
            reg.banks[bid] = Bank.from_dict(bdata)
        reg.merge_log = list(data.get("merge_log", []))
        return reg
