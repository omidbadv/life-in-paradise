"""Section H: Mortgages & Financing (home, construction, commercial loans; DSR check; amortization; penalties)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, getcontext
from enum import Enum
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter
from .models import ZERO, decimal_to_str, quantize_money, quantize_rate, rate_to_str, utc_now_iso
from .registry import PropertyRegistry

getcontext().prec = 28


class LoanType(str, Enum):
    HOME_MORTGAGE = "home_mortgage"
    CONSTRUCTION_LOAN = "construction_loan"
    COMMERCIAL_LOAN = "commercial_loan"


@dataclass
class Installment:
    number: int
    principal: Decimal
    interest: Decimal
    total_due: Decimal
    remaining_balance: Decimal
    paid: bool = False
    late_penalty: Decimal = ZERO

    def __post_init__(self) -> None:
        self.principal = quantize_money(self.principal)
        self.interest = quantize_money(self.interest)
        self.total_due = quantize_money(self.total_due)
        self.remaining_balance = quantize_money(self.remaining_balance)
        self.late_penalty = quantize_money(self.late_penalty)

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "principal": decimal_to_str(self.principal),
            "interest": decimal_to_str(self.interest),
            "total_due": decimal_to_str(self.total_due),
            "remaining_balance": decimal_to_str(self.remaining_balance),
            "paid": self.paid,
            "late_penalty": decimal_to_str(self.late_penalty),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Installment":
        return cls(
            number=int(data["number"]),
            principal=quantize_money(data["principal"]),
            interest=quantize_money(data["interest"]),
            total_due=quantize_money(data["total_due"]),
            remaining_balance=quantize_money(data["remaining_balance"]),
            paid=bool(data.get("paid", False)),
            late_penalty=quantize_money(data.get("late_penalty", "0.00")),
        )


@dataclass
class MortgageLoan:
    loan_id: str
    loan_type: LoanType
    borrower_id: str
    property_id: str
    property_price: Decimal
    down_payment: Decimal
    principal: Decimal
    annual_interest_rate: Decimal
    term_months: int
    monthly_installment: Decimal
    remaining_principal: Decimal
    schedule: list[Installment] = field(default_factory=list)
    total_penalties: Decimal = ZERO
    status: str = "active"  # active, paid_off
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if isinstance(self.loan_type, str):
            self.loan_type = LoanType(self.loan_type)
        self.property_price = quantize_money(self.property_price)
        self.down_payment = quantize_money(self.down_payment)
        self.principal = quantize_money(self.principal)
        self.annual_interest_rate = quantize_rate(self.annual_interest_rate)
        self.monthly_installment = quantize_money(self.monthly_installment)
        self.remaining_principal = quantize_money(self.remaining_principal)
        self.total_penalties = quantize_money(self.total_penalties)

    def to_dict(self) -> dict[str, Any]:
        return {
            "loan_id": self.loan_id,
            "loan_type": self.loan_type.value,
            "borrower_id": self.borrower_id,
            "property_id": self.property_id,
            "property_price": decimal_to_str(self.property_price),
            "down_payment": decimal_to_str(self.down_payment),
            "principal": decimal_to_str(self.principal),
            "annual_interest_rate": rate_to_str(self.annual_interest_rate),
            "term_months": self.term_months,
            "monthly_installment": decimal_to_str(self.monthly_installment),
            "remaining_principal": decimal_to_str(self.remaining_principal),
            "schedule": [inst.to_dict() for inst in self.schedule],
            "total_penalties": decimal_to_str(self.total_penalties),
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MortgageLoan":
        return cls(
            loan_id=str(data["loan_id"]),
            loan_type=LoanType(str(data["loan_type"])),
            borrower_id=str(data["borrower_id"]),
            property_id=str(data["property_id"]),
            property_price=quantize_money(data["property_price"]),
            down_payment=quantize_money(data["down_payment"]),
            principal=quantize_money(data["principal"]),
            annual_interest_rate=quantize_rate(data["annual_interest_rate"]),
            term_months=int(data["term_months"]),
            monthly_installment=quantize_money(data["monthly_installment"]),
            remaining_principal=quantize_money(data["remaining_principal"]),
            schedule=[Installment.from_dict(x) for x in data.get("schedule", [])],
            total_penalties=quantize_money(data.get("total_penalties", "0.00")),
            status=str(data.get("status", "active")),
            created_at=str(data.get("created_at", utc_now_iso())),
        )


def calculate_monthly_payment(principal: Decimal, annual_rate: Decimal, term_months: int) -> Decimal:
    """Standard fixed-rate annuity amortization payment in pure Decimal."""
    p = quantize_money(principal)
    if term_months <= 0:
        raise ValueError("term_months must be positive")
    monthly_rate = annual_rate / Decimal("12")
    if monthly_rate == Decimal("0"):
        return quantize_money(p / Decimal(term_months))
    factor = (Decimal("1") + monthly_rate) ** term_months
    payment = p * (monthly_rate * factor) / (factor - Decimal("1"))
    return quantize_money(payment)


def build_amortization_schedule(principal: Decimal, annual_rate: Decimal, term_months: int) -> list[Installment]:
    """Generate a penny-accurate Decimal amortization schedule."""
    payment = calculate_monthly_payment(principal, annual_rate, term_months)
    monthly_rate = annual_rate / Decimal("12")
    balance = quantize_money(principal)
    schedule: list[Installment] = []

    for idx in range(1, term_months + 1):
        interest = quantize_money(balance * monthly_rate)
        if idx == term_months:
            principal_part = balance
            total_due = quantize_money(principal_part + interest)
            balance = ZERO
        else:
            principal_part = quantize_money(payment - interest)
            if principal_part > balance:
                principal_part = balance
            total_due = quantize_money(principal_part + interest)
            balance = quantize_money(balance - principal_part)
        schedule.append(
            Installment(
                number=idx,
                principal=principal_part,
                interest=interest,
                total_due=total_due,
                remaining_balance=balance,
            )
        )
    return schedule


class FinancingManager:
    """Manages mortgages, construction/commercial loans, DSR checks, collateral, and debt ledger."""

    BANK_ACCOUNT = "paradise_central_bank"

    def __init__(
        self,
        registry: PropertyRegistry,
        ledger: BankingLedgerAdapter,
        late_penalty_rate: Decimal = Decimal("0.0400"),
        max_dsr: Decimal = Decimal("0.4500"),
    ) -> None:
        self.registry = registry
        self.ledger = ledger
        self.late_penalty_rate = quantize_rate(late_penalty_rate)
        self.max_dsr = quantize_rate(max_dsr)
        self.loans: dict[str, MortgageLoan] = {}
        self._seq: int = 0
        self.ledger.ensure_account(self.BANK_ACCOUNT, Decimal("50000000.00"))

    def _next_id(self) -> str:
        self._seq += 1
        return f"LOAN-{self._seq:05d}"

    def check_affordability(
        self,
        monthly_income: Decimal | int | str,
        existing_monthly_debt: Decimal | int | str,
        proposed_installment: Decimal | int | str,
    ) -> dict[str, Any]:
        income = quantize_money(monthly_income)
        if income <= ZERO:
            return {"approved": False, "dsr": Decimal("1.0000"), "max_dsr": self.max_dsr}
        total_debt = quantize_money(quantize_money(existing_monthly_debt) + quantize_money(proposed_installment))
        dsr = quantize_rate(total_debt / income)
        return {"approved": dsr <= self.max_dsr, "dsr": dsr, "max_dsr": self.max_dsr}

    def originate_loan(
        self,
        *,
        borrower_id: str,
        property_id: str,
        loan_type: LoanType | str,
        property_price: Decimal | int | str,
        down_payment: Decimal | int | str,
        annual_interest_rate: Decimal | str,
        term_months: int,
        monthly_income: Decimal | int | str | None = None,
        existing_monthly_debt: Decimal | int | str = ZERO,
        disburse_to_borrower: bool = True,
    ) -> MortgageLoan:
        prop = self.registry.require(property_id)
        price = quantize_money(property_price)
        down = quantize_money(down_payment)
        principal = quantize_money(price - down)
        if principal <= ZERO:
            raise ValueError("Loan principal must be greater than zero")

        rate = quantize_rate(annual_interest_rate)
        monthly_pmt = calculate_monthly_payment(principal, rate, term_months)

        if monthly_income is not None:
            check = self.check_affordability(monthly_income, existing_monthly_debt, monthly_pmt)
            if not check["approved"]:
                raise ValueError(f"Loan denied: DSR {check['dsr']} exceeds max {self.max_dsr}")

        loan_id = self._next_id()
        schedule = build_amortization_schedule(principal, rate, term_months)
        if disburse_to_borrower:
            self.ledger.transfer(
                from_account=self.BANK_ACCOUNT,
                to_account=borrower_id,
                amount=principal,
                category="loan_disbursement",
                reference_id=loan_id,
                description=f"{loan_type} disbursement for {property_id}",
                allow_overdraft=True,
            )

        prop.pledged_loan_id = loan_id
        loan = MortgageLoan(
            loan_id=loan_id,
            loan_type=LoanType(loan_type) if isinstance(loan_type, str) else loan_type,
            borrower_id=borrower_id,
            property_id=property_id,
            property_price=price,
            down_payment=down,
            principal=principal,
            annual_interest_rate=rate,
            term_months=term_months,
            monthly_installment=monthly_pmt,
            remaining_principal=principal,
            schedule=schedule,
        )
        self.loans[loan_id] = loan
        return loan

    def pay_installment(self, loan_id: str, is_late: bool = False) -> dict[str, Decimal | int]:
        loan = self.loans[loan_id]
        next_inst = next((i for i in loan.schedule if not i.paid), None)
        if next_inst is None:
            loan.status = "paid_off"
            return {"installment_number": 0, "total_paid": ZERO, "late_penalty": ZERO}

        penalty = quantize_money(next_inst.total_due * self.late_penalty_rate) if is_late else ZERO
        total_paid = quantize_money(next_inst.total_due + penalty)
        self.ledger.transfer(
            from_account=loan.borrower_id,
            to_account=self.BANK_ACCOUNT,
            amount=total_paid,
            category="loan_installment" if not is_late else "loan_installment_late",
            reference_id=loan_id,
            description=f"Installment #{next_inst.number} for {loan_id}",
        )
        next_inst.paid = True
        next_inst.late_penalty = penalty
        loan.total_penalties = quantize_money(loan.total_penalties + penalty)
        loan.remaining_principal = next_inst.remaining_balance
        if all(i.paid for i in loan.schedule):
            loan.status = "paid_off"
            prop = self.registry.get(loan.property_id)
            if prop and prop.pledged_loan_id == loan_id:
                prop.pledged_loan_id = None
        return {
            "installment_number": next_inst.number,
            "principal_paid": next_inst.principal,
            "interest_paid": next_inst.interest,
            "late_penalty": penalty,
            "total_paid": total_paid,
            "remaining_principal": loan.remaining_principal,
        }

    def get_total_debt(self, borrower_id: str) -> Decimal:
        return quantize_money(
            sum(
                (loan.remaining_principal for loan in self.loans.values() if loan.borrower_id == borrower_id),
                ZERO,
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "late_penalty_rate": rate_to_str(self.late_penalty_rate),
            "max_dsr": rate_to_str(self.max_dsr),
            "loans": {k: v.to_dict() for k, v in self.loans.items()},
            "seq": self._seq,
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.late_penalty_rate = quantize_rate(data.get("late_penalty_rate", "0.0400"))
        self.max_dsr = quantize_rate(data.get("max_dsr", "0.4500"))
        self.loans = {k: MortgageLoan.from_dict(v) for k, v in data.get("loans", {}).items()}
        self._seq = int(data.get("seq", 0))
