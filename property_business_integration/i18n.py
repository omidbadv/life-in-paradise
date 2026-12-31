"""Bilingual i18n (Persian 'fa' / English 'en') and accessibility helpers.

Keyboard-first, text-first NVDA / system screen reader friendly.
Does NOT force a custom TTS engine. Characters default to sighted (`is_blind=False`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Literal, Optional

Locale = Literal["en", "fa"]
AriaLive = Literal["polite", "assertive"]


class TextDirection(str, Enum):
    LTR = "ltr"
    RTL = "rtl"


@dataclass
class CharacterProfile:
    """Base character profile; sighted by default."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_locale: Locale = "en"

    @property
    def direction(self) -> str:
        return get_direction(self.preferred_locale)


@dataclass
class LiveAnnouncement:
    """Structured screen-reader friendly announcement for NVDA/ARIA bridges."""

    text: str
    aria_live: AriaLive = "polite"
    locale: Locale = "en"
    direction: str = "ltr"

    def to_html_attr(self) -> str:
        return f'dir="{self.direction}" aria-live="{self.aria_live}"'

    def to_dict(self) -> Dict[str, str]:
        return {
            "text": self.text,
            "aria_live": self.aria_live,
            "locale": self.locale,
            "direction": self.direction,
        }


def get_direction(locale: Locale) -> str:
    """Return HTML direction attribute value for the locale."""
    return TextDirection.RTL.value if locale == "fa" else TextDirection.LTR.value


TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Property Business & Urban Integration",
        "fa": "کسب‌وکار ملکی و یکپارچه‌سازی شهری",
    },
    "menu_main": {
        "en": "Main Management Menu",
        "fa": "منوی اصلی مدیریت",
    },
    "menu_properties": {
        "en": "Property List & Details",
        "fa": "فهرست و جزئیات املاک",
    },
    "menu_lands": {
        "en": "Land Parcels & Zoning",
        "fa": "قطعات زمین و کاربری",
    },
    "menu_prices": {
        "en": "Market Prices & Appraisals",
        "fa": "قیمت‌های بازار و ارزیابی",
    },
    "menu_contracts": {
        "en": "Contract Status & Renewals",
        "fa": "وضعیت قراردادها و تمدیدها",
    },
    "menu_finances": {
        "en": "Income, Expenses & Profit/Loss",
        "fa": "درآمد، هزینه‌ها و سود و زیان",
    },
    "menu_projects": {
        "en": "Active Construction Projects",
        "fa": "پروژه‌های ساختمانی فعال",
    },
    "menu_companies": {
        "en": "Construction & Property Companies",
        "fa": "شرکت‌های ساختمانی و ملکی",
    },
    "menu_investments": {
        "en": "Investment Portfolio",
        "fa": "سبد سرمایه‌گذاری",
    },
    "menu_complexes": {
        "en": "Large Complex & Hospitality Management",
        "fa": "مدیریت مجتمع‌های بزرگ و هتلداری",
    },
    "menu_missions": {
        "en": "Playable Urban Missions",
        "fa": "ماموریت‌های شهری قابل بازی",
    },
    "menu_report": {
        "en": "City Urban Economic Report",
        "fa": "گزارش اقتصادی شهری",
    },
    "menu_switch_lang": {
        "en": "Switch Language (EN / FA)",
        "fa": "تغییر زبان (فارسی / انگلیسی)",
    },
    "menu_quit": {
        "en": "Exit Menu",
        "fa": "خروج از منو",
    },
    "label_parcel": {"en": "Parcel", "fa": "قطعه زمین"},
    "label_price": {"en": "Price", "fa": "قیمت"},
    "label_status": {"en": "Status", "fa": "وضعیت"},
    "label_progress": {"en": "Progress", "fa": "پیشرفت"},
    "label_staff": {"en": "Staff", "fa": "نیروی انسانی"},
    "label_materials": {"en": "Material Stock", "fa": "موجودی مصالح"},
    "label_delivery": {"en": "Delivery Date", "fa": "تاریخ تحویل"},
    "label_income": {"en": "Income", "fa": "درآمد"},
    "label_expense": {"en": "Expense", "fa": "هزینه"},
    "label_profit": {"en": "Net Profit", "fa": "سود خالص"},
    "prompt_choice": {
        "en": "Select option number (keyboard input): ",
        "fa": "شماره گزینه را انتخاب کنید (ورودی صفحه‌کلید): ",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please try again.",
        "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
    "error_guard": {
        "en": "Integrity guard blocked operation",
        "fa": "محافظ یکپارچگی عملیات را مسدود کرد",
    },
    "lang_switched": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی تغییر یافت (راست‌به‌چپ).",
    },
    "exiting": {
        "en": "Exiting management menu.",
        "fa": "در حال خروج از منوی مدیریت.",
    },
    "no_records": {
        "en": "No records found.",
        "fa": "موردی یافت نشد.",
    },
}


class I18nManager:
    """Lightweight bilingual translator with ARIA live announcement queue."""

    def __init__(self, locale: Locale = "en") -> None:
        self.locale: Locale = locale if locale in ("en", "fa") else "en"
        self.announcements: List[LiveAnnouncement] = []

    @property
    def direction(self) -> str:
        return get_direction(self.locale)

    def set_locale(self, locale: Locale) -> LiveAnnouncement:
        if locale not in ("en", "fa"):
            raise ValueError(f"Unsupported locale: {locale}")
        self.locale = locale
        return self.announce(self.t("lang_switched"), aria_live="polite")

    def toggle_locale(self) -> LiveAnnouncement:
        return self.set_locale("fa" if self.locale == "en" else "en")

    def t(self, key: str, default: Optional[str] = None) -> str:
        entry = TRANSLATIONS.get(key)
        if entry is None:
            return default if default is not None else key
        return entry.get(self.locale, entry.get("en", key))

    def bilingual(self, en: str, fa: str) -> str:
        return fa if self.locale == "fa" else en

    def announce(self, text: str, aria_live: AriaLive = "polite") -> LiveAnnouncement:
        note = LiveAnnouncement(
            text=text,
            aria_live=aria_live,
            locale=self.locale,
            direction=self.direction,
        )
        self.announcements.append(note)
        return note

    def pop_announcements(self) -> List[LiveAnnouncement]:
        items = list(self.announcements)
        self.announcements.clear()
        return items


def format_bilingual_pair(en: str, fa: str) -> Dict[str, str]:
    """Helper to store bilingual labels consistently."""
    return {"en": en, "fa": fa}
