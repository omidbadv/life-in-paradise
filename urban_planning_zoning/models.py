"""Shared core utilities, schema versioning, Decimal helpers, and delta JSON diff/apply."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 1
_DELETED = object()
_DELETED_MARKER = "__deleted__"


def to_decimal(value: Any, places: str = "0.01") -> Decimal:
    """Convert a numeric/string value safely to a quantized Decimal."""
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, (int, str)):
        dec = Decimal(str(value))
    elif isinstance(value, float):
        dec = Decimal(str(value))
    else:
        raise TypeError(f"Cannot convert {type(value).__name__} to Decimal")
    return dec.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def dec_str(value: Decimal, places: str = "0.01") -> str:
    """Format a Decimal consistently for JSON serialization."""
    return str(to_decimal(value, places=places))


def _serialize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k: _serialize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize_value(v) for v in value]
    return value


def compute_delta(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive delta dict from ``before`` to ``after``."""
    delta: Dict[str, Any] = {}
    before_keys = set(before.keys())
    after_keys = set(after.keys())

    for key in before_keys - after_keys:
        delta[key] = _DELETED_MARKER

    for key in after_keys:
        if key not in before:
            delta[key] = copy.deepcopy(_serialize_value(after[key]))
        else:
            old_val = before[key]
            new_val = after[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub_delta = compute_delta(old_val, new_val)
                if sub_delta:
                    delta[key] = sub_delta
            elif old_val != new_val:
                delta[key] = copy.deepcopy(_serialize_value(new_val))
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Return a new dict representing ``base`` with ``delta`` applied."""
    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _DELETED_MARKER:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def save_json(path: Path, data: Dict[str, Any]) -> None:
    """Save JSON data using UTF-8 without escaping Persian characters."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(_serialize_value(data), fh, ensure_ascii=False, indent=2)


def load_json(path: Path) -> Dict[str, Any]:
    """Load UTF-8 JSON data from disk."""
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@dataclass
class Character:
    """Minimal character profile compatible with life-in-paradise defaults.

    Characters are sighted by default (``is_blind=False``).
    """

    character_id: str
    name: str
    language: str = "en"
    is_blind: bool = False
    cash_balance: Decimal = field(default_factory=lambda: to_decimal("250000.00"))
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "character_id": self.character_id,
            "name": self.name,
            "language": self.language,
            "is_blind": self.is_blind,
            "cash_balance": dec_str(self.cash_balance),
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            language=data.get("language", "en"),
            is_blind=bool(data.get("is_blind", False)),
            cash_balance=to_decimal(data.get("cash_balance", "250000.00")),
            metadata=copy.deepcopy(data.get("metadata", {})),
        )
