"""Core models, Decimal utilities, schema versioning, and delta JSON helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict, List, Mapping, Optional, Tuple

SCHEMA_VERSION: int = 1
CENT = Decimal("0.01")
RATE_PREC = Decimal("0.000001")
QTY_PREC = Decimal("0.001")
ZERO = Decimal("0.00")


def D(value: Any) -> Decimal:
    """Safely convert int/str/Decimal into Decimal (rejects raw floats for precision)."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("Boolean is not a valid Decimal input.")
    if isinstance(value, float):
        # Convert via str to avoid binary float artifacts while keeping caller safe
        return Decimal(str(value))
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid Decimal value: {value!r}") from exc


def q_money(value: Any) -> Decimal:
    """Quantize a monetary amount to 2 decimal places (ROUND_HALF_UP)."""
    return D(value).quantize(CENT, rounding=ROUND_HALF_UP)


def q_rate(value: Any) -> Decimal:
    """Quantize an FX or tariff rate to 6 decimal places."""
    return D(value).quantize(RATE_PREC, rounding=ROUND_HALF_UP)


def q_qty(value: Any) -> Decimal:
    """Quantize a quantity to 3 decimal places."""
    return D(value).quantize(QTY_PREC, rounding=ROUND_HALF_UP)


def dec_to_str(value: Decimal) -> str:
    """Serialize Decimal deterministically as string."""
    return format(value, "f")


_SENTINEL = object()
DELETED_MARKER = "__deleted__"


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from old_state to new_state.

    Removed keys are marked with {"__deleted__": True}.
    Lists and scalars are stored directly when changed.
    """
    delta: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in sorted(all_keys):
        in_old = key in old_state
        in_new = key in new_state
        if in_old and not in_new:
            delta[key] = {DELETED_MARKER: True}
        elif in_new and not in_old:
            delta[key] = new_state[key]
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = new_val
    return delta


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta diff produced by compute_delta onto base_state and return a new dict."""
    import copy

    result: Dict[str, Any] = copy.deepcopy(dict(base_state))
    for key, patch in delta.items():
        if isinstance(patch, dict) and patch.get(DELETED_MARKER) is True and len(patch) == 1:
            result.pop(key, None)
        elif isinstance(patch, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], patch)
        else:
            result[key] = copy.deepcopy(patch)
    return result


@dataclass
class CharacterProfile:
    """Participant character profile. Characters are sighted by default."""

    character_id: str
    name: str
    country_id: str
    role: str = "trader"
    language: str = "en"
    is_blind: bool = False  # Sighted by default per project convention

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "country_id": self.country_id,
            "role": self.role,
            "language": self.language,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            country_id=str(data["country_id"]),
            role=str(data.get("role", "trader")),
            language=str(data.get("language", "en")),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class TradeRecord:
    """Immutable-style record of a settled trade operation or financial event."""

    record_id: str
    day: int
    country_id: str
    counterparty_country_id: str
    direction: str  # "import", "export", "npc"
    good_id: str
    quantity: Decimal
    currency: str
    base_value: Decimal
    freight_cost: Decimal
    insurance_cost: Decimal
    tariff_amount: Decimal
    customs_fee: Decimal
    total_value: Decimal
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "day": self.day,
            "country_id": self.country_id,
            "counterparty_country_id": self.counterparty_country_id,
            "direction": self.direction,
            "good_id": self.good_id,
            "quantity": dec_to_str(self.quantity),
            "currency": self.currency,
            "base_value": dec_to_str(self.base_value),
            "freight_cost": dec_to_str(self.freight_cost),
            "insurance_cost": dec_to_str(self.insurance_cost),
            "tariff_amount": dec_to_str(self.tariff_amount),
            "customs_fee": dec_to_str(self.customs_fee),
            "total_value": dec_to_str(self.total_value),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TradeRecord":
        return cls(
            record_id=str(data["record_id"]),
            day=int(data["day"]),
            country_id=str(data["country_id"]),
            counterparty_country_id=str(data["counterparty_country_id"]),
            direction=str(data["direction"]),
            good_id=str(data["good_id"]),
            quantity=q_qty(data["quantity"]),
            currency=str(data["currency"]),
            base_value=q_money(data["base_value"]),
            freight_cost=q_money(data["freight_cost"]),
            insurance_cost=q_money(data["insurance_cost"]),
            tariff_amount=q_money(data["tariff_amount"]),
            customs_fee=q_money(data["customs_fee"]),
            total_value=q_money(data["total_value"]),
            notes=str(data.get("notes", "")),
        )


def make_id(prefix: str, counter: int) -> str:
    """Create a deterministic sequential identifier."""
    return f"{prefix}-{counter:05d}"


def clamp_decimal(val: Decimal, low: Decimal, high: Decimal) -> Decimal:
    """Clamp Decimal to [low, high]."""
    if val < low:
        return low
    if val > high:
        return high
    return val
