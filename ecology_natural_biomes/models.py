"""Core data models, constants, Decimal helpers, and delta JSON serialization."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
import copy
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION: int = 1
PARADISE_PROVINCE_ID: str = "paradise-province"
DEFAULT_PROVINCE_COUNT: int = 500
DEFAULT_STATE_COUNT: int = 500

TWO_PLACES = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")


def to_decimal(value: Any, default: str = "0.00") -> Decimal:
    """Convert any numeric or string input to a quantized Decimal."""
    if value is None:
        return Decimal(default)
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a floating-point value to [low, high]."""
    return max(low, min(high, value))


class Season(str, Enum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"

    @classmethod
    def from_day(cls, day_of_year: int) -> "Season":
        day = day_of_year % 360
        if day < 90:
            return cls.SPRING
        if day < 180:
            return cls.SUMMER
        if day < 270:
            return cls.AUTUMN
        return cls.WINTER


class LocalizedText:
    """Bilingual Persian (fa) and English (en) text pair."""

    def __init__(self, en: str, fa: str) -> None:
        self.en = en
        self.fa = fa

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LocalizedText):
            return False
        return self.en == other.en and self.fa == other.fa

    def __repr__(self) -> str:
        return f"LocalizedText(en={self.en!r}, fa={self.fa!r})"


@dataclass
class CharacterProfile:
    """Minimal character profile respecting sighted-by-default convention."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: str = "en"
    logged_species_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "logged_species_ids": list(self.logged_species_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            logged_species_ids=list(data.get("logged_species_ids", [])),
        )


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive JSON-safe delta from old_state to new_state."""
    removed_marker = "__removed__"

    def _diff(old_val: Any, new_val: Any) -> Any:
        if isinstance(old_val, dict) and isinstance(new_val, dict):
            delta: Dict[str, Any] = {}
            all_keys = set(old_val.keys()) | set(new_val.keys())
            for key in sorted(all_keys):
                if key not in new_val:
                    delta[key] = removed_marker
                elif key not in old_val:
                    delta[key] = copy.deepcopy(new_val[key])
                else:
                    sub = _diff(old_val[key], new_val[key])
                    if sub is not _NO_CHANGE:
                        delta[key] = sub
            return delta if delta else _NO_CHANGE
        if old_val == new_val:
            return _NO_CHANGE
        return copy.deepcopy(new_val)

    _NO_CHANGE = object()
    diff_body = _diff(old_state, new_state)
    changes = {} if diff_body is _NO_CHANGE else diff_body
    return {
        "schema_version": SCHEMA_VERSION,
        "type": "ecology_delta",
        "changes": changes,
    }


def apply_delta(base_state: Dict[str, Any], delta_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by compute_delta to base_state without mutating it."""
    if int(delta_payload.get("schema_version", 0)) != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {delta_payload.get('schema_version')}"
        )
    removed_marker = "__removed__"
    result = copy.deepcopy(base_state)

    def _apply(target: Dict[str, Any], patch: Dict[str, Any]) -> None:
        for key, value in patch.items():
            if value == removed_marker:
                target.pop(key, None)
            elif isinstance(value, dict) and isinstance(target.get(key), dict):
                _apply(target[key], value)
            else:
                target[key] = copy.deepcopy(value)

    _apply(result, delta_payload.get("changes", {}))
    return result
