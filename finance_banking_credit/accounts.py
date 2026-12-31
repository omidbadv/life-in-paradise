"""Section 2: Bank Accounts (accounts.py).

Supports checking, savings, short-term, long-term, and business accounts;
multi-account, joint & corporate ownership; strict closure rules; full ledger;
intra-bank & inter-bank transfers with idempotency key guards preventing
duplicate withdrawals/debits; multi-currency FX conversion; freeze/restriction
with logged reasons.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Set

from .banks import BankRegistry
from .types import (
    AccountStatus,
    AccountType,
    BankError,
    ClosureBlockedError,
    IdempotencyError,
    InsufficientFundsError,
    MonetaryPolicyAdapter,
    WorldClockAdapter,
    d_money,
    money_str,
)


@dataclass
class LedgerEntry:
    entry_id: str
    account_id: str
    tick: int
    entry_type: str  # deposit, withdrawal, transfer_in, transfer_out, fee, interest, loan_disbursement, loan_payment, freeze, unfreeze, status
    amount: Decimal
    currency: str
    balance_after: Decimal
    description: str = ""
    idempotency_key: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "account_id": self.account_id,
            "tick": self.tick,
            "entry_type": self.entry_type,
            "amount": money_str(self.amount),
            "currency": self.currency,
            "balance_after": money_str(self.balance_after),
            "description": self.description,
            "idempotency_key": self.idempotency_key,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            account_id=str(data["account_id"]),
            tick=int(data["tick"]),
            entry_type=str(data["entry_type"]),
            amount=d_money(data["amount"]),
            currency=str(data["currency"]),
            balance_after=d_money(data["balance_after"]),
            description=str(data.get("description", "")),
            idempotency_key=data.get("idempotency_key"),
        )


@dataclass
class TransferRecord:
    transfer_id: str
    from_account_id: str
    to_account_id: str
    from_bank_id: str
    to_bank_id: str
    amount_sent: Decimal
    currency_sent: str
    amount_received: Decimal
    currency_received: str
    fee: Decimal
    transfer_kind: str  # "intra_bank" or "inter_bank"
    tick: int
    idempotency_key: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "transfer_id": self.transfer_id,
            "from_account_id": self.from_account_id,
            "to_account_id": self.to_account_id,
            "from_bank_id": self.from_bank_id,
            "to_bank_id": self.to_bank_id,
            "amount_sent": money_str(self.amount_sent),
            "currency_sent": self.currency_sent,
            "amount_received": money_str(self.amount_received),
            "currency_received": self.currency_received,
            "fee": money_str(self.fee),
            "transfer_kind": self.transfer_kind,
            "tick": self.tick,
            "idempotency_key": self.idempotency_key,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransferRecord":
        return cls(
            transfer_id=str(data["transfer_id"]),
            from_account_id=str(data["from_account_id"]),
            to_account_id=str(data["to_account_id"]),
            from_bank_id=str(data["from_bank_id"]),
            to_bank_id=str(data["to_bank_id"]),
            amount_sent=d_money(data["amount_sent"]),
            currency_sent=str(data["currency_sent"]),
            amount_received=d_money(data["amount_received"]),
            currency_received=str(data["currency_received"]),
            fee=d_money(data["fee"]),
            transfer_kind=str(data["transfer_kind"]),
            tick=int(data["tick"]),
            idempotency_key=str(data["idempotency_key"]),
        )


@dataclass
class BankAccount:
    account_id: str
    bank_id: str
    owner_ids: List[str]
    account_type: AccountType
    currency: str = "PRD"
    balance: Decimal = Decimal("0.00")
    withdrawal_limit: Decimal = Decimal("5000.00")
    status: AccountStatus = AccountStatus.ACTIVE
    is_corporate: bool = False
    restriction_reason: Optional[str] = None
    opened_tick: int = 0
    closed_tick: Optional[int] = None
    ledger: List[LedgerEntry] = field(default_factory=list)
    status_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.currency = self.currency.upper()
        self.balance = d_money(self.balance)
        self.withdrawal_limit = d_money(self.withdrawal_limit)

    @property
    def is_joint(self) -> bool:
        return len(self.owner_ids) > 1 and not self.is_corporate

    def to_dict(self) -> Dict[str, Any]:
        return {
            "account_id": self.account_id,
            "bank_id": self.bank_id,
            "owner_ids": list(self.owner_ids),
            "account_type": self.account_type.value,
            "currency": self.currency,
            "balance": money_str(self.balance),
            "withdrawal_limit": money_str(self.withdrawal_limit),
            "status": self.status.value,
            "is_corporate": self.is_corporate,
            "restriction_reason": self.restriction_reason,
            "opened_tick": self.opened_tick,
            "closed_tick": self.closed_tick,
            "ledger": [e.to_dict() for e in self.ledger],
            "status_history": list(self.status_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BankAccount":
        acc = cls(
            account_id=str(data["account_id"]),
            bank_id=str(data["bank_id"]),
            owner_ids=list(data.get("owner_ids", [])),
            account_type=AccountType(data["account_type"]),
            currency=str(data.get("currency", "PRD")),
            balance=d_money(data.get("balance", "0.00")),
            withdrawal_limit=d_money(data.get("withdrawal_limit", "5000.00")),
            status=AccountStatus(data.get("status", "active")),
            is_corporate=bool(data.get("is_corporate", False)),
            restriction_reason=data.get("restriction_reason"),
            opened_tick=int(data.get("opened_tick", 0)),
            closed_tick=data.get("closed_tick"),
            status_history=list(data.get("status_history", [])),
        )
        acc.ledger = [LedgerEntry.from_dict(e) for e in data.get("ledger", [])]
        return acc


class AccountManager:
    """Manages accounts, ledger entries, FX transfers, and idempotency guards."""

    def __init__(
        self,
        registry: BankRegistry,
        policy: MonetaryPolicyAdapter,
        clock: WorldClockAdapter,
        active_debt_checker: Optional[Callable[[str], Decimal]] = None,
    ) -> None:
        self.registry = registry
        self.policy = policy
        self.clock = clock
        self.active_debt_checker = active_debt_checker
        self.accounts: Dict[str, BankAccount] = {}
        self.transfers: List[TransferRecord] = []
        self.used_idempotency_keys: Set[str] = set()
        self._entry_seq: int = 0
        self._transfer_seq: int = 0

    def _next_entry_id(self) -> str:
        self._entry_seq += 1
        return f"LED-{self._entry_seq:06d}"

    def _next_transfer_id(self) -> str:
        self._transfer_seq += 1
        return f"TRF-{self._transfer_seq:06d}"

    def _check_idempotency(self, key: Optional[str], raise_on_dup: bool = True) -> bool:
        if key is None:
            return False
        if key in self.used_idempotency_keys:
            if raise_on_dup:
                raise IdempotencyError(f"Duplicate idempotency key blocked: {key}")
            return True
        return False

    def open_account(
        self,
        account_id: str,
        bank_id: str,
        owner_ids: List[str],
        account_type: AccountType,
        currency: str = "PRD",
        initial_deposit: Any = "0.00",
        withdrawal_limit: Any = "5000.00",
        is_corporate: bool = False,
    ) -> BankAccount:
        if account_id in self.accounts:
            raise BankError(f"Account {account_id} already exists")
        if not owner_ids:
            raise BankError("At least one owner_id is required")
        if not self.policy.is_supported_currency(currency):
            raise BankError(f"Unsupported currency: {currency}")
        bank = self.registry.resolve_active_bank(bank_id)
        if account_type == AccountType.BUSINESS and not is_corporate:
            is_corporate = True

        init_amt = d_money(initial_deposit)
        if init_amt < Decimal("0.00"):
            raise ValueError("Initial deposit cannot be negative")

        acc = BankAccount(
            account_id=account_id,
            bank_id=bank.bank_id,
            owner_ids=list(owner_ids),
            account_type=account_type,
            currency=currency.upper(),
            balance=Decimal("0.00"),
            withdrawal_limit=d_money(withdrawal_limit),
            status=AccountStatus.ACTIVE,
            is_corporate=is_corporate,
            opened_tick=self.clock.now(),
        )
        self.accounts[account_id] = acc
        if init_amt > Decimal("0.00"):
            self.deposit(account_id, init_amt, description="Initial deposit")
        return acc

    def get_account(self, account_id: str) -> BankAccount:
        if account_id not in self.accounts:
            raise BankError(f"Account {account_id} not found")
        return self.accounts[account_id]

    def accounts_for_owner(self, owner_id: str) -> List[BankAccount]:
        return [a for a in self.accounts.values() if owner_id in a.owner_ids]

    def deposit(
        self,
        account_id: str,
        amount: Any,
        description: str = "Deposit",
        entry_type: str = "deposit",
        idempotency_key: Optional[str] = None,
    ) -> LedgerEntry:
        self._check_idempotency(idempotency_key, raise_on_dup=True)
        acc = self.get_account(account_id)
        if acc.status == AccountStatus.CLOSED:
            raise BankError(f"Account {account_id} is closed")
        if acc.status == AccountStatus.FROZEN:
            raise BankError(f"Account {account_id} is frozen: {acc.restriction_reason}")
        amt = d_money(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Deposit amount must be positive")

        bank = self.registry.resolve_active_bank(acc.bank_id)
        acc.bank_id = bank.bank_id
        acc.balance = d_money(acc.balance + amt)
        bank_amt = self.policy.convert(amt, acc.currency, bank.base_currency)
        bank.total_deposits = d_money(bank.total_deposits + bank_amt)
        bank.reserves = d_money(bank.reserves + bank_amt)

        if idempotency_key is not None:
            self.used_idempotency_keys.add(idempotency_key)

        entry = LedgerEntry(
            entry_id=self._next_entry_id(),
            account_id=account_id,
            tick=self.clock.now(),
            entry_type=entry_type,
            amount=amt,
            currency=acc.currency,
            balance_after=acc.balance,
            description=description,
            idempotency_key=idempotency_key,
        )
        acc.ledger.append(entry)
        return entry

    def withdraw(
        self,
        account_id: str,
        amount: Any,
        description: str = "Withdrawal",
        entry_type: str = "withdrawal",
        idempotency_key: Optional[str] = None,
        enforce_limit: bool = True,
    ) -> LedgerEntry:
        self._check_idempotency(idempotency_key, raise_on_dup=True)
        acc = self.get_account(account_id)
        if acc.status != AccountStatus.ACTIVE:
            raise BankError(
                f"Account {account_id} cannot withdraw (status={acc.status.value}, reason={acc.restriction_reason})"
            )
        amt = d_money(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Withdrawal amount must be positive")
        if enforce_limit and amt > acc.withdrawal_limit:
            raise BankError(
                f"Withdrawal {amt} exceeds limit {acc.withdrawal_limit} on {account_id}"
            )
        if acc.balance < amt:
            raise InsufficientFundsError(
                f"Insufficient funds on {account_id}: balance={acc.balance}, requested={amt}"
            )

        bank = self.registry.resolve_active_bank(acc.bank_id)
        acc.bank_id = bank.bank_id
        acc.balance = d_money(acc.balance - amt)
        bank_amt = self.policy.convert(amt, acc.currency, bank.base_currency)
        bank.total_deposits = d_money(max(Decimal("0.00"), bank.total_deposits - bank_amt))
        bank.reserves = d_money(max(Decimal("0.00"), bank.reserves - bank_amt))

        if idempotency_key is not None:
            self.used_idempotency_keys.add(idempotency_key)

        entry = LedgerEntry(
            entry_id=self._next_entry_id(),
            account_id=account_id,
            tick=self.clock.now(),
            entry_type=entry_type,
            amount=amt,
            currency=acc.currency,
            balance_after=acc.balance,
            description=description,
            idempotency_key=idempotency_key,
        )
        acc.ledger.append(entry)
        return entry

    def transfer(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: Any,
        idempotency_key: str,
        description: str = "Transfer",
    ) -> TransferRecord:
        """Intra-bank or inter-bank transfer with mandatory idempotency key."""
        if not idempotency_key or not str(idempotency_key).strip():
            raise ValueError("idempotency_key is required for transfers")
        self._check_idempotency(idempotency_key, raise_on_dup=True)

        if from_account_id == to_account_id:
            raise BankError("Cannot transfer to the same account")

        src = self.get_account(from_account_id)
        dst = self.get_account(to_account_id)
        if src.status != AccountStatus.ACTIVE:
            raise BankError(
                f"Source account {from_account_id} is not active ({src.status.value})"
            )
        if dst.status in (AccountStatus.CLOSED, AccountStatus.FROZEN):
            raise BankError(
                f"Destination account {to_account_id} cannot receive transfers ({dst.status.value})"
            )

        src_bank = self.registry.resolve_active_bank(src.bank_id)
        dst_bank = self.registry.resolve_active_bank(dst.bank_id)
        src.bank_id = src_bank.bank_id
        dst.bank_id = dst_bank.bank_id

        amt = d_money(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Transfer amount must be positive")
        if amt > src.withdrawal_limit:
            raise BankError(f"Transfer {amt} exceeds withdrawal limit {src.withdrawal_limit}")

        is_inter = src_bank.bank_id != dst_bank.bank_id
        fee_base = src_bank.transfer_fee if is_inter else Decimal("0.00")
        fee_in_src_curr = self.policy.convert(fee_base, src_bank.base_currency, src.currency)
        total_debit = d_money(amt + fee_in_src_curr)

        if src.balance < total_debit:
            raise InsufficientFundsError(
                f"Insufficient funds for transfer + fee: balance={src.balance}, required={total_debit}"
            )

        amt_received = self.policy.convert(amt, src.currency, dst.currency)

        # Atomic-style debit/credit updates
        src.balance = d_money(src.balance - total_debit)
        dst.balance = d_money(dst.balance + amt_received)

        src_bank_debit = self.policy.convert(amt, src.currency, src_bank.base_currency)
        dst_bank_credit = self.policy.convert(amt_received, dst.currency, dst_bank.base_currency)
        src_bank.total_deposits = d_money(
            max(Decimal("0.00"), src_bank.total_deposits - src_bank_debit - fee_base)
        )
        src_bank.reserves = d_money(max(Decimal("0.00"), src_bank.reserves - src_bank_debit))
        dst_bank.total_deposits = d_money(dst_bank.total_deposits + dst_bank_credit)
        dst_bank.reserves = d_money(dst_bank.reserves + dst_bank_credit)
        if fee_base > Decimal("0.00"):
            src_bank.record_fee_income(fee_base)

        self.used_idempotency_keys.add(idempotency_key)

        src.ledger.append(
            LedgerEntry(
                entry_id=self._next_entry_id(),
                account_id=src.account_id,
                tick=self.clock.now(),
                entry_type="transfer_out",
                amount=total_debit,
                currency=src.currency,
                balance_after=src.balance,
                description=f"{description} -> {dst.account_id} (fee {fee_in_src_curr})",
                idempotency_key=idempotency_key,
            )
        )
        dst.ledger.append(
            LedgerEntry(
                entry_id=self._next_entry_id(),
                account_id=dst.account_id,
                tick=self.clock.now(),
                entry_type="transfer_in",
                amount=amt_received,
                currency=dst.currency,
                balance_after=dst.balance,
                description=f"{description} <- {src.account_id}",
                idempotency_key=idempotency_key,
            )
        )

        record = TransferRecord(
            transfer_id=self._next_transfer_id(),
            from_account_id=src.account_id,
            to_account_id=dst.account_id,
            from_bank_id=src_bank.bank_id,
            to_bank_id=dst_bank.bank_id,
            amount_sent=amt,
            currency_sent=src.currency,
            amount_received=amt_received,
            currency_received=dst.currency,
            fee=fee_in_src_curr,
            transfer_kind="inter_bank" if is_inter else "intra_bank",
            tick=self.clock.now(),
            idempotency_key=idempotency_key,
        )
        self.transfers.append(record)
        return record

    def freeze_account(self, account_id: str, reason: str) -> BankAccount:
        acc = self.get_account(account_id)
        if acc.status == AccountStatus.CLOSED:
            raise BankError(f"Cannot freeze closed account {account_id}")
        acc.status = AccountStatus.FROZEN
        acc.restriction_reason = reason
        acc.status_history.append(
            {"tick": self.clock.now(), "status": "frozen", "reason": reason}
        )
        acc.ledger.append(
            LedgerEntry(
                entry_id=self._next_entry_id(),
                account_id=account_id,
                tick=self.clock.now(),
                entry_type="freeze",
                amount=Decimal("0.00"),
                currency=acc.currency,
                balance_after=acc.balance,
                description=f"Account frozen: {reason}",
            )
        )
        return acc

    def restrict_account(self, account_id: str, reason: str) -> BankAccount:
        acc = self.get_account(account_id)
        if acc.status == AccountStatus.CLOSED:
            raise BankError(f"Cannot restrict closed account {account_id}")
        acc.status = AccountStatus.RESTRICTED
        acc.restriction_reason = reason
        acc.status_history.append(
            {"tick": self.clock.now(), "status": "restricted", "reason": reason}
        )
        return acc

    def unfreeze_account(self, account_id: str, reason: str = "Issue resolved") -> BankAccount:
        acc = self.get_account(account_id)
        if acc.status == AccountStatus.CLOSED:
            raise BankError(f"Cannot unfreeze closed account {account_id}")
        acc.status = AccountStatus.ACTIVE
        acc.restriction_reason = None
        acc.status_history.append(
            {"tick": self.clock.now(), "status": "active", "reason": reason}
        )
        acc.ledger.append(
            LedgerEntry(
                entry_id=self._next_entry_id(),
                account_id=account_id,
                tick=self.clock.now(),
                entry_type="unfreeze",
                amount=Decimal("0.00"),
                currency=acc.currency,
                balance_after=acc.balance,
                description=f"Account unfrozen: {reason}",
            )
        )
        return acc

    def close_account(self, account_id: str) -> BankAccount:
        acc = self.get_account(account_id)
        if acc.status == AccountStatus.CLOSED:
            raise BankError(f"Account {account_id} is already closed")
        if acc.balance != Decimal("0.00"):
            raise ClosureBlockedError(
                f"Cannot close account {account_id} with non-zero balance: {acc.balance} {acc.currency}"
            )
        if self.active_debt_checker is not None:
            for owner_id in acc.owner_ids:
                debt = d_money(self.active_debt_checker(owner_id))
                if debt > Decimal("0.00"):
                    raise ClosureBlockedError(
                        f"Cannot close account {account_id}: owner {owner_id} has active debt {debt}"
                    )
        acc.status = AccountStatus.CLOSED
        acc.closed_tick = self.clock.now()
        acc.status_history.append(
            {"tick": self.clock.now(), "status": "closed", "reason": "Owner requested closure"}
        )
        return acc

    def migrate_bank_accounts(self, source_bank_id: str, target_bank_id: str) -> int:
        count = 0
        for acc in self.accounts.values():
            if acc.bank_id == source_bank_id:
                acc.bank_id = target_bank_id
                count += 1
        return count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "accounts": {k: v.to_dict() for k, v in self.accounts.items()},
            "transfers": [t.to_dict() for t in self.transfers],
            "used_idempotency_keys": sorted(self.used_idempotency_keys),
            "entry_seq": self._entry_seq,
            "transfer_seq": self._transfer_seq,
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        registry: BankRegistry,
        policy: MonetaryPolicyAdapter,
        clock: WorldClockAdapter,
        active_debt_checker: Optional[Callable[[str], Decimal]] = None,
    ) -> "AccountManager":
        mgr = cls(
            registry=registry,
            policy=policy,
            clock=clock,
            active_debt_checker=active_debt_checker,
        )
        for aid, adata in data.get("accounts", {}).items():
            mgr.accounts[aid] = BankAccount.from_dict(adata)
        mgr.transfers = [TransferRecord.from_dict(t) for t in data.get("transfers", [])]
        mgr.used_idempotency_keys = set(data.get("used_idempotency_keys", []))
        mgr._entry_seq = int(data.get("entry_seq", 0))
        mgr._transfer_seq = int(data.get("transfer_seq", 0))
        return mgr
