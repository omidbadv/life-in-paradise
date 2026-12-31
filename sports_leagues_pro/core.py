"""Core utilities for sports_leagues_pro: Decimal math, delta JSON, i18n, and adapters.

All entities in this package are strictly fictional / in-world.
Uses pure Python standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
import json
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, Tuple

SCHEMA_VERSION: int = 1
SUPPORTED_LOCALES: Tuple[str, ...] = ("en", "fa")
MONEY_QUANT = Decimal("0.01")


def to_decimal(value: Any, default: str = "0.00") -> Decimal:
    """Safely convert numeric/string input into a quantized Decimal."""
    if isinstance(value, Decimal):
        dec = value
    elif value is None:
        dec = Decimal(default)
    elif isinstance(value, bool):
        raise ValueError("Boolean cannot be converted to Decimal money value")
    else:
        try:
            dec = Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Invalid Decimal value: {value!r}") from exc
    return dec.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def decimal_to_str(value: Decimal) -> str:
    """Serialize a Decimal to a canonical two-decimal string."""
    return str(to_decimal(value))


def clamp_int(value: int, low: int, high: int) -> int:
    """Clamp an integer within [low, high]."""
    return max(low, min(high, int(value)))


def clamp_float(value: float, low: float, high: float) -> float:
    """Clamp a float within [low, high]."""
    return max(low, min(high, float(value)))


# ---------------------------------------------------------------------------
# Bilingual localization (en / fa) + RTL/LTR + aria-live accessibility helpers
# ---------------------------------------------------------------------------

def get_text_direction(locale: str) -> str:
    """Return HTML dir attribute value for the requested locale."""
    return "rtl" if locale == "fa" else "ltr"


def make_aria_event(
    text_en: str,
    text_fa: str,
    locale: str = "en",
    politeness: str = "polite",
    category: str = "info",
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a screen-reader-friendly live announcement payload.

    Compatible with NVDA / system screen readers without forcing any custom TTS engine.
    """
    loc = locale if locale in SUPPORTED_LOCALES else "en"
    pol = politeness if politeness in ("polite", "assertive") else "polite"
    payload: Dict[str, Any] = {
        "locale": loc,
        "dir": get_text_direction(loc),
        "aria_live": pol,
        "category": category,
        "text": text_fa if loc == "fa" else text_en,
        "text_en": text_en,
        "text_fa": text_fa,
    }
    if extra:
        payload.update(extra)
    return payload


# ---------------------------------------------------------------------------
# Schema v1 JSON serialization & Delta diff/apply engine
# ---------------------------------------------------------------------------

_TOMBSTONE = {"__deleted__": True}


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from old_state to new_state.

    Includes schema_version = 1 and records deletions via sentinel tombstone objects.
    """
    diff = _diff_recursive(old_state, new_state)
    return {
        "schema_version": SCHEMA_VERSION,
        "delta": diff,
    }


def _diff_recursive(old_val: Any, new_val: Any) -> Any:
    if isinstance(old_val, Mapping) and isinstance(new_val, Mapping):
        changes: Dict[str, Any] = {}
        all_keys = set(old_val.keys()) | set(new_val.keys())
        for key in sorted(all_keys, key=str):
            if key not in new_val:
                changes[key] = dict(_TOMBSTONE)
            elif key not in old_val:
                changes[key] = new_val[key]
            else:
                sub_old = old_val[key]
                sub_new = new_val[key]
                if sub_old != sub_new:
                    if isinstance(sub_old, Mapping) and isinstance(sub_new, Mapping):
                        changes[key] = _diff_recursive(sub_old, sub_new)
                    else:
                        changes[key] = sub_new
        return changes
    return new_val


def apply_delta(base_state: Mapping[str, Any], delta_packet: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta packet produced by compute_delta onto base_state.

    Validates schema_version == 1 and returns a brand-new deep-copied state dict.
    """
    version = delta_packet.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported delta schema_version: {version!r} (expected {SCHEMA_VERSION})"
        )
    base_copy = json.loads(json.dumps(dict(base_state)))
    patch = delta_packet.get("delta", {})
    if not isinstance(patch, Mapping):
        raise ValueError("Delta payload must be a mapping")
    return _apply_recursive(base_copy, patch)


def _apply_recursive(target: Any, patch: Any) -> Any:
    if isinstance(target, dict) and isinstance(patch, Mapping):
        result = dict(target)
        for key, value in patch.items():
            if isinstance(value, Mapping) and value.get("__deleted__") is True and len(value) == 1:
                result.pop(key, None)
            elif isinstance(value, Mapping) and isinstance(result.get(key), dict):
                result[key] = _apply_recursive(result[key], value)
            else:
                result[key] = json.loads(json.dumps(value))
        return result
    return json.loads(json.dumps(patch))


def save_json(data: Mapping[str, Any], filepath: str) -> None:
    """Save a schema-versioned dictionary to a UTF-8 JSON file."""
    payload = dict(data)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    with open(filepath, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)


def load_json(filepath: str) -> Dict[str, Any]:
    """Load a UTF-8 JSON file and validate schema_version == 1."""
    with open(filepath, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version in {filepath}: {data.get('schema_version')!r}"
        )
    return data


# ---------------------------------------------------------------------------
# Clean Adapter Hooks for sports_infrastructure/ and sports_integration_qa
# ---------------------------------------------------------------------------

class StadiumVenueAdapter(Protocol):
    """Protocol implemented by sports_infrastructure/ venue providers."""

    def get_venue_info(self, stadium_id: str) -> Dict[str, Any]:
        ...

    def get_venue_capacity(self, stadium_id: str) -> int:
        ...

    def is_venue_available(self, stadium_id: str, match_date: str) -> bool:
        ...


@dataclass
class DefaultStadiumVenueAdapter:
    """Lightweight in-memory fallback adapter when sports_infrastructure/ is decoupled."""

    venues: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def register_venue(
        self,
        stadium_id: str,
        name: str,
        city: str,
        capacity: int,
        surface: str = "natural_turf",
        roofed: bool = False,
    ) -> None:
        self.venues[stadium_id] = {
            "stadium_id": stadium_id,
            "name": name,
            "city": city,
            "capacity": int(capacity),
            "surface": surface,
            "roofed": bool(roofed),
        }

    def get_venue_info(self, stadium_id: str) -> Dict[str, Any]:
        return dict(
            self.venues.get(
                stadium_id,
                {
                    "stadium_id": stadium_id,
                    "name": f"Municipal Ground ({stadium_id})",
                    "city": "Unknown",
                    "capacity": 15000,
                    "surface": "natural_turf",
                    "roofed": False,
                },
            )
        )

    def get_venue_capacity(self, stadium_id: str) -> int:
        return int(self.get_venue_info(stadium_id).get("capacity", 15000))

    def is_venue_available(self, stadium_id: str, match_date: str) -> bool:
        return bool(stadium_id and match_date)


@dataclass
class IntegrationQAEventHook:
    """Observer hook for sports_integration_qa to inspect league/match lifecycle events."""

    listeners: List[Callable[[str, Dict[str, Any]], None]] = field(default_factory=list)
    recorded_events: List[Dict[str, Any]] = field(default_factory=list)

    def register_listener(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        self.listeners.append(callback)

    def emit(self, event_name: str, payload: Dict[str, Any]) -> None:
        entry = {"event": event_name, "payload": json.loads(json.dumps(payload))}
        self.recorded_events.append(entry)
        for listener in self.listeners:
            listener(event_name, entry["payload"])
