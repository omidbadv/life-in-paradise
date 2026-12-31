"""Shared core utilities for Planet, Ecology & Sustainable Civilization — Package 04.

Provides Decimal money/quantity helpers, schema_version=1 serialization,
delta JSON diff/apply, bilingual (en/fa) RTL/LTR metadata, and NVDA-friendly
aria-live announcement records. Pure Python stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Literal, Optional, Tuple
import json

SCHEMA_VERSION: int = 1
TWO_PLACES = Decimal("0.01")
THREE_PLACES = Decimal("0.001")
FOUR_PLACES = Decimal("0.0001")

LocaleCode = Literal["en", "fa"]
AriaLive = Literal["polite", "assertive"]

_MISSING = object()
_TOMBSTONE = {"__deleted__": True}


def D(value: Any) -> Decimal:
    """Safely convert int, float, str, or Decimal to Decimal."""
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def money(value: Any) -> Decimal:
    """Quantize a monetary value to 2 decimal places using ROUND_HALF_UP."""
    return D(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def kg(value: Any) -> Decimal:
    """Quantize a mass/weight value (kg) to 3 decimal places."""
    return D(value).quantize(THREE_PLACES, rounding=ROUND_HALF_UP)


def pct(value: Any) -> Decimal:
    """Quantize a percentage value (0-100) to 2 decimal places."""
    return D(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def clamp_decimal(value: Decimal, low: Decimal, high: Decimal) -> Decimal:
    """Clamp a Decimal value within [low, high]."""
    if value < low:
        return low
    if value > high:
        return high
    return value


def get_direction(lang: str) -> str:
    """Return HTML text direction ('rtl' for Persian, 'ltr' for English)."""
    return "rtl" if lang == "fa" else "ltr"


def get_locale_meta(lang: str) -> Dict[str, str]:
    """Return normalized locale metadata for screen-reader & UI rendering."""
    normalized = "fa" if lang == "fa" else "en"
    return {
        "lang": normalized,
        "dir": get_direction(normalized),
        "screen_reader_hint": "system-default",
        "force_custom_tts": "false",
    }


def tr(lang: str, en: str, fa: str) -> str:
    """Return localized text for English ('en') or Persian ('fa')."""
    return fa if lang == "fa" else en


@dataclass
class AriaAnnouncement:
    """Screen-reader announcement payload with aria-live politeness level."""

    message_en: str
    message_fa: str
    live: AriaLive = "polite"
    category: str = "status"

    def render(self, lang: str = "en") -> Dict[str, str]:
        normalized = "fa" if lang == "fa" else "en"
        return {
            "lang": normalized,
            "dir": get_direction(normalized),
            "aria_live": self.live,
            "category": self.category,
            "text": tr(normalized, self.message_en, self.message_fa),
        }

    def format_cli(self, lang: str = "en") -> str:
        rendered = self.render(lang)
        return f'[dir="{rendered["dir"]}" aria-live="{rendered["aria_live"]}"] {rendered["text"]}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "live": self.live,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AriaAnnouncement":
        return cls(
            message_en=data["message_en"],
            message_fa=data["message_fa"],
            live=data.get("live", "polite"),
            category=data.get("category", "status"),
        )


def compute_delta(old_state: Any, new_state: Any) -> Any:
    """Compute a minimal recursive JSON-compatible delta from old_state to new_state.

    Deleted dict keys are marked with {"__deleted__": True}.
    """
    if isinstance(old_state, dict) and isinstance(new_state, dict):
        diff: Dict[str, Any] = {}
        all_keys = set(old_state.keys()) | set(new_state.keys())
        for key in sorted(all_keys):
            old_val = old_state.get(key, _MISSING)
            new_val = new_state.get(key, _MISSING)
            if new_val is _MISSING:
                diff[key] = dict(_TOMBSTONE)
            elif old_val is _MISSING:
                diff[key] = new_val
            elif old_val != new_val:
                if isinstance(old_val, dict) and isinstance(new_val, dict):
                    nested = compute_delta(old_val, new_val)
                    if nested:
                        diff[key] = nested
                else:
                    diff[key] = new_val
        return diff
    return new_state


def apply_delta(base_state: Any, delta: Any) -> Any:
    """Apply a delta produced by compute_delta onto base_state and return a new copy."""
    if not isinstance(base_state, dict) or not isinstance(delta, dict):
        return delta
    result = json.loads(json.dumps(base_state))
    for key, patch in delta.items():
        if isinstance(patch, dict) and patch.get("__deleted__") is True:
            result.pop(key, None)
        elif (
            key in result
            and isinstance(result[key], dict)
            and isinstance(patch, dict)
            and patch.get("__deleted__") is not True
        ):
            result[key] = apply_delta(result[key], patch)
        else:
            result[key] = json.loads(json.dumps(patch))
    return result


def serialize_with_schema(payload: Dict[str, Any], schema_version: int = SCHEMA_VERSION) -> Dict[str, Any]:
    """Wrap a state dictionary with schema_version metadata."""
    wrapped = dict(payload)
    wrapped["schema_version"] = schema_version
    return wrapped


def validate_schema(data: Dict[str, Any], expected: int = SCHEMA_VERSION) -> None:
    """Validate schema_version in a serialized dictionary."""
    version = data.get("schema_version")
    if version != expected:
        raise ValueError(f"Unsupported schema_version={version!r}; expected {expected}")


def dumps_json(data: Dict[str, Any], indent: int = 2) -> str:
    """Serialize a dict to UTF-8 friendly JSON (keeps Persian readable)."""
    return json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=True)


def loads_json(raw: str) -> Dict[str, Any]:
    """Deserialize JSON string back to dict."""
    return json.loads(raw)


@dataclass
class CharacterProfile:
    """In-world character accessibility profile. Sighted by default."""

    character_id: str
    name_en: str
    name_fa: str
    is_blind: bool = False
    preferred_lang: LocaleCode = "en"
    district: str = "central"
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "district": self.district,
            "notes": list(self.notes),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=data.get("preferred_lang", "en"),
            district=data.get("district", "central"),
            notes=list(data.get("notes", [])),
        )


def round_trip_delta(old_dict: Dict[str, Any], new_dict: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Utility returning (delta, reconstructed_new_dict)."""
    delta = compute_delta(old_dict, new_dict)
    reconstructed = apply_delta(old_dict, delta)
    return delta, reconstructed
