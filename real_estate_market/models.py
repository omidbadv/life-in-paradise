"""Shared Decimal accounting helpers, schema constants, and delta JSON engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping

SCHEMA_VERSION: int = 1
CENT: Decimal = Decimal("0.01")
FOUR_DP: Decimal = Decimal("0.0001")
ZERO: Decimal = Decimal("0.00")
ONE: Decimal = Decimal("1.00")


def to_decimal(value: Decimal | int | float | str, default: Decimal = ZERO) -> Decimal:
    """Convert numeric input safely into a Decimal without float drift."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return default
    try:
        if isinstance(value, float):
            return Decimal(str(value))
        return Decimal(value)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid Decimal value: {value!r}") from exc


def quantize_money(value: Decimal | int | float | str) -> Decimal:
    """Round a monetary value to 2 decimal places using ROUND_HALF_UP."""
    return to_decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def quantize_rate(value: Decimal | int | float | str) -> Decimal:
    """Round a ratio/rate value to 4 decimal places using ROUND_HALF_UP."""
    return to_decimal(value).quantize(FOUR_DP, rounding=ROUND_HALF_UP)


def decimal_to_str(value: Decimal) -> str:
    """Serialize a Decimal cleanly for JSON."""
    return str(quantize_money(value))


def rate_to_str(value: Decimal) -> str:
    """Serialize a rate Decimal cleanly for JSON."""
    return str(quantize_rate(value))


def clamp_decimal(value: Decimal, minimum: Decimal, maximum: Decimal) -> Decimal:
    """Clamp a Decimal value between minimum and maximum inclusive."""
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value


def utc_now_iso() -> str:
    """Return a deterministic ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# Sentinel for removed keys in JSON delta patches.
_DELETE_MARKER = "__deleted__"


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff between two state dicts."""
    delta: dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in sorted(all_keys):
        in_old = key in old_state
        in_new = key in new_state
        if in_old and not in_new:
            delta[key] = _DELETE_MARKER
        elif not in_old and in_new:
            delta[key] = new_state[key]
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if old_val == new_val:
                continue
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub_delta = compute_delta(old_val, new_val)
                if sub_delta:
                    delta[key] = sub_delta
            else:
                delta[key] = new_val
    return delta


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> dict[str, Any]:
    """Apply a recursive delta patch onto a base state dict and return a new dict."""
    import copy

    result: dict[str, Any] = copy.deepcopy(dict(base_state))
    for key, patch_val in delta.items():
        if patch_val == _DELETE_MARKER:
            result.pop(key, None)
        elif isinstance(patch_val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], patch_val)
        else:
            result[key] = copy.deepcopy(patch_val)
    return result


@dataclass
class LedgerEntry:
    """Single immutable accounting record with Decimal amount."""

    entry_id: str
    timestamp: str
    category: str
    amount: Decimal
    debit_account: str
    credit_account: str
    reference_id: str
    description: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.amount = quantize_money(self.amount)

    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp,
            "category": self.category,
            "amount": decimal_to_str(self.amount),
            "debit_account": self.debit_account,
            "credit_account": self.credit_account,
            "reference_id": self.reference_id,
            "description": self.description,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            timestamp=str(data["timestamp"]),
            category=str(data["category"]),
            amount=quantize_money(data["amount"]),
            debit_account=str(data["debit_account"]),
            credit_account=str(data["credit_account"]),
            reference_id=str(data["reference_id"]),
            description=str(data["description"]),
            metadata=dict(data.get("metadata", {})),
        )
