"""Bilingual Persian (fa) / English (en) localization, RTL/LTR direction, and aria-live metadata.

Designed for keyboard-first, text-first CLI compatibility with NVDA and system screen readers.
Does NOT force any custom TTS engine.
"""

from __future__ import annotations

from typing import Dict, Any

SUPPORTED_LOCALES = ("en", "fa")

DIRECTION_MAP: Dict[str, str] = {
    "en": "ltr",
    "fa": "rtl",
}

CATALOG: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Ecology & Energy Grid Simulation",
        "fa": "شبیه‌سازی اکولوژی و شبکه هوشمند انرژی",
    },
    "menu_prompt": {
        "en": "Select an action [1-7, l=lang, q=quit]: ",
        "fa": "یک گزینه انتخاب کنید [1-7، l=زبان، q=خروج]: ",
    },
    "menu_status": {
        "en": "1. Grid & Generation Status",
        "fa": "۱. وضعیت شبکه و تولید برق",
    },
    "menu_plants": {
        "en": "2. List Power Plants",
        "fa": "۲. فهرست نیروگاه‌ها",
    },
    "menu_storage": {
        "en": "3. Battery Storage & Peak Shaving",
        "fa": "۳. ذخیره‌سازی انرژی و مدیریت پیک بار",
    },
    "menu_companies": {
        "en": "4. Energy Companies & P&L",
        "fa": "۴. شرکت‌های انرژی و سود و زیان",
    },
    "menu_clean": {
        "en": "5. Clean Energy & Emissions Index",
        "fa": "۵. انرژی پاک و شاخص آلایندگی",
    },
    "menu_jobs": {
        "en": "6. Energy Jobs Directory (11 Roles)",
        "fa": "۶. فهرست مشاغل انرژی (۱۱ نقش)",
    },
    "menu_demo": {
        "en": "7. Run Acceptance City Demo (Peak Surge + New Plant)",
        "fa": "۷. اجرای دمو شهر نمونه (پیک بار + نیروگاه جدید)",
    },
    "lang_switched": {
        "en": "Language switched to English (dir=ltr).",
        "fa": "زبان به فارسی تغییر یافت (dir=rtl).",
    },
    "goodbye": {
        "en": "Exiting Ecology & Energy Grid CLI.",
        "fa": "خروج از رابط خط فرمان اکولوژی و شبکه انرژی.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please use keyboard keys 1-7, l, or q.",
        "fa": "انتخاب نامعتبر است. لطفاً کلیدهای 1-7، l یا q را وارد کنید.",
    },
    "grid_stable": {
        "en": "Grid operating normally. Supply meets demand.",
        "fa": "شبکه در وضعیت عادی است. تولید پاسخگوی مصرف است.",
    },
    "grid_fault": {
        "en": "ALERT: Regional grid fault detected at {target}.",
        "fa": "هشدار: خطای منطقه‌ای شبکه در {target} شناسایی شد.",
    },
    "rolling_blackout": {
        "en": "CRITICAL: Rolling blackout activated for zones: {zones}. Deficit: {deficit} MW.",
        "fa": "بحرانی: خاموشی نوبتی برای مناطق فعال شد: {zones}. کسری: {deficit} مگاوات.",
    },
    "storage_discharging": {
        "en": "Peak shaving active: storage discharging {mw} MW.",
        "fa": "مدیریت پیک بار فعال شد: دشارژ ذخیره‌ساز به میزان {mw} مگاوات.",
    },
    "plant_connected": {
        "en": "New power plant {name} ({mw} MW) connected to live grid.",
        "fa": "نیروگاه جدید {name} ({mw} مگاوات) به شبکه زنده متصل شد.",
    },
    "repair_complete": {
        "en": "Repair completed on {target}. Node restored to online status.",
        "fa": "تعمیر در {target} تکمیل شد. گره به حالت برخط بازگشت.",
    },
}


def get_direction(locale: str) -> str:
    """Return HTML/UI text direction: 'rtl' for Persian, 'ltr' for English."""
    return DIRECTION_MAP.get(locale, "ltr")


def translate(key: str, locale: str = "en", **kwargs: Any) -> str:
    """Translate a catalog key into the requested locale with optional formatting."""
    entry = CATALOG.get(key)
    if entry is None:
        return key
    template = entry.get(locale) or entry.get("en") or key
    if kwargs:
        return template.format(**kwargs)
    return template


def format_aria_announcement(
    key: str,
    locale: str = "en",
    politeness: str = "polite",
    **kwargs: Any,
) -> Dict[str, str]:
    """Return a structured screen-reader friendly announcement dict.

    politeness must be 'polite' (normal status) or 'assertive' (grid faults/blackouts).
    """
    if politeness not in ("polite", "assertive"):
        politeness = "polite"
    return {
        "locale": locale if locale in SUPPORTED_LOCALES else "en",
        "dir": get_direction(locale),
        "aria_live": politeness,
        "text": translate(key, locale=locale, **kwargs),
    }
