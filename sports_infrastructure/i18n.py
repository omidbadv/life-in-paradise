"""Bilingual (Persian/English) localization, RTL/LTR direction, and aria-live announcements.

Compatible with NVDA and system screen readers via clean text-first output.
Does NOT force any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict


class AriaLive(str, Enum):
    POLITE = "polite"
    ASSERTIVE = "assertive"


SUPPORTED_LANGUAGES = ("en", "fa")


def normalize_lang(lang: str) -> str:
    return "fa" if lang.lower().startswith("fa") else "en"


def get_dir(lang: str) -> str:
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


@dataclass(frozen=True)
class Announcement:
    """Structured screen-reader-friendly announcement."""

    key: str
    text: str
    lang: str
    direction: str
    aria_live: str

    def format_line(self, include_attrs: bool = True) -> str:
        if not include_attrs:
            return self.text
        return f'[lang="{self.lang}" dir="{self.direction}" aria-live="{self.aria_live}"] {self.text}'

    def to_dict(self) -> Dict[str, str]:
        return {
            "key": self.key,
            "text": self.text,
            "lang": self.lang,
            "dir": self.direction,
            "aria_live": self.aria_live,
        }


MESSAGES: Dict[str, Dict[str, str]] = {
    "cli_welcome": {
        "en": "Paradise Sports Infrastructure Directory. Use number keys to navigate, 'l' to switch language, 'q' to quit.",
        "fa": "راهنمای زیرساخت‌های ورزشی بهشت. با کلیدهای عددی حرکت کنید، با 'l' زبان را تغییر دهید، و با 'q' خارج شوید.",
    },
    "menu_prompt": {
        "en": "Select an option (number, 'l' language, 'b' back, 'q' quit): ",
        "fa": "یک گزینه انتخاب کنید (شماره، 'l' تغییر زبان، 'b' بازگشت، 'q' خروج): ",
    },
    "menu_search_venues": {
        "en": "1. Search venues (voice-ready / keyword / sport)",
        "fa": "۱. جستجوی اماکن ورزشی (آماده فرمان صوتی / کلیدواژه / رشته)",
    },
    "menu_list_venues": {
        "en": "2. List all venues with distance & hours",
        "fa": "۲. فهرست تمام اماکن همراه با فاصله و ساعات کاری",
    },
    "menu_book_venue": {
        "en": "3. Book a venue session (voice-ready flow)",
        "fa": "۳. رزرو سانس مکان ورزشی (جریان آماده فرمان صوتی)",
    },
    "menu_list_clubs": {
        "en": "4. Browse sports clubs",
        "fa": "۴. مشاهده باشگاه‌های ورزشی",
    },
    "menu_switch_lang": {
        "en": "Language switched to English (LTR).",
        "fa": "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please enter a valid menu option.",
        "fa": "انتخاب نامعتبر است. لطفاً یک گزینه معتبر وارد کنید.",
    },
    "goodbye": {
        "en": "Exiting Sports Infrastructure Directory.",
        "fa": "در حال خروج از راهنمای زیرساخت‌های ورزشی.",
    },
    "venue_search_prompt": {
        "en": "Enter sport, venue name, or district (blank for all): ",
        "fa": "رشته ورزشی، نام مکان یا محله را وارد کنید (خالی برای همه): ",
    },
    "search_results_count": {
        "en": "{count} venue(s) found.",
        "fa": "{count} مکان ورزشی پیدا شد.",
    },
    "no_venues_found": {
        "en": "No matching venues were found.",
        "fa": "هیچ مکان ورزشی مطابقی پیدا نشد.",
    },
    "venue_announcement": {
        "en": "{name} — Sport: {sport}. Location: {city}, {district} ({distance_km:.2f} km away). Capacity: {athlete_cap} athletes, {spectator_cap} spectators. Hours: {hours}. Fee: {fee}. Status: {status}.",
        "fa": "{name} — رشته: {sport}. موقعیت: {city}، {district} (فاصله {distance_km:.2f} کیلومتر). ظرفیت: {athlete_cap} ورزشکار، {spectator_cap} تماشاگر. ساعات کاری: {hours}. هزینه: {fee}. وضعیت: {status}.",
    },
    "venue_audio_profile": {
        "en": "Ambient audio profile: {description}",
        "fa": "پروفایل صوتی محیطی: {description}",
    },
    "booking_confirmed": {
        "en": "Booking confirmed: {booking_id} at {venue_name} on {date} from {start_hour:02d}:00 to {end_hour:02d}:00. Total fee: {total_fee}.",
        "fa": "رزرو تایید شد: {booking_id} در {venue_name} در تاریخ {date} از ساعت {start_hour:02d}:00 تا {end_hour:02d}:00. مبلغ کل: {total_fee}.",
    },
    "booking_failed": {
        "en": "Booking failed: {reason}",
        "fa": "رزرو ناموفق بود: {reason}",
    },
    "club_announcement": {
        "en": "{name} ({club_type}) — Branches: {branches}. Monthly tuition: {monthly}, Annual tuition: {annual}. Active members: {members}.",
        "fa": "{name} ({club_type}) — شعبه‌ها: {branches}. شهریه ماهانه: {monthly}، شهریه سالانه: {annual}. اعضای فعال: {members}.",
    },
    "sport_type_announcement": {
        "en": "Sport type: {sport_type} ({venue_type}).",
        "fa": "رشته ورزشی: {sport_type} ({venue_type}).",
    },
    "capacity_hours_announcement": {
        "en": "Athlete capacity: {athlete_cap}, Spectator capacity: {spectator_cap}. Operating hours: {hours}.",
        "fa": "ظرفیت ورزشکار: {athlete_cap}، ظرفیت تماشاگر: {spectator_cap}. ساعات کاری: {hours}.",
    },
    "distance_location_announcement": {
        "en": "Located in {city}, {district} at coordinates ({lat:.4f}, {lon:.4f}), {distance_km:.2f} km from you.",
        "fa": "واقع در {city}، {district} با مختصات ({lat:.4f}، {lon:.4f})، در فاصله {distance_km:.2f} کیلومتری شما.",
    },
}


def announce(
    key: str,
    lang: str = "en",
    aria_live: AriaLive = AriaLive.POLITE,
    **kwargs: Any,
) -> Announcement:
    """Create a localized announcement with dir and aria-live metadata."""
    norm_lang = normalize_lang(lang)
    template_map = MESSAGES.get(key, {})
    template = template_map.get(norm_lang) or template_map.get("en") or key
    text = template.format(**kwargs) if kwargs else template
    return Announcement(
        key=key,
        text=text,
        lang=norm_lang,
        direction=get_dir(norm_lang),
        aria_live=aria_live.value if isinstance(aria_live, AriaLive) else str(aria_live),
    )
