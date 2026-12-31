"""Shared primitives, Decimal helpers, access roles, and delta JSON utilities."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple

SCHEMA_VERSION = 1
TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")
_MISSING = object()


def to_decimal(value: Any, default: Decimal = ZERO) -> Decimal:
    """Convert a numeric/string value safely into a quantized 2-decimal Decimal."""
    if value is None:
        return default.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    if isinstance(value, float):
        return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def clamp_score(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp an in-game numeric index strictly within [low, high]."""
    return round(max(low, min(high, float(value))), 2)


def decimal_to_str(value: Decimal) -> str:
    """Serialize a Decimal canonically with two decimal places."""
    return f"{to_decimal(value):.2f}"


class SimulationError(Exception):
    """Base error for health, insurance, and wellbeing simulation."""


class AuthorizationError(PermissionError):
    """Raised when an actor attempts unauthorized access to confidential health records."""


class AntiStigmaError(ValueError):
    """Raised when code or dialogue attempts to attach a stigmatizing label to a score."""


class AccessRole(str, Enum):
    """Actor roles for record access control."""

    SELF = "self"
    GUARDIAN = "guardian"
    AUTHORIZED_CARE_TEAM = "authorized_care_team"
    AUTHORIZED_COUNSELOR = "authorized_counselor"
    INSURER_CLAIMS_OFFICER = "insurer_claims_officer"
    PUBLIC_HEALTH_ANALYST = "public_health_analyst"
    NPC_PUBLIC = "npc_public"
    SYSTEM = "system"


@dataclass(frozen=True)
class AccessContext:
    """Caller identity and role passed into confidential record operations."""

    actor_id: str
    role: AccessRole
    explicit_consent: bool = False
    purpose: str = "routine_view"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "actor_id": self.actor_id,
            "role": self.role.value,
            "explicit_consent": self.explicit_consent,
            "purpose": self.purpose,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AccessContext":
        return cls(
            actor_id=str(data["actor_id"]),
            role=AccessRole(data["role"]),
            explicit_consent=bool(data.get("explicit_consent", False)),
            purpose=str(data.get("purpose", "routine_view")),
        )


@dataclass(frozen=True)
class LocalizedText:
    """Bilingual English / Persian text container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LocalizedText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from old_state to new_state.

    Deleted keys are marked with ``{"__deleted__": True}`` so apply_delta can restore
    the exact state cleanly.
    """
    diff: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in sorted(all_keys):
        in_old = key in old_state
        in_new = key in new_state
        if in_old and not in_new:
            diff[key] = {"__deleted__": True}
        elif not in_old and in_new:
            diff[key] = deepcopy(new_state[key])
        else:
            ov = old_state[key]
            nv = new_state[key]
            if isinstance(ov, dict) and isinstance(nv, dict):
                sub = compute_delta(ov, nv)
                if sub:
                    diff[key] = sub
            elif ov != nv:
                diff[key] = deepcopy(nv)
    return diff


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a new state dictionary by applying a delta patch produced by compute_delta."""
    result = deepcopy(dict(base_state))
    for key, val in delta.items():
        if isinstance(val, dict) and val.get("__deleted__") is True and len(val) == 1:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = deepcopy(val)
    return result


def wrap_schema(payload: Dict[str, Any], schema_version: int = SCHEMA_VERSION) -> Dict[str, Any]:
    """Wrap serialized state dictionary with explicit schema_version metadata."""
    wrapped = deepcopy(payload)
    wrapped["schema_version"] = schema_version
    return wrapped


def validate_schema_version(data: Mapping[str, Any], expected: int = SCHEMA_VERSION) -> int:
    """Validate serialized schema version compatibility."""
    version = int(data.get("schema_version", -1))
    if version != expected:
        raise ValueError(f"Unsupported schema_version: {version} (expected {expected})")
    return version


def build_delta_envelope(
    previous_state: Mapping[str, Any],
    current_state: Mapping[str, Any],
    base_revision: int,
    new_revision: int,
) -> Dict[str, Any]:
    """Build a versioned delta save envelope suitable for JSON persistence."""
    return {
        "schema_version": SCHEMA_VERSION,
        "type": "delta",
        "base_revision": base_revision,
        "revision": new_revision,
        "changes": compute_delta(previous_state, current_state),
    }


def apply_delta_envelope(
    base_state: Mapping[str, Any],
    envelope: Mapping[str, Any],
) -> Dict[str, Any]:
    """Validate and apply a delta save envelope to a base state snapshot."""
    validate_schema_version(envelope)
    if envelope.get("type") != "delta":
        raise ValueError("Envelope type must be 'delta'")
    return apply_delta(base_state, envelope.get("changes", {}))
