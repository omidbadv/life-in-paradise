"""Bilingual Persian (fa, RTL) and English (en, LTR) screen-reader-ready i18n utilities."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict

from .models import AlertPriority, AriaAlert, decimal_str, generate_id, quantize_money


def normalize_lang(lang: str) -> str:
    value = (lang or "en").strip().lower()
    return "fa" if value.startswith("fa") else "en"


def text_direction(lang: str) -> str:
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "menu_title": "Paradise Payments & FinTech (Keyboard-First)",
        "menu_prompt": "Select option (1-7, L=Language, Q=Quit): ",
        "opt_1": "1. Pay Merchant (POS / Online)",
        "opt_2": "2. Digital Wallet (Balance / Top-up / P2P Transfer)",
        "opt_3": "3. ATM Operations (Withdraw / Deposit / Balance)",
        "opt_4": "4. Digital Services (Utility Bills / Rent / Subscriptions / Autopay)",
        "opt_5": "5. Search Transaction History (Date / Amount / Type)",
        "opt_6": "6. Security, Outage & Reconciliation Status",
        "opt_7": "7. Request Refund / Reversal",
        "lang_switched": "Language switched to English (LTR).",
        "pre_confirm": (
            "Confirm payment? Amount: {amount} {currency}, Merchant: {merchant}, "
            "Fee: {fee} {currency}, Destination account: {destination}. "
            "Total debit: {total} {currency}. Enter Y to confirm or N to cancel."
        ),
        "confirmed": "Payment confirmed. Tracking ID: {tracking_id}.",
        "cancelled": "Payment cancelled before submission. No funds were moved.",
        "receipt_header": "PAYMENT RECEIPT",
        "receipt_line": (
            "Tracking ID: {tracking_id} | Status: {status} | Type: {payment_type} | "
            "Amount: {amount} {currency} | Fee: {fee} {currency} | Total: {total} {currency} | "
            "Merchant: {merchant} | Destination: {destination} | Date: {timestamp}"
        ),
        "alert_payment_success": "Payment succeeded: {amount} {currency} to {merchant} (Tracking {tracking_id}).",
        "alert_payment_failed": "Payment failed: {amount} {currency} to {merchant}. Reason: {reason}. No unrecorded balance loss.",
        "alert_bill_due": "Upcoming bill due on {due_date}: {label} for {amount} {currency}.",
        "alert_bill_paid": "Bill paid: {label} ({amount} {currency}, Tracking {tracking_id}).",
        "alert_payroll": "Payroll received: {amount} {currency} into {destination}.",
        "alert_refund": "Refund processed: {amount} {currency} for Tracking {tracking_id}.",
        "alert_outage": "Simulated network outage active. Transactions are paused or queued for reconciliation.",
        "alert_recovery": "Network recovered. Reconciliation completed: {recovered} reconciled, {failed} failed.",
        "search_empty": "No matching transactions found.",
    },
    "fa": {
        "menu_title": "شبکه پرداخت و فین‌تک پردایس (کنترل کامل با صفحه‌کلید)",
        "menu_prompt": "گزینه را انتخاب کنید (۱ تا ۷، L=تغییر زبان، Q=خروج): ",
        "opt_1": "۱. پرداخت به پذیرنده (پوز / آنلاین)",
        "opt_2": "۲. کیف پول دیجیتال (موجودی / شارژ / انتقال همتابه‌همتا)",
        "opt_3": "۳. عملیات خودپرداز (برداشت / واریز / موجودی)",
        "opt_4": "۴. خدمات مالی دیجیتال (قبوض / اجاره / اشتراک / پرداخت خودکار)",
        "opt_5": "۵. جستجوی تاریخچه تراکنش‌ها (تاریخ / مبلغ / نوع)",
        "opt_6": "۶. وضعیت امنیت، قطعی شبکه و تطبیق",
        "opt_7": "۷. درخواست بازگشت وجه / لغو تراکنش",
        "lang_switched": "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
        "pre_confirm": (
            "آیا پرداخت را تایید می‌کنید؟ مبلغ: {amount} {currency}، پذیرنده: {merchant}، "
            "کارمزد: {fee} {currency}، حساب مقصد: {destination}. "
            "مجموع برداشت: {total} {currency}. برای تایید Y و برای انصراف N بزنید."
        ),
        "confirmed": "پرداخت تایید شد. کد رهگیری: {tracking_id}.",
        "cancelled": "پرداخت پیش از ارسال لغو شد. هیچ مبلغی جابه‌جا نشد.",
        "receipt_header": "رسید پرداخت",
        "receipt_line": (
            "کد رهگیری: {tracking_id} | وضعیت: {status} | نوع: {payment_type} | "
            "مبلغ: {amount} {currency} | کارمزد: {fee} {currency} | مجموع: {total} {currency} | "
            "پذیرنده: {merchant} | مقصد: {destination} | تاریخ: {timestamp}"
        ),
        "alert_payment_success": "پرداخت موفق: {amount} {currency} به {merchant} (کد رهگیری {tracking_id}).",
        "alert_payment_failed": "پرداخت ناموفق: {amount} {currency} به {merchant}. علت: {reason}. هیچ کسر ثبت‌نشده‌ای انجام نشد.",
        "alert_bill_due": "قبض پیش‌رو با سررسید {due_date}: {label} به مبلغ {amount} {currency}.",
        "alert_bill_paid": "قبض پرداخت شد: {label} ({amount} {currency}، کد رهگیری {tracking_id}).",
        "alert_payroll": "حقوق واریز شد: {amount} {currency} به حساب {destination}.",
        "alert_refund": "بازگشت وجه انجام شد: {amount} {currency} برای کد رهگیری {tracking_id}.",
        "alert_outage": "قطعی شبیه‌سازی‌شده شبکه فعال است. تراکنش‌ها متوقف یا در صف تطبیق قرار گرفتند.",
        "alert_recovery": "شبکه بازیابی شد. تطبیق پایان یافت: {recovered} تطبیق‌یافته، {failed} ناموفق.",
        "search_empty": "هیچ تراکنش مطابقی یافت نشد.",
    },
}


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    norm = normalize_lang(lang)
    template = MESSAGES[norm].get(key) or MESSAGES["en"].get(key, key)
    return template.format(**kwargs) if kwargs else template


def make_alert(
    message_key: str,
    lang: str = "en",
    priority: AlertPriority = AlertPriority.POLITE,
    category: str = "payment",
    **kwargs: object,
) -> AriaAlert:
    norm = normalize_lang(lang)
    return AriaAlert(
        alert_id=generate_id("ALT"),
        language=norm,
        direction=text_direction(norm),
        aria_live=priority.value,
        message=t(message_key, norm, **kwargs),
        category=category,
    )


def format_pre_confirmation(
    *,
    amount: Decimal,
    currency: str,
    merchant: str,
    fee: Decimal,
    destination: str,
    lang: str = "en",
) -> AriaAlert:
    amt_d = quantize_money(amount)
    fee_d = quantize_money(fee)
    total_d = quantize_money(amt_d + fee_d)
    return make_alert(
        "pre_confirm",
        lang=lang,
        priority=AlertPriority.ASSERTIVE,
        category="pre_confirmation",
        amount=decimal_str(amt_d),
        currency=currency,
        merchant=merchant,
        fee=decimal_str(fee_d),
        destination=destination,
        total=decimal_str(total_d),
    )


def format_receipt_text(
    *,
    tracking_id: str,
    status: str,
    payment_type: str,
    amount: Decimal,
    fee: Decimal,
    currency: str,
    merchant: str,
    destination: str,
    timestamp: str,
    lang: str = "en",
) -> str:
    norm = normalize_lang(lang)
    direction = text_direction(norm)
    amt_d = quantize_money(amount)
    fee_d = quantize_money(fee)
    total_d = quantize_money(amt_d + fee_d)
    header = t("receipt_header", norm)
    body = t(
        "receipt_line",
        norm,
        tracking_id=tracking_id,
        status=status,
        payment_type=payment_type,
        amount=decimal_str(amt_d),
        fee=decimal_str(fee_d),
        total=decimal_str(total_d),
        currency=currency,
        merchant=merchant,
        destination=destination,
        timestamp=timestamp,
    )
    return f'[ARIA-LIVE polite dir="{direction}" lang="{norm}"] {header}: {body}'
