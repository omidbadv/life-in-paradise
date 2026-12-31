"""Core utilities for game_dev_digital_entertainment.

Provides:
- Decimal quantization and safe serialization helpers
- schema_version = 1 validation
- Delta JSON diff / apply / save / load utilities
- Bilingual (fa / en) localization with dir ("rtl" / "ltr") and aria-live announcements
- Base Character / Person dataclass with is_blind=False (sighted by default)
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION: int = 1
TWO_DP = Decimal("0.01")


def D(value: Any) -> Decimal:
    """Convert a numeric, string, or Decimal value into a quantized Decimal (0.01)."""
    if isinstance(value, Decimal):
        return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def d_to_str(value: Decimal) -> str:
    """Serialize a Decimal safely as a fixed 2-decimal string."""
    return str(D(value))


def d_from_str(value: Any) -> Decimal:
    """Deserialize a string/number back into a quantized Decimal."""
    return D(value)


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'fa' or 'en' (default 'en')."""
    if not lang:
        return "en"
    lowered = lang.strip().lower()
    if lowered.startswith("fa") or lowered.startswith("per"):
        return "fa"
    return "en"


def text_direction(lang: str) -> str:
    """Return HTML/UI text direction for the language."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


def t(en: str, fa: str, lang: str = "en") -> str:
    """Select bilingual text based on language code."""
    return fa if normalize_lang(lang) == "fa" else en


@dataclass
class AriaAnnouncement:
    """Screen-reader-friendly announcement record (NVDA / system screen reader safe)."""

    message: str
    lang: str = "en"
    politeness: str = "polite"  # "polite" | "assertive"
    direction: str = field(init=False)

    def __post_init__(self) -> None:
        self.lang = normalize_lang(self.lang)
        self.direction = text_direction(self.lang)
        if self.politeness not in ("polite", "assertive"):
            raise ValueError(f"Unsupported aria-live politeness: {self.politeness}")

    def to_html_attrs(self) -> Dict[str, str]:
        return {
            "lang": self.lang,
            "dir": self.direction,
            "aria-live": self.politeness,
            "role": "alert" if self.politeness == "assertive" else "status",
        }

    def to_markup(self) -> str:
        attrs = self.to_html_attrs()
        return (
            f'<div lang="{attrs["lang"]}" dir="{attrs["dir"]}" '
            f'aria-live="{attrs["aria-live"]}" role="{attrs["role"]}">'
            f"{self.message}</div>"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "lang": self.lang,
            "dir": self.direction,
            "aria_live": self.politeness,
        }


def make_announcement(
    en: str,
    fa: str,
    lang: str = "en",
    politeness: str = "polite",
) -> AriaAnnouncement:
    """Create a bilingual AriaAnnouncement."""
    norm = normalize_lang(lang)
    return AriaAnnouncement(
        message=t(en, fa, norm),
        lang=norm,
        politeness=politeness,
    )


@dataclass
class Character:
    """Base in-world character. Characters are sighted by default (is_blind=False)."""

    character_id: str
    name: str
    is_blind: bool = False
    accessibility_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "accessibility_notes": self.accessibility_notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            accessibility_notes=data.get("accessibility_notes", ""),
        )


# ---------------------------------------------------------------------------
# Delta JSON diff / apply / save / load helpers (schema_version = 1)
# ---------------------------------------------------------------------------

_DELETED = "__LIP_DELETED__"


def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta from `old` to `new`."""
    delta: Dict[str, Any] = {}
    all_keys = set(old.keys()) | set(new.keys())
    for key in sorted(all_keys):
        if key not in new:
            delta[key] = _DELETED
        elif key not in old:
            delta[key] = copy.deepcopy(new[key])
        else:
            old_val, new_val = old[key], new[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = copy.deepcopy(new_val)
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Return a new dict produced by applying `delta` onto a deep copy of `base`."""
    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _DELETED:
            result.pop(key, None)
        elif (
            isinstance(val, dict)
            and key in result
            and isinstance(result[key], dict)
        ):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def wrap_snapshot(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap a serialized state dictionary with schema_version metadata."""
    return {
        "schema_version": SCHEMA_VERSION,
        "type": "snapshot",
        "payload": copy.deepcopy(payload),
    }


def wrap_delta(base_payload: Dict[str, Any], updated_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Create a schema-versioned delta envelope between two states."""
    return {
        "schema_version": SCHEMA_VERSION,
        "type": "delta",
        "delta": compute_delta(base_payload, updated_payload),
    }


def save_json(data: Dict[str, Any], path: str | Path) -> Path:
    """Write a JSON document using UTF-8 encoding."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
    return target


def load_json(path: str | Path) -> Dict[str, Any]:
    """Read and validate schema_version on a JSON document."""
    target = Path(path)
    with target.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version {version!r}; expected {SCHEMA_VERSION}"
        )
    return data


def save_delta_state(
    old_state: Dict[str, Any],
    new_state: Dict[str, Any],
    path: str | Path,
) -> Dict[str, Any]:
    """Save only the delta between `old_state` and `new_state` to disk."""
    envelope = wrap_delta(old_state, new_state)
    save_json(envelope, path)
    return envelope


def load_delta_state(base_state: Dict[str, Any], path: str | Path) -> Dict[str, Any]:
    """Load a snapshot or apply a saved delta file onto `base_state`."""
    envelope = load_json(path)
    kind = envelope.get("type")
    if kind == "snapshot":
        return copy.deepcopy(envelope["payload"])
    if kind == "delta":
        return apply_delta(base_state, envelope["delta"])
    raise ValueError(f"Unknown save envelope type: {kind!r}")


def compare_states(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Return (number_of_changed_top_level_keys, delta_dict)."""
    delta = compute_delta(old_state, new_state)
    return len(delta), delta
