"""Section 4: Loans & Credit (loans_credit.py).

Supports personal, goods, mortgage/housing, auto, business, and education loans;
strictly consistent Decimal amortization; collateral; credit underwriting
(including business financials); fictional credit history & score (300-850);
automatic installment scheduling & recording with idempotency guard against
duplicate installment payment; early payoff; late-payment tracking; loan
restructuring/rescheduling; and reasonable economic consequences for default.

Strictly fictional in-world game mechanics — NOT real financial advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Set, Tuple

from .accounts import AccountManager
from .banks import BankRegistry
from .types import (
    AriaNotification,
    BankError,
    ExternalLoanHooks,
    IdempotencyError,
    LoanStatus,
    LoanType,
    MonetaryPolicyAdapter,
    WorldClockAdapter,
    d_money,
    d_rate,
    money_str,
    rate_str,
)


@dataclass
class Collateral:
    asset_id: str
    asset_type: str  # "housing", "vehicle", "deposit", "equipment", "other"
    appraised_value: Decimal
    seized: bool = False

    def __post_init__(self) -> None:
        self.appraised_value = d_money(self.appraised_value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "asset_id": self.asset_id,
            "asset_type": self.asset_type,
            "appraised_value": money_str(self.appraised_value),
            "seized": self.seized,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Collateral":
        return cls(
            asset_id=str(data["asset_id"]),
            asset_type=str(data["asset_type"]),
            appraised_value=data["appraised_value"],
            seized=bool(data.get("seized", False)),
        )


@dataclass
class BusinessFinancials:
    business_id: str
    annual_revenue: Decimal
    annual_expenses: Decimal
    existing_debt_service: Decimal = Decimal("0.00")
    cash_reserves: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.annual_revenue = d_money(self.annual_revenue)
        self.annual_expenses = d_money(self.annual_expenses)
        self.existing_debt_service = d_money(self.existing_debt_service)
        self.cash_reserves = d_money(self.cash_reserves)

    @property
    def net_operating_income(self) -> Decimal:
        return d_money(self.annual_revenue - self.annual_expenses)


@dataclass
class Installment:
    number: int
    due_tick: int
    principal_due: Decimal
    interest_due: Decimal
    total_due: Decimal
    paid: bool = False
    paid_tick: Optional[int] = None
    late_marked: bool = False
    late_fee: Decimal = Decimal("0.00")
    idempotency_key: Optional[str] = None

    def __post_init__(self) -> None:
        self.principal_due = d_money(self.principal_due)
        self.interest_due = d_money(self.interest_due)
        self.total_due = d_money(self.total_due)
        self.late_fee = d_money(self.late_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "number": self.number,
            "due_tick": self.due_tick,
            "principal_due": money_str(self.principal_due),
            "interest_due": money_str(self.interest_due),
            "total_due": money_str(self.total_due),
            "paid": self.paid,
            "paid_tick": self.paid_tick,
            "late_marked": self.late_marked,
            "late_fee": money_str(self.late_fee),
            "idempotency_key": self.idempotency_key,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Installment":
        return cls(
            number=int(data["number"]),
            due_tick=int(data["due_tick"]),
            principal_due=data["principal_due"],
            interest_due=data["interest_due"],
            total_due=data["total_due"],
            paid=bool(data.get("paid", False)),
            paid_tick=data.get("paid_tick"),
            late_marked=bool(data.get("late_marked", False)),
            late_fee=data.get("late_fee", "0.00"),
            idempotency_key=data.get("idempotency_key"),
        )


@dataclass
class CreditProfile:
    """Fictional in-world credit score (300-850) derived from history & obligations."""

    owner_id: str
    score: int = 650
    on_time_payments: int = 0
    late_payments: int = 0
    defaults: int = 0
    restructurings: int = 0
    history: List[Dict[str, Any]] = field(default_factory=list)

    def adjust(self, delta: int, reason: str, tick: int) -> int:
        old = self.score
        self.score = max(300, min(850, self.score + int(delta)))
        self.history.append(
            {"tick": tick, "old_score": old, "new_score": self.score, "delta": delta, "reason": reason}
        )
        return self.score

    def to_dict(self) -> Dict[str, Any]:
        return {
            "owner_id": self.owner_id,
            "score": self.score,
            "on_time_payments": self.on_time_payments,
            "late_payments": self.late_payments,
            "defaults": self.defaults,
            "restructurings": self.restructurings,
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreditProfile":
        return cls(
            owner_id=str(data["owner_id"]),
            score=int(data.get("score", 650)),
            on_time_payments=int(data.get("on_time_payments", 0)),
            late_payments=int(data.get("late_payments", 0)),
            defaults=int(data.get("defaults", 0)),
            restructurings=int(data.get("restructurings", 0)),
            history=list(data.get("history", [])),
        )


@dataclass
class Loan:
    loan_id: str
    bank_id: str
    owner_id: str
    account_id: str
    loan_type: LoanType
    principal: Decimal
    currency: str
    annual_rate: Decimal
    term_installments: int
    interval_ticks: int
    status: LoanStatus = LoanStatus.PENDING
    remaining_principal: Decimal = Decimal("0.00")
    total_interest_paid: Decimal = Decimal("0.00")
    origination_tick: int = 0
    collateral: Optional[Collateral] = None
    installments: List[Installment] = field(default_factory=list)
    rejection_reason: Optional[str] = None
    late_fee_rate: Decimal = Decimal("0.0500")
    restructure_count: int = 0

    def __post_init__(self) -> None:
        self.principal = d_money(self.principal)
        self.currency = self.currency.upper()
        self.annual_rate = d_rate(self.annual_rate)
        self.remaining_principal = d_money(self.remaining_principal)
        self.total_interest_paid = d_money(self.total_interest_paid)
        self.late_fee_rate = d_rate(self.late_fee_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "loan_id": self.loan_id,
            "bank_id": self.bank_id,
            "owner_id": self.owner_id,
            "account_id": self.account_id,
            "loan_type": self.loan_type.value,
            "principal": money_str(self.principal),
            "currency": self.currency,
            "annual_rate": rate_str(self.annual_rate),
            "term_installments": self.term_installments,
            "interval_ticks": self.interval_ticks,
            "status": self.status.value,
            "remaining_principal": money_str(self.remaining_principal),
            "total_interest_paid": money_str(self.total_interest_paid),
            "origination_tick": self.origination_tick,
            "collateral": self.collateral.to_dict() if self.collateral else None,
            "installments": [i.to_dict() for i in self.installments],
            "rejection_reason": self.rejection_reason,
            "late_fee_rate": rate_str(self.late_fee_rate),
            "restructure_count": self.restructure_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Loan":
        col = Collateral.from_dict(data["collateral"]) if data.get("collateral") else None
        loan = cls(
            loan_id=str(data["loan_id"]),
            bank_id=str(data["bank_id"]),
            owner_id=str(data["owner_id"]),
            account_id=str(data["account_id"]),
            loan_type=LoanType(data["loan_type"]),
            principal=data["principal"],
            currency=str(data["currency"]),
            annual_rate=data["annual_rate"],
            term_installments=int(data["term_installments"]),
            interval_ticks=int(data["interval_ticks"]),
            status=LoanStatus(data.get("status", "pending")),
            remaining_principal=data.get("remaining_principal", "0.00"),
            total_interest_paid=data.get("total_interest_paid", "0.00"),
            origination_tick=int(data.get("origination_tick", 0)),
            collateral=col,
            rejection_reason=data.get("rejection_reason"),
            late_fee_rate=data.get("late_fee_rate", "0.0500"),
            restructure_count=int(data.get("restructure_count", 0)),
        )
        loan.installments = [Installment.from_dict(i) for i in data.get("installments", [])]
        return loan


def build_amortization_schedule(
    principal: Decimal,
    annual_rate: Decimal,
    term_installments: int,
    start_tick: int,
    interval_ticks: int,
    periods_per_year: int = 12,
) -> List[Installment]:
    """Generate a strictly consistent Decimal amortization schedule.

    Guarantees sum(i.principal_due for i in schedule) == d_money(principal)
    and each installment satisfies total_due == principal_due + interest_due.
    """
    p = d_money(principal)
    if p <= Decimal("0.00"):
        raise ValueError("Principal must be positive")
    if term_installments <= 0:
        raise ValueError("term_installments must be positive")

    periodic_rate = annual_rate / Decimal(periods_per_year)
    if periodic_rate == Decimal("0"):
        base_payment = d_money(p / Decimal(term_installments))
    else:
        factor = (Decimal("1") + periodic_rate) ** term_installments
        base_payment = d_money(p * (periodic_rate * factor) / (factor - Decimal("1")))

    schedule: List[Installment] = []
    remaining = p
    for n in range(1, term_installments + 1):
        interest_due = d_money(remaining * periodic_rate)
        if n == term_installments:
            # Final installment absorbs rounding residual for exact principal reconciliation
            principal_due = d_money(remaining)
        else:
            principal_due = d_money(base_payment - interest_due)
            if principal_due > remaining:
                principal_due = d_money(remaining)
        total_due = d_money(principal_due + interest_due)
        remaining = d_money(remaining - principal_due)
        schedule.append(
            Installment(
                number=n,
                due_tick=start_tick + n * interval_ticks,
                principal_due=principal_due,
                interest_due=interest_due,
                total_due=total_due,
            )
        )
    return schedule


class LoanManager:
    """Manages underwriting, disbursement, repayment, credit scoring, and defaults."""

    def __init__(
        self,
        registry: BankRegistry,
        accounts: AccountManager,
        policy: MonetaryPolicyAdapter,
        clock: WorldClockAdapter,
        notifications: List[AriaNotification],
        hooks: Optional[ExternalLoanHooks] = None,
    ) -> None:
        self.registry = registry
        self.accounts = accounts
        self.policy = policy
        self.clock = clock
        self.notifications = notifications
        self.hooks = hooks or ExternalLoanHooks()
        self.loans: Dict[str, Loan] = {}
        self.credit_profiles: Dict[str, CreditProfile] = {}
        self.used_payment_keys: Set[str] = set()
        self._loan_seq: int = 0

    def _next_loan_id(self) -> str:
        self._loan_seq += 1
        return f"LON-{self._loan_seq:06d}"

    def get_credit_profile(self, owner_id: str) -> CreditProfile:
        if owner_id not in self.credit_profiles:
            self.credit_profiles[owner_id] = CreditProfile(owner_id=owner_id)
        return self.credit_profiles[owner_id]

    def active_debt_for_owner(self, owner_id: str) -> Decimal:
        total = Decimal("0.00")
        for loan in self.loans.values():
            if loan.owner_id == owner_id and loan.status in (
                LoanStatus.APPROVED,
                LoanStatus.ACTIVE,
                LoanStatus.LATE,
                LoanStatus.RESTRUCTURED,
                LoanStatus.DEFAULTED,
            ):
                total += loan.remaining_principal
        return d_money(total)

    def _underwrite(
        self,
        owner_id: str,
        loan_type: LoanType,
        principal: Decimal,
        annual_income: Decimal,
        collateral: Optional[Collateral],
        business_financials: Optional[BusinessFinancials],
    ) -> Tuple[bool, Optional[str]]:
        profile = self.get_credit_profile(owner_id)
        min_scores = {
            LoanType.PERSONAL: 550,
            LoanType.GOODS: 520,
            LoanType.EDUCATION: 500,
            LoanType.AUTO: 580,
            LoanType.MORTGAGE: 620,
            LoanType.BUSINESS: 600,
        }
        required = min_scores[loan_type]
        if profile.score < required:
            return False, f"Credit score {profile.score} below minimum {required}"

        if loan_type == LoanType.MORTGAGE:
            if collateral is None or collateral.appraised_value < d_money(
                principal * Decimal("0.80")
            ):
                return False, "Mortgage requires collateral appraised at >= 80% of principal"

        if loan_type == LoanType.BUSINESS:
            if business_financials is None:
                return False, "Business loan requires business_financials"
            noi = business_financials.net_operating_income
            if noi <= Decimal("0.00"):
                return False, "Business net operating income must be positive"
            est_annual_service = d_money(principal * Decimal("0.20"))
            dscr = noi / (est_annual_service + business_financials.existing_debt_service)
            if dscr < Decimal("1.10"):
                return False, f"Business DSCR {dscr:.2f} below minimum 1.10"
        else:
            existing = self.active_debt_for_owner(owner_id)
            if annual_income <= Decimal("0.00"):
                return False, "Annual income must be positive for underwriting"
            max_allowed = d_money(annual_income * Decimal("5.00"))
            if existing + principal > max_allowed:
                return False, f"Total debt {existing + principal} exceeds income cap {max_allowed}"

        return True, None

    def apply_and_disburse_loan(
        self,
        bank_id: str,
        owner_id: str,
        account_id: str,
        loan_type: LoanType,
        principal: Any,
        term_installments: int,
        interval_ticks: int = 24,
        annual_income: Any = "60000.00",
        rate_spread_adjustment: Any = "0.0000",
        collateral: Optional[Collateral] = None,
        business_financials: Optional[BusinessFinancials] = None,
    ) -> Loan:
        bank = self.registry.resolve_active_bank(bank_id)
        acc = self.accounts.get_account(account_id)
        if owner_id not in acc.owner_ids:
            raise BankError(f"Owner {owner_id} does not own account {account_id}")

        p = d_money(principal)
        inc = d_money(annual_income)
        loan_id = self._next_loan_id()
        annual_rate = d_rate(
            bank.base_lending_rate(self.policy) + d_rate(rate_spread_adjustment)
        )

        approved, reason = self._underwrite(
            owner_id=owner_id,
            loan_type=loan_type,
            principal=p,
            annual_income=inc,
            collateral=collateral,
            business_financials=business_financials,
        )

        if not approved:
            rejected = Loan(
                loan_id=loan_id,
                bank_id=bank.bank_id,
                owner_id=owner_id,
                account_id=account_id,
                loan_type=loan_type,
                principal=p,
                currency=acc.currency,
                annual_rate=annual_rate,
                term_installments=term_installments,
                interval_ticks=interval_ticks,
                status=LoanStatus.REJECTED,
                remaining_principal=Decimal("0.00"),
                origination_tick=self.clock.now(),
                collateral=collateral,
                rejection_reason=reason,
            )
            self.loans[loan_id] = rejected
            return rejected

        # Check bank liquidity in base currency
        p_base = self.policy.convert(p, acc.currency, bank.base_currency)
        if bank.reserves < p_base:
            raise BankError(f"Bank {bank.bank_id} lacks liquidity to disburse loan {p_base}")

        schedule = build_amortization_schedule(
            principal=p,
            annual_rate=annual_rate,
            term_installments=term_installments,
            start_tick=self.clock.now(),
            interval_ticks=interval_ticks,
        )

        loan = Loan(
            loan_id=loan_id,
            bank_id=bank.bank_id,
            owner_id=owner_id,
            account_id=account_id,
            loan_type=loan_type,
            principal=p,
            currency=acc.currency,
            annual_rate=annual_rate,
            term_installments=term_installments,
            interval_ticks=interval_ticks,
            status=LoanStatus.ACTIVE,
            remaining_principal=p,
            origination_tick=self.clock.now(),
            collateral=collateral,
            installments=schedule,
        )
        self.loans[loan_id] = loan

        # Disburse funds and update bank balance sheet
        bank.reserves = d_money(bank.reserves - p_base)
        bank.total_loans_outstanding = d_money(bank.total_loans_outstanding + p_base)
        self.accounts.deposit(
            account_id,
            p,
            description=f"Loan disbursement ({loan_id}, {loan_type.value})",
            entry_type="loan_disbursement",
        )

        # Fire domain hooks
        if loan_type == LoanType.MORTGAGE and self.hooks.on_housing_loan_disbursed:
            self.hooks.on_housing_loan_disbursed(loan_id, owner_id, p)
        elif loan_type == LoanType.AUTO and self.hooks.on_vehicle_loan_disbursed:
            self.hooks.on_vehicle_loan_disbursed(loan_id, owner_id, p)
        elif loan_type == LoanType.EDUCATION and self.hooks.on_education_loan_disbursed:
            self.hooks.on_education_loan_disbursed(loan_id, owner_id, p)
        elif loan_type == LoanType.BUSINESS and self.hooks.on_business_loan_disbursed:
            self.hooks.on_business_loan_disbursed(loan_id, owner_id, p)

        return loan

    def pay_installment(
        self,
        loan_id: str,
        installment_number: int,
        idempotency_key: str,
    ) -> Installment:
        """Pay a single installment with strict idempotency guard."""
        if not idempotency_key or not str(idempotency_key).strip():
            raise ValueError("idempotency_key is required for installment payment")
        if idempotency_key in self.used_payment_keys:
            raise IdempotencyError(
                f"Duplicate installment payment blocked: {idempotency_key}"
            )
        if loan_id not in self.loans:
            raise BankError(f"Loan {loan_id} not found")
        loan = self.loans[loan_id]
        if loan.status in (LoanStatus.PAID_OFF, LoanStatus.REJECTED):
            raise BankError(f"Loan {loan_id} is not payable (status={loan.status.value})")

        inst = next((i for i in loan.installments if i.number == installment_number), None)
        if inst is None:
            raise BankError(f"Installment {installment_number} not found on loan {loan_id}")
        if inst.paid:
            raise IdempotencyError(
                f"Installment {installment_number} on loan {loan_id} is already paid"
            )

        total_charge = d_money(inst.total_due + inst.late_fee)
        self.accounts.withdraw(
            loan.account_id,
            total_charge,
            description=f"Loan {loan_id} installment #{inst.number}",
            entry_type="loan_payment",
            enforce_limit=False,
        )

        bank = self.registry.resolve_active_bank(loan.bank_id)
        loan.bank_id = bank.bank_id
        prin_base = self.policy.convert(inst.principal_due, loan.currency, bank.base_currency)
        int_base = self.policy.convert(inst.interest_due, loan.currency, bank.base_currency)
        fee_base = self.policy.convert(inst.late_fee, loan.currency, bank.base_currency)

        bank.total_loans_outstanding = d_money(
            max(Decimal("0.00"), bank.total_loans_outstanding - prin_base)
        )
        bank.reserves = d_money(bank.reserves + prin_base)
        bank.record_interest_income(int_base)
        if fee_base > Decimal("0.00"):
            bank.record_fee_income(fee_base)

        inst.paid = True
        inst.paid_tick = self.clock.now()
        inst.idempotency_key = idempotency_key
        self.used_payment_keys.add(idempotency_key)

        loan.remaining_principal = d_money(
            max(Decimal("0.00"), loan.remaining_principal - inst.principal_due)
        )
        loan.total_interest_paid = d_money(loan.total_interest_paid + inst.interest_due)

        profile = self.get_credit_profile(loan.owner_id)
        if not inst.late_marked:
            profile.on_time_payments += 1
            profile.adjust(+5, f"On-time payment {loan_id} #{inst.number}", self.clock.now())
        else:
            profile.adjust(+2, f"Late payment cleared {loan_id} #{inst.number}", self.clock.now())

        if all(i.paid for i in loan.installments):
            loan.remaining_principal = Decimal("0.00")
            loan.status = LoanStatus.PAID_OFF
            profile.adjust(+15, f"Loan paid off {loan_id}", self.clock.now())
        elif loan.status == LoanStatus.LATE and not any(
            (not i.paid and i.late_marked) for i in loan.installments
        ):
            loan.status = LoanStatus.ACTIVE

        return inst

    def early_payoff(self, loan_id: str, idempotency_key: str) -> Decimal:
        """Pay off remaining principal (plus any unpaid late fees) in one step."""
        if idempotency_key in self.used_payment_keys:
            raise IdempotencyError(f"Duplicate early payoff blocked: {idempotency_key}")
        if loan_id not in self.loans:
            raise BankError(f"Loan {loan_id} not found")
        loan = self.loans[loan_id]
        if loan.status in (LoanStatus.PAID_OFF, LoanStatus.REJECTED):
            raise BankError(f"Loan {loan_id} is not active")

        unpaid_late_fees = d_money(
            sum((i.late_fee for i in loan.installments if not i.paid), Decimal("0.00"))
        )
        payoff_amount = d_money(loan.remaining_principal + unpaid_late_fees)
        self.accounts.withdraw(
            loan.account_id,
            payoff_amount,
            description=f"Early payoff for loan {loan_id}",
            entry_type="loan_early_payoff",
            enforce_limit=False,
        )

        bank = self.registry.resolve_active_bank(loan.bank_id)
        prin_base = self.policy.convert(
            loan.remaining_principal, loan.currency, bank.base_currency
        )
        fee_base = self.policy.convert(unpaid_late_fees, loan.currency, bank.base_currency)
        bank.total_loans_outstanding = d_money(
            max(Decimal("0.00"), bank.total_loans_outstanding - prin_base)
        )
        bank.reserves = d_money(bank.reserves + prin_base)
        if fee_base > Decimal("0.00"):
            bank.record_fee_income(fee_base)

        now = self.clock.now()
        for inst in loan.installments:
            if not inst.paid:
                inst.paid = True
                inst.paid_tick = now
                inst.idempotency_key = idempotency_key

        loan.remaining_principal = Decimal("0.00")
        loan.status = LoanStatus.PAID_OFF
        self.used_payment_keys.add(idempotency_key)
        self.get_credit_profile(loan.owner_id).adjust(
            +20, f"Early payoff {loan_id}", now
        )
        return payoff_amount

    def restructure_loan(
        self,
        loan_id: str,
        new_term_installments: int,
        new_annual_rate: Optional[Any] = None,
        new_interval_ticks: Optional[int] = None,
    ) -> Loan:
        """Restructure remaining principal into a fresh consistent amortization schedule."""
        if loan_id not in self.loans:
            raise BankError(f"Loan {loan_id} not found")
        loan = self.loans[loan_id]
        if loan.status not in (LoanStatus.ACTIVE, LoanStatus.LATE, LoanStatus.RESTRUCTURED):
            raise BankError(f"Loan {loan_id} cannot be restructured (status={loan.status.value})")
        if new_term_installments <= 0:
            raise ValueError("new_term_installments must be positive")

        rate = d_rate(new_annual_rate) if new_annual_rate is not None else loan.annual_rate
        interval = new_interval_ticks if new_interval_ticks is not None else loan.interval_ticks
        new_schedule = build_amortization_schedule(
            principal=loan.remaining_principal,
            annual_rate=rate,
            term_installments=new_term_installments,
            start_tick=self.clock.now(),
            interval_ticks=interval,
        )
        loan.annual_rate = rate
        loan.term_installments = new_term_installments
        loan.interval_ticks = interval
        loan.installments = new_schedule
        loan.restructure_count += 1
        loan.status = LoanStatus.RESTRUCTURED

        profile = self.get_credit_profile(loan.owner_id)
        profile.restructurings += 1
        profile.adjust(-15, f"Loan restructured {loan_id}", self.clock.now())
        return loan

    def process_tick(self, default_threshold_late_count: int = 3) -> List[AriaNotification]:
        """Track overdue installments, apply late fees, score shifts, and defaults."""
        now = self.clock.now()
        emitted: List[AriaNotification] = []
        for loan in self.loans.values():
            if loan.status not in (LoanStatus.ACTIVE, LoanStatus.LATE, LoanStatus.RESTRUCTURED):
                continue

            profile = self.get_credit_profile(loan.owner_id)
            newly_late = 0
            for inst in loan.installments:
                if not inst.paid and not inst.late_marked and now > inst.due_tick:
                    inst.late_marked = True
                    inst.late_fee = d_money(inst.total_due * loan.late_fee_rate)
                    newly_late += 1
                    profile.late_payments += 1
                    profile.adjust(
                        -25, f"Late installment {loan.loan_id} #{inst.number}", now
                    )
                    note = AriaNotification(
                        message_en=(
                            f"Installment #{inst.number} for loan {loan.loan_id} is late. "
                            f"Late fee {inst.late_fee} {loan.currency} applied."
                        ),
                        message_fa=(
                            f"قسط شماره {inst.number} برای وام {loan.loan_id} معوق شده است. "
                            f"جریمه دیرکرد {inst.late_fee} {loan.currency} اعمال شد."
                        ),
                        aria_live="assertive",
                        category="loan_late",
                        tick=now,
                    )
                    self.notifications.append(note)
                    emitted.append(note)

            late_count = sum(1 for i in loan.installments if not i.paid and i.late_marked)
            if late_count > 0 and loan.status != LoanStatus.DEFAULTED:
                loan.status = LoanStatus.LATE

            if late_count >= default_threshold_late_count:
                loan.status = LoanStatus.DEFAULTED
                profile.defaults += 1
                profile.adjust(-100, f"Loan defaulted {loan.loan_id}", now)
                if loan.collateral is not None:
                    loan.collateral.seized = True
                bank = self.registry.resolve_active_bank(loan.bank_id)
                loss_base = self.policy.convert(
                    loan.remaining_principal, loan.currency, bank.base_currency
                )
                bank.record_loss_provision(loss_base)
                self.accounts.restrict_account(
                    loan.account_id,
                    reason=f"Default on loan {loan.loan_id}",
                )
                if self.hooks.on_default_consequence:
                    self.hooks.on_default_consequence(
                        loan.loan_id, loan.owner_id, loan.remaining_principal
                    )
                note = AriaNotification(
                    message_en=(
                        f"Loan {loan.loan_id} entered DEFAULT. Account restricted and credit score reduced."
                    ),
                    message_fa=(
                        f"وام {loan.loan_id} وارد وضعیت نکول شد. حساب محدود و امتیاز اعتباری کاهش یافت."
                    ),
                    aria_live="assertive",
                    category="loan_default",
                    tick=now,
                )
                self.notifications.append(note)
                emitted.append(note)
        return emitted

    def to_dict(self) -> Dict[str, Any]:
        return {
            "loans": {k: v.to_dict() for k, v in self.loans.items()},
            "credit_profiles": {k: v.to_dict() for k, v in self.credit_profiles.items()},
            "used_payment_keys": sorted(self.used_payment_keys),
            "loan_seq": self._loan_seq,
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        registry: BankRegistry,
        accounts: AccountManager,
        policy: MonetaryPolicyAdapter,
        clock: WorldClockAdapter,
        notifications: List[AriaNotification],
        hooks: Optional[ExternalLoanHooks] = None,
    ) -> "LoanManager":
        mgr = cls(
            registry=registry,
            accounts=accounts,
            policy=policy,
            clock=clock,
            notifications=notifications,
            hooks=hooks,
        )
        for lid, ldata in data.get("loans", {}).items():
            mgr.loans[lid] = Loan.from_dict(ldata)
        for oid, pdata in data.get("credit_profiles", {}).items():
            mgr.credit_profiles[oid] = CreditProfile.from_dict(pdata)
        mgr.used_payment_keys = set(data.get("used_payment_keys", []))
        mgr._loan_seq = int(data.get("loan_seq", 0))
        return mgr
