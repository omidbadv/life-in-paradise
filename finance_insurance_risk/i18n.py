"""Bilingual (Persian fa / English en) localization and accessibility helpers.

Keyboard-first, text-first, NVDA screen-reader friendly without forcing custom TTS.
Default visual mode is sighted (`is_blind=False`).
"""

from __future__ import annotations

from typing import Dict

SUPPORTED_LANGS = ("en", "fa")

STRINGS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Insurance, Asset Coverage & Risk Management",
        "fa": "زندگی در بهشت — صنعت بیمه، پوشش دارایی‌ها و مدیریت ریسک",
    },
    "menu_header": {
        "en": "Main Menu (Type option number and press Enter)",
        "fa": "منوی اصلی (شماره گزینه را وارد کرده و Enter بزنید)",
    },
    "menu_1_insurers": {
        "en": "1. List Insurers & Solvency Ratios",
        "fa": "1. فهرست شرکت‌های بیمه و نسبت توانگری مالی",
    },
    "menu_2_quotes": {
        "en": "2. Compare Quotes & Purchase Policy",
        "fa": "2. مقایسه قیمت و خرید بیمه‌نامه",
    },
    "menu_3_policies": {
        "en": "3. View, Renew, Modify or Cancel Policies",
        "fa": "3. مشاهده، تمدید، تغییر یا لغو بیمه‌نامه‌ها",
    },
    "menu_4_claims": {
        "en": "4. File & Track Claims",
        "fa": "4. ثبت و پیگیری خسارت‌ها",
    },
    "menu_5_catastrophe": {
        "en": "5. Run Catastrophe & Reinsurance Stress Simulation",
        "fa": "5. شبیه‌سازی بحران و اتکایی",
    },
    "menu_6_npc_jobs": {
        "en": "6. NPC Market Activity & Insurance Jobs",
        "fa": "6. رفتار NPC در بازار و مشاغل بیمه",
    },
    "menu_7_notifications": {
        "en": "7. Renewal & Expiration Notifications",
        "fa": "7. اعلان‌های تمدید و انقضا",
    },
    "menu_8_lang": {
        "en": "8. Switch Language (EN / FA)",
        "fa": "8. تغییر زبان (انگلیسی / فارسی)",
    },
    "menu_0_exit": {
        "en": "0. Exit",
        "fa": "0. خروج",
    },
    "prompt_choice": {
        "en": "Enter choice: ",
        "fa": "انتخاب شما: ",
    },
    "invalid_choice": {
        "en": "Invalid option. Please enter a number from the menu.",
        "fa": "گزینه نامعتبر است. لطفاً یک شماره از منو وارد کنید.",
    },
    "exit_message": {
        "en": "Exiting Insurance & Risk Management console.",
        "fa": "خروج از کنسول بیمه و مدیریت ریسک.",
    },
    "lang_switched": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
    },
    "no_insurers": {
        "en": "No insurers registered.",
        "fa": "هیچ شرکت بیمه‌ای ثبت نشده است.",
    },
    "no_policies": {
        "en": "No policies found.",
        "fa": "هیچ بیمه‌نامه‌ای یافت نشد.",
    },
    "no_claims": {
        "en": "No claims found.",
        "fa": "هیچ پرونده خسارتی یافت نشد.",
    },
    "no_notifications": {
        "en": "No upcoming renewal or expiration notifications.",
        "fa": "هیچ اعلان تمدید یا انقضای نزدیکی وجود ندارد.",
    },
    "policy_purchased": {
        "en": "Policy {policy_id} issued by {insurer_id} for asset {asset_id}. Premium: {premium}.",
        "fa": "بیمه‌نامه {policy_id} توسط {insurer_id} برای دارایی {asset_id} صادر شد. حق بیمه: {premium}.",
    },
    "policy_renewed": {
        "en": "Policy {policy_id} renewed until {end_date}. Renewal premium: {premium}.",
        "fa": "بیمه‌نامه {policy_id} تا تاریخ {end_date} تمدید شد. حق بیمه تمدید: {premium}.",
    },
    "policy_cancelled": {
        "en": "Policy {policy_id} cancelled. Refund: {refund}.",
        "fa": "بیمه‌نامه {policy_id} لغو شد. مبلغ بازگشتی: {refund}.",
    },
    "renewal_notice": {
        "en": "Notice: Policy {policy_id} for {asset_id} expires in {days} days ({end_date}).",
        "fa": "اعلان: بیمه‌نامه {policy_id} برای دارایی {asset_id} تا {days} روز دیگر ({end_date}) منقضی می‌شود.",
    },
    "expired_notice": {
        "en": "Alert: Policy {policy_id} for {asset_id} expired on {end_date}.",
        "fa": "هشدار: بیمه‌نامه {policy_id} برای دارایی {asset_id} در تاریخ {end_date} منقضی شده است.",
    },
    "claim_filed": {
        "en": "Claim {claim_id} filed for policy {policy_id} (event {event_id}).",
        "fa": "خسارت {claim_id} برای بیمه‌نامه {policy_id} (رویداد {event_id}) ثبت شد.",
    },
    "claim_paid": {
        "en": "Claim {claim_id} settled. Payout: {payout}.",
        "fa": "خسارت {claim_id} تسویه شد. مبلغ پرداختی: {payout}.",
    },
    "claim_rejected": {
        "en": "Claim {claim_id} rejected. Reason: {reason}.",
        "fa": "خسارت {claim_id} رد شد. دلیل: {reason}.",
    },
    "health_excluded": {
        "en": "Medical/health insurance is managed by healthcare_network / health_wellbeing and is excluded from this module.",
        "fa": "بیمه درمانی و سلامت توسط ماژول healthcare_network / health_wellbeing مدیریت می‌شود و در این بخش پوشش داده نمی‌شود.",
    },
    "insurer_line": {
        "en": "{id} | {name} | {category} | Active: {active} | Capital: {capital} | Reserves: {reserves} | Solvency: {solvency}",
        "fa": "{id} | {name} | {category} | فعال: {active} | سرمایه: {capital} | ذخایر: {reserves} | توانگری: {solvency}",
    },
    "catastrophe_summary": {
        "en": "Catastrophe {event_id} ({geo}): Gross={gross}, Reinsured={reinsured}, Net={net}, Solvency Alerts={alerts}",
        "fa": "بحران {event_id} ({geo}): خسارت کل={gross}، اتکایی={reinsured}، خالص={net}، هشدار توانگری={alerts}",
    },
    "npc_summary": {
        "en": "NPC decisions processed: {purchased} purchased, {skipped} skipped. Open job roles: {jobs}.",
        "fa": "تصمیم‌های NPC پردازش شد: {purchased} خرید، {skipped} بدون خرید. فرصت‌های شغلی باز: {jobs}.",
    },
}

INSURANCE_TYPE_LABELS: Dict[str, Dict[str, str]] = {
    "auto_vehicle": {"en": "Auto & Vehicles", "fa": "خودرو و وسایل نقلیه"},
    "building_real_estate": {"en": "Building & Real Estate", "fa": "ساختمان و املاک"},
    "personal_property": {"en": "Personal Property", "fa": "اموال شخصی"},
    "cargo_freight": {"en": "Cargo & Freight", "fa": "باربری و حمل‌ونقل"},
    "travel": {"en": "Travel", "fa": "مسافرت"},
    "business_liability": {"en": "Business Liability", "fa": "مسئولیت کسب‌وکار"},
    "industrial_equipment": {"en": "Industrial Equipment", "fa": "تجهیزات و ماشین‌آلات صنعتی"},
    "agriculture_livestock_crops": {"en": "Agriculture, Livestock & Crops", "fa": "کشاورزی، دام و محصولات"},
    "natural_disaster_environmental": {"en": "Natural Disaster & Environmental", "fa": "بلایای طبیعی و خطرات زیست‌محیطی"},
    "professional_cyber_digital": {"en": "Professional Liability & Cyber/Digital", "fa": "مسئولیت حرفه‌ای و ریسک سایبری/دیجیتال"},
}

ROLE_LABELS: Dict[str, Dict[str, str]] = {
    "agent": {"en": "Insurance Agent", "fa": "نماینده بیمه"},
    "broker": {"en": "Insurance Broker", "fa": "کارگزار بیمه"},
    "claims_adjuster": {"en": "Claims Adjuster", "fa": "ارزیاب خسارت"},
    "underwriter": {"en": "Underwriter", "fa": "کارشناس صدور و ریسک"},
    "branch_manager": {"en": "Branch Manager", "fa": "مدیر شعبه"},
}


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'en' or 'fa'."""
    code = (lang or "en").strip().lower()
    if code.startswith("fa"):
        return "fa"
    return "en"


def dir_for_lang(lang: str) -> str:
    """Return text direction ('rtl' for Persian, 'ltr' for English)."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a key into the requested language and format placeholders."""
    code = normalize_lang(lang)
    entry = STRINGS.get(key)
    if entry is None:
        return key
    template = entry.get(code) or entry["en"]
    return template.format(**kwargs) if kwargs else template


def format_accessible_line(
    text: str,
    *,
    lang: str = "en",
    live: str = "polite",
    is_blind: bool = False,
) -> str:
    """Wrap CLI output with structural dir and aria-live metadata.

    Sight-first default (`is_blind=False`): emits clean readable text with a compact
    accessible attribute prefix suitable for parsers and screen readers (NVDA).
    When `is_blind=True`, keeps extra explicit spoken-friendly region/live markers.
    """
    direction = dir_for_lang(lang)
    aria_live = live if live in ("polite", "assertive", "off") else "polite"
    if is_blind:
        return f'[dir="{direction}" aria-live="{aria_live}" role="status"] {text}'
    return f'[dir="{direction}" aria-live="{aria_live}"] {text}'
