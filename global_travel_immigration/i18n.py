"""Bilingual Persian (fa) / English (en) accessibility helpers.

Provides directionality (``dir="rtl"`` / ``dir="ltr"``), ``aria-live`` metadata
(``polite`` / ``assertive``), and NVDA / screen-reader-friendly text formatting
without forcing any custom TTS engine.
"""

from __future__ import annotations

from typing import Any, Dict

SUPPORTED_LOCALES = ("en", "fa")

MESSAGES: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Global Travel, Immigration & Citizen Life",
        "fa": "زندگی در بهشت — سفر بین‌المللی، مهاجرت و زندگی شهروند جهانی",
    },
    "disclaimer": {
        "en": "Notice: All permits, passes, and immigration rules are strictly fictional and in-world only.",
        "fa": "توجه: تمامی مجوزها، گذرها و قوانین مهاجرت صرفاً تخیلی و درون‌جهانی هستند.",
    },
    "menu_prompt": {
        "en": "Select an option (number or key): ",
        "fa": "یک گزینه را انتخاب کنید (عدد یا کلید): ",
    },
    "search_results": {
        "en": "Found {count} destination(s) matching '{query}'.",
        "fa": "{count} مقصد مطابق با «{query}» یافت شد.",
    },
    "local_time": {
        "en": "Local time in {city}: {time_str} ({tz}).",
        "fa": "زمان محلی در {city}: {time_str} ({tz}).",
    },
    "travel_quote": {
        "en": "Mode {mode}: {hours}h, cost {cost} {currency}.",
        "fa": "حالت سفر {mode}: {hours} ساعت، هزینه {cost} {currency}.",
    },
    "ticket_booked": {
        "en": "Ticket {ticket_id} booked to {city} ({mode}) for {cost} {currency}.",
        "fa": "بلیط {ticket_id} به مقصد {city} ({mode}) با هزینه {cost} {currency} رزرو شد.",
    },
    "hotel_booked": {
        "en": "Accommodation {booking_id} booked in {city} for {nights} night(s), total {cost} {currency}.",
        "fa": "اقامتگاه {booking_id} در {city} برای {nights} شب با هزینه کل {cost} {currency} رزرو شد.",
    },
    "permit_status": {
        "en": "Permit application {app_id} ({permit_type}) status: {status}.",
        "fa": "وضعیت درخواست مجوز {app_id} ({permit_type}): {status}.",
    },
    "residency_status": {
        "en": "Residency dossier {dossier_id} ({residency_type}) in {country}: {status}.",
        "fa": "پرونده اقامت {dossier_id} ({residency_type}) در {country}: {status}.",
    },
    "home_registered": {
        "en": "Address registered at {address} in {city} (rent {rent} {currency}/month).",
        "fa": "نشانی {address} در {city} ثبت شد (اجاره ماهانه {rent} {currency}).",
    },
    "job_hired": {
        "en": "Employed as {role} in {city}, annual salary {salary} {currency}.",
        "fa": "استخدام در نقش {role} در {city} با حقوق سالانه {salary} {currency}.",
    },
    "npc_migration_summary": {
        "en": "NPC migration tick: {moved} moved, {returned} returned, population/housing/labor updated.",
        "fa": "چرخ مهاجرت NPCها: {moved} نفر جابه‌جا شدند، {returned} نفر بازگشتند؛ جمعیت، مسکن و کار به‌روزرسانی شد.",
    },
    "step_guide": {
        "en": "Step {step}: {text}",
        "fa": "گام {step}: {text}",
    },
    "error_generic": {
        "en": "Error: {detail}",
        "fa": "خطا: {detail}",
    },
    "goodbye": {
        "en": "Session saved. Goodbye!",
        "fa": "جلسه ذخیره شد. خداحافظ!",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please try again.",
        "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
}


def normalize_locale(locale: str) -> str:
    """Normalize locale code to ``en`` or ``fa``."""
    loc = (locale or "en").strip().lower()
    if loc.startswith("fa"):
        return "fa"
    return "en"


def text_direction(locale: str) -> str:
    """Return HTML/accessibility directionality: ``rtl`` for Persian, ``ltr`` for English."""
    return "rtl" if normalize_locale(locale) == "fa" else "ltr"


def t(key: str, locale: str = "en", **kwargs: Any) -> str:
    """Translate a message key in the requested locale."""
    loc = normalize_locale(locale)
    entry = MESSAGES.get(key, {"en": key, "fa": key})
    template = entry.get(loc, entry.get("en", key))
    return template.format(**kwargs) if kwargs else template


def make_aria_announcement(
    message: str,
    locale: str = "en",
    politeness: str = "polite",
    role: str = "status",
) -> Dict[str, str]:
    """Return a structured screen-reader announcement envelope.

    Compatible with NVDA and system screen readers via semantic text +
    ``aria-live`` metadata without bundling or forcing a custom TTS engine.
    """
    loc = normalize_locale(locale)
    live = "assertive" if politeness == "assertive" else "polite"
    return {
        "lang": loc,
        "dir": text_direction(loc),
        "aria-live": live,
        "role": role,
        "text": message,
    }


def render_html_aria_snippet(announcement: Dict[str, str]) -> str:
    """Render an accessible HTML snippet with ``dir`` and ``aria-live`` attributes."""
    esc = (
        announcement["text"]
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return (
        f'<div lang="{announcement["lang"]}" dir="{announcement["dir"]}" '
        f'role="{announcement["role"]}" aria-live="{announcement["aria-live"]}">'
        f"{esc}</div>"
    )
