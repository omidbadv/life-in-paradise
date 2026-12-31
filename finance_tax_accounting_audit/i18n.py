"""Bilingual Persian (fa/RTL) and English (en/LTR) i18n and NVDA-friendly structured output."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List

SUPPORTED_LANGS = ("en", "fa")


@dataclass
class LocaleConfig:
    """Locale and accessibility settings (sighted by default)."""

    lang: str = "en"
    is_blind: bool = False

    def __post_init__(self) -> None:
        if self.lang not in SUPPORTED_LANGS:
            raise ValueError(f"Unsupported lang {self.lang!r}; expected one of {SUPPORTED_LANGS}")

    @property
    def direction(self) -> str:
        return "rtl" if self.lang == "fa" else "ltr"

    def to_dict(self) -> Dict[str, Any]:
        return {"lang": self.lang, "is_blind": self.is_blind, "dir": self.direction}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocaleConfig":
        return cls(lang=data.get("lang", "en"), is_blind=bool(data.get("is_blind", False)))


STRINGS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — Tax, Double-Entry Accounting, Treasury & Audit",
        "fa": "زندگی در بهشت — مالیات، حسابداری دوطرفه، خزانه‌داری و نظارت مالی",
    },
    "menu_prompt": {
        "en": "Choose an option (number or 'q' to quit): ",
        "fa": "یک گزینه را انتخاب کنید (شماره یا 'q' برای خروج): ",
    },
    "menu_citizen_panel": {
        "en": "1. Citizen Tax Panel",
        "fa": "۱. پنل مالیاتی شهروند",
    },
    "menu_business_panel": {
        "en": "2. Business Accounting Panel",
        "fa": "۲. پنل حسابداری کسب‌وکار",
    },
    "menu_file_return": {
        "en": "3. File Tax Return",
        "fa": "۳. ثبت اظهارنامه مالیاتی",
    },
    "menu_search": {
        "en": "4. Search Financial Records",
        "fa": "۴. جستجوی اسناد مالی",
    },
    "menu_transparency": {
        "en": "5. Public Transparency Report",
        "fa": "۵. گزارش شفافیت مالی عمومی",
    },
    "menu_quit": {
        "en": "0. Exit",
        "fa": "۰. خروج",
    },
    "receipt_title": {
        "en": "Tax Payment Receipt",
        "fa": "رسید پرداخت مالیات",
    },
    "receipt_body": {
        "en": "Receipt {receipt_id}: Taxpayer {taxpayer_id} paid {amount} {currency} toward return {return_id}. Remaining balance: {balance} {currency}.",
        "fa": "رسید {receipt_id}: مودی {taxpayer_id} مبلغ {amount} {currency} بابت اظهارنامه {return_id} پرداخت کرد. مانده بدهی: {balance} {currency}.",
    },
    "notif_due_date": {
        "en": "Tax return {return_id} is due on {due_date}. Liability: {amount} {currency}.",
        "fa": "سررسید اظهارنامه مالیاتی {return_id} تاریخ {due_date} است. بدهی: {amount} {currency}.",
    },
    "notif_liability": {
        "en": "Current tax liability for {taxpayer_id}: {amount} {currency}.",
        "fa": "بدهی مالیاتی فعلی برای {taxpayer_id}: {amount} {currency}.",
    },
    "notif_posted_entry": {
        "en": "Journal entry {entry_id} posted: {description} (balanced at {amount} {currency}).",
        "fa": "سند حسابداری {entry_id} ثبت شد: {description} (تراز در {amount} {currency}).",
    },
    "notif_audit_result": {
        "en": "Audit completed for {entity_id}: {count} anomaly(ies) detected.",
        "fa": "حسابرسی برای {entity_id} پایان یافت: {count} ناهنجاری شناسایی شد.",
    },
    "panel_income": {"en": "Income", "fa": "درآمد"},
    "panel_expenses": {"en": "Expenses", "fa": "هزینه‌ها"},
    "panel_tax": {"en": "Tax Liability", "fa": "بدهی مالیاتی"},
    "panel_paid": {"en": "Tax Paid", "fa": "مالیات پرداخت‌شده"},
    "panel_debt": {"en": "Remaining Balance", "fa": "مانده بدهی"},
    "panel_status": {"en": "Payment Status", "fa": "وضعیت پرداخت"},
    "transparency_title": {
        "en": "Public Financial Transparency Report",
        "fa": "گزارش شفافیت مالی عمومی",
    },
    "search_results_title": {
        "en": "Record Search Results",
        "fa": "نتایج جستجوی اسناد",
    },
    "no_results": {
        "en": "No matching records found.",
        "fa": "هیچ سند مطابقی یافت نشد.",
    },
    "invalid_choice": {
        "en": "Invalid selection. Please enter a valid number.",
        "fa": "انتخاب نامعتبر است. لطفاً یک شماره معتبر وارد کنید.",
    },
    "exiting": {
        "en": "Exiting finance CLI.",
        "fa": "در حال خروج از رابط مالی.",
    },
    "return_filed": {
        "en": "Tax return {return_id} filed. Calculated tax: {tax} {currency}.",
        "fa": "اظهارنامه مالیاتی {return_id} ثبت شد. مالیات محاسبه‌شده: {tax} {currency}.",
    },
}


def t(key: str, lang: str = "en", **kwargs: Any) -> str:
    """Translate a key into the requested language ('en' or 'fa')."""
    entry = STRINGS.get(key)
    if not entry:
        return key
    template = entry.get(lang) or entry["en"]
    return template.format(**kwargs) if kwargs else template


def format_accessible_block(
    title: str,
    lines: Iterable[str],
    lang: str = "en",
    politeness: str = "polite",
) -> str:
    """Format keyboard-first, NVDA-friendly structured text with dir and aria-live metadata."""
    if politeness not in ("polite", "assertive"):
        politeness = "polite"
    direction = "rtl" if lang == "fa" else "ltr"
    header = f'[dir="{direction}" aria-live="{politeness}"] {title}'
    body: List[str] = [header]
    for line in lines:
        body.append(f"- {line}")
    return "\n".join(body)
