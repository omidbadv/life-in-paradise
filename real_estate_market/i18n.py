"""Bilingual Persian (fa) / English (en) accessibility helpers.

Designed for keyboard-first, text-first CLI compatible with NVDA and system
screen readers without forcing any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["en", "fa"]
Direction = Literal["ltr", "rtl"]
AriaLive = Literal["polite", "assertive"]

_MESSAGES: dict[str, dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise - Real Estate Market",
        "fa": "زندگی در بهشت - بازار املاک و مستغلات",
    },
    "menu_prompt": {
        "en": "Select an action number (or q to quit): ",
        "fa": "شماره عملیات را انتخاب کنید (یا q برای خروج): ",
    },
    "menu_search": {
        "en": "1. Search & filter properties",
        "fa": "۱. جستجو و فیلتر املاک",
    },
    "menu_inspect": {
        "en": "2. Inspect property details",
        "fa": "۲. مشاهده جزئیات ملک",
    },
    "menu_offer": {
        "en": "3. Negotiate & buy property",
        "fa": "۳. مذاکره و خرید ملک",
    },
    "menu_rentals": {
        "en": "4. Rental market & lease actions",
        "fa": "۴. بازار اجاره و قراردادها",
    },
    "menu_portfolio": {
        "en": "5. Portfolio, ROI & mortgages",
        "fa": "۵. سبد املاک، بازده سرمایه و وام مسکن",
    },
    "menu_brokerages": {
        "en": "6. Real estate brokerages",
        "fa": "۶. آژانس‌های املاک",
    },
    "menu_npc_tick": {
        "en": "7. Run autonomous NPC market tick",
        "fa": "۷. اجرای چرخه معاملات خودکار NPCها",
    },
    "menu_save_load": {
        "en": "8. Save / verify delta JSON persistence",
        "fa": "۸. ذخیره و بررسی بازیابی دلتا JSON",
    },
    "menu_lang": {
        "en": "9. Switch language (en / fa)",
        "fa": "۹. تغییر زبان (fa / en)",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please enter a valid menu number.",
        "fa": "انتخاب نامعتبر است. لطفاً یک شماره معتبر وارد کنید.",
    },
    "bye": {
        "en": "Exiting Real Estate Market. Goodbye.",
        "fa": "خروج از بازار املاک. خداحافظ.",
    },
    "property_not_found": {
        "en": "Property not found.",
        "fa": "ملک مورد نظر پیدا نشد.",
    },
    "no_results": {
        "en": "No properties matched your filters.",
        "fa": "هیچ ملکی با فیلترهای شما مطابقت نداشت.",
    },
    "save_ok": {
        "en": "Market state saved and delta verified.",
        "fa": "وضعیت بازار ذخیره و دلتا تأیید شد.",
    },
    "npc_tick_done": {
        "en": "Autonomous NPC market cycle completed.",
        "fa": "چرخه معاملات خودکار NPCها انجام شد.",
    },
}


def get_direction(lang: str) -> Direction:
    """Return text direction for the language code ('rtl' for Persian, 'ltr' otherwise)."""
    return "rtl" if lang == "fa" else "ltr"


def translate(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a message key into English or Persian with optional format kwargs."""
    entry = _MESSAGES.get(key)
    if entry is None:
        return key
    template = entry.get(lang) or entry["en"]
    if kwargs:
        return template.format(**kwargs)
    return template


@dataclass(frozen=True)
class AccessibleAnnouncement:
    """Structured screen-reader-friendly message with language, dir, and aria-live metadata."""

    text: str
    lang: LanguageCode = "en"
    aria_live: AriaLive = "polite"

    @property
    def direction(self) -> Direction:
        return get_direction(self.lang)

    def format_cli(self) -> str:
        """Format plain text line preserving direction and aria-live semantics for screen readers."""
        return f'[lang="{self.lang}" dir="{self.direction}" aria-live="{self.aria_live}"] {self.text}'

    def to_dict(self) -> dict[str, str]:
        return {
            "lang": self.lang,
            "dir": self.direction,
            "aria_live": self.aria_live,
            "text": self.text,
        }


def announce(
    text: str,
    lang: str = "en",
    aria_live: AriaLive = "polite",
) -> AccessibleAnnouncement:
    """Create a bilingual accessible announcement object."""
    normalized_lang: LanguageCode = "fa" if lang == "fa" else "en"
    normalized_live: AriaLive = "assertive" if aria_live == "assertive" else "polite"
    return AccessibleAnnouncement(text=text, lang=normalized_lang, aria_live=normalized_live)
