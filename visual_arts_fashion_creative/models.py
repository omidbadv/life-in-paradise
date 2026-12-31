"""Shared data types, Decimal helpers, and delta JSON utilities."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional
import copy
import json

SCHEMA_VERSION: int = 1
CENT: Decimal = Decimal("0.01")
ZERO: Decimal = Decimal("0.00")


def to_decimal(value: Any, default: str = "0.00") -> Decimal:
    """Safely convert numeric or string values to a 2-decimal quantized Decimal."""
    if value is None:
        return Decimal(default).quantize(CENT, rounding=ROUND_HALF_UP)
    if isinstance(value, Decimal):
        return value.quantize(CENT, rounding=ROUND_HALF_UP)
    if isinstance(value, bool):
        return Decimal(default).quantize(CENT, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def dec_str(value: Decimal) -> str:
    """Serialize a Decimal stably as a 2-decimal string."""
    return f"{to_decimal(value):.2f}"


class MoneyError(ValueError):
    """Raised when a financial operation violates balance or positivity rules."""


def require_positive(amount: Decimal, label: str = "amount") -> Decimal:
    """Ensure a Decimal amount is strictly positive."""
    val = to_decimal(amount)
    if val <= ZERO:
        raise MoneyError(f"{label} must be positive, got {val}")
    return val


def require_non_negative(amount: Decimal, label: str = "amount") -> Decimal:
    """Ensure a Decimal amount is non-negative."""
    val = to_decimal(amount)
    if val < ZERO:
        raise MoneyError(f"{label} cannot be negative, got {val}")
    return val


class Language(str, Enum):
    """Supported UI and announcement languages."""

    EN = "en"
    FA = "fa"


@dataclass
class CharacterProfile:
    """Base character profile used across creative civilization systems.

    Characters are sighted by default (`is_blind=False`).
    """

    character_id: str
    name: str
    is_blind: bool = False
    language: str = "en"
    cash_balance: Decimal = field(default_factory=lambda: Decimal("5000.00"))
    biography: str = ""

    def __post_init__(self) -> None:
        self.cash_balance = to_decimal(self.cash_balance)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "language": self.language,
            "cash_balance": dec_str(self.cash_balance),
            "biography": self.biography,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            language=data.get("language", "en"),
            cash_balance=to_decimal(data.get("cash_balance", "5000.00")),
            biography=data.get("biography", ""),
        )


_SENTINEL_DELETED = {"__deleted__": True}


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff between two state dicts."""
    delta: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in sorted(all_keys):
        in_old = key in old_state
        in_new = key in new_state
        if in_old and not in_new:
            delta[key] = copy.deepcopy(_SENTINEL_DELETED)
        elif not in_old and in_new:
            delta[key] = copy.deepcopy(new_state[key])
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = copy.deepcopy(new_val)
    return delta


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta diff produced by `compute_delta` to a base state dict."""
    result = copy.deepcopy(base_state)
    for key, patch_val in delta.items():
        if patch_val == _SENTINEL_DELETED:
            result.pop(key, None)
        elif (
            isinstance(patch_val, dict)
            and key in result
            and isinstance(result[key], dict)
        ):
            result[key] = apply_delta(result[key], patch_val)
        else:
            result[key] = copy.deepcopy(patch_val)
    return result


def dumps_json(payload: Dict[str, Any]) -> str:
    """Serialize a dict to canonical UTF-8 JSON (preserving Persian characters)."""
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)


def loads_json(raw: str) -> Dict[str, Any]:
    """Parse a JSON string back into a dictionary."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected top-level JSON object")
    return data


def clamp_score(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp numeric skill/fame/reputation scores cleanly."""
    return max(low, min(high, float(value)))


def make_list_unique(items: List[str]) -> List[str]:
    """Preserve order while removing duplicate string entries."""
    seen = set()
    out: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
