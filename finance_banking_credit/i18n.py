"""Bilingual Persian (fa) / English (en) labels and ARIA formatting helpers."""

from __future__ import annotations

from typing import Dict

SUPPORTED_LANGS = ("en", "fa")

MESSAGES: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Banking, Accounts & Credit (Fictional Game System)",
        "fa": "زندگی در بهشت — سیستم بانکداری، حساب‌ها و اعتبار (مکانیک بازی تخیلی)",
    },
    "disclaimer": {
        "en": "All banks, accounts, credit scores, and loans are strictly fictional in-game mechanics.",
        "fa": "تمامی بانک‌ها، حساب‌ها، امتیازهای اعتباری و وام‌ها صرفاً مکانیک تخیلی بازی هستند.",
    },
    "menu_prompt": {
        "en": "Select an action [1-7, l=lang, q=quit]: ",
        "fa": "یک عملیات را انتخاب کنید [1-7, l=زبان, q=خروج]: ",
    },
    "menu_1": {
        "en": "1) List banks & branches",
        "fa": "۱) فهرست بانک‌ها و شعب",
    },
    "menu_2": {
        "en": "2) Open account",
        "fa": "۲) افتتاح حساب",
    },
    "menu_3": {
        "en": "3) Deposit / Withdraw",
        "fa": "۳) واریز / برداشت",
    },
    "menu_4": {
        "en": "4) Transfer (with idempotency key)",
        "fa": "۴) انتقال وجه (با کلید یکتایی)",
    },
    "menu_5": {
        "en": "5) Term deposits & interest",
        "fa": "۵) سپرده‌های مدت‌دار و سود",
    },
    "menu_6": {
        "en": "6) Loans & credit status",
        "fa": "۶) وضعیت وام‌ها و اعتبار",
    },
    "menu_7": {
        "en": "7) Advance world clock & run NPC ticks",
        "fa": "۷) پیشبرد ساعت جهان و اجرای رفتار شخصیت‌ها",
    },
    "lang_switched": {
        "en": "Language switched to English (dir=ltr).",
        "fa": "زبان به فارسی تغییر یافت (dir=rtl).",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please enter 1-7, l, or q.",
        "fa": "انتخاب نامعتبر است. لطفاً 1-7، l یا q را وارد کنید.",
    },
    "goodbye": {
        "en": "Exiting banking terminal.",
        "fa": "خروج از پایانه بانکی.",
    },
    "bank_summary_header": {
        "en": "Registered Banks:",
        "fa": "بانک‌های ثبت‌شده:",
    },
    "no_notifications": {
        "en": "No new notifications.",
        "fa": "اعلان جدیدی وجود ندارد.",
    },
    "tick_advanced": {
        "en": "World clock advanced to tick {tick} (day {day}, hour {hour}).",
        "fa": "ساعت جهان به تیک {tick} رسید (روز {day}، ساعت {hour}).",
    },
    "error_prefix": {
        "en": "Error:",
        "fa": "خطا:",
    },
    "sight_status": {
        "en": "is_blind={is_blind}",
        "fa": "نابینا={is_blind}",
    },
}


def get_dir(lang: str) -> str:
    return "rtl" if lang == "fa" else "ltr"


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    normalized = "fa" if lang == "fa" else "en"
    entry = MESSAGES.get(key, {})
    template = entry.get(normalized) or entry.get("en") or key
    return template.format(**kwargs) if kwargs else template


def format_aria_line(
    text: str,
    lang: str = "en",
    aria_live: str = "polite",
) -> str:
    """Format a keyboard-first, screen-reader friendly line with dir/aria-live metadata."""
    normalized = "fa" if lang == "fa" else "en"
    direction = get_dir(normalized)
    return f'[lang="{normalized}" dir="{direction}" aria-live="{aria_live}"] {text}'
