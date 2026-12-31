"""Bilingual Persian (fa) / English (en) accessibility metadata and text catalog.

Compatible with NVDA and OS screen readers via keyboard-first plain text
and structured ARIA live region metadata (`polite` / `assertive`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Literal

AriaLive = Literal["polite", "assertive"]
Direction = Literal["ltr", "rtl"]


def normalize_lang(lang: str) -> str:
    """Normalize language code to 'en' or 'fa'."""
    code = (lang or "en").strip().lower()
    if code.startswith("fa"):
        return "fa"
    return "en"


def text_direction(lang: str) -> Direction:
    """Return HTML/UI text direction for the language."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


@dataclass(frozen=True)
class LiveAnnouncement:
    """Screen-reader-ready announcement envelope (no custom TTS engine)."""

    message: str
    lang: str
    direction: Direction
    aria_live: AriaLive = "polite"
    role: str = "status"

    def to_html_attrs(self) -> Dict[str, str]:
        """Return standard HTML attributes for accessible rendering."""
        return {
            "lang": self.lang,
            "dir": self.direction,
            "aria-live": self.aria_live,
            "role": "alert" if self.aria_live == "assertive" else self.role,
        }

    def format_cli(self) -> str:
        """Plain-text CLI formatting suitable for NVDA / system screen readers."""
        tag = "ALERT" if self.aria_live == "assertive" else "INFO"
        return f"[{tag} | {self.lang} | dir={self.direction} | aria-live={self.aria_live}] {self.message}"


CATALOG: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Visual Arts, Fashion & Creative Civilization",
        "fa": "زندگی در بهشت — هنرهای تجسمی، مد و تمدن خلاق",
    },
    "menu_prompt": {
        "en": "Select an option (number or 'q' to quit): ",
        "fa": "یک گزینه را انتخاب کنید (شماره یا 'q' برای خروج): ",
    },
    "artwork_created": {
        "en": "Artwork '{title}' created by {artist}.",
        "fa": "اثر هنری «{title}» توسط {artist} خلق شد.",
    },
    "ticket_sold": {
        "en": "Ticket sold for {venue}: {price}.",
        "fa": "بلیت برای {venue} فروخته شد: {price}.",
    },
    "auction_won": {
        "en": "Auction closed: '{title}' sold to {buyer} for {price}.",
        "fa": "حراج پایان یافت: «{title}» به مبلغ {price} به {buyer} فروخته شد.",
    },
    "garment_designed": {
        "en": "Garment '{name}' designed for non-visual customization ({summary}).",
        "fa": "لباس «{name}» با توصیف غیربصری طراحی شد ({summary}).",
    },
    "garment_purchased": {
        "en": "Purchased '{name}' in size {size} for {price}.",
        "fa": "لباس «{name}» در سایز {size} به مبلغ {price} خریداری شد.",
    },
    "handicraft_exported": {
        "en": "Exported {qty} unit(s) of '{item}' to {destination} for {revenue}.",
        "fa": "{qty} عدد «{item}» به مقصد {destination} به مبلغ {revenue} صادر شد.",
    },
    "design_contract_completed": {
        "en": "Design contract '{project}' completed for {client}. Revenue: {revenue}.",
        "fa": "قرارداد طراحی «{project}» برای {client} تکمیل شد. درآمد: {revenue}.",
    },
    "order_served": {
        "en": "Order served at {restaurant}: {dish} ({price}), rating {rating}/5.",
        "fa": "سفارش در {restaurant} سرو شد: {dish} ({price})، امتیاز {rating}/5.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please try again.",
        "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
    "goodbye": {
        "en": "Exiting Creative Civilization CLI.",
        "fa": "خروج از رابط خط فرمان تمدن خلاق.",
    },
    "state_saved": {
        "en": "State saved successfully (schema v{version}).",
        "fa": "وضعیت با موفقیت ذخیره شد (نسخه طرحواره {version}).",
    },
    "state_loaded": {
        "en": "State loaded successfully (schema v{version}).",
        "fa": "وضعیت با موفقیت بارگذاری شد (نسخه طرحواره {version}).",
    },
}


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a catalog key into English or Persian."""
    norm = normalize_lang(lang)
    entry = CATALOG.get(key)
    if not entry:
        return key
    template = entry.get(norm, entry["en"])
    if kwargs:
        return template.format(**kwargs)
    return template


def announce(
    key: str,
    lang: str = "en",
    aria_live: AriaLive = "polite",
    **kwargs: object,
) -> LiveAnnouncement:
    """Create a structured bilingual ARIA live announcement."""
    norm = normalize_lang(lang)
    return LiveAnnouncement(
        message=t(key, norm, **kwargs),
        lang=norm,
        direction=text_direction(norm),
        aria_live=aria_live,
    )


def announce_text(
    message_en: str,
    message_fa: str,
    lang: str = "en",
    aria_live: AriaLive = "polite",
) -> LiveAnnouncement:
    """Create an announcement from inline bilingual strings."""
    norm = normalize_lang(lang)
    return LiveAnnouncement(
        message=message_fa if norm == "fa" else message_en,
        lang=norm,
        direction=text_direction(norm),
        aria_live=aria_live,
    )
