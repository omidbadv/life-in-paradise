"""Bilingual Persian (fa) / English (en) accessibility and formatting helpers."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict

from .models import AccessibilityMessage, direction_for_lang, q_money

SUPPORTED_LANGS = ("en", "fa")


UI_STRINGS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Music Industry",
        "fa": "زندگی در بهشت — صنعت موسیقی",
    },
    "menu_prompt": {
        "en": "Choose an option (number or Q to quit): ",
        "fa": "یک گزینه انتخاب کنید (شماره یا Q برای خروج): ",
    },
    "lang_switched": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی تغییر کرد (راست‌به‌چپ).",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please try again.",
        "fa": "گزینه نامعتبر است. دوباره تلاش کنید.",
    },
    "quit_message": {
        "en": "Exiting Music Industry CLI.",
        "fa": "خروج از رابط خط فرمان صنعت موسیقی.",
    },
    "volume_status": {
        "en": "Music volume: {music}% | Speech volume: {speech}% | Ducking: {ducking}",
        "fa": "صدای موسیقی: {music}٪ | صدای گفتار: {speech}٪ | کاهش خودکار صدا: {ducking}",
    },
    "critical_alert": {
        "en": "Critical notice: music volume temporarily ducked for clarity.",
        "fa": "اعلان مهم: صدای موسیقی برای وضوح بیشتر موقتاً کاهش یافت.",
    },
    "on": {"en": "ON", "fa": "روشن"},
    "off": {"en": "OFF", "fa": "خاموش"},
    "wallet": {"en": "Wallet", "fa": "کیف پول"},
    "fame": {"en": "Fame", "fa": "شهرت"},
    "sighted_note": {
        "en": "Character mode: sighted (is_blind=False).",
        "fa": "حالت شخصیت: بینا (is_blind=False).",
    },
}


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a UI string key into en or fa."""
    entry = UI_STRINGS.get(key)
    if entry is None:
        return key
    template = entry.get(lang, entry["en"])
    return template.format(**kwargs) if kwargs else template


def get_dir(lang: str = "en") -> str:
    """Return 'rtl' for Persian (fa), 'ltr' otherwise."""
    return direction_for_lang(lang)


def format_currency(amount: Decimal, currency: str = "USD") -> str:
    """Format a Decimal monetary amount."""
    quantized = q_money(amount)
    return f"{quantized:,.2f} {currency}"


def announce(
    text_en: str,
    text_fa: str,
    aria_live: str = "polite",
    lang: str = "en",
) -> AccessibilityMessage:
    """Create a bilingual aria-live announcement payload."""
    return AccessibilityMessage(
        text_en=text_en,
        text_fa=text_fa,
        aria_live=aria_live,
        lang=lang,
        requires_ducking=(aria_live == "assertive"),
    )


def render_cli_banner(message: AccessibilityMessage) -> str:
    """Render a screen-reader-friendly CLI line with dir and aria-live tags."""
    tag = f'[lang={message.lang} dir={message.direction} aria-live="{message.aria_live}"]'
    return f"{tag} {message.text}"
