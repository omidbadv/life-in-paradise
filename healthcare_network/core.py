"""Core utilities, constants, Decimal helpers, and delta JSON serialization."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Tuple
import copy
import json

SCHEMA_VERSION: int = 1
DEFAULT_IS_BLIND: bool = False
MONEY_QUANT = Decimal("0.01")


class HealthcareNetworkError(Exception):
    """Base domain exception for healthcare network simulation."""


class CapacityExceededError(HealthcareNetworkError):
    """Raised when a bed, room, or queue capacity limit is exceeded."""


class InsufficientBudgetError(HealthcareNetworkError):
    """Raised when a facility or national budget cannot cover an expense."""


class InsufficientStockError(HealthcareNetworkError):
    """Raised when consumable stock is insufficient for requested usage."""


class InvalidTransitionError(HealthcareNetworkError):
    """Raised when an admission, ticket, or hiring workflow transition is invalid."""


def money(value: Any) -> Decimal:
    """Convert a numeric/string/Decimal value into a quantized Decimal (0.01)."""
    if isinstance(value, Decimal):
        return value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def money_to_str(value: Decimal) -> str:
    """Serialize Decimal currency safely as a 2-decimal string."""
    return str(money(value))


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a float value within [low, high]."""
    return max(low, min(high, value))


@dataclass
class CharacterAccessibilityProfile:
    """Accessibility flags for simulation characters.

    Characters are sighted by default (is_blind=False).
    """

    character_id: str
    is_blind: bool = DEFAULT_IS_BLIND
    preferred_locale: str = "en"
    screen_reader_enabled: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "is_blind": self.is_blind,
            "preferred_locale": self.preferred_locale,
            "screen_reader_enabled": self.screen_reader_enabled,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterAccessibilityProfile":
        return cls(
            character_id=data["character_id"],
            is_blind=bool(data.get("is_blind", DEFAULT_IS_BLIND)),
            preferred_locale=data.get("preferred_locale", "en"),
            screen_reader_enabled=bool(data.get("screen_reader_enabled", False)),
        )


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta between two state dicts.

    Uses a simple {'set': ..., 'delete': [...]} envelope at dict levels so
    apply_delta can reconstruct new_state deterministically from old_state.
    """
    set_ops: Dict[str, Any] = {}
    delete_ops: List[str] = []

    for key in old_state:
        if key not in new_state:
            delete_ops.append(key)

    for key, new_val in new_state.items():
        if key not in old_state:
            set_ops[key] = copy.deepcopy(new_val)
        else:
            old_val = old_state[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                if old_val != new_val:
                    sub_delta = compute_delta(old_val, new_val)
                    set_ops[key] = {"__delta__": True, **sub_delta}
            elif old_val != new_val:
                set_ops[key] = copy.deepcopy(new_val)

    return {
        "schema_version": SCHEMA_VERSION,
        "set": set_ops,
        "delete": sorted(delete_ops),
    }


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by compute_delta onto a deep copy of base_state."""
    if delta.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported delta schema_version: {delta.get('schema_version')} "
            f"(expected {SCHEMA_VERSION})"
        )
    result = copy.deepcopy(base_state)
    for key in delta.get("delete", []):
        result.pop(key, None)
    for key, val in delta.get("set", {}).items():
        if isinstance(val, dict) and val.get("__delta__") is True:
            existing = result.get(key, {})
            if not isinstance(existing, dict):
                existing = {}
            sub_delta = {
                "schema_version": SCHEMA_VERSION,
                "set": val.get("set", {}),
                "delete": val.get("delete", []),
            }
            result[key] = apply_delta(existing, sub_delta)
        else:
            result[key] = copy.deepcopy(val)
    return result


def dumps_state(state: Dict[str, Any]) -> str:
    """Serialize a state or delta dict to canonical UTF-8 JSON."""
    return json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True)


def loads_state(raw: str) -> Dict[str, Any]:
    """Deserialize a JSON string into a state or delta dict."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Serialized state must be a JSON object.")
    return data
