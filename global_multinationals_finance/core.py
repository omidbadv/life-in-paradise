"""Core utilities for Package 05: global_multinationals_finance.

Pure Python stdlib, strict Decimal arithmetic, schema_version = 1,
delta JSON save/load helpers, bilingual (fa/en) localization with
RTL/LTR direction and aria-live metadata, and sighted-by-default characters.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional, Tuple
import json

SCHEMA_VERSION: int = 1

MONEY_QUANT = Decimal("0.01")
RATE_QUANT = Decimal("0.000001")
PCT_QUANT = Decimal("0.0001")

_SENTINEL_DELETED = "__GMF_DELETED__"


def D(value: Any) -> Decimal:
    """Convert any numeric/string value safely into a Decimal."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("Boolean cannot be converted to Decimal")
    if isinstance(value, float):
        return Decimal(str(value))
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid Decimal value: {value!r}") from exc


def money(value: Any) -> Decimal:
    """Quantize monetary values to 2 decimal places using ROUND_HALF_UP."""
    return D(value).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def rate(value: Any) -> Decimal:
    """Quantize FX or interest rates to 6 decimal places."""
    return D(value).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def pct(value: Any) -> Decimal:
    """Quantize ratios/percentages (0.0000-1.0000+) to 4 decimal places."""
    return D(value).quantize(PCT_QUANT, rounding=ROUND_HALF_UP)


def dec_str(value: Any) -> str:
    """Serialize a Decimal safely to string for JSON persistence."""
    return str(D(value))


def get_lang_dir(lang: str) -> str:
    """Return HTML direction attribute value for the language ('rtl' or 'ltr')."""
    normalized = (lang or "en").strip().lower()
    return "rtl" if normalized.startswith("fa") else "ltr"


def get_aria_live_attrs(politeness: str = "polite", lang: str = "en") -> Dict[str, str]:
    """Return screen-reader-friendly HTML/ARIA metadata without forcing custom TTS."""
    level = politeness if politeness in ("polite", "assertive", "off") else "polite"
    return {
        "lang": "fa" if (lang or "en").lower().startswith("fa") else "en",
        "dir": get_lang_dir(lang),
        "aria-live": level,
        "aria-atomic": "true",
    }


def format_accessible_message(
    text: str,
    lang: str = "en",
    politeness: str = "polite",
) -> Dict[str, Any]:
    """Build a structured, NVDA/screen-reader-compatible bilingual announcement."""
    attrs = get_aria_live_attrs(politeness=politeness, lang=lang)
    return {
        "text": text,
        "lang": attrs["lang"],
        "dir": attrs["dir"],
        "aria_live": attrs["aria-live"],
        "aria_atomic": attrs["aria-atomic"],
        "html": (
            f'<div lang="{attrs["lang"]}" dir="{attrs["dir"]}" '
            f'aria-live="{attrs["aria-live"]}" aria-atomic="true">{text}</div>'
        ),
    }


@dataclass
class CharacterAccessibilityProfile:
    """Character accessibility flags. Characters are sighted by default."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: str = "en"
    screen_reader_hints: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "screen_reader_hints": self.screen_reader_hints,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterAccessibilityProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            screen_reader_hints=bool(data.get("screen_reader_hints", False)),
        )


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta from old_state to new_state."""
    delta: Dict[str, Any] = {}
    old_keys = set(old_state.keys())
    new_keys = set(new_state.keys())

    for key in sorted(old_keys - new_keys):
        delta[key] = _SENTINEL_DELETED

    for key in sorted(new_keys):
        if key not in old_state:
            delta[key] = new_state[key]
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if isinstance(old_val, Mapping) and isinstance(new_val, Mapping):
                sub = compute_delta(old_val, new_val)
                if sub:
                    delta[key] = sub
            elif old_val != new_val:
                delta[key] = new_val
    return delta


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a recursive delta dictionary onto base_state and return a new dict."""
    result: Dict[str, Any] = json.loads(json.dumps(base_state))
    for key, patch in delta.items():
        if patch == _SENTINEL_DELETED:
            result.pop(key, None)
        elif (
            isinstance(patch, Mapping)
            and isinstance(result.get(key), Mapping)
            and _SENTINEL_DELETED not in (patch,)
        ):
            result[key] = apply_delta(result[key], patch)
        else:
            result[key] = json.loads(json.dumps(patch))
    return result


I18N: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Global Multinationals, FDI & Finance (Fictional Simulation)",
        "fa": "شرکت‌های چندملیتی، سرمایه‌گذاری خارجی و مالی جهانی (شبیه‌سازی تخیلی)",
    },
    "disclaimer": {
        "en": "All markets, stocks, bonds, and FX rules are strictly fictional with no guaranteed profit.",
        "fa": "تمامی بازارها، سهام، اوراق و محدودیت‌های ارزی کاملاً تخیلی بوده و هیچ سود تضمینی وجود ندارد.",
    },
    "menu_prompt": {
        "en": "Select an action number (0 to exit): ",
        "fa": "شماره گزینه مورد نظر را وارد کنید (0 برای خروج): ",
    },
    "menu_summary": {
        "en": "1. Consolidated MNC Report",
        "fa": "1. گزارش تلفیقی شرکت چندملیتی",
    },
    "menu_fdi": {
        "en": "2. FDI & Joint Venture ROI",
        "fa": "2. سرمایه‌گذاری مستقیم خارجی و بازده سرمایه",
    },
    "menu_hiring": {
        "en": "3. International Hiring & Transfers",
        "fa": "3. استخدام بین‌المللی و انتقال درون‌سازمانی",
    },
    "menu_fx": {
        "en": "4. FX Accounts & Cross-Border Transfer",
        "fa": "4. حساب‌های ارزی و حواله فرامرزی",
    },
    "menu_market": {
        "en": "5. Fictional Stock Exchange & Portfolio",
        "fa": "5. بورس تخیلی و سبد سرمایه‌گذاری",
    },
    "menu_intercompany": {
        "en": "6. Inter-Company Trade & Logistics",
        "fa": "6. تجارت درون‌گروهی و لجستیک",
    },
    "menu_competition": {
        "en": "7. Global Competition & Restructuring",
        "fa": "7. رقابت جهانی و بازسازی مالی",
    },
    "menu_lang": {
        "en": "8. Switch Language (English / فارسی)",
        "fa": "8. تغییر زبان (فارسی / English)",
    },
    "menu_exit": {
        "en": "0. Exit",
        "fa": "0. خروج",
    },
    "goodbye": {
        "en": "Session ended.",
        "fa": "جلسه به پایان رسید.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please enter a listed number.",
        "fa": "انتخاب نامعتبر است. لطفاً یکی از شماره‌های فهرست را وارد کنید.",
    },
    "switched_lang": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی تغییر یافت (راست‌به‌چپ).",
    },
}


def t(key: str, lang: str = "en") -> str:
    """Translate a UI key to Persian or English."""
    code = "fa" if (lang or "en").lower().startswith("fa") else "en"
    entry = I18N.get(key)
    if not entry:
        return key
    return entry.get(code, entry.get("en", key))
