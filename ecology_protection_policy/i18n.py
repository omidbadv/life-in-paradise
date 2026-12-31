"""Bilingual Persian (fa) / English (en) localization and ARIA metadata.

Compatible with NVDA / system screen readers via plain text and explicit
dir="rtl"/"ltr" and aria-live="polite"/"assertive" attributes. Does NOT
force any custom TTS engine.
"""

from __future__ import annotations

from typing import Dict

SUPPORTED_LANGS = ("en", "fa")

MESSAGES: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Ecology Protection, Natural Resources & Green Policy (Fictional Simulation)",
        "fa": "حفاظت از محیط زیست، منابع طبیعی و سیاست‌های سبز (شبیه‌سازی داستانی)",
    },
    "disclaimer": {
        "en": "Notice: All laws, permits, taxes, fines, and reserves are strictly fictional game mechanics.",
        "fa": "توجه: تمام قوانین، مجوزها، مالیات‌ها، جریمه‌ها و ذخیره‌گاه‌ها صرفاً مکانیک بازی داستانی هستند.",
    },
    "menu_prompt": {
        "en": "Select an option [1-9, 0=Exit]: ",
        "fa": "یک گزینه را انتخاب کنید [1-9، 0=خروج]: ",
    },
    "menu_overview": {"en": "1. System Overview & Budgets", "fa": "۱. نمای کلی و بودجه‌ها"},
    "menu_institutions": {"en": "2. Environmental Institutions", "fa": "۲. نهادهای محیط زیستی"},
    "menu_protected": {"en": "3. Protected Areas (6 Types)", "fa": "۳. مناطق حفاظت‌شده (۶ نوع)"},
    "menu_resources": {"en": "4. Natural Resources & Quotas", "fa": "۴. منابع طبیعی و سهمیه‌ها"},
    "menu_laws": {"en": "5. Laws, Permits & Enforcement", "fa": "۵. قوانین، مجوزها و نظارت"},
    "menu_monitoring": {"en": "6. Pollution & Monitoring", "fa": "۶. آلودگی و پایش محیط زیست"},
    "menu_restoration": {"en": "7. Restoration Projects (10 Types)", "fa": "۷. پروژه‌های احیای طبیعت (۱۰ نوع)"},
    "menu_green": {"en": "8. Green Policies & Leaderboard", "fa": "۸. سیاست‌های سبز و رتبه‌بندی"},
    "menu_jobs": {"en": "9. Environmental Jobs (11 Roles)", "fa": "۹. مشاغل محیط زیستی (۱۱ نقش)"},
    "menu_tick": {"en": "t. Advance Simulation Tick", "fa": "t. پیشروی یک گام شبیه‌سازی"},
    "menu_lang": {"en": "l. Toggle Language (en/fa)", "fa": "l. تغییر زبان (fa/en)"},
    "menu_exit": {"en": "0. Exit", "fa": "۰. خروج"},
    "tick_advanced": {"en": "Simulation advanced to tick {tick}.", "fa": "شبیه‌سازی به گام {tick} پیش رفت."},
    "violation_alert": {
        "en": "VIOLATION: {entity} exceeded {metric} ({value} vs limit {limit}). Fine: {fine}.",
        "fa": "تخلف: {entity} از حد مجاز {metric} عبور کرد ({value} در برابر حد {limit}). جریمه: {fine}.",
    },
    "pollution_spike": {
        "en": "POLLUTION SPIKE in {zone}: {metric} reached {value}.",
        "fa": "جهش آلودگی در {zone}: شاخص {metric} به {value} رسید.",
    },
    "remediation_done": {
        "en": "Remediation completed for {entity}. Environmental compliance restored.",
        "fa": "اقدام اصلاحی برای {entity} تکمیل شد. انطباق محیط زیستی بازیابی گردید.",
    },
    "restoration_progress": {
        "en": "Restoration project '{name}' is {pct}% complete.",
        "fa": "پروژه احیا «{name}» به {pct}٪ پیشرفت رسید.",
    },
    "invalid_choice": {"en": "Invalid choice. Please try again.", "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید."},
    "goodbye": {"en": "Exiting Environmental Policy CLI.", "fa": "خروج از رابط متنی سیاست محیط زیست."},
}


def get_dir(lang: str) -> str:
    """Return HTML/ARIA text direction for the language."""
    return "rtl" if lang == "fa" else "ltr"


def get_aria_live(severity: str) -> str:
    """Return aria-live politeness level: assertive for violations & spikes."""
    if severity in ("violation", "critical", "spike", "error"):
        return "assertive"
    return "polite"


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a message key into en or fa with optional formatting."""
    safe_lang = lang if lang in SUPPORTED_LANGS else "en"
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    template = entry.get(safe_lang, entry["en"])
    if kwargs:
        return template.format(**kwargs)
    return template


def wrap_accessible_line(text: str, lang: str = "en", severity: str = "info") -> str:
    """Wrap a text line with semantic dir and aria-live tags for screen readers."""
    direction = get_dir(lang)
    live = get_aria_live(severity)
    return f'<div lang="{lang}" dir="{direction}" aria-live="{live}">{text}</div>'
