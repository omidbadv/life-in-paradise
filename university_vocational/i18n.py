"""Bilingual EN/FA message catalog for CLI and screen-reader announcements."""

from __future__ import annotations

from typing import Dict

MESSAGES: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Universities, Vocational Education & Career Pathways",
        "fa": "زندگی در بهشت — دانشگاه‌ها، آموزش فنی‌وحرفه‌ای و مسیرهای شغلی",
    },
    "menu_prompt": {
        "en": "Select an option (number or Q to quit): ",
        "fa": "یک گزینه انتخاب کنید (شماره یا Q برای خروج): ",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please try again.",
        "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
    "exiting": {
        "en": "Exiting University & Vocational module. Progress saved.",
        "fa": "خروج از بخش دانشگاه و فنی‌وحرفه‌ای. پیشرفت ذخیره شد.",
    },
    "menu_language": {
        "en": "Switch language (EN/FA)",
        "fa": "تغییر زبان (EN/FA)",
    },
    "menu_universities": {
        "en": "List universities & budgets",
        "fa": "فهرست دانشگاه‌ها و بودجه‌ها",
    },
    "menu_majors": {
        "en": "Browse 34-major catalog",
        "fa": "مرور فهرست ۳۴ رشته تحصیلی",
    },
    "menu_enroll": {
        "en": "Register & enroll in a university major",
        "fa": "ثبت‌نام و انتخاب رشته در دانشگاه",
    },
    "menu_vocational": {
        "en": "List 15 vocational training areas",
        "fa": "فهرست ۱۵ حوزه آموزش فنی‌وحرفه‌ای",
    },
    "menu_languages": {
        "en": "Language education & placement status",
        "fa": "آموزش زبان و وضعیت تعیین سطح",
    },
    "menu_career": {
        "en": "View resume & matching job postings",
        "fa": "مشاهده رزومه و آگهی‌های شغلی مرتبط",
    },
    "menu_demo": {
        "en": "Run end-to-end student-to-career demo",
        "fa": "اجرای سناریوی کامل دانشجو تا اشتغال",
    },
}


def t(key: str, lang: str = "en") -> str:
    """Translate a catalog key into English or Persian."""
    entry = MESSAGES.get(key)
    if not entry:
        return key
    return entry["fa"] if lang.lower().startswith("fa") else entry["en"]
