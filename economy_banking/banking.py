"""Central bank, commercial banks, accounts, debit/credit cards, credit score, and loans."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import hashlib
from typing import Dict, List, Mapping, Optional, Tuple

from .accessibility import AnnouncementQueue
from .currency import Money, MoneyInput, to_decimal

SCHEMA_VERSION = 1

ACCOUNT_TYPES: Tuple[str, ...] = ("checking", "savings", "term_deposit")


def _hash_pin(pin: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{pin}".encode("utf-8")).hexdigest()


def _mask_card(card_number: str) -> str:
    digits = "".join(ch for ch in card_number if ch.isdigit())
    return f"****-****-****-{digits[-4:]}" if len(digits) >= 4 else "****"


@dataclass
class CentralBank:
    """Central Bank of Paradise controlling policy rate, reserve ratio, and target inflation."""

    name_en: str = "Central Bank of Paradise"
    name_fa: str = "بانک مرکزی پردایس"
    base_interest_rate: Decimal = Decimal("0.045")  # 4.5% APY
    reserve_ratio: Decimal = Decimal("0.10")  # 10%
    inflation_target: Decimal = Decimal("0.025")  # 2.5%

    def update_policy_rate(self, current_inflation: Decimal) -> Decimal:
        """Simple Taylor-inspired policy rate adjustment."""
        gap = current_inflation - self.inflation_target
        adjusted = self.base_interest_rate + (gap * Decimal("0.5"))
        self.base_interest_rate = max(Decimal("0.005"), min(Decimal("0.25"), adjusted)).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        return self.base_interest_rate

    def to_dict(self) -> Dict[str, str]:
        return {
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "base_interest_rate": str(self.base_interest_rate),
            "reserve_ratio": str(self.reserve_ratio),
            "inflation_target": str(self.inflation_target),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CentralBank":
        return cls(
            name_en=str(data.get("name_en", "Central Bank of Paradise")),
            name_fa=str(data.get("name_fa", "بانک مرکزی پردایس")),
            base_interest_rate=to_decimal(str(data.get("base_interest_rate", "0.045"))),
            reserve_ratio=to_decimal(str(data.get("reserve_ratio", "0.10"))),
            inflation_target=to_decimal(str(data.get("inflation_target", "0.025"))),
        )


@dataclass
class Transaction:
    """Immutable ledger entry on a bank account."""

    tx_id: str
    account_iban: str
    tx_type: str  # deposit | withdraw | transfer_in | transfer_out | interest | autopay | card_purchase | loan
    amount: Money
    balance_after: Money
    description: str
    counterparty: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "tx_id": self.tx_id,
            "account_iban": self.account_iban,
            "tx_type": self.tx_type,
            "amount": self.amount.to_dict(),
            "balance_after": self.balance_after.to_dict(),
            "description": self.description,
            "counterparty": self.counterparty,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Transaction":
        return cls(
            tx_id=str(data["tx_id"]),
            account_iban=str(data["account_iban"]),
            tx_type=str(data["tx_type"]),
            amount=Money.from_dict(data["amount"]),  # type: ignore[arg-type]
            balance_after=Money.from_dict(data["balance_after"]),  # type: ignore[arg-type]
            description=str(data.get("description", "")),
            counterparty=str(data.get("counterparty", "")),
        )


@dataclass
class AutoPayMandate:
    """Recurring automatic bill payment linked to a bank account."""

    mandate_id: str
    label: str
    recipient_iban: str
    amount: Money
    due_day_of_month: int = 1
    active: bool = True

    def to_dict(self) -> Dict[str, object]:
        return {
            "mandate_id": self.mandate_id,
            "label": self.label,
            "recipient_iban": self.recipient_iban,
            "amount": self.amount.to_dict(),
            "due_day_of_month": self.due_day_of_month,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "AutoPayMandate":
        return cls(
            mandate_id=str(data["mandate_id"]),
            label=str(data["label"]),
            recipient_iban=str(data["recipient_iban"]),
            amount=Money.from_dict(data["amount"]),  # type: ignore[arg-type]
            due_day_of_month=int(data.get("due_day_of_month", 1)),
            active=bool(data.get("active", True)),
        )


@dataclass
class BankAccount:
    """Checking, savings, or term-deposit account."""

    iban: str
    owner_id: str
    bank_id: str
    account_type: str  # checking | savings | term_deposit
    balance: Money
    apy: Decimal = Decimal("0")
    term_months: int = 0
    months_elapsed: int = 0
    low_balance_threshold: Money = field(default_factory=lambda: Money("100", "PRD"))
    autopay_mandates: List[AutoPayMandate] = field(default_factory=list)
    ledger: List[Transaction] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "iban": self.iban,
            "owner_id": self.owner_id,
            "bank_id": self.bank_id,
            "account_type": self.account_type,
            "balance": self.balance.to_dict(),
            "apy": str(self.apy),
            "term_months": self.term_months,
            "months_elapsed": self.months_elapsed,
            "low_balance_threshold": self.low_balance_threshold.to_dict(),
            "autopay_mandates": [m.to_dict() for m in self.autopay_mandates],
            "ledger": [t.to_dict() for t in self.ledger],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "BankAccount":
        return cls(
            iban=str(data["iban"]),
            owner_id=str(data["owner_id"]),
            bank_id=str(data["bank_id"]),
            account_type=str(data["account_type"]),
            balance=Money.from_dict(data["balance"]),  # type: ignore[arg-type]
            apy=to_decimal(str(data.get("apy", "0"))),
            term_months=int(data.get("term_months", 0)),
            months_elapsed=int(data.get("months_elapsed", 0)),
            low_balance_threshold=Money.from_dict(data["low_balance_threshold"])  # type: ignore[arg-type]
            if "low_balance_threshold" in data
            else Money("100", "PRD"),
            autopay_mandates=[AutoPayMandate.from_dict(m) for m in data.get("autopay_mandates", [])],  # type: ignore[union-attr]
            ledger=[Transaction.from_dict(t) for t in data.get("ledger", [])],  # type: ignore[union-attr]
        )


@dataclass
class DebitCard:
    """Debit card linked directly to a checking account."""

    card_id: str
    card_number: str
    owner_id: str
    account_iban: str
    pin_hash: str
    daily_limit: Money
    spent_today: Money = field(default_factory=lambda: Money.zero("PRD"))
    frozen: bool = False

    def masked_number(self) -> str:
        return _mask_card(self.card_number)

    def verify_pin(self, pin: str) -> bool:
        return _hash_pin(pin, self.card_id) == self.pin_hash

    def to_dict(self) -> Dict[str, object]:
        return {
            "card_id": self.card_id,
            "card_number": self.card_number,
            "owner_id": self.owner_id,
            "account_iban": self.account_iban,
            "pin_hash": self.pin_hash,
            "daily_limit": self.daily_limit.to_dict(),
            "spent_today": self.spent_today.to_dict(),
            "frozen": self.frozen,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "DebitCard":
        return cls(
            card_id=str(data["card_id"]),
            card_number=str(data["card_number"]),
            owner_id=str(data["owner_id"]),
            account_iban=str(data["account_iban"]),
            pin_hash=str(data["pin_hash"]),
            daily_limit=Money.from_dict(data["daily_limit"]),  # type: ignore[arg-type]
            spent_today=Money.from_dict(data["spent_today"]),  # type: ignore[arg-type]
            frozen=bool(data.get("frozen", False)),
        )


@dataclass
class CreditCardStatement:
    """Monthly billing statement for a credit card."""

    statement_id: str
    card_id: str
    period: str
    previous_balance: Money
    interest_charged: Money
    late_fee_charged: Money
    new_balance: Money
    minimum_payment: Money
    due_in_days: int = 21

    def to_dict(self) -> Dict[str, object]:
        return {
            "statement_id": self.statement_id,
            "card_id": self.card_id,
            "period": self.period,
            "previous_balance": self.previous_balance.to_dict(),
            "interest_charged": self.interest_charged.to_dict(),
            "late_fee_charged": self.late_fee_charged.to_dict(),
            "new_balance": self.new_balance.to_dict(),
            "minimum_payment": self.minimum_payment.to_dict(),
            "due_in_days": self.due_in_days,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CreditCardStatement":
        return cls(
            statement_id=str(data["statement_id"]),
            card_id=str(data["card_id"]),
            period=str(data["period"]),
            previous_balance=Money.from_dict(data["previous_balance"]),  # type: ignore[arg-type]
            interest_charged=Money.from_dict(data["interest_charged"]),  # type: ignore[arg-type]
            late_fee_charged=Money.from_dict(data["late_fee_charged"]),  # type: ignore[arg-type]
            new_balance=Money.from_dict(data["new_balance"]),  # type: ignore[arg-type]
            minimum_payment=Money.from_dict(data["minimum_payment"]),  # type: ignore[arg-type]
            due_in_days=int(data.get("due_in_days", 21)),
        )


@dataclass
class CreditCard:
    """Revolving credit card with APR, minimum payment, freeze, and late fee tracking."""

    card_id: str
    card_number: str
    owner_id: str
    bank_id: str
    pin_hash: str
    credit_limit: Money
    current_balance: Money = field(default_factory=lambda: Money.zero("PRD"))
    statement_balance: Money = field(default_factory=lambda: Money.zero("PRD"))
    minimum_payment_due: Money = field(default_factory=lambda: Money.zero("PRD"))
    paid_since_statement: Money = field(default_factory=lambda: Money.zero("PRD"))
    apr: Decimal = Decimal("0.22")  # 22% APR
    late_fee: Money = field(default_factory=lambda: Money("35", "PRD"))
    billing_cycle_day: int = 1
    frozen: bool = False
    missed_payments: int = 0
    on_time_payments: int = 0
    age_months: int = 1
    statements: List[CreditCardStatement] = field(default_factory=list)

    def masked_number(self) -> str:
        return _mask_card(self.card_number)

    def verify_pin(self, pin: str) -> bool:
        return _hash_pin(pin, self.card_id) == self.pin_hash

    def available_credit(self) -> Money:
        avail = max(Decimal("0"), self.credit_limit.amount - self.current_balance.amount)
        return Money(avail, self.credit_limit.currency, self.credit_limit.decimals)

    def utilization_ratio(self) -> Decimal:
        if self.credit_limit.amount <= 0:
            return Decimal("1")
        return (self.current_balance.amount / self.credit_limit.amount).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "card_id": self.card_id,
            "card_number": self.card_number,
            "owner_id": self.owner_id,
            "bank_id": self.bank_id,
            "pin_hash": self.pin_hash,
            "credit_limit": self.credit_limit.to_dict(),
            "current_balance": self.current_balance.to_dict(),
            "statement_balance": self.statement_balance.to_dict(),
            "minimum_payment_due": self.minimum_payment_due.to_dict(),
            "paid_since_statement": self.paid_since_statement.to_dict(),
            "apr": str(self.apr),
            "late_fee": self.late_fee.to_dict(),
            "billing_cycle_day": self.billing_cycle_day,
            "frozen": self.frozen,
            "missed_payments": self.missed_payments,
            "on_time_payments": self.on_time_payments,
            "age_months": self.age_months,
            "statements": [s.to_dict() for s in self.statements],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CreditCard":
        return cls(
            card_id=str(data["card_id"]),
            card_number=str(data["card_number"]),
            owner_id=str(data["owner_id"]),
            bank_id=str(data["bank_id"]),
            pin_hash=str(data["pin_hash"]),
            credit_limit=Money.from_dict(data["credit_limit"]),  # type: ignore[arg-type]
            current_balance=Money.from_dict(data["current_balance"]),  # type: ignore[arg-type]
            statement_balance=Money.from_dict(data["statement_balance"]),  # type: ignore[arg-type]
            minimum_payment_due=Money.from_dict(data["minimum_payment_due"]),  # type: ignore[arg-type]
            paid_since_statement=Money.from_dict(data["paid_since_statement"]),  # type: ignore[arg-type]
            apr=to_decimal(str(data.get("apr", "0.22"))),
            late_fee=Money.from_dict(data["late_fee"]) if "late_fee" in data else Money("35", "PRD"),  # type: ignore[arg-type]
            billing_cycle_day=int(data.get("billing_cycle_day", 1)),
            frozen=bool(data.get("frozen", False)),
            missed_payments=int(data.get("missed_payments", 0)),
            on_time_payments=int(data.get("on_time_payments", 0)),
            age_months=int(data.get("age_months", 1)),
            statements=[CreditCardStatement.from_dict(s) for s in data.get("statements", [])],  # type: ignore[union-attr]
        )


@dataclass
class Loan:
    """Installment loan or mortgage with exact Decimal amortization schedule."""

    loan_id: str
    borrower_id: str
    bank_id: str
    loan_type: str  # personal | mortgage | business | auto | student
    principal: Money
    remaining_principal: Money
    annual_apr: Decimal
    term_months: int
    months_paid: int = 0
    monthly_payment: Money = field(default_factory=lambda: Money.zero("PRD"))
    overdue_count: int = 0
    is_paid_off: bool = False

    def __post_init__(self) -> None:
        if self.monthly_payment.amount == 0 and self.principal.amount > 0 and self.term_months > 0:
            self.monthly_payment = self.calculate_monthly_payment(
                self.principal, self.annual_apr, self.term_months
            )

    @staticmethod
    def calculate_monthly_payment(principal: Money, annual_apr: Decimal, term_months: int) -> Money:
        if term_months <= 0:
            raise ValueError("term_months must be positive.")
        if annual_apr <= 0:
            return principal / term_months
        r = annual_apr / Decimal("12")
        factor = (Decimal("1") + r) ** term_months
        payment = principal.amount * (r * factor) / (factor - Decimal("1"))
        return Money(payment, principal.currency, principal.decimals)

    def amortization_schedule(self) -> List[Dict[str, str]]:
        """Generate full month-by-month principal & interest amortization schedule."""
        schedule: List[Dict[str, str]] = []
        balance = self.principal.amount
        r = self.annual_apr / Decimal("12")
        pmt = self.monthly_payment.amount
        cur = self.principal.currency
        for month in range(1, self.term_months + 1):
            interest = (balance * r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if month == self.term_months:
                principal_part = balance
                total_pmt = principal_part + interest
            else:
                principal_part = min(balance, pmt - interest)
                total_pmt = principal_part + interest
            balance = max(Decimal("0"), balance - principal_part)
            schedule.append(
                {
                    "month": str(month),
                    "payment": str(Money(total_pmt, cur).amount),
                    "principal": str(Money(principal_part, cur).amount),
                    "interest": str(Money(interest, cur).amount),
                    "remaining_balance": str(Money(balance, cur).amount),
                }
            )
        return schedule

    def to_dict(self) -> Dict[str, object]:
        return {
            "loan_id": self.loan_id,
            "borrower_id": self.borrower_id,
            "bank_id": self.bank_id,
            "loan_type": self.loan_type,
            "principal": self.principal.to_dict(),
            "remaining_principal": self.remaining_principal.to_dict(),
            "annual_apr": str(self.annual_apr),
            "term_months": self.term_months,
            "months_paid": self.months_paid,
            "monthly_payment": self.monthly_payment.to_dict(),
            "overdue_count": self.overdue_count,
            "is_paid_off": self.is_paid_off,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Loan":
        return cls(
            loan_id=str(data["loan_id"]),
            borrower_id=str(data["borrower_id"]),
            bank_id=str(data["bank_id"]),
            loan_type=str(data.get("loan_type", "personal")),
            principal=Money.from_dict(data["principal"]),  # type: ignore[arg-type]
            remaining_principal=Money.from_dict(data["remaining_principal"]),  # type: ignore[arg-type]
            annual_apr=to_decimal(str(data["annual_apr"])),
            term_months=int(data["term_months"]),
            months_paid=int(data.get("months_paid", 0)),
            monthly_payment=Money.from_dict(data["monthly_payment"]),  # type: ignore[arg-type]
            overdue_count=int(data.get("overdue_count", 0)),
            is_paid_off=bool(data.get("is_paid_off", False)),
        )


@dataclass
class Bank:
    """Commercial bank operating across Paradise provinces/states."""

    bank_id: str
    name_en: str
    name_fa: str
    province_id: str = "PROV-001"
    savings_apy_spread: Decimal = Decimal("0.00")
    loan_apr_spread: Decimal = Decimal("0.035")

    def to_dict(self) -> Dict[str, str]:
        return {
            "bank_id": self.bank_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "province_id": self.province_id,
            "savings_apy_spread": str(self.savings_apy_spread),
            "loan_apr_spread": str(self.loan_apr_spread),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Bank":
        return cls(
            bank_id=str(data["bank_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            province_id=str(data.get("province_id", "PROV-001")),
            savings_apy_spread=to_decimal(str(data.get("savings_apy_spread", "0.00"))),
            loan_apr_spread=to_decimal(str(data.get("loan_apr_spread", "0.035"))),
        )


class BankingSystem:
    """Coordinates Central Bank, commercial banks, accounts, cards, credit scores, and loans."""

    def __init__(
        self,
        *,
        central_bank: Optional[CentralBank] = None,
        announcements: Optional[AnnouncementQueue] = None,
        large_deposit_threshold: Money = Money("5000", "PRD"),
    ) -> None:
        self.central_bank = central_bank or CentralBank()
        self.announcements = announcements
        self.large_deposit_threshold = large_deposit_threshold
        self.banks: Dict[str, Bank] = {
            "BANK-001": Bank("BANK-001", "Bank of Paradise", "بانک پردایس", "PROV-001", Decimal("0.005"), Decimal("0.030")),
            "BANK-002": Bank("BANK-002", "National Commerce Bank", "بانک تجارت ملی", "PROV-002", Decimal("0.010"), Decimal("0.035")),
            "BANK-003": Bank("BANK-003", "State Savings & Trust", "بانک پس‌انداز ایالتی", "STATE-001", Decimal("0.015"), Decimal("0.040")),
        }
        self.accounts: Dict[str, BankAccount] = {}
        self.debit_cards: Dict[str, DebitCard] = {}
        self.credit_cards: Dict[str, CreditCard] = {}
        self.loans: Dict[str, Loan] = {}
        self._seq: int = 1

    def _next_num(self) -> int:
        n = self._seq
        self._seq += 1
        return n

    def _emit(self, event_key: str, **kwargs: object) -> None:
        if self.announcements is not None:
            self.announcements.emit(event_key, **kwargs)

    def _generate_iban(self, bank_id: str) -> str:
        n = self._next_num()
        bnum = int("".join(ch for ch in bank_id if ch.isdigit()) or "1")
        return f"PR{bnum % 99:02d}-{bnum:04d}-{(n // 10000) % 10000:04d}-{n % 10000:04d}"

    def _record_tx(
        self,
        account: BankAccount,
        tx_type: str,
        amount: Money,
        description: str,
        counterparty: str = "",
    ) -> Transaction:
        tx = Transaction(
            tx_id=f"TX-{self._next_num():08d}",
            account_iban=account.iban,
            tx_type=tx_type,
            amount=amount,
            balance_after=account.balance,
            description=description,
            counterparty=counterparty,
        )
        account.ledger.append(tx)
        return tx

    def open_account(
        self,
        owner_id: str,
        *,
        bank_id: str = "BANK-001",
        account_type: str = "checking",
        initial_deposit: Optional[Money] = None,
        currency: str = "PRD",
        term_months: int = 0,
    ) -> BankAccount:
        if account_type not in ACCOUNT_TYPES:
            raise ValueError(f"Invalid account_type: {account_type!r}")
        if bank_id not in self.banks:
            raise ValueError(f"Unknown bank_id: {bank_id!r}")
        bank = self.banks[bank_id]
        base = self.central_bank.base_interest_rate
        if account_type == "savings":
            apy = base + bank.savings_apy_spread
        elif account_type == "term_deposit":
            apy = base + bank.savings_apy_spread + Decimal("0.025")
            if term_months <= 0:
                term_months = 12
        else:
            apy = Decimal("0")
        bal = initial_deposit if initial_deposit is not None else Money.zero(currency)
        iban = self._generate_iban(bank_id)
        acc = BankAccount(
            iban=iban,
            owner_id=owner_id,
            bank_id=bank_id,
            account_type=account_type,
            balance=bal,
            apy=apy,
            term_months=term_months,
            low_balance_threshold=Money("100", bal.currency),
        )
        self.accounts[iban] = acc
        if bal.amount > 0:
            self._record_tx(acc, "deposit", bal, "Initial deposit")
        return acc

    def deposit(self, iban: str, amount: Money, description: str = "Deposit") -> Transaction:
        if amount.amount <= 0:
            raise ValueError("Deposit must be positive.")
        acc = self.accounts[iban]
        acc.balance = acc.balance + amount
        tx = self._record_tx(acc, "deposit", amount, description)
        if amount.currency == self.large_deposit_threshold.currency and amount >= self.large_deposit_threshold:
            self._emit("large_deposit", account=acc.iban, amount=amount.format("fa"))
        return tx

    def withdraw(self, iban: str, amount: Money, description: str = "Withdrawal") -> Transaction:
        if amount.amount <= 0:
            raise ValueError("Withdrawal must be positive.")
        acc = self.accounts[iban]
        if acc.account_type == "term_deposit" and acc.months_elapsed < acc.term_months:
            raise ValueError("Term deposit has not matured yet.")
        if acc.balance < amount:
            self._emit("low_balance", account=acc.iban, balance=acc.balance.format("fa"))
            raise ValueError(f"Insufficient funds in {iban}: have {acc.balance}, need {amount}.")
        acc.balance = acc.balance - amount
        tx = self._record_tx(acc, "withdraw", amount, description)
        if acc.balance < acc.low_balance_threshold:
            self._emit("low_balance", account=acc.iban, balance=acc.balance.format("fa"))
        return tx

    def transfer(
        self,
        from_iban: str,
        to_iban: str,
        amount: Money,
        description: str = "IBAN Transfer",
    ) -> Tuple[Transaction, Transaction]:
        if from_iban == to_iban:
            raise ValueError("Cannot transfer to the same account.")
        src = self.accounts[from_iban]
        dst = self.accounts[to_iban]
        if src.balance < amount:
            raise ValueError(f"Insufficient funds in {from_iban}.")
        src.balance = src.balance - amount
        dst.balance = dst.balance + amount
        tx_out = self._record_tx(src, "transfer_out", amount, description, counterparty=to_iban)
        tx_in = self._record_tx(dst, "transfer_in", amount, description, counterparty=from_iban)
        self._emit("transfer_sent", amount=amount.format("en"), sender=from_iban, receiver=to_iban)
        if src.balance < src.low_balance_threshold:
            self._emit("low_balance", account=src.iban, balance=src.balance.format("en"))
        return tx_out, tx_in

    def add_autopay(
        self, iban: str, label: str, recipient_iban: str, amount: Money, due_day_of_month: int = 1
    ) -> AutoPayMandate:
        acc = self.accounts[iban]
        mandate = AutoPayMandate(
            mandate_id=f"AP-{self._next_num():05d}",
            label=label,
            recipient_iban=recipient_iban,
            amount=amount,
            due_day_of_month=due_day_of_month,
        )
        acc.autopay_mandates.append(mandate)
        return mandate

    def issue_debit_card(
        self, owner_id: str, account_iban: str, pin: str = "1234", daily_limit: Optional[Money] = None
    ) -> DebitCard:
        acc = self.accounts[account_iban]
        n = self._next_num()
        card_id = f"DC-{n:05d}"
        card_number = f"4532{n:012d}"
        card = DebitCard(
            card_id=card_id,
            card_number=card_number,
            owner_id=owner_id,
            account_iban=account_iban,
            pin_hash=_hash_pin(pin, card_id),
            daily_limit=daily_limit or Money("2000", acc.balance.currency),
        )
        self.debit_cards[card_id] = card
        return card

    def issue_credit_card(
        self,
        owner_id: str,
        *,
        bank_id: str = "BANK-001",
        pin: str = "1234",
        credit_limit: Optional[Money] = None,
        apr: MoneyInput = Decimal("0.22"),
        late_fee: Optional[Money] = None,
        billing_cycle_day: int = 1,
    ) -> CreditCard:
        n = self._next_num()
        card_id = f"CC-{n:05d}"
        card_number = f"5412{n:012d}"
        card = CreditCard(
            card_id=card_id,
            card_number=card_number,
            owner_id=owner_id,
            bank_id=bank_id,
            pin_hash=_hash_pin(pin, card_id),
            credit_limit=credit_limit or Money("3000", "PRD"),
            apr=to_decimal(apr),
            late_fee=late_fee or Money("35", "PRD"),
            billing_cycle_day=billing_cycle_day,
        )
        self.credit_cards[card_id] = card
        return card

    def set_card_frozen(self, card_id: str, frozen: bool) -> None:
        if card_id in self.debit_cards:
            card = self.debit_cards[card_id]
            card.frozen = frozen
            self._emit("card_frozen" if frozen else "card_unfrozen", card=card.masked_number())
        elif card_id in self.credit_cards:
            cc = self.credit_cards[card_id]
            cc.frozen = frozen
            self._emit("card_frozen" if frozen else "card_unfrozen", card=cc.masked_number())
        else:
            raise KeyError(f"Unknown card_id: {card_id}")

    def debit_purchase(self, card_id: str, amount: Money, pin: str, merchant: str = "Store") -> bool:
        card = self.debit_cards[card_id]
        masked = card.masked_number()
        if card.frozen:
            self._emit("card_declined", card=masked, reason="card is frozen")
            return False
        if not card.verify_pin(pin):
            self._emit("card_declined", card=masked, reason="invalid PIN")
            return False
        if card.spent_today + amount > card.daily_limit:
            self._emit("card_declined", card=masked, reason="daily limit exceeded")
            return False
        acc = self.accounts[card.account_iban]
        if acc.balance < amount:
            self._emit("card_declined", card=masked, reason="insufficient funds")
            return False
        acc.balance = acc.balance - amount
        card.spent_today = card.spent_today + amount
        self._record_tx(acc, "card_purchase", amount, f"Debit purchase at {merchant}", merchant)
        self._emit("card_approved", card=masked, amount=amount.format("en"))
        return True

    def credit_purchase(self, card_id: str, amount: Money, pin: str, merchant: str = "Store") -> bool:
        cc = self.credit_cards[card_id]
        masked = cc.masked_number()
        if cc.frozen:
            self._emit("card_declined", card=masked, reason="card is frozen")
            return False
        if not cc.verify_pin(pin):
            self._emit("card_declined", card=masked, reason="invalid PIN")
            return False
        if cc.current_balance + amount > cc.credit_limit:
            self._emit("card_declined", card=masked, reason="credit limit exceeded")
            return False
        cc.current_balance = cc.current_balance + amount
        self._emit("card_approved", card=masked, amount=amount.format("en"))
        return True

    def pay_credit_card(self, card_id: str, amount: Money, from_iban: Optional[str] = None) -> Money:
        cc = self.credit_cards[card_id]
        pay = min(amount, cc.current_balance)
        if pay.amount <= 0:
            return Money.zero(cc.credit_limit.currency)
        if from_iban is not None:
            self.withdraw(from_iban, pay, f"Credit card payment {cc.masked_number()}")
        cc.current_balance = cc.current_balance - pay
        cc.paid_since_statement = cc.paid_since_statement + pay
        return pay

    def run_credit_card_cycle(self, period: str) -> List[CreditCardStatement]:
        """Generate monthly statements, apply APR interest and late fees."""
        statements: List[CreditCardStatement] = []
        for cc in self.credit_cards.values():
            cc.age_months += 1
            prev_bal = cc.current_balance
            late_fee_applied = Money.zero(cc.credit_limit.currency)
            if cc.minimum_payment_due.amount > 0:
                if cc.paid_since_statement < cc.minimum_payment_due:
                    cc.missed_payments += 1
                    late_fee_applied = cc.late_fee
                    cc.current_balance = cc.current_balance + late_fee_applied
                    self._emit("card_late_fee", card=cc.masked_number(), amount=late_fee_applied.format("en"))
                else:
                    cc.on_time_payments += 1

            interest_charged = Money.zero(cc.credit_limit.currency)
            if cc.statement_balance.amount > 0 and cc.paid_since_statement < cc.statement_balance:
                revolving = cc.statement_balance - cc.paid_since_statement
                monthly_rate = cc.apr / Decimal("12")
                interest_charged = revolving * monthly_rate
                cc.current_balance = cc.current_balance + interest_charged

            cc.statement_balance = cc.current_balance
            if cc.statement_balance.amount > 0:
                min_pct = cc.statement_balance * Decimal("0.05")
                min_floor = min(cc.statement_balance, Money("25", cc.credit_limit.currency))
                cc.minimum_payment_due = max(min_pct, min_floor)
            else:
                cc.minimum_payment_due = Money.zero(cc.credit_limit.currency)
            cc.paid_since_statement = Money.zero(cc.credit_limit.currency)

            stmt = CreditCardStatement(
                statement_id=f"STMT-{self._next_num():06d}",
                card_id=cc.card_id,
                period=period,
                previous_balance=prev_bal,
                interest_charged=interest_charged,
                late_fee_charged=late_fee_applied,
                new_balance=cc.statement_balance,
                minimum_payment=cc.minimum_payment_due,
            )
            cc.statements.append(stmt)
            statements.append(stmt)
            if stmt.new_balance.amount > 0:
                self._emit(
                    "card_statement",
                    card=cc.masked_number(),
                    balance=stmt.new_balance.format("en"),
                    min_payment=stmt.minimum_payment.format("en"),
                )
        return statements

    def calculate_credit_score(self, owner_id: str) -> int:
        """Calculate deterministic credit score in the range 300..850."""
        cards = [c for c in self.credit_cards.values() if c.owner_id == owner_id]
        loans = [ln for ln in self.loans.values() if ln.borrower_id == owner_id]

        if not cards and not loans:
            return 650

        on_time = sum(c.on_time_payments for c in cards) + sum(ln.months_paid for ln in loans)
        missed = sum(c.missed_payments for c in cards) + sum(ln.overdue_count for ln in loans)
        total_events = on_time + missed
        payment_ratio = (on_time / total_events) if total_events > 0 else 0.90
        payment_score = int(round(payment_ratio * 192)) - min(missed * 45, 180)

        total_limit = sum((c.credit_limit.amount for c in cards), Decimal("0"))
        total_bal = sum((c.current_balance.amount for c in cards), Decimal("0"))
        if total_limit > 0:
            util = float(total_bal / total_limit)
            if util <= 0.10:
                util_score = 165
            elif util <= 0.30:
                util_score = 140
            elif util <= 0.50:
                util_score = 100
            elif util <= 0.80:
                util_score = 55
            else:
                util_score = 15
        else:
            util_score = 110

        max_age = max([c.age_months for c in cards] + [ln.months_paid for ln in loans] + [1])
        age_score = min(82, max_age * 4)

        mix_types = len({ln.loan_type for ln in loans}) + (1 if cards else 0)
        mix_score = min(55, mix_types * 18)

        raw = 356 + payment_score + util_score + age_score + mix_score
        return max(300, min(850, raw))

    def apply_for_loan(
        self,
        borrower_id: str,
        principal: Money,
        term_months: int,
        *,
        annual_income: Money,
        bank_id: str = "BANK-001",
        loan_type: str = "personal",
        deposit_iban: Optional[str] = None,
        min_credit_score: int = 580,
    ) -> Optional[Loan]:
        score = self.calculate_credit_score(borrower_id)
        if score < min_credit_score:
            self._emit("loan_rejected", reason=f"credit score {score} below minimum {min_credit_score}")
            return None
        bank = self.banks[bank_id]
        score_discount = Decimal("0.015") if score >= 740 else Decimal("0")
        apr = max(
            Decimal("0.02"),
            self.central_bank.base_interest_rate + bank.loan_apr_spread - score_discount,
        )
        est_pmt = Loan.calculate_monthly_payment(principal, apr, term_months)
        monthly_income = annual_income / 12
        existing_pmts = sum(
            (ln.monthly_payment for ln in self.loans.values() if ln.borrower_id == borrower_id and not ln.is_paid_off),
            Money.zero(principal.currency),
        )
        if monthly_income.amount <= 0 or (existing_pmts + est_pmt).amount > monthly_income.amount * Decimal("0.45"):
            self._emit("loan_rejected", reason="debt-to-income ratio exceeds 45%")
            return None
        loan = Loan(
            loan_id=f"LN-{self._next_num():05d}",
            borrower_id=borrower_id,
            bank_id=bank_id,
            loan_type=loan_type,
            principal=principal,
            remaining_principal=principal,
            annual_apr=apr,
            term_months=term_months,
            monthly_payment=est_pmt,
        )
        self.loans[loan.loan_id] = loan
        if deposit_iban is not None:
            self.deposit(deposit_iban, principal, f"Loan disbursement {loan.loan_id}")
        self._emit("loan_approved", loan_id=loan.loan_id, amount=principal.format("en"))
        return loan

    def pay_loan_installment(self, loan_id: str, from_iban: Optional[str] = None) -> Money:
        loan = self.loans[loan_id]
        if loan.is_paid_off:
            return Money.zero(loan.principal.currency)
        monthly_rate = loan.annual_apr / Decimal("12")
        interest = loan.remaining_principal * monthly_rate
        total_due = min(loan.monthly_payment, loan.remaining_principal + interest)
        if from_iban is not None:
            acc = self.accounts[from_iban]
            if acc.balance < total_due:
                loan.overdue_count += 1
                self._emit("loan_overdue", loan_id=loan.loan_id, amount=total_due.format("en"))
                return Money.zero(loan.principal.currency)
            self.withdraw(from_iban, total_due, f"Loan installment {loan.loan_id}")
        principal_part = max(Money.zero(loan.principal.currency), total_due - interest)
        loan.remaining_principal = max(Money.zero(loan.principal.currency), loan.remaining_principal - principal_part)
        loan.months_paid += 1
        if loan.remaining_principal.amount <= Decimal("0.01"):
            loan.remaining_principal = Money.zero(loan.principal.currency)
            loan.is_paid_off = True
        self._emit(
            "loan_payment",
            loan_id=loan.loan_id,
            amount=total_due.format("en"),
            remaining=loan.remaining_principal.format("en"),
        )
        return total_due

    def accrue_monthly_interest(self) -> List[Money]:
        accrued: List[Money] = []
        for acc in self.accounts.values():
            if acc.account_type in ("savings", "term_deposit") and acc.apy > 0 and acc.balance.amount > 0:
                monthly_rate = acc.apy / Decimal("12")
                interest = acc.balance * monthly_rate
                if interest.amount > 0:
                    acc.balance = acc.balance + interest
                    self._record_tx(acc, "interest", interest, "Monthly interest accrual")
                    self._emit("interest_accrued", account=acc.iban, amount=interest.format("en"))
                    accrued.append(interest)
            if acc.account_type == "term_deposit":
                acc.months_elapsed += 1
        return accrued

    def process_autopay_day(self, day_of_month: int) -> int:
        paid = 0
        for acc in self.accounts.values():
            for mandate in acc.autopay_mandates:
                if mandate.active and mandate.due_day_of_month == day_of_month:
                    if acc.balance >= mandate.amount and mandate.recipient_iban in self.accounts:
                        self.transfer(acc.iban, mandate.recipient_iban, mandate.amount, f"Auto-pay: {mandate.label}")
                        self._emit(
                            "utility_autopay",
                            label=mandate.label,
                            amount=mandate.amount.format("en"),
                            account=acc.iban,
                        )
                        paid += 1
                    else:
                        self._emit("low_balance", account=acc.iban, balance=acc.balance.format("en"))
        return paid

    def reset_daily_card_limits(self) -> None:
        for card in self.debit_cards.values():
            card.spent_today = Money.zero(card.daily_limit.currency)

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "central_bank": self.central_bank.to_dict(),
            "large_deposit_threshold": self.large_deposit_threshold.to_dict(),
            "banks": {k: v.to_dict() for k, v in self.banks.items()},
            "accounts": {k: v.to_dict() for k, v in self.accounts.items()},
            "debit_cards": {k: v.to_dict() for k, v in self.debit_cards.items()},
            "credit_cards": {k: v.to_dict() for k, v in self.credit_cards.items()},
            "loans": {k: v.to_dict() for k, v in self.loans.items()},
            "seq": self._seq,
        }

    @classmethod
    def from_dict(
        cls, data: Mapping[str, object], announcements: Optional[AnnouncementQueue] = None
    ) -> "BankingSystem":
        cb = CentralBank.from_dict(data["central_bank"]) if "central_bank" in data else CentralBank()  # type: ignore[arg-type]
        threshold = (
            Money.from_dict(data["large_deposit_threshold"])  # type: ignore[arg-type]
            if "large_deposit_threshold" in data
            else Money("5000", "PRD")
        )
        bs = cls(central_bank=cb, announcements=announcements, large_deposit_threshold=threshold)
        raw_banks = data.get("banks", {})
        if isinstance(raw_banks, Mapping) and raw_banks:
            bs.banks = {k: Bank.from_dict(v) for k, v in raw_banks.items()}
        bs.accounts = {k: BankAccount.from_dict(v) for k, v in data.get("accounts", {}).items()}  # type: ignore[union-attr]
        bs.debit_cards = {k: DebitCard.from_dict(v) for k, v in data.get("debit_cards", {}).items()}  # type: ignore[union-attr]
        bs.credit_cards = {k: CreditCard.from_dict(v) for k, v in data.get("credit_cards", {}).items()}  # type: ignore[union-attr]
        bs.loans = {k: Loan.from_dict(v) for k, v in data.get("loans", {}).items()}  # type: ignore[union-attr]
        bs._seq = int(data.get("seq", 1))
        return bs
