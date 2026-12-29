"""Bilingual (Persian/English) accessible announcements and sound event mapping.

Designed for screen-reader-ready ``aria-live`` output (``polite`` / ``assertive``)
and decoupled integration with ``sound_gen/`` event keys.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 1

SOUND_EVENTS: Dict[str, str] = {
    "cash_register": "cash_register",
    "notification_chime": "notification_chime",
    "error_tone": "error_tone",
    "success_tone": "success_tone",
    "warning_tone": "warning_tone",
}

_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "low_balance": {
        "aria_live": "assertive",
        "sound_event": "warning_tone",
        "fa": "هشدار: موجودی حساب {account} کم است ({balance}).",
        "en": "Warning: balance in account {account} is low ({balance}).",
    },
    "large_deposit": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "واریز مبلغ کلان: {amount} به حساب {account} واریز شد.",
        "en": "Large deposit: {amount} was deposited into account {account}.",
    },
    "cash_received": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "مبلغ {amount} وجه نقد به کیف‌پول اضافه شد.",
        "en": "{amount} in cash was added to the wallet.",
    },
    "cash_paid": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "مبلغ {amount} وجه نقد از کیف‌پول پرداخت شد.",
        "en": "{amount} in cash was paid from the wallet.",
    },
    "transfer_sent": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "انتقال انجام شد: {amount} از {sender} به {receiver}.",
        "en": "Transfer completed: {amount} from {sender} to {receiver}.",
    },
    "transfer_received": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "دریافت حواله: {amount} از {sender} به {receiver}.",
        "en": "Transfer received: {amount} from {sender} to {receiver}.",
    },
    "card_declined": {
        "aria_live": "assertive",
        "sound_event": "error_tone",
        "fa": "تراکنش کارت {card} رد شد: {reason}.",
        "en": "Card {card} transaction declined: {reason}.",
    },
    "card_approved": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "خرید {amount} با کارت {card} تأیید شد.",
        "en": "Purchase of {amount} with card {card} was approved.",
    },
    "card_frozen": {
        "aria_live": "polite",
        "sound_event": "warning_tone",
        "fa": "کارت {card} مسدود شد.",
        "en": "Card {card} has been frozen.",
    },
    "card_unfrozen": {
        "aria_live": "polite",
        "sound_event": "success_tone",
        "fa": "کارت {card} فعال شد.",
        "en": "Card {card} has been unfrozen.",
    },
    "card_statement": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "صورت‌حساب ماهانه کارت {card} صادر شد: مانده {balance}، حداقل پرداخت {min_payment}.",
        "en": "Monthly statement ready for card {card}: balance {balance}, minimum due {min_payment}.",
    },
    "card_late_fee": {
        "aria_live": "assertive",
        "sound_event": "warning_tone",
        "fa": "جریمه دیرکرد {amount} به کارت اعتباری {card} اضافه شد.",
        "en": "A late fee of {amount} was applied to credit card {card}.",
    },
    "loan_approved": {
        "aria_live": "polite",
        "sound_event": "success_tone",
        "fa": "وام {loan_id} به مبلغ {amount} تأیید و واریز شد.",
        "en": "Loan {loan_id} for {amount} was approved and disbursed.",
    },
    "loan_rejected": {
        "aria_live": "assertive",
        "sound_event": "error_tone",
        "fa": "درخواست وام رد شد: {reason}.",
        "en": "Loan application rejected: {reason}.",
    },
    "loan_payment": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "قسط وام {loan_id} به مبلغ {amount} پرداخت شد. اصل باقی‌مانده: {remaining}.",
        "en": "Loan {loan_id} installment of {amount} paid. Remaining principal: {remaining}.",
    },
    "loan_overdue": {
        "aria_live": "assertive",
        "sound_event": "error_tone",
        "fa": "هشدار: قسط وام {loan_id} به مبلغ {amount} معوق شده است.",
        "en": "Alert: loan {loan_id} installment of {amount} is overdue.",
    },
    "tax_filed": {
        "aria_live": "polite",
        "sound_event": "success_tone",
        "fa": "اظهارنامه مالیاتی {period} ثبت شد. مالیات خالص: {net_tax}.",
        "en": "Tax return for {period} filed. Net tax: {net_tax}.",
    },
    "tax_refund": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "بازپرداخت مالیات به مبلغ {amount} برای دوره {period} محاسبه شد.",
        "en": "Tax refund of {amount} calculated for period {period}.",
    },
    "tax_penalty": {
        "aria_live": "assertive",
        "sound_event": "warning_tone",
        "fa": "جریمه مالیاتی {amount} برای دوره {period} اعمال شد.",
        "en": "Tax penalty of {amount} applied for period {period}.",
    },
    "tax_deadline": {
        "aria_live": "assertive",
        "sound_event": "warning_tone",
        "fa": "یادآوری مهلت مالیاتی: {days} روز تا پایان موعد {period} باقی مانده است.",
        "en": "Tax deadline reminder: {days} days remaining for {period}.",
    },
    "interest_accrued": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "سود بانکی به مبلغ {amount} به حساب {account} واریز شد.",
        "en": "Interest of {amount} accrued on account {account}.",
    },
    "utility_autopay": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "پرداخت خودکار قبض {label} به مبلغ {amount} از حساب {account} انجام شد.",
        "en": "Auto-paid utility bill {label} of {amount} from account {account}.",
    },
    "market_buy": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "خرید {qty} عدد {item} به مبلغ کل {total} (شامل مالیات ارزش افزوده {vat}) انجام شد.",
        "en": "Purchased {qty} x {item} for total {total} (including VAT {vat}).",
    },
    "market_sell": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "فروش {qty} عدد {item} به مبلغ {total} انجام شد.",
        "en": "Sold {qty} x {item} for {total}.",
    },
    "market_barter": {
        "aria_live": "polite",
        "sound_event": "success_tone",
        "fa": "معامله پایاپای {trade_id} با موفقیت انجام شد.",
        "en": "Barter trade {trade_id} completed successfully.",
    },
    "market_refund": {
        "aria_live": "polite",
        "sound_event": "cash_register",
        "fa": "بازپرداخت سفارش امانی {escrow_id} به مبلغ {amount} انجام شد.",
        "en": "Escrow order {escrow_id} refunded for {amount}.",
    },
    "macro_news": {
        "aria_live": "polite",
        "sound_event": "notification_chime",
        "fa": "خبر اقتصادی: {headline_fa}",
        "en": "Economy news: {headline_en}",
    },
}


@dataclass(frozen=True)
class Announcement:
    """A single bilingual screen-reader-ready notification."""

    event_key: str
    aria_live: str  # "polite" | "assertive"
    sound_event: str
    message_fa: str
    message_en: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def format(self, lang: str = "fa") -> str:
        """Return localized announcement text."""
        return self.message_fa if lang == "fa" else self.message_en

    def to_aria_payload(self, lang: str = "fa") -> Dict[str, Any]:
        """Return a UI/screen-reader ready dictionary."""
        return {
            "role": "alert" if self.aria_live == "assertive" else "status",
            "aria-live": self.aria_live,
            "sound_event": self.sound_event,
            "event_key": self.event_key,
            "text": self.format(lang),
            "fa": self.message_fa,
            "en": self.message_en,
            "metadata": dict(self.metadata),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_key": self.event_key,
            "aria_live": self.aria_live,
            "sound_event": self.sound_event,
            "message_fa": self.message_fa,
            "message_en": self.message_en,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Announcement":
        return cls(
            event_key=str(data["event_key"]),
            aria_live=str(data.get("aria_live", "polite")),
            sound_event=str(data.get("sound_event", "notification_chime")),
            message_fa=str(data["message_fa"]),
            message_en=str(data["message_en"]),
            metadata=dict(data.get("metadata", {})),
        )


def build_announcement(
    event_key: str,
    *,
    aria_live: Optional[str] = None,
    sound_event: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    **kwargs: Any,
) -> Announcement:
    """Create a bilingual announcement from a predefined template."""
    template = _TEMPLATES.get(event_key)
    if template is None:
        text_fa = str(kwargs.get("message_fa", event_key))
        text_en = str(kwargs.get("message_en", event_key))
        return Announcement(
            event_key=event_key,
            aria_live=aria_live or "polite",
            sound_event=SOUND_EVENTS.get(sound_event or "notification_chime", "notification_chime"),
            message_fa=text_fa,
            message_en=text_en,
            metadata=dict(metadata or {}),
        )
    chosen_live = aria_live or template["aria_live"]
    chosen_sound = sound_event or template["sound_event"]
    return Announcement(
        event_key=event_key,
        aria_live=chosen_live if chosen_live in ("polite", "assertive") else "polite",
        sound_event=SOUND_EVENTS.get(chosen_sound, "notification_chime"),
        message_fa=template["fa"].format(**kwargs),
        message_en=template["en"].format(**kwargs),
        metadata=dict(metadata or {}),
    )


class AnnouncementQueue:
    """FIFO queue storing screen-reader announcements with JSON persistence."""

    def __init__(self, max_size: int = 500) -> None:
        self.max_size = max_size
        self._items: List[Announcement] = []

    def push(self, announcement: Announcement) -> Announcement:
        self._items.append(announcement)
        if len(self._items) > self.max_size:
            self._items = self._items[-self.max_size :]
        return announcement

    def emit(self, event_key: str, **kwargs: Any) -> Announcement:
        ann = build_announcement(event_key, **kwargs)
        return self.push(ann)

    def drain(self, aria_live: Optional[str] = None) -> List[Announcement]:
        if aria_live is None:
            items = list(self._items)
            self._items.clear()
            return items
        matched = [a for a in self._items if a.aria_live == aria_live]
        self._items = [a for a in self._items if a.aria_live != aria_live]
        return matched

    @property
    def items(self) -> List[Announcement]:
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "max_size": self.max_size,
            "items": [a.to_dict() for a in self._items],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnnouncementQueue":
        q = cls(max_size=int(data.get("max_size", 500)))
        for raw in data.get("items", []):
            q.push(Announcement.from_dict(raw))
        return q
