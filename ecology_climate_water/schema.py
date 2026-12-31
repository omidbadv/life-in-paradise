"""Core schema, Decimal helpers, delta JSON persistence, and accessibility types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Literal, Optional, Tuple
import copy
import json

SCHEMA_VERSION: int = 1
ZERO: Decimal = Decimal("0")
ONE: Decimal = Decimal("1")
HUNDRED: Decimal = Decimal("100")

Language = Literal["en", "fa"]
TextDir = Literal["ltr", "rtl"]
AriaLive = Literal["off", "polite", "assertive"]

_DELETE_SENTINEL = "__lip_delete__"


def to_decimal(value: Any, quant: Optional[str] = None) -> Decimal:
    """Safely convert numeric or string values to Decimal without float drift."""
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, bool):
        result = Decimal(int(value))
    elif isinstance(value, int):
        result = Decimal(value)
    else:
        result = Decimal(str(value))
    if quant is not None:
        return result.quantize(Decimal(quant), rounding=ROUND_HALF_UP)
    return result


def dec_str(value: Decimal, quant: str = "0.01") -> str:
    """Format Decimal deterministically for JSON persistence."""
    return str(to_decimal(value, quant))


def clamp_decimal(value: Decimal, low: Decimal, high: Decimal) -> Decimal:
    """Clamp a Decimal within [low, high]."""
    if value < low:
        return low
    if value > high:
        return high
    return value


def lang_dir(lang: str) -> TextDir:
    """Return HTML text direction for the requested language."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass
class LocalizedText:
    """Bilingual English/Persian text pair."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))


@dataclass
class AccessibleMessage:
    """Screen-reader-ready message envelope with bilingual direction and aria-live."""

    message_id: str
    text: LocalizedText
    aria_live: AriaLive = "polite"
    category: str = "status"
    day: int = 0

    def render(self, lang: str = "en") -> Dict[str, Any]:
        return {
            "id": self.message_id,
            "lang": lang if lang in ("en", "fa") else "en",
            "dir": lang_dir(lang),
            "aria_live": self.aria_live,
            "category": self.category,
            "day": self.day,
            "text": self.text.get(lang),
        }

    def format_cli_line(self, lang: str = "en") -> str:
        direction = lang_dir(lang)
        prefix = "ALERT" if self.aria_live == "assertive" else "INFO"
        if lang == "fa":
            prefix = "هشدار" if self.aria_live == "assertive" else "اطلاع"
        return f"[{prefix} | lang={lang} dir={direction} aria-live={self.aria_live}] {self.text.get(lang)}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "text": self.text.to_dict(),
            "aria_live": self.aria_live,
            "category": self.category,
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibleMessage":
        return cls(
            message_id=str(data["message_id"]),
            text=LocalizedText.from_dict(data["text"]),
            aria_live=data.get("aria_live", "polite"),
            category=str(data.get("category", "status")),
            day=int(data.get("day", 0)),
        )


@dataclass
class CharacterProfile:
    """Player or NPC profile — characters are sighted by default (is_blind=False)."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: Language = "en"
    screen_reader_mode: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "screen_reader_mode": self.screen_reader_mode,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=data.get("preferred_lang", "en"),
            screen_reader_mode=bool(data.get("screen_reader_mode", False)),
        )


def compute_delta(base: Dict[str, Any], updated: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive delta dict from base state to updated state."""
    delta: Dict[str, Any] = {}
    base_keys = set(base.keys())
    updated_keys = set(updated.keys())

    for removed_key in sorted(base_keys - updated_keys):
        delta[removed_key] = _DELETE_SENTINEL

    for key in sorted(updated_keys):
        new_val = updated[key]
        if key not in base:
            delta[key] = copy.deepcopy(new_val)
            continue
        old_val = base[key]
        if old_val == new_val:
            continue
        if isinstance(old_val, dict) and isinstance(new_val, dict):
            sub_delta = compute_delta(old_val, new_val)
            if sub_delta:
                delta[key] = sub_delta
        else:
            delta[key] = copy.deepcopy(new_val)

    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta dict produced by compute_delta to a deep copy of base."""
    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _DELETE_SENTINEL:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def dumps_canonical_json(payload: Dict[str, Any]) -> str:
    """Serialize payload deterministically to UTF-8 JSON (preserving Persian text)."""
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)


def loads_canonical_json(raw: str) -> Dict[str, Any]:
    """Deserialize JSON payload and return a dictionary."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected top-level JSON object.")
    return data


def validate_schema_version(data: Dict[str, Any]) -> int:
    """Validate that loaded state matches SCHEMA_VERSION."""
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: expected {SCHEMA_VERSION}, got {version!r}"
        )
    return int(version)
