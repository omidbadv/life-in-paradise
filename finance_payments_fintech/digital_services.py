"""Section 4: Digital Financial Services.

Covers utility bills (water, power, energy, internet, municipal), payroll payouts,
rent & loan installment payments, digital subscriptions, ticketing/booking/tourism,
autopay & scheduled payments, and voice-ready aria-live alerts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import BankingCreditAdapter, PayrollAdapter, TourismAdapter, UtilityServiceAdapter
from .i18n import make_alert
from .models import (
    AlertPriority,
    AriaAlert,
    BillCategory,
    InstrumentType,
    PaymentChannel,
    ValidationError,
    decimal_str,
    generate_id,
    quantize_money,
)
from .payment_network import PaymentNetwork, PaymentTransaction


@dataclass
class UtilityBill:
    bill_id: str
    category: BillCategory
    label: str
    payer_id: str
    source_account_id: str
    merchant_id: str
    amount: Decimal
    currency: str
    due_date: str  # YYYY-MM-DD
    status: str = "unpaid"  # unpaid, paid
    paid_tracking_id: Optional[str] = None
    autopay: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bill_id": self.bill_id,
            "category": self.category.value,
            "label": self.label,
            "payer_id": self.payer_id,
            "source_account_id": self.source_account_id,
            "merchant_id": self.merchant_id,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "due_date": self.due_date,
            "status": self.status,
            "paid_tracking_id": self.paid_tracking_id,
            "autopay": self.autopay,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UtilityBill":
        return cls(
            bill_id=data["bill_id"],
            category=BillCategory(data["category"]),
            label=data["label"],
            payer_id=data["payer_id"],
            source_account_id=data["source_account_id"],
            merchant_id=data["merchant_id"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            due_date=data["due_date"],
            status=data.get("status", "unpaid"),
            paid_tracking_id=data.get("paid_tracking_id"),
            autopay=bool(data.get("autopay", False)),
        )


@dataclass
class SubscriptionPlan:
    subscription_id: str
    label: str
    payer_id: str
    source_account_id: str
    merchant_id: str
    amount: Decimal
    currency: str
    next_billing_date: str
    autopay: bool = True
    active: bool = True
    last_tracking_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subscription_id": self.subscription_id,
            "label": self.label,
            "payer_id": self.payer_id,
            "source_account_id": self.source_account_id,
            "merchant_id": self.merchant_id,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "next_billing_date": self.next_billing_date,
            "autopay": self.autopay,
            "active": self.active,
            "last_tracking_id": self.last_tracking_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SubscriptionPlan":
        return cls(
            subscription_id=data["subscription_id"],
            label=data["label"],
            payer_id=data["payer_id"],
            source_account_id=data["source_account_id"],
            merchant_id=data["merchant_id"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            next_billing_date=data["next_billing_date"],
            autopay=bool(data.get("autopay", True)),
            active=bool(data.get("active", True)),
            last_tracking_id=data.get("last_tracking_id"),
        )


@dataclass
class ScheduledPayment:
    schedule_id: str
    label: str
    payer_id: str
    source_account_id: str
    merchant_id: str
    amount: Decimal
    currency: str
    scheduled_date: str
    status: str = "scheduled"  # scheduled, executed, failed
    tracking_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schedule_id": self.schedule_id,
            "label": self.label,
            "payer_id": self.payer_id,
            "source_account_id": self.source_account_id,
            "merchant_id": self.merchant_id,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "scheduled_date": self.scheduled_date,
            "status": self.status,
            "tracking_id": self.tracking_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScheduledPayment":
        return cls(
            schedule_id=data["schedule_id"],
            label=data["label"],
            payer_id=data["payer_id"],
            source_account_id=data["source_account_id"],
            merchant_id=data["merchant_id"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            scheduled_date=data["scheduled_date"],
            status=data.get("status", "scheduled"),
            tracking_id=data.get("tracking_id"),
        )


class DigitalServicesManager:
    """Orchestrates bills, payroll, rent/loan installments, subscriptions, tourism, and autopay."""

    def __init__(
        self,
        network: PaymentNetwork,
        banking: BankingCreditAdapter,
        utilities: UtilityServiceAdapter,
        payroll: PayrollAdapter,
        tourism: TourismAdapter,
    ) -> None:
        self.network = network
        self.banking = banking
        self.utilities = utilities
        self.payroll = payroll
        self.tourism = tourism
        self.bills: Dict[str, UtilityBill] = {}
        self.subscriptions: Dict[str, SubscriptionPlan] = {}
        self.scheduled_payments: Dict[str, ScheduledPayment] = {}
        self.alerts: List[AriaAlert] = []

    def add_bill(self, bill: UtilityBill) -> None:
        self.bills[bill.bill_id] = bill

    def add_subscription(self, sub: SubscriptionPlan) -> None:
        self.subscriptions[sub.subscription_id] = sub

    def add_scheduled_payment(self, sp: ScheduledPayment) -> None:
        self.scheduled_payments[sp.schedule_id] = sp

    def emit_due_date_alerts(self, as_of_date: str, lang: str = "en") -> List[AriaAlert]:
        created: List[AriaAlert] = []
        for bill in self.bills.values():
            if bill.status == "unpaid" and bill.due_date <= as_of_date:
                alert = make_alert(
                    "alert_bill_due",
                    lang=lang,
                    priority=AlertPriority.ASSERTIVE,
                    category="due_date",
                    due_date=bill.due_date,
                    label=bill.label,
                    amount=decimal_str(bill.amount),
                    currency=bill.currency,
                )
                self.alerts.append(alert)
                created.append(alert)
        return created

    def pay_bill(self, bill_id: str, *, lang: str = "en", idempotency_key: Optional[str] = None) -> PaymentTransaction:
        bill = self.bills.get(bill_id)
        if bill is None:
            raise ValidationError(f"Unknown bill: {bill_id}")
        key = idempotency_key or f"BILL-{bill_id}"
        tx = self.network.process_payment(
            idempotency_key=key,
            payer_id=bill.payer_id,
            source_account_id=bill.source_account_id,
            merchant_id=bill.merchant_id,
            amount=bill.amount,
            currency=bill.currency,
            channel=PaymentChannel.RECURRING if bill.autopay else PaymentChannel.ONLINE,
            instrument=InstrumentType.BANK_ACCOUNT,
            metadata={"bill_id": bill_id, "category": bill.category.value},
        )
        if tx.status.value == "succeeded":
            bill.status = "paid"
            bill.paid_tracking_id = tx.tracking_id
            self.utilities.notify_paid(bill.bill_id, tx.tracking_id, bill.amount, bill.currency)
            self.alerts.append(
                make_alert(
                    "alert_bill_paid",
                    lang=lang,
                    priority=AlertPriority.POLITE,
                    category="bill_paid",
                    label=bill.label,
                    amount=decimal_str(bill.amount),
                    currency=bill.currency,
                    tracking_id=tx.tracking_id,
                )
            )
        else:
            self.alerts.append(
                make_alert(
                    "alert_payment_failed",
                    lang=lang,
                    priority=AlertPriority.ASSERTIVE,
                    category="bill_failed",
                    amount=decimal_str(bill.amount),
                    currency=bill.currency,
                    merchant=bill.label,
                    reason=tx.failure_reason,
                )
            )
        return tx

    def pay_payroll(
        self,
        *,
        payroll_id: str,
        employer_account_id: str,
        employee_id: str,
        employee_account_id: str,
        amount: Decimal,
        currency: str = "PRD",
        lang: str = "en",
    ) -> Dict[str, Any]:
        amt = quantize_money(amount, allow_zero=False)
        cur = currency.upper()
        with self.network.concurrency.global_lock:
            self.banking.transfer(employer_account_id, employee_account_id, amt)
            tid = generate_id("PAY")
            self.payroll.record_payout(payroll_id, employee_id, tid, amt, cur)
            alert = make_alert(
                "alert_payroll",
                lang=lang,
                priority=AlertPriority.POLITE,
                category="payroll",
                amount=decimal_str(amt),
                currency=cur,
                destination=employee_account_id,
            )
            self.alerts.append(alert)
            return {"payroll_id": payroll_id, "tracking_id": tid, "amount": decimal_str(amt), "currency": cur, "alert": alert}

    def pay_rent(
        self,
        *,
        tenant_id: str,
        tenant_account_id: str,
        landlord_merchant_id: str,
        amount: Decimal,
        currency: str = "PRD",
        idempotency_key: Optional[str] = None,
    ) -> PaymentTransaction:
        return self.network.process_payment(
            idempotency_key=idempotency_key or generate_id("RENT"),
            payer_id=tenant_id,
            source_account_id=tenant_account_id,
            merchant_id=landlord_merchant_id,
            amount=quantize_money(amount, allow_zero=False),
            currency=currency,
            channel=PaymentChannel.RECURRING,
            instrument=InstrumentType.BANK_ACCOUNT,
            metadata={"service_type": BillCategory.RENT.value},
        )

    def pay_loan_installment(
        self,
        *,
        loan_id: str,
        borrower_id: str,
        borrower_account_id: str,
        lender_merchant_id: str,
        amount: Optional[Decimal] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        loan = self.banking.get_loan(loan_id)
        pay_amt = quantize_money(amount if amount is not None else loan["installment_amount"], allow_zero=False)
        tx = self.network.process_payment(
            idempotency_key=idempotency_key or generate_id("LOAN"),
            payer_id=borrower_id,
            source_account_id=borrower_account_id,
            merchant_id=lender_merchant_id,
            amount=pay_amt,
            currency=loan["currency"],
            channel=PaymentChannel.RECURRING,
            instrument=InstrumentType.BANK_ACCOUNT,
            fee_waived=True,
            metadata={"loan_id": loan_id, "service_type": BillCategory.LOAN_INSTALLMENT.value},
        )
        remaining = loan["principal_remaining"]
        if tx.status.value == "succeeded":
            remaining = self.banking.apply_loan_payment(loan_id, pay_amt)
        return {"transaction": tx, "principal_remaining": decimal_str(remaining)}

    def charge_subscription(
        self,
        subscription_id: str,
        *,
        cycle_tag: str = "cycle-1",
        lang: str = "en",
    ) -> PaymentTransaction:
        sub = self.subscriptions.get(subscription_id)
        if sub is None or not sub.active:
            raise ValidationError(f"Unknown or inactive subscription: {subscription_id}")
        tx = self.network.process_payment(
            idempotency_key=f"SUB-{subscription_id}-{cycle_tag}",
            payer_id=sub.payer_id,
            source_account_id=sub.source_account_id,
            merchant_id=sub.merchant_id,
            amount=sub.amount,
            currency=sub.currency,
            channel=PaymentChannel.RECURRING,
            instrument=InstrumentType.BANK_ACCOUNT,
            metadata={"subscription_id": subscription_id, "cycle_tag": cycle_tag},
        )
        if tx.status.value == "succeeded":
            sub.last_tracking_id = tx.tracking_id
            self.alerts.append(
                make_alert(
                    "alert_payment_success",
                    lang=lang,
                    priority=AlertPriority.POLITE,
                    category="subscription",
                    amount=decimal_str(sub.amount),
                    currency=sub.currency,
                    merchant=sub.label,
                    tracking_id=tx.tracking_id,
                )
            )
        return tx

    def pay_tourism_booking(
        self,
        *,
        booking_ref: str,
        traveler_id: str,
        source_account_id: str,
        merchant_id: str,
        amount: Decimal,
        currency: str = "PRD",
        idempotency_key: Optional[str] = None,
    ) -> PaymentTransaction:
        amt = quantize_money(amount, allow_zero=False)
        tx = self.network.process_payment(
            idempotency_key=idempotency_key or f"TOUR-{booking_ref}",
            payer_id=traveler_id,
            source_account_id=source_account_id,
            merchant_id=merchant_id,
            amount=amt,
            currency=currency,
            channel=PaymentChannel.ONLINE,
            instrument=InstrumentType.CARD,
            metadata={"booking_ref": booking_ref, "service_type": BillCategory.TOURISM.value},
        )
        if tx.status.value == "succeeded":
            self.tourism.confirm_booking(booking_ref, traveler_id, tx.tracking_id, amt, currency)
        return tx

    def run_due_autopay(self, as_of_date: str, lang: str = "en") -> Dict[str, List[str]]:
        """Execute all unpaid autopay bills, active autopay subscriptions, and scheduled payments due."""
        paid_bills: List[str] = []
        charged_subs: List[str] = []
        executed_schedules: List[str] = []
        failed_ids: List[str] = []

        for bill in self.bills.values():
            if bill.status == "unpaid" and bill.autopay and bill.due_date <= as_of_date:
                tx = self.pay_bill(bill.bill_id, lang=lang, idempotency_key=f"AUTO-BILL-{bill.bill_id}")
                (paid_bills if tx.status.value == "succeeded" else failed_ids).append(bill.bill_id)

        for sub in self.subscriptions.values():
            if sub.active and sub.autopay and sub.next_billing_date <= as_of_date:
                tx = self.charge_subscription(sub.subscription_id, cycle_tag=as_of_date, lang=lang)
                (charged_subs if tx.status.value == "succeeded" else failed_ids).append(sub.subscription_id)

        for sp in self.scheduled_payments.values():
            if sp.status == "scheduled" and sp.scheduled_date <= as_of_date:
                tx = self.network.process_payment(
                    idempotency_key=f"SCHED-{sp.schedule_id}",
                    payer_id=sp.payer_id,
                    source_account_id=sp.source_account_id,
                    merchant_id=sp.merchant_id,
                    amount=sp.amount,
                    currency=sp.currency,
                    channel=PaymentChannel.RECURRING,
                    instrument=InstrumentType.BANK_ACCOUNT,
                    metadata={"schedule_id": sp.schedule_id},
                )
                if tx.status.value == "succeeded":
                    sp.status = "executed"
                    sp.tracking_id = tx.tracking_id
                    executed_schedules.append(sp.schedule_id)
                else:
                    sp.status = "failed"
                    failed_ids.append(sp.schedule_id)

        return {
            "paid_bills": paid_bills,
            "charged_subscriptions": charged_subs,
            "executed_schedules": executed_schedules,
            "failed": failed_ids,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bills": {k: v.to_dict() for k, v in self.bills.items()},
            "subscriptions": {k: v.to_dict() for k, v in self.subscriptions.items()},
            "scheduled_payments": {k: v.to_dict() for k, v in self.scheduled_payments.items()},
            "alerts": [a.to_dict() for a in self.alerts],
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        network: PaymentNetwork,
        banking: BankingCreditAdapter,
        utilities: UtilityServiceAdapter,
        payroll: PayrollAdapter,
        tourism: TourismAdapter,
    ) -> "DigitalServicesManager":
        mgr = cls(network=network, banking=banking, utilities=utilities, payroll=payroll, tourism=tourism)
        mgr.bills = {k: UtilityBill.from_dict(v) for k, v in data.get("bills", {}).items()}
        mgr.subscriptions = {k: SubscriptionPlan.from_dict(v) for k, v in data.get("subscriptions", {}).items()}
        mgr.scheduled_payments = {k: ScheduledPayment.from_dict(v) for k, v in data.get("scheduled_payments", {}).items()}
        mgr.alerts = [AriaAlert.from_dict(a) for a in data.get("alerts", [])]
        return mgr
