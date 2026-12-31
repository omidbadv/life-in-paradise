"""Section 3: Savings & Interest (savings.py).

Supports deposit term plans, configurable interest rules, periodic interest
payouts on game clock ticks, early-withdrawal rules & penalty, maturity
tracking with voice-ready aria-live notifications, household vs business
options, and NPC saving behavior hooks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .accounts import AccountManager
from .banks import BankRegistry
from .types import (
    AriaNotification,
    BankError,
    DepositStatus,
    MonetaryPolicyAdapter,
    WorldClockAdapter,
    d_money,
    d_rate,
    money_str,
    rate_str,
)


@dataclass
class DepositPlan:
    plan_id: str
    name: str
    term_ticks: int
    payout_interval_ticks: int
    annual_rate: Decimal
    early_withdrawal_penalty_rate: Decimal = Decimal("0.0200")
    min_principal: Decimal = Decimal("100.00")
    audience: str = "household"  # "household" or "business"
    ticks_per_year: int = 8640  # 360 * 24

    def __post_init__(self) -> None:
        self.annual_rate = d_rate(self.annual_rate)
        self.early_withdrawal_penalty_rate = d_rate(self.early_withdrawal_penalty_rate)
        self.min_principal = d_money(self.min_principal)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "name": self.name,
            "term_ticks": self.term_ticks,
            "payout_interval_ticks": self.payout_interval_ticks,
            "annual_rate": rate_str(self.annual_rate),
            "early_withdrawal_penalty_rate": rate_str(self.early_withdrawal_penalty_rate),
            "min_principal": money_str(self.min_principal),
            "audience": self.audience,
            "ticks_per_year": self.ticks_per_year,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DepositPlan":
        return cls(
            plan_id=str(data["plan_id"]),
            name=str(data["name"]),
            term_ticks=int(data["term_ticks"]),
            payout_interval_ticks=int(data["payout_interval_ticks"]),
            annual_rate=data["annual_rate"],
            early_withdrawal_penalty_rate=data.get("early_withdrawal_penalty_rate", "0.0200"),
            min_principal=data.get("min_principal", "100.00"),
            audience=str(data.get("audience", "household")),
            ticks_per_year=int(data.get("ticks_per_year", 8640)),
        )


@dataclass
class TermDeposit:
    deposit_id: str
    plan_id: str
    account_id: str
    bank_id: str
    owner_id: str
    principal: Decimal
    currency: str
    annual_rate: Decimal
    early_withdrawal_penalty_rate: Decimal
    start_tick: int
    maturity_tick: int
    payout_interval_ticks: int
    last_payout_tick: int
    accrued_interest_paid: Decimal = Decimal("0.00")
    audience: str = "household"
    status: DepositStatus = DepositStatus.ACTIVE
    penalty_charged: Decimal = Decimal("0.00")
    ticks_per_year: int = 8640

    def __post_init__(self) -> None:
        self.principal = d_money(self.principal)
        self.annual_rate = d_rate(self.annual_rate)
        self.early_withdrawal_penalty_rate = d_rate(self.early_withdrawal_penalty_rate)
        self.accrued_interest_paid = d_money(self.accrued_interest_paid)
        self.penalty_charged = d_money(self.penalty_charged)

    def calculate_period_interest(self, ticks_elapsed: int) -> Decimal:
        if ticks_elapsed <= 0:
            return Decimal("0.00")
        raw = (
            self.principal
            * self.annual_rate
            * Decimal(ticks_elapsed)
            / Decimal(self.ticks_per_year)
        )
        return d_money(raw)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "deposit_id": self.deposit_id,
            "plan_id": self.plan_id,
            "account_id": self.account_id,
            "bank_id": self.bank_id,
            "owner_id": self.owner_id,
            "principal": money_str(self.principal),
            "currency": self.currency,
            "annual_rate": rate_str(self.annual_rate),
            "early_withdrawal_penalty_rate": rate_str(self.early_withdrawal_penalty_rate),
            "start_tick": self.start_tick,
            "maturity_tick": self.maturity_tick,
            "payout_interval_ticks": self.payout_interval_ticks,
            "last_payout_tick": self.last_payout_tick,
            "accrued_interest_paid": money_str(self.accrued_interest_paid),
            "audience": self.audience,
            "status": self.status.value,
            "penalty_charged": money_str(self.penalty_charged),
            "ticks_per_year": self.ticks_per_year,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TermDeposit":
        return cls(
            deposit_id=str(data["deposit_id"]),
            plan_id=str(data["plan_id"]),
            account_id=str(data["account_id"]),
            bank_id=str(data["bank_id"]),
            owner_id=str(data["owner_id"]),
            principal=data["principal"],
            currency=str(data["currency"]),
            annual_rate=data["annual_rate"],
            early_withdrawal_penalty_rate=data["early_withdrawal_penalty_rate"],
            start_tick=int(data["start_tick"]),
            maturity_tick=int(data["maturity_tick"]),
            payout_interval_ticks=int(data["payout_interval_ticks"]),
            last_payout_tick=int(data["last_payout_tick"]),
            accrued_interest_paid=data.get("accrued_interest_paid", "0.00"),
            audience=str(data.get("audience", "household")),
            status=DepositStatus(data.get("status", "active")),
            penalty_charged=data.get("penalty_charged", "0.00"),
            ticks_per_year=int(data.get("ticks_per_year", 8640)),
        )


class SavingsManager:
    """Manages deposit plans, periodic interest payouts, early withdrawals, and maturity."""

    def __init__(
        self,
        registry: BankRegistry,
        accounts: AccountManager,
        policy: MonetaryPolicyAdapter,
        clock: WorldClockAdapter,
        notifications: List[AriaNotification],
    ) -> None:
        self.registry = registry
        self.accounts = accounts
        self.policy = policy
        self.clock = clock
        self.notifications = notifications
        self.plans: Dict[str, DepositPlan] = {}
        self.deposits: Dict[str, TermDeposit] = {}
        self._dep_seq: int = 0

    def _next_deposit_id(self) -> str:
        self._dep_seq += 1
        return f"DEP-{self._dep_seq:06d}"

    def register_plan(self, plan: DepositPlan) -> DepositPlan:
        self.plans[plan.plan_id] = plan
        return plan

    def open_deposit(
        self,
        plan_id: str,
        account_id: str,
        owner_id: str,
        principal: Any,
        bonus_rate: Any = "0.0000",
    ) -> TermDeposit:
        if plan_id not in self.plans:
            raise BankError(f"Deposit plan {plan_id} not found")
        plan = self.plans[plan_id]
        acc = self.accounts.get_account(account_id)
        if owner_id not in acc.owner_ids:
            raise BankError(f"Owner {owner_id} does not own account {account_id}")
        if plan.audience == "business" and not acc.is_corporate:
            raise BankError("Business deposit plan requires a corporate/business account")

        amt = d_money(principal)
        if amt < plan.min_principal:
            raise BankError(
                f"Principal {amt} is below minimum {plan.min_principal} for plan {plan_id}"
            )

        dep_id = self._next_deposit_id()
        # Lock funds out of checking/source account
        self.accounts.withdraw(
            account_id,
            amt,
            description=f"Term deposit opened ({dep_id})",
            entry_type="term_deposit_lock",
            enforce_limit=False,
        )
        # Re-add principal to bank's deposits ledger because it's still held by the bank
        bank = self.registry.resolve_active_bank(acc.bank_id)
        bank_amt = self.policy.convert(amt, acc.currency, bank.base_currency)
        bank.total_deposits = d_money(bank.total_deposits + bank_amt)
        bank.reserves = d_money(bank.reserves + bank_amt)

        now = self.clock.now()
        effective_rate = d_rate(plan.annual_rate + d_rate(bonus_rate))
        dep = TermDeposit(
            deposit_id=dep_id,
            plan_id=plan.plan_id,
            account_id=account_id,
            bank_id=bank.bank_id,
            owner_id=owner_id,
            principal=amt,
            currency=acc.currency,
            annual_rate=effective_rate,
            early_withdrawal_penalty_rate=plan.early_withdrawal_penalty_rate,
            start_tick=now,
            maturity_tick=now + plan.term_ticks,
            payout_interval_ticks=plan.payout_interval_ticks,
            last_payout_tick=now,
            audience=plan.audience,
            ticks_per_year=plan.ticks_per_year,
        )
        self.deposits[dep_id] = dep
        return dep

    def process_tick(self) -> List[AriaNotification]:
        """Pay periodic interest and emit aria-live maturity notifications."""
        now = self.clock.now()
        emitted: List[AriaNotification] = []
        for dep in self.deposits.values():
            if dep.status != DepositStatus.ACTIVE:
                continue

            bank = self.registry.resolve_active_bank(dep.bank_id)
            dep.bank_id = bank.bank_id

            # Periodic interest payouts
            effective_end = min(now, dep.maturity_tick)
            while effective_end - dep.last_payout_tick >= dep.payout_interval_ticks:
                payout = dep.calculate_period_interest(dep.payout_interval_ticks)
                dep.last_payout_tick += dep.payout_interval_ticks
                if payout > Decimal("0.00"):
                    bank_payout = self.policy.convert(payout, dep.currency, bank.base_currency)
                    if bank.reserves >= bank_payout:
                        bank.record_interest_expense(bank_payout)
                        self.accounts.deposit(
                            dep.account_id,
                            payout,
                            description=f"Deposit interest payout ({dep.deposit_id})",
                            entry_type="interest",
                        )
                        dep.accrued_interest_paid = d_money(
                            dep.accrued_interest_paid + payout
                        )

            # Maturity check
            if now >= dep.maturity_tick:
                # Pay any remaining partial interest before maturity
                rem_ticks = dep.maturity_tick - dep.last_payout_tick
                if rem_ticks > 0:
                    rem_payout = dep.calculate_period_interest(rem_ticks)
                    dep.last_payout_tick = dep.maturity_tick
                    if rem_payout > Decimal("0.00"):
                        bank_payout = self.policy.convert(
                            rem_payout, dep.currency, bank.base_currency
                        )
                        if bank.reserves >= bank_payout:
                            bank.record_interest_expense(bank_payout)
                            self.accounts.deposit(
                                dep.account_id,
                                rem_payout,
                                description=f"Final deposit interest ({dep.deposit_id})",
                                entry_type="interest",
                            )
                            dep.accrued_interest_paid = d_money(
                                dep.accrued_interest_paid + rem_payout
                            )

                # Release principal back to linked account
                self.accounts.deposit(
                    dep.account_id,
                    dep.principal,
                    description=f"Matured term deposit principal ({dep.deposit_id})",
                    entry_type="term_deposit_maturity",
                )
                dep.status = DepositStatus.MATURED
                note = AriaNotification(
                    message_en=(
                        f"Term deposit {dep.deposit_id} matured. "
                        f"Principal {dep.principal} {dep.currency} returned "
                        f"(total interest paid: {dep.accrued_interest_paid} {dep.currency})."
                    ),
                    message_fa=(
                        f"سپرده مدت‌دار {dep.deposit_id} سررسید شد. "
                        f"اصل سپرده {dep.principal} {dep.currency} بازگردانده شد "
                        f"(مجموع سود پرداختی: {dep.accrued_interest_paid} {dep.currency})."
                    ),
                    aria_live="polite",
                    category="deposit_maturity",
                    tick=now,
                )
                self.notifications.append(note)
                emitted.append(note)
        return emitted

    def early_withdraw(self, deposit_id: str) -> Dict[str, Decimal]:
        if deposit_id not in self.deposits:
            raise BankError(f"Deposit {deposit_id} not found")
        dep = self.deposits[deposit_id]
        if dep.status != DepositStatus.ACTIVE:
            raise BankError(f"Deposit {deposit_id} is not active (status={dep.status.value})")

        penalty = d_money(dep.principal * dep.early_withdrawal_penalty_rate)
        net_return = d_money(max(Decimal("0.00"), dep.principal - penalty))

        bank = self.registry.resolve_active_bank(dep.bank_id)
        dep.bank_id = bank.bank_id
        # Return net principal to customer account
        self.accounts.deposit(
            dep.account_id,
            net_return,
            description=f"Early withdrawal {dep.deposit_id} (penalty {penalty})",
            entry_type="term_deposit_early_withdrawal",
        )
        # Penalty becomes bank fee income
        penalty_base = self.policy.convert(penalty, dep.currency, bank.base_currency)
        if penalty_base > Decimal("0.00"):
            bank.record_fee_income(penalty_base)
            # Net out the earlier principal lock from bank deposits
            bank.total_deposits = d_money(max(Decimal("0.00"), bank.total_deposits - penalty_base))

        dep.penalty_charged = penalty
        dep.status = DepositStatus.WITHDRAWN_EARLY

        self.notifications.append(
            AriaNotification(
                message_en=(
                    f"Early withdrawal completed for {dep.deposit_id}. "
                    f"Returned {net_return} {dep.currency}; penalty {penalty} {dep.currency}."
                ),
                message_fa=(
                    f"برداشت زودهنگام برای سپرده {dep.deposit_id} انجام شد. "
                    f"مبلغ بازگشتی {net_return} {dep.currency}؛ جریمه {penalty} {dep.currency}."
                ),
                aria_live="assertive",
                category="deposit_early_withdrawal",
                tick=self.clock.now(),
            )
        )
        return {"returned": net_return, "penalty": penalty}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plans": {k: v.to_dict() for k, v in self.plans.items()},
            "deposits": {k: v.to_dict() for k, v in self.deposits.items()},
            "dep_seq": self._dep_seq,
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
    ) -> "SavingsManager":
        mgr = cls(
            registry=registry,
            accounts=accounts,
            policy=policy,
            clock=clock,
            notifications=notifications,
        )
        for pid, pdata in data.get("plans", {}).items():
            mgr.plans[pid] = DepositPlan.from_dict(pdata)
        for did, ddata in data.get("deposits", {}).items():
            mgr.deposits[did] = TermDeposit.from_dict(ddata)
        mgr._dep_seq = int(data.get("dep_seq", 0))
        return mgr
