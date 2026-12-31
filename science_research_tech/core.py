"""Core utilities, Decimal helpers, delta JSON persistence, and accessibility.

ALL scientific data, journals, papers, experiments, patents, companies, and
metrics in this package are strictly fictional / in-world simulation data for
`omidbadv/life-in-paradise` and NEVER represent real scientific research.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple
import json

SCHEMA_VERSION: int = 1
QUANT_MONEY = Decimal("0.01")

FICTIONAL_NOTICE_EN = (
    "FICTIONAL IN-WORLD SIMULATION DATA ONLY — Not real scientific research, "
    "journals, papers, patents, or commercial entities."
)
FICTIONAL_NOTICE_FA = (
    "صرفاً داده‌های تخیلی درون‌جهانی شبیه‌سازی — پژوهش، ژورنال، مقاله یا ثبت اختراع واقعی نیست."
)

# Sentinel used in delta JSON diffs to mark deleted keys.
_DELETE_SENTINEL = {"__delta_op__": "delete"}


def D(value: Any) -> Decimal:
    """Convert int/str/Decimal safely to a 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        return value.quantize(QUANT_MONEY, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(QUANT_MONEY, rounding=ROUND_HALF_UP)


def money_str(value: Decimal) -> str:
    """Serialize a Decimal amount as an exact 2-decimal string."""
    return f"{D(value):.2f}"


def money_from(value: Any) -> Decimal:
    """Deserialize a Decimal amount from JSON string/int/Decimal."""
    return D(value)


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'en' or 'fa'."""
    low = (lang or "en").strip().lower()
    if low.startswith("fa") or low in ("persian", "farsi"):
        return "fa"
    return "en"


def text_direction(lang: str) -> str:
    """Return HTML/ARIA text direction ('rtl' for Persian, 'ltr' for English)."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


def get_fictional_notice(lang: str = "en") -> str:
    """Return the localized fictional-simulation disclaimer."""
    return FICTIONAL_NOTICE_FA if normalize_lang(lang) == "fa" else FICTIONAL_NOTICE_EN


@dataclass
class BilingualText:
    """Container for paired English and Persian strings."""

    en: str
    fa: str = ""

    def get(self, lang: str = "en") -> str:
        norm = normalize_lang(lang)
        if norm == "fa" and self.fa:
            return self.fa
        return self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BilingualText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))


@dataclass
class AccessibilityMessage:
    """Screen-reader-friendly announcement metadata (NVDA / CLI compatible).

    Does NOT force any custom TTS engine; emits structured text and ARIA hints
    (`dir`, `aria-live`) that terminal or web UI layers can consume directly.
    """

    text: str
    lang: str = "en"
    politeness: str = "polite"  # 'polite' or 'assertive'

    def __post_init__(self) -> None:
        self.lang = normalize_lang(self.lang)
        if self.politeness not in ("polite", "assertive"):
            raise ValueError("politeness must be 'polite' or 'assertive'")

    @property
    def direction(self) -> str:
        return text_direction(self.lang)

    def to_aria_attrs(self) -> Dict[str, str]:
        return {
            "lang": self.lang,
            "dir": self.direction,
            "aria-live": self.politeness,
            "role": "alert" if self.politeness == "assertive" else "status",
        }

    def format_cli(self) -> str:
        """Render a concise screen-reader-friendly CLI line."""
        tag = "ALERT" if self.politeness == "assertive" else "INFO"
        return f"[{tag} lang={self.lang} dir={self.direction} aria-live={self.politeness}] {self.text}"

    def to_html_region(self) -> str:
        """Render a semantic HTML live region snippet."""
        attrs = self.to_aria_attrs()
        return (
            f'<div lang="{attrs["lang"]}" dir="{attrs["dir"]}" '
            f'aria-live="{attrs["aria-live"]}" role="{attrs["role"]}">'
            f"{self.text}</div>"
        )


def announce(
    en: str,
    fa: str = "",
    lang: str = "en",
    politeness: str = "polite",
) -> AccessibilityMessage:
    """Create a localized AccessibilityMessage."""
    bt = BilingualText(en=en, fa=fa or en)
    return AccessibilityMessage(text=bt.get(lang), lang=lang, politeness=politeness)


@dataclass
class Character:
    """Minimal in-world character profile.

    Characters are sighted by default (`is_blind=False`).
    """

    character_id: str
    name: str
    role: str = "citizen"
    affiliation: str = ""
    preferred_lang: str = "en"
    is_blind: bool = False
    skills: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.preferred_lang = normalize_lang(self.preferred_lang)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "role": self.role,
            "affiliation": self.affiliation,
            "preferred_lang": self.preferred_lang,
            "is_blind": self.is_blind,
            "skills": list(self.skills),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            role=str(data.get("role", "citizen")),
            affiliation=str(data.get("affiliation", "")),
            preferred_lang=str(data.get("preferred_lang", "en")),
            is_blind=bool(data.get("is_blind", False)),
            skills=list(data.get("skills", [])),
        )


def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from `old` to `new`."""
    delta: Dict[str, Any] = {}
    for key in old:
        if key not in new:
            delta[key] = dict(_DELETE_SENTINEL)
    for key, new_val in new.items():
        if key not in old:
            delta[key] = new_val
        else:
            old_val = old[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = new_val
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta diff produced by `compute_delta` onto a deep copy of `base`."""
    result = json.loads(json.dumps(base))
    for key, val in delta.items():
        if isinstance(val, dict) and val == _DELETE_SENTINEL:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = val
    return result


def validate_schema(data: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate serialized schema version."""
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        return False, f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})"
    return True, "ok"
