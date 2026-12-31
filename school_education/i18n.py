"""Bilingual Persian (fa) / English (en) text, directionality, and ARIA helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

Language = Literal["en", "fa"]
TextDirection = Literal["ltr", "rtl"]
AriaLive = Literal["polite", "assertive"]


def get_direction(lang: Language) -> TextDirection:
    """Return HTML/UI text direction for the selected language."""
    return "rtl" if lang == "fa" else "ltr"


def format_aria_attrs(lang: Language, live: AriaLive = "polite") -> dict[str, str]:
    """Return standard accessibility metadata for screen readers and UI shells."""
    return {
        "lang": lang,
        "dir": get_direction(lang),
        "aria-live": live,
    }


@dataclass
class BilingualText:
    """Container for paired English and Persian strings."""

    en: str
    fa: str

    def get(self, lang: Language = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | str) -> "BilingualText":
        if isinstance(data, str):
            return cls(en=data, fa=data)
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", data.get("en", ""))))


MESSAGES: dict[str, dict[Language, str]] = {
    "app_title": {
        "en": "School Education System",
        "fa": "سامانه آموزش و پرورش مدرسه",
    },
    "menu_prompt": {
        "en": "Select an option (number or letter):",
        "fa": "یک گزینه را انتخاب کنید (عدد یا حرف):",
    },
    "menu_school_info": {"en": "School Information", "fa": "اطلاعات مدرسه"},
    "menu_schedule": {"en": "Weekly Schedule", "fa": "برنامه هفتگی"},
    "menu_report_card": {"en": "Report Card & GPA", "fa": "کارنامه و معدل"},
    "menu_students": {"en": "Students & Attendance", "fa": "دانش‌آموزان و حضور و غیاب"},
    "menu_facilities": {"en": "Facilities & Fault Tickets", "fa": "امکانات و تیکت تعمیرات"},
    "menu_guidance": {"en": "Academic Guidance & Pathways", "fa": "هدایت تحصیلی و مسیرها"},
    "menu_announcements": {"en": "Read Announcements", "fa": "خواندن اعلان‌ها"},
    "menu_language": {"en": "Switch Language (fa/en)", "fa": "تغییر زبان (fa/en)"},
    "menu_quit": {"en": "Quit", "fa": "خروج"},
    "invalid_choice": {
        "en": "Invalid option. Please try again.",
        "fa": "گزینه نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
    "no_announcements": {
        "en": "No announcements in queue.",
        "fa": "اعلانی در صف وجود ندارد.",
    },
    "language_switched": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
    },
    "capacity": {"en": "Capacity", "fa": "ظرفیت"},
    "district": {"en": "District", "fa": "منطقه"},
    "tuition": {"en": "Tuition", "fa": "شهریه"},
    "gpa": {"en": "Weighted GPA", "fa": "معدل وزنی"},
    "status": {"en": "Status", "fa": "وضعیت"},
    "active": {"en": "Active", "fa": "فعال"},
    "inactive": {"en": "Inactive", "fa": "غیرفعال"},
    "open_tickets": {"en": "Open Fault Tickets", "fa": "تیکت‌های باز خرابی"},
    "screen_reader_hint": {
        "en": "Keyboard navigation active. Press the menu key and Enter.",
        "fa": "ناوبری صفحه‌کلید فعال است. کلید منو را بزنید و Enter کنید.",
    },
}


def t(key: str, lang: Language = "en") -> str:
    """Translate a UI message key into English or Persian."""
    entry = MESSAGES.get(key)
    if not entry:
        return key
    return entry.get(lang, entry.get("en", key))
