"""Shared core utilities for film_theatre_media simulation package.

Pure Python stdlib, Decimal financial precision, schema_version = 1,
delta JSON save/load, bilingual Persian (fa) / English (en) strings,
RTL/LTR direction helpers, and NVDA-friendly aria-live announcements.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION: int = 1
_PENNY = Decimal("0.01")
_DELETED = "__FTM_DELETED__"


def money(value: Decimal | int | float | str) -> Decimal:
    """Convert a numeric value to a quantized Decimal (0.01, ROUND_HALF_UP)."""
    if isinstance(value, Decimal):
        return value.quantize(_PENNY, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(_PENNY, rounding=ROUND_HALF_UP)


def decimal_str(value: Decimal) -> str:
    """Serialize Decimal safely as a fixed-precision string."""
    return str(money(value))


def parse_decimal(value: Any) -> Decimal:
    """Deserialize Decimal from string or numeric representation."""
    return money(str(value))


def get_direction(lang: str) -> str:
    """Return HTML text direction ('rtl' for Persian, 'ltr' for English)."""
    return "rtl" if lang == "fa" else "ltr"


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'en' or 'fa'."""
    code = (lang or "en").strip().lower()
    return "fa" if code.startswith("fa") else "en"


TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Film, Theatre, Television & Audio Media",
        "fa": "زندگی در بهشت — سینما، تئاتر، تلویزیون و رسانه‌های صوتی",
    },
    "cli_menu_header": {
        "en": "Main Menu (keyboard-first, screen-reader friendly)",
        "fa": "منوی اصلی (کیبورد‌محور و سازگار با صفحه‌خوان)",
    },
    "cli_opt_demo": {
        "en": "1. Run full acceptance demo (Film + Premiere + Radio/Podcast)",
        "fa": "1. اجرای دموی پذیرش کامل (فیلم + اکران + رادیو/پادکست)",
    },
    "cli_opt_seats": {
        "en": "2. Non-visual cinema seat browser & reservation",
        "fa": "2. مرور و رزرو غیربصری صندلی سینما",
    },
    "cli_opt_film": {
        "en": "3. View film production summary & revenue",
        "fa": "3. مشاهده خلاصه تولید فیلم و درآمد",
    },
    "cli_opt_theatre": {
        "en": "4. View theatre & performing arts summary",
        "fa": "4. مشاهده خلاصه تئاتر و هنرهای نمایشی",
    },
    "cli_opt_tv": {
        "en": "5. View television networks & ad revenue",
        "fa": "5. مشاهده شبکه‌های تلویزیونی و درآمد تبلیغاتی",
    },
    "cli_opt_audio": {
        "en": "6. View radio, podcasts & audiobooks",
        "fa": "6. مشاهده رادیو، پادکست و کتاب صوتی",
    },
    "cli_opt_lang": {
        "en": "l. Switch language (English / Persian)",
        "fa": "l. تغییر زبان (انگلیسی / فارسی)",
    },
    "cli_opt_quit": {
        "en": "q. Quit",
        "fa": "q. خروج",
    },
    "cli_prompt": {
        "en": "Enter choice: ",
        "fa": "انتخاب خود را وارد کنید: ",
    },
    "cli_invalid": {
        "en": "Invalid choice. Please enter a listed shortcut key.",
        "fa": "انتخاب نامعتبر است. لطفاً یکی از کلیدهای فهرست‌شده را وارد کنید.",
    },
    "cli_goodbye": {
        "en": "Session ended cleanly.",
        "fa": "نشست با موفقیت پایان یافت.",
    },
    "lang_switched": {
        "en": "Language switched to English (dir=ltr).",
        "fa": "زبان به فارسی تغییر یافت (dir=rtl).",
    },
    "seat_available": {
        "en": "Row {row}, Seat {num} ({label}) — Available [{tags}]",
        "fa": "ردیف {row}، صندلی {num} ({label}) — آزاد [{tags}]",
    },
    "seat_reserved": {
        "en": "Row {row}, Seat {num} ({label}) — Reserved [{tags}]",
        "fa": "ردیف {row}، صندلی {num} ({label}) — رزروشده [{tags}]",
    },
    "seat_booked_ok": {
        "en": "Seat {label} reserved for {patron}. Price: {price}.",
        "fa": "صندلی {label} برای {patron} رزرو شد. مبلغ: {price}.",
    },
    "seat_double_booked": {
        "en": "Seat {label} is already reserved. Please choose another seat.",
        "fa": "صندلی {label} قبلاً رزرو شده است. لطفاً صندلی دیگری انتخاب کنید.",
    },
    "seat_not_found": {
        "en": "Seat {label} does not exist in this hall.",
        "fa": "صندلی {label} در این سالن وجود ندارد.",
    },
    "demo_done": {
        "en": "Acceptance demo completed successfully.",
        "fa": "دموی پذیرش با موفقیت اجرا شد.",
    },
    "prompt_seat_label": {
        "en": "Enter seat label (e.g. A-01 or C-05, blank to cancel): ",
        "fa": "برچسب صندلی را وارد کنید (مثلاً A-01 یا C-05، خالی برای لغو): ",
    },
    "prompt_patron_name": {
        "en": "Enter patron name: ",
        "fa": "نام تماشاگر را وارد کنید: ",
    },
    "tag_center": {"en": "center", "fa": "مرکز"},
    "tag_aisle": {"en": "aisle", "fa": "راهرو"},
    "tag_accessible": {"en": "accessible", "fa": "دسترس‌پذیر"},
    "tag_standard": {"en": "standard", "fa": "عادی"},
    "tag_front": {"en": "front", "fa": "جلو"},
    "tag_rear": {"en": "rear", "fa": "عقب"},
    "no_active_showtime": {
        "en": "No active showtime loaded. Run option 1 first.",
        "fa": "هیچ سانسی بارگذاری نشده است. ابتدا گزینه 1 را اجرا کنید.",
    },
}


def t(key: str, lang: str = "en", **kwargs: Any) -> str:
    """Translate a key into the requested language with optional formatting."""
    lcode = normalize_lang(lang)
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return key.format(**kwargs) if kwargs else key
    template = entry.get(lcode, entry.get("en", key))
    return template.format(**kwargs) if kwargs else template


@dataclass
class AriaEvent:
    """Structured screen-reader live-region announcement."""

    message: str
    aria_live: str = "polite"  # "polite" or "assertive"
    lang: str = "en"
    text_dir: str = "ltr"

    def to_html(self) -> str:
        """Render as an accessible HTML live-region fragment."""
        return (
            f'<div lang="{self.lang}" dir="{self.text_dir}" '
            f'aria-live="{self.aria_live}" role="status">{self.message}</div>'
        )

    def to_cli_line(self) -> str:
        """Render as a clean NVDA-friendly text-first CLI line."""
        return (
            f'[{self.lang} | dir="{self.text_dir}" | aria-live="{self.aria_live}"] '
            f"{self.message}"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "aria_live": self.aria_live,
            "lang": self.lang,
            "text_dir": self.text_dir,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AriaEvent":
        return cls(
            message=data["message"],
            aria_live=data.get("aria_live", "polite"),
            lang=data.get("lang", "en"),
            text_dir=data.get("text_dir", get_direction(data.get("lang", "en"))),
        )


class AccessibilityEmitter:
    """Emits bilingual polite/assertive aria-live messages without custom TTS."""

    def __init__(self, lang: str = "en") -> None:
        self.lang = normalize_lang(lang)
        self.events: List[AriaEvent] = []

    @property
    def text_dir(self) -> str:
        return get_direction(self.lang)

    def set_lang(self, lang: str) -> AriaEvent:
        self.lang = normalize_lang(lang)
        return self.emit(t("lang_switched", self.lang), aria_live="polite")

    def emit(self, message: str, aria_live: str = "polite") -> AriaEvent:
        if aria_live not in ("polite", "assertive"):
            raise ValueError("aria_live must be 'polite' or 'assertive'")
        event = AriaEvent(
            message=message,
            aria_live=aria_live,
            lang=self.lang,
            text_dir=self.text_dir,
        )
        self.events.append(event)
        return event

    def emit_key(self, key: str, aria_live: str = "polite", **kwargs: Any) -> AriaEvent:
        return self.emit(t(key, self.lang, **kwargs), aria_live=aria_live)

    def last_event(self) -> Optional[AriaEvent]:
        return self.events[-1] if self.events else None


@dataclass
class CharacterProfile:
    """Base profile for any fictional character in the media ecosystem.

    Characters are sighted by default (is_blind=False).
    """

    character_id: str
    name: str
    role: str
    is_blind: bool = False
    fame: Decimal = field(default_factory=lambda: Decimal("0.00"))
    earnings: Decimal = field(default_factory=lambda: Decimal("0.00"))
    skills: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "role": self.role,
            "is_blind": self.is_blind,
            "fame": decimal_str(self.fame),
            "earnings": decimal_str(self.earnings),
            "skills": list(self.skills),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            role=data["role"],
            is_blind=bool(data.get("is_blind", False)),
            fame=parse_decimal(data.get("fame", "0.00")),
            earnings=parse_decimal(data.get("earnings", "0.00")),
            skills=list(data.get("skills", [])),
        )


def compute_delta(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive JSON delta from snapshot `before` to `after`."""
    delta: Dict[str, Any] = {}
    all_keys = set(before.keys()) | set(after.keys())
    for key in all_keys:
        if key not in after:
            delta[key] = _DELETED
        elif key not in before:
            delta[key] = copy.deepcopy(after[key])
        else:
            b_val = before[key]
            a_val = after[key]
            if isinstance(b_val, dict) and isinstance(a_val, dict):
                sub = compute_delta(b_val, a_val)
                if sub:
                    delta[key] = sub
            elif b_val != a_val:
                delta[key] = copy.deepcopy(a_val)
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a JSON delta produced by `compute_delta` onto a copy of `base`."""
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


def save_json_file(path: str | Path, data: Dict[str, Any]) -> Path:
    """Write a JSON payload with UTF-8 encoding (preserving Persian text)."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
    return target


def load_json_file(path: str | Path) -> Dict[str, Any]:
    """Read a UTF-8 JSON payload from disk."""
    target = Path(path)
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def enum_value(val: Enum | str) -> str:
    return val.value if isinstance(val, Enum) else str(val)
