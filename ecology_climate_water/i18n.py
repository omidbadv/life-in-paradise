"""Bilingual Persian (fa) and English (en) labels and voice-ready text helpers."""

from __future__ import annotations

from typing import Dict
from .schema import LocalizedText, lang_dir

SEASONS: Dict[str, LocalizedText] = {
    "spring": LocalizedText(en="Spring", fa="بهار"),
    "summer": LocalizedText(en="Summer", fa="تابستان"),
    "autumn": LocalizedText(en="Autumn", fa="پاییز"),
    "winter": LocalizedText(en="Winter", fa="زمستان"),
}

WEATHER_EVENT_LABELS: Dict[str, LocalizedText] = {
    "normal_rain": LocalizedText(en="Normal Rain", fa="بارش معمولی"),
    "heavy_rain": LocalizedText(en="Heavy Rain", fa="بارش شدید"),
    "snow": LocalizedText(en="Snowfall", fa="بارش برف"),
    "extreme_cold": LocalizedText(en="Extreme Cold", fa="سرمای شدید"),
    "extreme_heat": LocalizedText(en="Extreme Heat", fa="گرمای شدید"),
    "dense_fog": LocalizedText(en="Dense Fog", fa="مه غلیظ"),
    "strong_wind": LocalizedText(en="Strong Wind", fa="باد شدید"),
    "natural_storm": LocalizedText(en="Natural Storm", fa="طوفان طبیعی"),
    "drought": LocalizedText(en="Drought", fa="خشکسالی"),
    "flood": LocalizedText(en="Flood", fa="سیلاب"),
    "sudden_weather_shift": LocalizedText(
        en="Sudden Weather Shift", fa="تغییر ناگهانی هوا"
    ),
}

SHORTAGE_LEVEL_LABELS: Dict[str, LocalizedText] = {
    "normal": LocalizedText(en="Normal Supply", fa="عرضه عادی"),
    "watch": LocalizedText(en="Conservation Watch", fa="هشدار صرفه‌جویی"),
    "warning": LocalizedText(en="Mandatory Conservation", fa="محدودیت اجباری مصرف"),
    "emergency": LocalizedText(en="Water Emergency Rationing", fa="جیره‌بندی اضطراری آب"),
}

CLI_LABELS: Dict[str, LocalizedText] = {
    "title": LocalizedText(
        en="Life in Paradise — Climate, Weather & Water Management CLI",
        fa="زندگی در بهشت — رابط خط فرمان اقلیم، آب‌وهوا و مدیریت آب",
    ),
    "menu_prompt": LocalizedText(
        en="Select command (1-7, l=lang, q=quit): ",
        fa="دستور را انتخاب کنید (1-7، l=تغییر زبان، q=خروج): ",
    ),
    "cmd_weather": LocalizedText(
        en="1) Voice-ready weather report",
        fa="۱) گزارش صوتی‌آماده آب‌وهوا",
    ),
    "cmd_forecast": LocalizedText(
        en="2) Multi-day forecast",
        fa="۲) پیش‌بینی چندروزه",
    ),
    "cmd_water": LocalizedText(
        en="3) Water resource status",
        fa="۳) وضعیت منابع آب",
    ),
    "cmd_alerts": LocalizedText(
        en="4) Environmental alerts",
        fa="۴) هشدارهای زیست‌محیطی",
    ),
    "cmd_consumption": LocalizedText(
        en="5) Water consumption announcement",
        fa="۵) اعلام مصرف آب شهری",
    ),
    "cmd_agriculture": LocalizedText(
        en="6) Agriculture & crop price status",
        fa="۶) وضعیت کشاورزی و قیمت محصولات",
    ),
    "cmd_advance": LocalizedText(
        en="7) Advance simulation 1 day",
        fa="۷) پیشبرد شبیه‌سازی به اندازه ۱ روز",
    ),
    "goodbye": LocalizedText(
        en="Session ended. No external TTS engine was forced.",
        fa="جلسه پایان یافت. هیچ موتور TTS سفارشی تحمیل نشد.",
    ),
    "invalid_choice": LocalizedText(
        en="Invalid selection. Use keyboard keys 1-7, l, or q.",
        fa="انتخاب نامعتبر. از کلیدهای 1-7، l یا q استفاده کنید.",
    ),
}


def accessibility_header(lang: str = "en", aria_live: str = "polite") -> Dict[str, str]:
    """Return standard accessibility metadata for UI/CLI consumers."""
    safe_lang = "fa" if lang == "fa" else "en"
    return {
        "lang": safe_lang,
        "dir": lang_dir(safe_lang),
        "aria_live": aria_live,
        "screen_reader_policy": "system_or_nvda_text_first_no_forced_tts",
    }
