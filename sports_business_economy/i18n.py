"""Bilingual (fa/en) localization with RTL/LTR direction and ARIA live helpers.

Compatible with NVDA and system screen readers via plain keyboard-first text output.
Does NOT force or bundle any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class Language(str, Enum):
    EN = "en"
    FA = "fa"


class AriaLive(str, Enum):
    POLITE = "polite"
    ASSERTIVE = "assertive"


TEXT_DIRECTIONS: dict[Language, str] = {
    Language.EN: "ltr",
    Language.FA: "rtl",
}

MESSAGES: dict[str, dict[Language, str]] = {
    "app_title": {
        Language.EN: "Life in Paradise — Sports Business & Economy",
        Language.FA: "زندگی در بهشت — کسب‌وکار و اقتصاد ورزش",
    },
    "menu_prompt": {
        Language.EN: "Select an action number (0 to exit): ",
        Language.FA: "شماره عملیات را وارد کنید (0 برای خروج): ",
    },
    "menu_summary": {
        Language.EN: "View economy & businesses summary",
        Language.FA: "مشاهده خلاصه اقتصاد و کسب‌وکارها",
    },
    "menu_demo": {
        Language.EN: "Run full acceptance demo (club P&L + player business ROI)",
        Language.FA: "اجرای دمو کامل پذیرش (سود و زیان باشگاه + بازده سرمایه بازیکن)",
    },
    "menu_businesses": {
        Language.EN: "List all 12 sports business types",
        Language.FA: "نمایش همه ۱۲ نوع کسب‌وکار ورزشی",
    },
    "menu_products": {
        Language.EN: "List all 13 equipment manufacturing categories",
        Language.FA: "نمایش همه ۱۳ دسته تولید تجهیزات ورزشی",
    },
    "menu_lang": {
        Language.EN: "Switch language (English / Persian)",
        Language.FA: "تغییر زبان (فارسی / انگلیسی)",
    },
    "menu_exit": {
        Language.EN: "Exit",
        Language.FA: "خروج",
    },
    "invalid_choice": {
        Language.EN: "Invalid selection. Please enter a valid menu number.",
        Language.FA: "انتخاب نامعتبر است. لطفاً یک شماره معتبر وارد کنید.",
    },
    "goodbye": {
        Language.EN: "Exiting Sports Business & Economy CLI.",
        Language.FA: "خروج از رابط خط فرمان کسب‌وکار و اقتصاد ورزش.",
    },
    "lang_switched": {
        Language.EN: "Language switched to English (LTR).",
        Language.FA: "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
    },
    "bankruptcy_alert": {
        Language.EN: "CRITICAL: Club {club_name} has triggered automatic bankruptcy protection.",
        Language.FA: "هشدار بحرانی: باشگاه {club_name} مشمول اعلام ورشکستگی خودکار شد.",
    },
    "pnl_title": {
        Language.EN: "Profit & Loss Statement — {name}",
        Language.FA: "صورت سود و زیان — {name}",
    },
    "revenue_label": {
        Language.EN: "Total Revenue",
        Language.FA: "مجموع درآمد",
    },
    "expense_label": {
        Language.EN: "Total Expense",
        Language.FA: "مجموع هزینه",
    },
    "net_income_label": {
        Language.EN: "Net Income",
        Language.FA: "سود خالص",
    },
    "roi_label": {
        Language.EN: "Return on Investment (ROI)",
        Language.FA: "بازده سرمایه‌گذاری (ROI)",
    },
    "owner_label": {
        Language.EN: "CEO / Owner",
        Language.FA: "مدیرعامل / مالک",
    },
    "demo_completed": {
        Language.EN: "Acceptance demo completed and ledger verified balanced.",
        Language.FA: "دمو پذیرش کامل شد و تراز بودن دفترکل تأیید گردید.",
    },
    "club_pnl_summary": {
        Language.EN: "Club {club}: Revenue={rev}, Expense={exp}, Net={net}, Solvent={solvent}",
        Language.FA: "باشگاه {club}: درآمد={rev}، هزینه={exp}، سود خالص={net}، وضعیت مالی={solvent}",
    },
    "player_roi_summary": {
        Language.EN: "Business {biz} ({owner}): Cost={cost}, Gain={gain}, ROI={roi}%",
        Language.FA: "کسب‌وکار {biz} ({owner}): هزینه={cost}، بازده={gain}، نرخ بازده={roi}%",
    },
    "summary_counts": {
        Language.EN: "Businesses={biz}, Products={prod}, Sponsors={spon}, Clubs={clubs}, Athletes={ath}, Tours={tours}",
        Language.FA: "کسب‌وکارها={biz}، محصولات={prod}، حامیان={spon}، باشگاه‌ها={clubs}، ورزشکاران={ath}، تورها={tours}",
    },
}


def get_direction(lang: Language | str) -> str:
    language = Language(lang) if not isinstance(lang, Language) else lang
    return TEXT_DIRECTIONS[language]


def translate(key: str, lang: Language | str = Language.EN, **kwargs: Any) -> str:
    language = Language(lang) if not isinstance(lang, Language) else lang
    template = MESSAGES.get(key, {}).get(language) or MESSAGES.get(key, {}).get(Language.EN) or key
    return template.format(**kwargs) if kwargs else template


@dataclass(frozen=True)
class AccessibleMessage:
    """Screen-reader-friendly structured text with dir and aria-live metadata."""

    text: str
    lang: Language = Language.EN
    aria_live: AriaLive = AriaLive.POLITE

    @property
    def direction(self) -> str:
        return get_direction(self.lang)

    def format_cli_line(self) -> str:
        return f'[lang="{self.lang.value}" dir="{self.direction}" aria-live="{self.aria_live.value}"] {self.text}'

    def to_dict(self) -> dict[str, str]:
        return {
            "lang": self.lang.value,
            "dir": self.direction,
            "aria_live": self.aria_live.value,
            "text": self.text,
        }


def announce(
    key: str,
    lang: Language | str = Language.EN,
    aria_live: AriaLive = AriaLive.POLITE,
    **kwargs: Any,
) -> AccessibleMessage:
    language = Language(lang) if not isinstance(lang, Language) else lang
    return AccessibleMessage(
        text=translate(key, language, **kwargs),
        lang=language,
        aria_live=aria_live,
    )
