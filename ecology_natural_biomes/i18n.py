"""Bilingual Persian (fa) / English (en) i18n, RTL/LTR direction, and aria-live helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


SUPPORTED_LANGS = ("en", "fa")


@dataclass(frozen=True)
class LiveAnnouncement:
    """Screen-reader compatible aria-live announcement payload."""

    text: str
    lang: str
    direction: str
    aria_live: str  # "polite" or "assertive"

    def render_cli(self) -> str:
        return f'[lang={self.lang} dir="{self.direction}" aria-live="{self.aria_live}"] {self.text}'

    def to_dict(self) -> Dict[str, str]:
        return {
            "text": self.text,
            "lang": self.lang,
            "dir": self.direction,
            "aria-live": self.aria_live,
        }


def get_dir(lang: str) -> str:
    """Return HTML/UI text direction for the language."""
    return "rtl" if lang == "fa" else "ltr"


def normalize_lang(lang: str) -> str:
    cleaned = (lang or "en").strip().lower()
    return "fa" if cleaned.startswith("fa") else "en"


def announce(text: str, lang: str = "en", urgency: str = "polite") -> LiveAnnouncement:
    """Create a bilingual NVDA-friendly live region announcement."""
    norm_lang = normalize_lang(lang)
    level = "assertive" if urgency == "assertive" else "polite"
    return LiveAnnouncement(
        text=text,
        lang=norm_lang,
        direction=get_dir(norm_lang),
        aria_live=level,
    )


UI_STRINGS: Dict[str, Dict[str, str]] = {
    "cli_title": {
        "en": "Life in Paradise — Ecology & Natural Biomes CLI",
        "fa": "زندگی در بهشت — رابط متنی بوم‌شناسی و زیست‌بوم‌های طبیعی",
    },
    "cli_help": {
        "en": (
            "Commands: [L] List biomes | [S] Search locations | [G] Audio-ready species guide | "
            "[T] Advance ticks | [R] Toggle rain/drought | [P] Parks & eco-tours | "
            "[F] Switch language (en/fa) | [Q] Quit"
        ),
        "fa": (
            "دستورها: [L] فهرست زیست‌بوم‌ها | [S] جستجوی مکان‌ها | [G] راهنمای صوتی‌محور گونه‌ها | "
            "[T] پیشروی زمان | [R] تغییر بارش/خشکسالی | [P] پارک‌ها و گردشگری طبیعی | "
            "[F] تغییر زبان (en/fa) | [Q] خروج"
        ),
    },
    "prompt_choice": {
        "en": "Enter command key: ",
        "fa": "کلید دستور را وارد کنید: ",
    },
    "prompt_search": {
        "en": "Search query (name, type, biome, or region): ",
        "fa": "عبارت جستجو (نام، نوع، زیست‌بوم یا منطقه): ",
    },
    "prompt_species": {
        "en": "Species ID or name (blank for all): ",
        "fa": "شناسه یا نام گونه (خالی برای همه): ",
    },
    "prompt_ticks": {
        "en": "Number of ticks to advance (default 1): ",
        "fa": "تعداد تیک برای پیشروی (پیش‌فرض ۱): ",
    },
    "prompt_mode": {
        "en": "Weather mode [rain/drought/normal]: ",
        "fa": "حالت آب‌وهوا [rain/drought/normal]: ",
    },
    "no_results": {
        "en": "No matching records found.",
        "fa": "موردی مطابق جستجو پیدا نشد.",
    },
    "lang_switched": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی تغییر یافت (راست‌به‌چپ).",
    },
    "goodbye": {
        "en": "Exiting Ecology CLI.",
        "fa": "خروج از رابط متنی بوم‌شناسی.",
    },
    "unknown_command": {
        "en": "Unknown command. Press H for help.",
        "fa": "دستور نامعتبر است. برای راهنما کلید H را بزنید.",
    },
    "drought_alert": {
        "en": "Drought condition activated across active biomes.",
        "fa": "وضعیت خشکسالی در زیست‌بوم‌های فعال آغاز شد.",
    },
    "rain_boost": {
        "en": "Heavy rainfall boost applied across active biomes.",
        "fa": "تقویت بارش باران در زیست‌بوم‌های فعال اعمال شد.",
    },
    "normal_weather": {
        "en": "Weather returned to baseline seasonal regime.",
        "fa": "آب‌وهوا به الگوی فصلی متعادل بازگشت.",
    },
}


def t(key: str, lang: str = "en") -> str:
    norm = normalize_lang(lang)
    entry = UI_STRINGS.get(key, {})
    return entry.get(norm) or entry.get("en") or key
