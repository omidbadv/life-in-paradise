"""Core Decimal double-entry accounting ledger and delta JSON utilities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import Any, Mapping
import copy
import uuid

SCHEMA_VERSION = 1
CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def D(value: Any) -> Decimal:
    """Safely convert numeric or string input into a Decimal without float drift."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError("Boolean cannot be converted to Decimal monetary value.")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Decimal string: {value!r}") from exc
    if isinstance(value, float):
        return Decimal(str(value))
    raise TypeError(f"Unsupported type for Decimal conversion: {type(value).__name__}")


def money(value: Any) -> Decimal:
    """Quantize a value to 2 decimal places using standard half-up rounding."""
    return D(value).quantize(CENT, rounding=ROUND_HALF_UP)


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


class AccountType(str, Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


@dataclass(frozen=True)
class LedgerLine:
    account: str
    account_type: AccountType
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    memo: str = ""

    def __post_init__(self) -> None:
        debit = money(self.debit)
        credit = money(self.credit)
        if debit < ZERO or credit < ZERO:
            raise ValueError("Ledger line debit/credit cannot be negative.")
        if debit > ZERO and credit > ZERO:
            raise ValueError("Ledger line cannot have both debit and credit > 0.")
        if debit == ZERO and credit == ZERO:
            raise ValueError("Ledger line must have a positive debit or credit.")
        object.__setattr__(self, "debit", debit)
        object.__setattr__(self, "credit", credit)

    def to_dict(self) -> dict[str, Any]:
        return {
            "account": self.account,
            "account_type": self.account_type.value,
            "debit": str(self.debit),
            "credit": str(self.credit),
            "memo": self.memo,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> LedgerLine:
        return cls(
            account=str(data["account"]),
            account_type=AccountType(data["account_type"]),
            debit=money(data["debit"]),
            credit=money(data["credit"]),
            memo=str(data.get("memo", "")),
        )


@dataclass
class JournalEntry:
    entry_id: str
    description: str
    entity_id: str
    lines: list[LedgerLine]
    timestamp: str = field(default_factory=utc_now_iso)
    reference_id: str = ""
    category: str = "general"

    def __post_init__(self) -> None:
        if len(self.lines) < 2:
            raise ValueError("Double-entry journal entry requires at least 2 lines.")
        total_debit = sum((line.debit for line in self.lines), ZERO)
        total_credit = sum((line.credit for line in self.lines), ZERO)
        if money(total_debit) != money(total_credit):
            raise ValueError(
                f"Unbalanced journal entry {self.entry_id!r}: "
                f"debit={total_debit} != credit={total_credit}"
            )

    @property
    def total_amount(self) -> Decimal:
        return money(sum((line.debit for line in self.lines), ZERO))

    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "description": self.description,
            "entity_id": self.entity_id,
            "lines": [line.to_dict() for line in self.lines],
            "timestamp": self.timestamp,
            "reference_id": self.reference_id,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> JournalEntry:
        return cls(
            entry_id=str(data["entry_id"]),
            description=str(data["description"]),
            entity_id=str(data["entity_id"]),
            lines=[LedgerLine.from_dict(item) for item in data["lines"]],
            timestamp=str(data.get("timestamp", utc_now_iso())),
            reference_id=str(data.get("reference_id", "")),
            category=str(data.get("category", "general")),
        )


class AccountingLedger:
    """Double-entry Decimal ledger supporting multi-entity P&L and solvency checks."""

    def __init__(self, entries: list[JournalEntry] | None = None) -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.entries: list[JournalEntry] = list(entries) if entries else []

    def post(
        self,
        *,
        entity_id: str,
        description: str,
        lines: list[LedgerLine],
        reference_id: str = "",
        category: str = "general",
        entry_id: str | None = None,
        timestamp: str | None = None,
    ) -> JournalEntry:
        entry = JournalEntry(
            entry_id=entry_id or f"JE-{uuid.uuid4().hex[:10].upper()}",
            description=description,
            entity_id=entity_id,
            lines=lines,
            timestamp=timestamp or utc_now_iso(),
            reference_id=reference_id,
            category=category,
        )
        self.entries.append(entry)
        return entry

    def record_cash_revenue(
        self,
        *,
        entity_id: str,
        revenue_account: str,
        amount: Any,
        description: str,
        reference_id: str = "",
        category: str = "revenue",
        cash_account: str = "cash",
    ) -> JournalEntry:
        amt = money(amount)
        if amt <= ZERO:
            raise ValueError("Revenue amount must be positive.")
        return self.post(
            entity_id=entity_id,
            description=description,
            reference_id=reference_id,
            category=category,
            lines=[
                LedgerLine(cash_account, AccountType.ASSET, debit=amt, memo=description),
                LedgerLine(revenue_account, AccountType.REVENUE, credit=amt, memo=description),
            ],
        )

    def record_cash_expense(
        self,
        *,
        entity_id: str,
        expense_account: str,
        amount: Any,
        description: str,
        reference_id: str = "",
        category: str = "expense",
        cash_account: str = "cash",
    ) -> JournalEntry:
        amt = money(amount)
        if amt <= ZERO:
            raise ValueError("Expense amount must be positive.")
        return self.post(
            entity_id=entity_id,
            description=description,
            reference_id=reference_id,
            category=category,
            lines=[
                LedgerLine(expense_account, AccountType.EXPENSE, debit=amt, memo=description),
                LedgerLine(cash_account, AccountType.ASSET, credit=amt, memo=description),
            ],
        )

    def record_asset_purchase(
        self,
        *,
        entity_id: str,
        asset_account: str,
        amount: Any,
        description: str,
        reference_id: str = "",
        category: str = "asset_purchase",
        funding_account: str = "cash",
        funding_type: AccountType = AccountType.ASSET,
    ) -> JournalEntry:
        amt = money(amount)
        if amt <= ZERO:
            raise ValueError("Asset purchase amount must be positive.")
        return self.post(
            entity_id=entity_id,
            description=description,
            reference_id=reference_id,
            category=category,
            lines=[
                LedgerLine(asset_account, AccountType.ASSET, debit=amt, memo=description),
                LedgerLine(funding_account, funding_type, credit=amt, memo=description),
            ],
        )

    def account_balance(self, entity_id: str, account: str) -> Decimal:
        """Return natural-sign balance for an account of a given entity."""
        total = ZERO
        for entry in self.entries:
            if entry.entity_id != entity_id:
                continue
            for line in entry.lines:
                if line.account != account:
                    continue
                if line.account_type in (AccountType.ASSET, AccountType.EXPENSE):
                    total += line.debit - line.credit
                else:
                    total += line.credit - line.debit
        return money(total)

    def trial_balance(self, entity_id: str | None = None) -> dict[str, Decimal]:
        debits = ZERO
        credits = ZERO
        for entry in self.entries:
            if entity_id is not None and entry.entity_id != entity_id:
                continue
            for line in entry.lines:
                debits += line.debit
                credits += line.credit
        return {
            "total_debits": money(debits),
            "total_credits": money(credits),
            "difference": money(debits - credits),
        }

    def profit_and_loss(self, entity_id: str) -> dict[str, Any]:
        revenues: dict[str, Decimal] = {}
        expenses: dict[str, Decimal] = {}
        for entry in self.entries:
            if entry.entity_id != entity_id:
                continue
            for line in entry.lines:
                if line.account_type == AccountType.REVENUE:
                    revenues[line.account] = money(
                        revenues.get(line.account, ZERO) + line.credit - line.debit
                    )
                elif line.account_type == AccountType.EXPENSE:
                    expenses[line.account] = money(
                        expenses.get(line.account, ZERO) + line.debit - line.credit
                    )
        total_revenue = money(sum(revenues.values(), ZERO))
        total_expense = money(sum(expenses.values(), ZERO))
        net_income = money(total_revenue - total_expense)
        return {
            "entity_id": entity_id,
            "revenues": revenues,
            "expenses": expenses,
            "total_revenue": total_revenue,
            "total_expense": total_expense,
            "net_income": net_income,
        }

    def is_balanced(self, entity_id: str | None = None) -> bool:
        return self.trial_balance(entity_id)["difference"] == ZERO

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "entries": [entry.to_dict() for entry in self.entries],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AccountingLedger:
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported ledger schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        entries = [JournalEntry.from_dict(item) for item in data.get("entries", [])]
        return cls(entries=entries)


_DELETE_SENTINEL = {"__delta_deleted__": True}


def compute_delta(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, Any]:
    """Compute a deterministic JSON-serializable delta diff between two state dicts."""
    diff: dict[str, Any] = {}
    all_keys = set(before.keys()) | set(after.keys())
    for key in sorted(all_keys):
        if key not in after:
            diff[key] = copy.deepcopy(_DELETE_SENTINEL)
        elif key not in before:
            diff[key] = copy.deepcopy(after[key])
        else:
            old_val = before[key]
            new_val = after[key]
            if isinstance(old_val, Mapping) and isinstance(new_val, Mapping):
                nested = compute_delta(old_val, new_val)
                if nested:
                    diff[key] = nested
            elif old_val != new_val:
                diff[key] = copy.deepcopy(new_val)
    return diff


def apply_delta(base: Mapping[str, Any], delta: Mapping[str, Any]) -> dict[str, Any]:
    """Apply a delta diff produced by compute_delta to a base state dict."""
    result: dict[str, Any] = copy.deepcopy(dict(base))
    for key, val in delta.items():
        if val == _DELETE_SENTINEL:
            result.pop(key, None)
        elif isinstance(val, Mapping) and isinstance(result.get(key), Mapping):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result
