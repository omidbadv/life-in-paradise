"""Section 6: Screen-Reader UX & Keyboard-First Bilingual CLI.

100% keyboard-first, NVDA / system screen-reader friendly (no custom TTS engine),
bilingual Persian (fa, dir="rtl") / English (en, dir="ltr"), aria-live polite/assertive
announcements, pre-confirmation before payments, text/audio-ready receipts, and
zero dependency on charts, colors, maps, or visual cues.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Callable, List, Optional

from .engine import FinancePaymentsEngine
from .i18n import format_pre_confirmation, make_alert, normalize_lang, t, text_direction
from .models import (
    AlertPriority,
    InstrumentType,
    PaymentChannel,
    decimal_str,
    generate_id,
    quantize_money,
)


class PaymentsCLI:
    """Keyboard-first bilingual CLI compatible with NVDA / system screen readers."""

    def __init__(
        self,
        engine: FinancePaymentsEngine,
        *,
        active_payer_id: str,
        active_account_id: str,
        active_wallet_id: Optional[str] = None,
        language: str = "en",
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.engine = engine
        self.active_payer_id = active_payer_id
        self.active_account_id = active_account_id
        self.active_wallet_id = active_wallet_id
        self.lang = normalize_lang(language)
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.transcript: List[str] = []

    def _emit(self, text: str) -> None:
        self.transcript.append(text)
        self.output_fn(text)

    def _emit_menu(self) -> None:
        direction = text_direction(self.lang)
        self._emit(f'[ARIA-LIVE polite dir="{direction}" lang="{self.lang}"] {t("menu_title", self.lang)}')
        for key in ("opt_1", "opt_2", "opt_3", "opt_4", "opt_5", "opt_6", "opt_7"):
            self._emit(t(key, self.lang))

    def switch_language(self, new_lang: Optional[str] = None) -> str:
        if new_lang is None:
            self.lang = "fa" if self.lang == "en" else "en"
        else:
            self.lang = normalize_lang(new_lang)
        msg = f'[ARIA-LIVE assertive dir="{text_direction(self.lang)}" lang="{self.lang}"] {t("lang_switched", self.lang)}'
        self._emit(msg)
        return msg

    def pay_merchant_interactive(
        self,
        *,
        merchant_id: str,
        amount: Decimal,
        currency: str = "PRD",
        channel: PaymentChannel = PaymentChannel.ONLINE,
        instrument: InstrumentType = InstrumentType.CARD,
        idempotency_key: Optional[str] = None,
    ) -> Optional[str]:
        """Run pre-confirmation announcement -> Y/N -> execute -> emit receipt."""
        merchant = self.engine.network.merchants[merchant_id]
        amt = quantize_money(amount, allow_zero=False)
        fee_split = self.engine.network.calculate_fee_split(amt, merchant.psp_id)
        confirm_alert = format_pre_confirmation(
            amount=amt,
            currency=currency,
            merchant=merchant.name,
            fee=fee_split.total_fee,
            destination=merchant.account_id,
            lang=self.lang,
        )
        self._emit(confirm_alert.format_accessible())
        answer = self.input_fn("> ").strip().lower()
        if answer not in ("y", "yes", "بله", "1"):
            cancel_alert = make_alert("cancelled", lang=self.lang, priority=AlertPriority.POLITE, category="cancel")
            self._emit(cancel_alert.format_accessible())
            return None

        tx = self.engine.network.process_payment(
            idempotency_key=idempotency_key or generate_id("CLI"),
            payer_id=self.active_payer_id,
            source_account_id=self.active_account_id,
            merchant_id=merchant_id,
            amount=amt,
            currency=currency,
            channel=channel,
            instrument=instrument,
        )
        if tx.status.value == "succeeded":
            self._emit(
                make_alert(
                    "alert_payment_success",
                    lang=self.lang,
                    priority=AlertPriority.ASSERTIVE,
                    category="payment_success",
                    amount=decimal_str(tx.amount),
                    currency=tx.currency,
                    merchant=tx.merchant_name,
                    tracking_id=tx.tracking_id,
                ).format_accessible()
            )
        else:
            self._emit(
                make_alert(
                    "alert_payment_failed",
                    lang=self.lang,
                    priority=AlertPriority.ASSERTIVE,
                    category="payment_failed",
                    amount=decimal_str(tx.amount),
                    currency=tx.currency,
                    merchant=tx.merchant_name,
                    reason=tx.failure_reason,
                ).format_accessible()
            )
        receipt = tx.format_receipt(lang=self.lang)
        self._emit(receipt)
        return tx.tracking_id

    def search_history_text(
        self,
        *,
        date_iso: Optional[str] = None,
        min_amount: Optional[Decimal] = None,
        max_amount: Optional[Decimal] = None,
        payment_type: Optional[str] = None,
    ) -> List[str]:
        results = self.engine.network.search_transactions(
            date_iso=date_iso,
            min_amount=min_amount,
            max_amount=max_amount,
            payment_type=payment_type,
        )
        if not results:
            msg = f'[ARIA-LIVE polite dir="{text_direction(self.lang)}" lang="{self.lang}"] {t("search_empty", self.lang)}'
            self._emit(msg)
            return []
        lines = [tx.format_receipt(lang=self.lang) for tx in results]
        for line in lines:
            self._emit(line)
        return lines

    def run_loop(self, max_steps: Optional[int] = None) -> None:
        steps = 0
        while max_steps is None or steps < max_steps:
            steps += 1
            self._emit_menu()
            choice = self.input_fn(t("menu_prompt", self.lang)).strip().lower()
            if choice in ("q", "quit", "exit"):
                break
            if choice == "l":
                self.switch_language()
                continue
            if choice == "1":
                merchant_id = self.input_fn("Merchant ID: ").strip()
                amount_str = self.input_fn("Amount: ").strip()
                self.pay_merchant_interactive(merchant_id=merchant_id, amount=Decimal(amount_str))
            elif choice == "2":
                if not self.active_wallet_id:
                    self._emit("No active wallet configured.")
                    continue
                wallet = self.engine.wallets.wallets[self.active_wallet_id]
                bal = wallet.get_balance("PRD")
                self._emit(f'[ARIA-LIVE polite dir="{text_direction(self.lang)}" lang="{self.lang}"] Wallet {wallet.wallet_id}: {decimal_str(bal)} PRD')
            elif choice == "3":
                bal = self.engine.banking.get_balance(self.active_account_id)
                self._emit(f'[ARIA-LIVE polite dir="{text_direction(self.lang)}" lang="{self.lang}"] Account {self.active_account_id}: {decimal_str(bal)} PRD')
            elif choice == "4":
                unpaid = [b for b in self.engine.services.bills.values() if b.status == "unpaid"]
                for b in unpaid:
                    self._emit(f"- {b.bill_id}: {b.label} ({decimal_str(b.amount)} {b.currency}, due {b.due_date})")
            elif choice == "5":
                date_filter = self.input_fn("Date (YYYY-MM-DD or blank): ").strip() or None
                type_filter = self.input_fn("Type (in_person/online/recurring/municipal or blank): ").strip() or None
                min_str = self.input_fn("Min amount (or blank): ").strip()
                min_amt = Decimal(min_str) if min_str else None
                self.search_history_text(date_iso=date_filter, min_amount=min_amt, payment_type=type_filter)
            elif choice == "6":
                outage = self.engine.fault_controller.outage_active
                anomalies = len(self.engine.risk_engine.anomalies)
                self._emit(
                    f'[ARIA-LIVE polite dir="{text_direction(self.lang)}" lang="{self.lang}"] '
                    f"Outage active: {outage} | Pending queue: {len(self.engine.fault_controller.pending_queue)} | "
                    f"Anomalies flagged: {anomalies}"
                )
            elif choice == "7":
                tid = self.input_fn("Tracking ID to reverse: ").strip()
                tx = self.engine.network.reverse_transaction(tid, reason="CLI user request")
                self._emit(
                    make_alert(
                        "alert_refund",
                        lang=self.lang,
                        priority=AlertPriority.ASSERTIVE,
                        category="refund",
                        amount=decimal_str(tx.amount + tx.fee_split.total_fee),
                        currency=tx.currency,
                        tracking_id=tx.tracking_id,
                    ).format_accessible()
                )
