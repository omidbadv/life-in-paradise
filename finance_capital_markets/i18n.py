"""Bilingual (fa/en) localization and accessibility formatting utilities.

Provides ``dir="rtl"`` / ``"ltr"`` and ``aria-live`` (``polite`` / ``assertive``)
structured labels for screen-reader-friendly CLI and UI consumers without
forcing any custom TTS engine. Sighted mode is the default (``is_blind=False``).
"""

from __future__ import annotations

from typing import Any, Dict

SUPPORTED_LANGS = ("en", "fa")

STRINGS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Capital Markets & Investing",
        "fa": "زندگی در بهشت — بازار سرمایه، بورس و سرمایه‌گذاری",
    },
    "menu_prompt": {
        "en": "Choose an action (number or key): ",
        "fa": "یک عملیات انتخاب کنید (شماره یا کلید): ",
    },
    "menu_summary": {
        "en": "[1] Market Summary",
        "fa": "[1] خلاصه بازار",
    },
    "menu_portfolio": {
        "en": "[2] Portfolio Report",
        "fa": "[2] گزارش سبد سرمایه‌گذاری",
    },
    "menu_order": {
        "en": "[3] Place Equity Order",
        "fa": "[3] ثبت سفارش سهام",
    },
    "menu_bonds_funds": {
        "en": "[4] Bonds & Investment Funds",
        "fa": "[4] اوراق بدهی و صندوق‌های سرمایه‌گذاری",
    },
    "menu_news": {
        "en": "[5] Market News & Alerts",
        "fa": "[5] اخبار و هشدارهای بازار",
    },
    "menu_lang": {
        "en": "[L] Switch Language (en/fa)",
        "fa": "[L] تغییر زبان (en/fa)",
    },
    "menu_quit": {
        "en": "[Q] Quit",
        "fa": "[Q] خروج",
    },
    "order_confirmed": {
        "en": "Order {order_id} accepted ({side} {quantity} {ticker}, status: {status}).",
        "fa": "سفارش {order_id} ثبت شد ({side} {quantity} {ticker}، وضعیت: {status}).",
    },
    "order_rejected": {
        "en": "ALERT: Order rejected — {reason}",
        "fa": "هشدار: سفارش رد شد — {reason}",
    },
    "trade_filled": {
        "en": "Trade {trade_id}: {quantity} {ticker} executed at {price} {currency} (gross {gross}, fees {fees}).",
        "fa": "معامله {trade_id}: {quantity} سهم {ticker} به قیمت {price} {currency} انجام شد (مبلغ کل {gross}، کارمزد {fees}).",
    },
    "market_summary_header": {
        "en": "Market Summary ({exchanges} exchanges, {listings} listed equities, {bonds} bonds, {funds} funds)",
        "fa": "خلاصه بازار ({exchanges} بورس، {listings} سهم پذیرفته‌شده، {bonds} اوراق بدهی، {funds} صندوق)",
    },
    "portfolio_header": {
        "en": "Portfolio for {name} | Cash: {cash} {currency} | Holdings Value: {holdings_value} | Realized P&L: {realized} | Unrealized P&L: {unrealized}",
        "fa": "سبد سرمایه‌گذاری {name} | موجودی نقدی: {cash} {currency} | ارزش دارایی‌ها: {holdings_value} | سود و زیان تحقق‌یافته: {realized} | سود و زیان تحقق‌نیافته: {unrealized}",
    },
    "halted_alert": {
        "en": "TRADING HALT on {target}: {reason}",
        "fa": "توقف معاملات در {target}: {reason}",
    },
    "buy_label": {
        "en": "BUY",
        "fa": "خرید",
    },
    "sell_label": {
        "en": "SELL",
        "fa": "فروش",
    },
    "goodbye": {
        "en": "Exiting Capital Markets terminal.",
        "fa": "خروج از پایانه بازار سرمایه.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please try again.",
        "fa": "انتخاب نامعتبر است. لطفاً دوباره تلاش کنید.",
    },
    "no_news": {
        "en": "No market news items available.",
        "fa": "هیچ خبر بازاری موجود نیست.",
    },
    "bond_line": {
        "en": "Bond {symbol} ({rating}): price {price}, face {face}, coupon {coupon_pct}%, YTM {ytm_pct}%, available {available}",
        "fa": "اوراق {symbol} ({rating}): قیمت {price}، ارزش اسمی {face}، کوپن {coupon_pct}%، بازده {ytm_pct}%، موجود {available}",
    },
    "fund_line": {
        "en": "Fund {symbol} ({fund_type}): NAV {nav}, fee {fee_pct}%, total units {units}",
        "fa": "صندوق {symbol} ({fund_type}): خالص ارزش دارایی {nav}، کارمزد {fee_pct}%، واحدها {units}",
    },
}


def text_dir(lang: str) -> str:
    """Return HTML/CLI text direction attribute for the given language."""
    return "rtl" if lang == "fa" else "ltr"


def normalize_lang(lang: str) -> str:
    cleaned = (lang or "en").strip().lower()
    if cleaned not in SUPPORTED_LANGS:
        raise ValueError(f"Unsupported language {lang!r}; expected one of {SUPPORTED_LANGS}")
    return cleaned


def t(key: str, lang: str = "en", **kwargs: Any) -> str:
    """Translate a message key into ``en`` or ``fa`` with optional formatting."""
    lcode = normalize_lang(lang)
    entry = STRINGS.get(key)
    if not entry:
        return key
    template = entry.get(lcode, entry["en"])
    return template.format(**kwargs) if kwargs else template


def format_accessible_message(
    text: str,
    *,
    lang: str = "en",
    aria_live: str = "polite",
    is_blind: bool = False,
) -> Dict[str, Any]:
    """Return a structured, screen-reader-ready payload with ``dir`` and ``aria-live``.

    No custom TTS engine is invoked; NVDA or any OS screen reader consumes the
    plain-text output and ARIA metadata directly.
    """
    if aria_live not in ("polite", "assertive"):
        raise ValueError(f"aria_live must be 'polite' or 'assertive', got {aria_live!r}")
    return {
        "lang": normalize_lang(lang),
        "dir": text_dir(normalize_lang(lang)),
        "aria_live": aria_live,
        "is_blind": bool(is_blind),
        "text": text,
    }


def render_cli_line(payload: Dict[str, Any]) -> str:
    """Render an accessible structured message as a concise, NVDA-friendly CLI line."""
    prefix = "!" if payload["aria_live"] == "assertive" else "*"
    return f"[{prefix} dir={payload['dir']} aria-live={payload['aria_live']}] {payload['text']}"
