"""Bilingual Persian (fa) / English (en) accessibility & screen-reader helpers.

Provides dir="rtl"/"ltr" metadata, aria-live ("polite"/"assertive") hints,
and keyboard-first text-first CLI formatting compatible with NVDA and system
screen readers without forcing any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Mapping, Optional

SUPPORTED_LANGUAGES = ("en", "fa")

DIRECTION_MAP: Dict[str, str] = {
    "en": "ltr",
    "fa": "rtl",
}

MESSAGES: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Global Trade & Customs Simulation (Package 03)",
        "fa": "شبیه‌سازی تجارت جهانی و گمرک (بسته ۰۳)",
    },
    "menu_prompt": {
        "en": "Select an option (number or q to quit): ",
        "fa": "یک گزینه را انتخاب کنید (شماره یا q برای خروج): ",
    },
    "menu_1": {
        "en": "1. Foreign Trade Summary & Balance",
        "fa": "۱. خلاصه تجارت خارجی و تراز تجاری",
    },
    "menu_2": {
        "en": "2. Browse 18 Global Goods Categories",
        "fa": "۲. مرور ۱۸ دسته کالاهای جهانی",
    },
    "menu_3": {
        "en": "3. Run 3-Country End-to-End Trade Cycle",
        "fa": "۳. اجرای چرخه کامل تجارت سه‌کشوری",
    },
    "menu_4": {
        "en": "4. Inspect Customs Checkpoints & Bonded Warehouse",
        "fa": "۴. بررسی گمرک‌ها و انبار تحت نظارت",
    },
    "menu_5": {
        "en": "5. View FX Rates & Anti-Arbitrage Check",
        "fa": "۵. مشاهده نرخ ارز و بررسی ضدآربیتراژ",
    },
    "menu_6": {
        "en": "6. Run Autonomous NPC Trade Tick",
        "fa": "۶. اجرای یک گام تجارت خودکار شرکت‌های NPC",
    },
    "menu_7": {
        "en": "7. Switch Language (English / فارسی)",
        "fa": "۷. تغییر زبان (فارسی / English)",
    },
    "menu_0": {
        "en": "0. Exit",
        "fa": "۰. خروج",
    },
    "invalid_choice": {
        "en": "Invalid choice. Please enter a valid menu number.",
        "fa": "انتخاب نامعتبر است. لطفاً شماره گزینه صحیح وارد کنید.",
    },
    "language_switched": {
        "en": "Language set to English (dir=ltr).",
        "fa": "زبان به فارسی تغییر یافت (dir=rtl).",
    },
    "exiting": {
        "en": "Exiting Global Trade & Customs CLI.",
        "fa": "خروج از رابط خط فرمان تجارت جهانی و گمرک.",
    },
    "trade_balance": {
        "en": "Trade Balance for {country}: Exports={exports}, Imports={imports}, Net={net}",
        "fa": "تراز تجاری {country}: صادرات={exports}، واردات={imports}، خالص={net}",
    },
    "cycle_complete": {
        "en": "3-country trade cycle completed. Landed cost: {landed} {currency}.",
        "fa": "چرخه تجارت سه‌کشوری تکمیل شد. بهای تمام‌شده: {landed} {currency}.",
    },
    "arbitrage_blocked": {
        "en": "Anti-arbitrage guard blocked risk-free loop: {detail}",
        "fa": "سامانه ضدآربیتراژ حلقه سود بدون ریسک را مسدود کرد: {detail}",
    },
    "arbitrage_ok": {
        "en": "Anti-arbitrage check passed (no risk-free loop). Round-trip factor: {factor}",
        "fa": "بررسی ضدآربیتراژ موفق بود (بدون حلقه سود). ضریب رفت‌وبرگشت: {factor}",
    },
    "npc_trades_done": {
        "en": "Executed {count} autonomous NPC trade(s).",
        "fa": "{count} معامله خودکار NPC اجرا شد.",
    },
    "customs_status": {
        "en": "Checkpoint {cid} ({kind}): processed={processed}/{capacity}, wait={wait}h, bonded={bonded}",
        "fa": "گمرک {cid} ({kind}): پردازش={processed}/{capacity}، انتظار={wait} ساعت، انبار={bonded}",
    },
}


def get_direction(lang: str) -> str:
    """Return HTML dir attribute ('ltr' or 'rtl') for the given language."""
    norm = (lang or "en").lower()
    if norm.startswith("fa"):
        return "rtl"
    return "ltr"


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a message key into English ('en') or Persian ('fa')."""
    norm = "fa" if (lang or "en").lower().startswith("fa") else "en"
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    template = entry.get(norm) or entry["en"]
    if kwargs:
        return template.format(**kwargs)
    return template


@dataclass(frozen=True)
class LiveAnnouncement:
    """Accessible announcement metadata for UI/CLI bridges."""

    text: str
    lang: str
    direction: str  # "ltr" or "rtl"
    aria_live: str  # "polite" or "assertive"

    def to_html_attributes(self) -> str:
        return f'lang="{self.lang}" dir="{self.direction}" aria-live="{self.aria_live}"'

    def format_cli(self) -> str:
        """Plain text-first output friendly to NVDA and system screen readers."""
        return f"[{self.aria_live.upper()} | {self.lang} | dir=\"{self.direction}\"] {self.text}"

    def to_dict(self) -> Dict[str, str]:
        return {
            "text": self.text,
            "lang": self.lang,
            "dir": self.direction,
            "aria_live": self.aria_live,
        }


def announce(
    message: str,
    lang: str = "en",
    priority: str = "polite",
) -> LiveAnnouncement:
    """Create a bilingual accessible announcement with dir and aria-live."""
    norm_lang = "fa" if (lang or "en").lower().startswith("fa") else "en"
    aria_live = "assertive" if priority == "assertive" else "polite"
    return LiveAnnouncement(
        text=message,
        lang=norm_lang,
        direction=get_direction(norm_lang),
        aria_live=aria_live,
    )
