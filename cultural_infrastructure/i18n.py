"""Bilingual (Persian/English) accessibility and localization utilities.

Provides `dir="rtl"` / `dir="ltr"` direction metadata, `aria-live` politeness
levels (`polite` / `assertive`), and screen-reader-friendly text formatting
for keyboard-first CLI output compatible with NVDA and system screen readers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Literal

Language = Literal["en", "fa"]
Direction = Literal["ltr", "rtl"]
AriaLive = Literal["polite", "assertive", "off"]

SUPPORTED_LANGUAGES = ("en", "fa")


def get_direction(lang: str = "en") -> Direction:
    """Return HTML/accessibility text direction for the given language code."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass(frozen=True)
class LocalizedText:
    """A bilingual string carrying both English and Persian representations."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, str] | str) -> "LocalizedText":
        if isinstance(data, str):
            return cls(en=data, fa=data)
        return cls(en=data.get("en", ""), fa=data.get("fa", data.get("en", "")))


@dataclass(frozen=True)
class AccessibleAnnouncement:
    """Structured screen-reader announcement with ARIA-live metadata."""

    message: str
    lang: Language = "en"
    dir: Direction = "ltr"
    aria_live: AriaLive = "polite"
    role: str = "status"

    def format_cli(self) -> str:
        """Render an NVDA/screen-reader-friendly plain-text line."""
        return f"[lang={self.lang} dir={self.dir} aria-live={self.aria_live}] {self.message}"

    def to_dict(self) -> Dict[str, str]:
        return {
            "message": self.message,
            "lang": self.lang,
            "dir": self.dir,
            "aria_live": self.aria_live,
            "role": self.role,
        }


def announce(
    en: str,
    fa: str,
    lang: str = "en",
    aria_live: AriaLive = "polite",
) -> AccessibleAnnouncement:
    """Create a localized announcement with matching direction and ARIA role."""
    resolved_lang: Language = "fa" if lang == "fa" else "en"
    resolved_dir: Direction = get_direction(resolved_lang)
    role = "alert" if aria_live == "assertive" else "status"
    text = fa if resolved_lang == "fa" else en
    return AccessibleAnnouncement(
        message=text,
        lang=resolved_lang,
        dir=resolved_dir,
        aria_live=aria_live,
        role=role,
    )


UI_STRINGS: Dict[str, LocalizedText] = {
    "app_title": LocalizedText(
        en="Life in Paradise — Cultural Infrastructure & Art Centers",
        fa="زندگی در بهشت — زیرساخت فرهنگی و مراکز هنری",
    ),
    "menu_prompt": LocalizedText(
        en="Select an option (number or key): ",
        fa="یک گزینه را انتخاب کنید (شماره یا کلید): ",
    ),
    "opt_overview": LocalizedText(
        en="1) District overview & cultural identity",
        fa="۱) نمای کلی منطقه و هویت فرهنگی",
    ),
    "opt_institutions": LocalizedText(
        en="2) Cultural institutions, budgets & calendar",
        fa="۲) نهادهای فرهنگی، بودجه و تقویم",
    ),
    "opt_venues": LocalizedText(
        en="3) Cultural venues & ambient audio cues",
        fa="۳) فضاهای فرهنگی و نشانه‌های صوتی محیطی",
    ),
    "opt_operations": LocalizedText(
        en="4) Venue operations, ticketing, surveys & maintenance",
        fa="۴) مدیریت فضاها، بلیت‌فروشی، نظرسنجی و نگهداری",
    ),
    "opt_artists": LocalizedText(
        en="5) NPC artists, collaborations & rivalries",
        fa="۵) هنرمندان NPC، همکاری‌ها و رقابت‌ها",
    ),
    "opt_economy": LocalizedText(
        en="6) Neighborhood attractiveness & economic impact",
        fa="۶) جذابیت محله و اثر اقتصادی",
    ),
    "opt_switch_lang": LocalizedText(
        en="L) Switch language (EN / FA)",
        fa="L) تغییر زبان (EN / FA)",
    ),
    "opt_save": LocalizedText(
        en="S) Export JSON snapshot",
        fa="S) خروجی تصویر وضعیت JSON",
    ),
    "opt_quit": LocalizedText(
        en="Q) Quit",
        fa="Q) خروج",
    ),
    "invalid_choice": LocalizedText(
        en="Invalid selection. Please enter a valid menu key.",
        fa="انتخاب نامعتبر است. لطفاً کلید منوی معتبری وارد کنید.",
    ),
    "goodbye": LocalizedText(
        en="Exiting Cultural Infrastructure CLI.",
        fa="خروج از رابط متنی زیرساخت فرهنگی.",
    ),
}


def t(key: str, lang: str = "en") -> str:
    """Translate a UI string key into the active language."""
    item = UI_STRINGS.get(key)
    if item is None:
        return key
    return item.get(lang)
