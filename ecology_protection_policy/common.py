"""Shared utilities for ecology_protection_policy (pure Python stdlib).

All environmental laws, permits, taxes, fines, reserves, and polluting
factories modeled in this package are strictly fictional / in-world game
mechanics and do NOT constitute real legal advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Mapping, Optional, Tuple
import copy
import json

SCHEMA_VERSION: int = 1
ZERO: Decimal = Decimal("0.00")
CENT: Decimal = Decimal("0.01")
UNIT: Decimal = Decimal("0.0001")
_TOMBSTONE = "__DELETED__"


def money(value: Any) -> Decimal:
    """Convert any numeric or string value to a 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        return value.quantize(CENT, rounding=ROUND_HALF_UP)
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid Decimal monetary value.")
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def dec(value: Any, places: str = "0.01") -> Decimal:
    """Convert a value to a quantized Decimal."""
    q = Decimal(places)
    if isinstance(value, Decimal):
        return value.quantize(q, rounding=ROUND_HALF_UP)
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid Decimal value.")
    return Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP)


def clamp_dec(value: Any, low: str = "0.00", high: str = "100.00") -> Decimal:
    """Clamp a Decimal value cleanly within [low, high]."""
    v = dec(value)
    lo = Decimal(low)
    hi = Decimal(high)
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def clamp_int(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, int(value)))


def d2s(value: Decimal) -> str:
    """Serialize Decimal safely to string for JSON persistence."""
    return str(value)


def s2d(value: Any, default: str = "0.00") -> Decimal:
    """Deserialize Decimal safely from JSON string/number."""
    if value is None:
        return Decimal(default)
    return money(value)


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive delta dict transforming old_state -> new_state."""
    delta: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in all_keys:
        if key not in new_state:
            delta[key] = _TOMBSTONE
        elif key not in old_state:
            delta[key] = copy.deepcopy(new_state[key])
        else:
            old_v = old_state[key]
            new_v = new_state[key]
            if isinstance(old_v, dict) and isinstance(new_v, dict):
                sub = compute_delta(old_v, new_v)
                if sub:
                    delta[key] = sub
            elif old_v != new_v:
                delta[key] = copy.deepcopy(new_v)
    return delta


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta dict produced by compute_delta to a base state dict."""
    result = copy.deepcopy(dict(base_state))
    for key, val in delta.items():
        if val == _TOMBSTONE:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def dumps_delta_package(
    base_state: Mapping[str, Any],
    new_state: Mapping[str, Any],
    schema_version: int = SCHEMA_VERSION,
) -> str:
    """Serialize a delta JSON envelope with schema_version."""
    package = {
        "schema_version": schema_version,
        "format": "delta_json_v1",
        "delta": compute_delta(base_state, new_state),
    }
    return json.dumps(package, ensure_ascii=False, sort_keys=True, indent=2)


def loads_delta_package(base_state: Mapping[str, Any], raw_json: str) -> Dict[str, Any]:
    """Load and apply a delta JSON envelope onto base_state, checking schema_version."""
    package = json.loads(raw_json)
    version = package.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})."
        )
    return apply_delta(base_state, package.get("delta", {}))


def serialize_full_state(state_dict: Mapping[str, Any]) -> str:
    """Serialize a full state dictionary to JSON with schema_version."""
    payload = dict(state_dict)
    payload["schema_version"] = SCHEMA_VERSION
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)


def deserialize_full_state(raw_json: str) -> Dict[str, Any]:
    """Parse and validate a full state JSON document."""
    payload = json.loads(raw_json)
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {payload.get('schema_version')!r} "
            f"(expected {SCHEMA_VERSION})."
        )
    return payload


@dataclass
class CharacterProfile:
    """In-world character accessibility & profile flags.

    Characters are sighted by default (is_blind=False).
    """

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: str = "en"
    role_id: Optional[str] = None
    skills: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": bool(self.is_blind),
            "preferred_lang": self.preferred_lang,
            "role_id": self.role_id,
            "skills": dict(self.skills),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            role_id=data.get("role_id"),
            skills={str(k): int(v) for k, v in data.get("skills", {}).items()},
        )


@dataclass
class PolicyEvent:
    """Structured event suitable for screen-reader aria-live announcements."""

    tick: int
    event_type: str
    severity: str  # "info", "warning", "violation", "critical"
    message_en: str
    message_fa: str
    aria_live: str = "polite"  # "polite" or "assertive"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def format_for_lang(self, lang: str = "en") -> str:
        text = self.message_fa if lang == "fa" else self.message_en
        direction = "rtl" if lang == "fa" else "ltr"
        return f'[dir="{direction}" aria-live="{self.aria_live}"] {text}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "event_type": self.event_type,
            "severity": self.severity,
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "aria_live": self.aria_live,
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PolicyEvent":
        return cls(
            tick=int(data["tick"]),
            event_type=str(data["event_type"]),
            severity=str(data["severity"]),
            message_en=str(data["message_en"]),
            message_fa=str(data["message_fa"]),
            aria_live=str(data.get("aria_live", "polite")),
            metadata=copy.deepcopy(dict(data.get("metadata", {}))),
        )
