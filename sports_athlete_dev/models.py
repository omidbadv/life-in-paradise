"""Shared primitives, Decimal helpers, localization (fa/en), and delta JSON persistence.

All monetary values use :class:`decimal.Decimal` and serialize as exact strings.
All health/fatigue/recovery fields represent strictly fictional, general game mechanics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Mapping
import json
import uuid

SCHEMA_VERSION: int = 1
TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")


class Language(str, Enum):
    EN = "en"
    FA = "fa"


def text_direction(lang: str | Language) -> str:
    """Return HTML dir attribute value for the given language."""
    code = lang.value if isinstance(lang, Language) else str(lang).lower()
    return "rtl" if code == "fa" else "ltr"


def format_aria_announcement(
    message: str,
    lang: str | Language = Language.EN,
    politeness: str = "polite",
    role: str = "status",
) -> dict[str, str]:
    """Return structured screen-reader announcement metadata compatible with NVDA."""
    level = politeness if politeness in {"polite", "assertive", "off"} else "polite"
    code = lang.value if isinstance(lang, Language) else str(lang).lower()
    return {
        "lang": "fa" if code == "fa" else "en",
        "dir": text_direction(code),
        "role": role,
        "aria_live": level,
        "text": message,
    }


def render_aria_html_span(
    message: str,
    lang: str | Language = Language.EN,
    politeness: str = "polite",
) -> str:
    """Render an accessible live-region span with lang, dir, and aria-live."""
    meta = format_aria_announcement(message, lang=lang, politeness=politeness)
    escaped = (
        meta["text"]
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    return (
        f'<span lang="{meta["lang"]}" dir="{meta["dir"]}" '
        f'role="{meta["role"]}" aria-live="{meta["aria_live"]}">{escaped}</span>'
    )


def D(value: Decimal | int | str | float) -> Decimal:
    """Convert numeric input to a 2-decimal-place Decimal using ROUND_HALF_UP."""
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    if isinstance(value, float):
        return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def to_decimal_str(value: Decimal | int | str) -> str:
    return str(D(value))


def from_decimal_str(value: str | Decimal | int) -> Decimal:
    return D(value)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def today_iso() -> str:
    return date.today().isoformat()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# Localization dictionary (EN / FA)
# ---------------------------------------------------------------------------

TRANSLATIONS: dict[str, dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Athlete Development, Academies & Pro Careers",
        "fa": "زندگی در بهشت — پرورش ورزشکار، آکادمی‌ها و دوران حرفه‌ای",
    },
    "menu_prompt": {
        "en": "Choose an option (number or q to quit): ",
        "fa": "یک گزینه را انتخاب کنید (شماره یا q برای خروج): ",
    },
    "menu_toggle_lang": {
        "en": "Switch language (EN/FA)",
        "fa": "تغییر زبان (فارسی/انگلیسی)",
    },
    "menu_view_profile": {
        "en": "View athlete profile",
        "fa": "مشاهده پروفایل ورزشکار",
    },
    "menu_view_skills": {
        "en": "View 10 core athletic skills",
        "fa": "مشاهده ۱۰ مهارت اصلی ورزشی",
    },
    "menu_view_academies": {
        "en": "Browse 13 sports academies",
        "fa": "مشاهده ۱۳ نوع آکادمی ورزشی",
    },
    "menu_view_pathway": {
        "en": "View career pathway status",
        "fa": "مشاهده وضعیت مسیر حرفه‌ای",
    },
    "menu_run_demo": {
        "en": "Run full acceptance demo",
        "fa": "اجرای دمو کامل پذیرش",
    },
    "menu_save_snapshot": {
        "en": "Export schema_version=1 JSON snapshot",
        "fa": "خروجی JSON با schema_version=1",
    },
    "menu_quit": {
        "en": "Exit",
        "fa": "خروج",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please enter a listed option number.",
        "fa": "گزینه نامعتبر است. لطفاً یکی از شماره‌های لیست را وارد کنید.",
    },
    "goodbye": {
        "en": "Session ended. Goodbye.",
        "fa": "جلسه پایان یافت. خداحافظ.",
    },
    "sighted_default_note": {
        "en": "Sighted character (is_blind=False)",
        "fa": "شخصیت بینا (is_blind=False)",
    },
    "fatigue_warning": {
        "en": "High fatigue detected: training restricted until general in-game rest.",
        "fa": "خستگی بالا تشخیص داده شد: تمرین تا زمان استراحت عمومی بازی محدود است.",
    },
    "promotion_notice": {
        "en": "Athlete promoted to a new stage.",
        "fa": "ورزشکار به مرحله جدید ارتقا یافت.",
    },
}


def t(key: str, lang: str | Language = Language.EN, fallback: str | None = None) -> str:
    code = lang.value if isinstance(lang, Language) else str(lang).lower()
    entry = TRANSLATIONS.get(key)
    if not entry:
        return fallback if fallback is not None else key
    return entry.get(code, entry.get("en", fallback or key))


# ---------------------------------------------------------------------------
# Delta JSON diff / apply helpers (schema_version = 1)
# ---------------------------------------------------------------------------

_TOMBSTONE = "__DELETE__"


def compute_delta(old: Mapping[str, Any], new: Mapping[str, Any]) -> dict[str, Any]:
    """Compute a minimal recursive delta dict transforming ``old`` into ``new``."""
    delta: dict[str, Any] = {}
    old_keys = set(old.keys())
    new_keys = set(new.keys())

    for key in old_keys - new_keys:
        delta[key] = _TOMBSTONE

    for key in new_keys:
        new_val = new[key]
        if key not in old:
            delta[key] = new_val
            continue
        old_val = old[key]
        if isinstance(old_val, Mapping) and isinstance(new_val, Mapping):
            sub_delta = compute_delta(old_val, new_val)
            if sub_delta:
                delta[key] = sub_delta
        elif old_val != new_val:
            delta[key] = new_val

    return delta


def apply_delta(base: Mapping[str, Any], delta: Mapping[str, Any]) -> dict[str, Any]:
    """Apply a delta produced by :func:`compute_delta` to ``base``."""
    result: dict[str, Any] = json.loads(json.dumps(dict(base)))
    for key, patch_val in delta.items():
        if patch_val == _TOMBSTONE:
            result.pop(key, None)
        elif (
            isinstance(patch_val, Mapping)
            and key in result
            and isinstance(result[key], Mapping)
        ):
            result[key] = apply_delta(result[key], patch_val)
        else:
            result[key] = json.loads(json.dumps(patch_val))
    return result


def wrap_envelope(payload: dict[str, Any], entity_type: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "entity_type": entity_type,
        "data": payload,
    }


def unwrap_envelope(envelope: Mapping[str, Any], expected_type: str | None = None) -> dict[str, Any]:
    version = envelope.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})")
    if expected_type is not None and envelope.get("entity_type") != expected_type:
        raise ValueError(
            f"Unexpected entity_type: {envelope.get('entity_type')!r} (expected {expected_type!r})"
        )
    data = envelope.get("data")
    if not isinstance(data, dict):
        raise ValueError("Envelope 'data' field must be a dict.")
    return data


@dataclass
class BilingualLabel:
    en: str
    fa: str

    def get(self, lang: str | Language = Language.EN) -> str:
        code = lang.value if isinstance(lang, Language) else str(lang).lower()
        return self.fa if code == "fa" else self.en

    def to_dict(self) -> dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BilingualLabel":
        return cls(en=str(data["en"]), fa=str(data["fa"]))
