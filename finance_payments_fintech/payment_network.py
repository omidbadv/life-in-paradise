"""Section 1: National & Inter-Bank Payment Network.

Links banks, merchants, and PSPs with strict Decimal fee/revenue splits,
full transaction lifecycle, unique tracking IDs, fictional limits,
idempotency guarantees, and thread-safe concurrency locking.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .adapters import BankingCreditAdapter, CentralBankAdapter
from .i18n import format_receipt_text
from .models import (
    AuditEvent,
    FraudFlag,
    IdempotencyConflictError,
    IdempotencyRecord,
    InsufficientFundsError,
    InstrumentType,
    LimitExceededError,
    NetworkOutageError,
    PaymentChannel,
    TransactionStatus,
    ValidationError,
    decimal_str,
    generate_id,
    payload_fingerprint,
    quantize_money,
    today_iso,
    utc_now_iso,
)
from .security import (
    ConcurrencyGuard,
    DisputeCase,
    NetworkFaultController,
    ReconciliationReport,
    RiskEngine,
)


@dataclass
class BankNode:
    bank_id: str
    name: str
    settlement_account_id: str
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bank_id": self.bank_id,
            "name": self.name,
            "settlement_account_id": self.settlement_account_id,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BankNode":
        return cls(
            bank_id=data["bank_id"],
            name=data["name"],
            settlement_account_id=data["settlement_account_id"],
            active=bool(data.get("active", True)),
        )


@dataclass
class PSPNode:
    psp_id: str
    name: str
    fee_account_id: str
    fee_rate: Decimal = Decimal("0.0050")  # 0.50%
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "psp_id": self.psp_id,
            "name": self.name,
            "fee_account_id": self.fee_account_id,
            "fee_rate": str(self.fee_rate),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PSPNode":
        return cls(
            psp_id=data["psp_id"],
            name=data["name"],
            fee_account_id=data["fee_account_id"],
            fee_rate=Decimal(str(data.get("fee_rate", "0.0050"))),
            active=bool(data.get("active", True)),
        )


@dataclass
class MerchantNode:
    merchant_id: str
    name: str
    account_id: str
    bank_id: str
    psp_id: str
    category: str = "retail"
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "merchant_id": self.merchant_id,
            "name": self.name,
            "account_id": self.account_id,
            "bank_id": self.bank_id,
            "psp_id": self.psp_id,
            "category": self.category,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MerchantNode":
        return cls(
            merchant_id=data["merchant_id"],
            name=data["name"],
            account_id=data["account_id"],
            bank_id=data["bank_id"],
            psp_id=data["psp_id"],
            category=data.get("category", "retail"),
            active=bool(data.get("active", True)),
        )


@dataclass
class FeeSplit:
    total_fee: Decimal
    network_fee: Decimal
    psp_fee: Decimal
    interchange_fee: Decimal
    merchant_net: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_fee": decimal_str(self.total_fee),
            "network_fee": decimal_str(self.network_fee),
            "psp_fee": decimal_str(self.psp_fee),
            "interchange_fee": decimal_str(self.interchange_fee),
            "merchant_net": decimal_str(self.merchant_net),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeeSplit":
        return cls(
            total_fee=quantize_money(data["total_fee"]),
            network_fee=quantize_money(data["network_fee"]),
            psp_fee=quantize_money(data["psp_fee"]),
            interchange_fee=quantize_money(data["interchange_fee"]),
            merchant_net=quantize_money(data["merchant_net"]),
        )


@dataclass
class PaymentTransaction:
    tracking_id: str
    idempotency_key: str
    payer_id: str
    source_account_id: str
    destination_account_id: str
    merchant_id: str
    merchant_name: str
    bank_id: str
    psp_id: str
    channel: PaymentChannel
    instrument: InstrumentType
    amount: Decimal
    currency: str
    fee_split: FeeSplit
    status: TransactionStatus
    timestamp: str
    date_iso: str
    failure_reason: str = ""
    fraud_flags: List[str] = field(default_factory=list)
    reversed_tracking_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tracking_id": self.tracking_id,
            "idempotency_key": self.idempotency_key,
            "payer_id": self.payer_id,
            "source_account_id": self.source_account_id,
            "destination_account_id": self.destination_account_id,
            "merchant_id": self.merchant_id,
            "merchant_name": self.merchant_name,
            "bank_id": self.bank_id,
            "psp_id": self.psp_id,
            "channel": self.channel.value,
            "instrument": self.instrument.value,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "fee_split": self.fee_split.to_dict(),
            "status": self.status.value,
            "timestamp": self.timestamp,
            "date_iso": self.date_iso,
            "failure_reason": self.failure_reason,
            "fraud_flags": list(self.fraud_flags),
            "reversed_tracking_id": self.reversed_tracking_id,
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PaymentTransaction":
        return cls(
            tracking_id=data["tracking_id"],
            idempotency_key=data["idempotency_key"],
            payer_id=data["payer_id"],
            source_account_id=data["source_account_id"],
            destination_account_id=data["destination_account_id"],
            merchant_id=data["merchant_id"],
            merchant_name=data["merchant_name"],
            bank_id=data["bank_id"],
            psp_id=data["psp_id"],
            channel=PaymentChannel(data["channel"]),
            instrument=InstrumentType(data["instrument"]),
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            fee_split=FeeSplit.from_dict(data["fee_split"]),
            status=TransactionStatus(data["status"]),
            timestamp=data["timestamp"],
            date_iso=data["date_iso"],
            failure_reason=data.get("failure_reason", ""),
            fraud_flags=list(data.get("fraud_flags", [])),
            reversed_tracking_id=data.get("reversed_tracking_id"),
            metadata=copy.deepcopy(data.get("metadata", {})),
        )

    def format_receipt(self, lang: str = "en") -> str:
        return format_receipt_text(
            tracking_id=self.tracking_id,
            status=self.status.value,
            payment_type=self.channel.value,
            amount=self.amount,
            fee=self.fee_split.total_fee,
            currency=self.currency,
            merchant=self.merchant_name,
            destination=self.destination_account_id,
            timestamp=self.timestamp,
            lang=lang,
        )


class PaymentNetwork:
    """National & inter-bank fictional payment switch with strict idempotency."""

    def __init__(
        self,
        banking: BankingCreditAdapter,
        central_bank: CentralBankAdapter,
        fault_controller: NetworkFaultController,
        risk_engine: RiskEngine,
        concurrency: ConcurrencyGuard,
        *,
        network_fee_account_id: str = "ACCT-NET-FEE",
        network_fee_rate: Decimal = Decimal("0.0020"),  # 0.20%
        interchange_rate: Decimal = Decimal("0.0030"),  # 0.30%
        min_tx_amount: Decimal = Decimal("0.10"),
        max_tx_amount: Decimal = Decimal("25000.00"),
        daily_limit_per_payer: Decimal = Decimal("50000.00"),
    ) -> None:
        self.banking = banking
        self.central_bank = central_bank
        self.fault_controller = fault_controller
        self.risk_engine = risk_engine
        self.concurrency = concurrency

        self.network_fee_account_id = network_fee_account_id
        self.network_fee_rate = Decimal(str(network_fee_rate))
        self.interchange_rate = Decimal(str(interchange_rate))
        self.min_tx_amount = quantize_money(min_tx_amount)
        self.max_tx_amount = quantize_money(max_tx_amount)
        self.daily_limit_per_payer = quantize_money(daily_limit_per_payer)

        self.banks: Dict[str, BankNode] = {}
        self.psps: Dict[str, PSPNode] = {}
        self.merchants: Dict[str, MerchantNode] = {}
        self.transactions: Dict[str, PaymentTransaction] = {}
        self.idempotency_records: Dict[str, IdempotencyRecord] = {}
        self.disputes: Dict[str, DisputeCase] = {}
        self.audit_log: List[AuditEvent] = []
        self._daily_totals: Dict[Tuple[str, str], Decimal] = {}

    def register_bank(self, bank: BankNode) -> None:
        self.banks[bank.bank_id] = bank

    def register_psp(self, psp: PSPNode) -> None:
        self.psps[psp.psp_id] = psp

    def register_merchant(self, merchant: MerchantNode) -> None:
        self.merchants[merchant.merchant_id] = merchant

    def calculate_fee_split(self, amount: Decimal, psp_id: str, *, fee_waived: bool = False) -> FeeSplit:
        amt = quantize_money(amount, allow_zero=False)
        if fee_waived:
            return FeeSplit(
                total_fee=Decimal("0.00"),
                network_fee=Decimal("0.00"),
                psp_fee=Decimal("0.00"),
                interchange_fee=Decimal("0.00"),
                merchant_net=amt,
            )
        psp = self.psps.get(psp_id)
        psp_rate = psp.fee_rate if psp else Decimal("0.0050")
        net_fee = quantize_money(amt * self.network_fee_rate)
        psp_fee = quantize_money(amt * psp_rate)
        interchange = quantize_money(amt * self.interchange_rate)
        total_fee = quantize_money(net_fee + psp_fee + interchange)
        return FeeSplit(
            total_fee=total_fee,
            network_fee=net_fee,
            psp_fee=psp_fee,
            interchange_fee=interchange,
            merchant_net=amt,
        )

    def _record_audit(
        self,
        category: str,
        actor_id: str,
        target_id: str,
        amount: Decimal,
        currency: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.audit_log.append(
            AuditEvent(
                event_id=generate_id("AUD"),
                timestamp=utc_now_iso(),
                category=category,
                actor_id=actor_id,
                target_id=target_id,
                amount=quantize_money(amount),
                currency=currency.upper(),
                description=description,
                metadata=metadata or {},
            )
        )

    def process_payment(
        self,
        *,
        idempotency_key: str,
        payer_id: str,
        source_account_id: str,
        merchant_id: str,
        amount: Decimal,
        currency: str = "PRD",
        channel: PaymentChannel = PaymentChannel.IN_PERSON,
        instrument: InstrumentType = InstrumentType.CARD,
        fee_waived: bool = False,
        queue_on_outage: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PaymentTransaction:
        """Process a payment transaction atomically with at-most-once idempotency guarantee."""
        if not idempotency_key or not idempotency_key.strip():
            raise ValidationError("idempotency_key is required for every payment.")
        amt = quantize_money(amount, allow_zero=False)
        cur = currency.upper()
        fp = payload_fingerprint(
            {
                "payer_id": payer_id,
                "source_account_id": source_account_id,
                "merchant_id": merchant_id,
                "amount": decimal_str(amt),
                "currency": cur,
                "channel": channel.value,
                "instrument": instrument.value,
                "fee_waived": fee_waived,
            }
        )

        # Acquire global lock so parallel duplicate requests & double-spends serialize cleanly.
        with self.concurrency.global_lock:
            existing = self.idempotency_records.get(idempotency_key)
            if existing is not None:
                if existing.fingerprint != fp:
                    raise IdempotencyConflictError(
                        f"Idempotency key '{idempotency_key}' was already used with a different payload."
                    )
                original = self.transactions[existing.tracking_id]
                self.risk_engine.evaluate(
                    subject_id=payer_id,
                    tracking_id=original.tracking_id,
                    amount=amt,
                    currency=cur,
                    is_duplicate_retry=True,
                )
                return original

            merchant = self.merchants.get(merchant_id)
            if merchant is None or not merchant.active:
                raise ValidationError(f"Unknown or inactive merchant: {merchant_id}")
            bank = self.banks.get(merchant.bank_id)
            if bank is None or not bank.active:
                raise ValidationError(f"Unknown or inactive bank: {merchant.bank_id}")
            psp = self.psps.get(merchant.psp_id)
            if psp is None or not psp.active:
                raise ValidationError(f"Unknown or inactive PSP: {merchant.psp_id}")

            # Validate amount limits (fictional)
            if amt < self.min_tx_amount or amt > self.max_tx_amount:
                raise LimitExceededError(
                    f"Amount {decimal_str(amt)} outside fictional limits "
                    f"[{decimal_str(self.min_tx_amount)}, {decimal_str(self.max_tx_amount)}]."
                )

            day = today_iso()
            daily_key = (payer_id, day)
            spent_today = self._daily_totals.get(daily_key, Decimal("0.00"))
            if spent_today + amt > self.daily_limit_per_payer:
                raise LimitExceededError(
                    f"Daily fictional limit {decimal_str(self.daily_limit_per_payer)} exceeded for {payer_id}."
                )

            fee_split = self.calculate_fee_split(amt, merchant.psp_id, fee_waived=fee_waived)
            tracking_id = generate_id("TXN")
            now_iso = utc_now_iso()

            # Check simulated network outage
            if self.fault_controller.outage_active:
                tx = PaymentTransaction(
                    tracking_id=tracking_id,
                    idempotency_key=idempotency_key,
                    payer_id=payer_id,
                    source_account_id=source_account_id,
                    destination_account_id=merchant.account_id,
                    merchant_id=merchant.merchant_id,
                    merchant_name=merchant.name,
                    bank_id=merchant.bank_id,
                    psp_id=merchant.psp_id,
                    channel=channel,
                    instrument=instrument,
                    amount=amt,
                    currency=cur,
                    fee_split=fee_split,
                    status=TransactionStatus.PENDING if queue_on_outage else TransactionStatus.FAILED,
                    timestamp=now_iso,
                    date_iso=day,
                    failure_reason="" if queue_on_outage else self.fault_controller.outage_reason,
                    metadata=copy.deepcopy(metadata or {}),
                )
                self.transactions[tracking_id] = tx
                self.idempotency_records[idempotency_key] = IdempotencyRecord(
                    idempotency_key=idempotency_key,
                    fingerprint=fp,
                    tracking_id=tracking_id,
                    status=tx.status.value,
                    created_at=now_iso,
                )
                if queue_on_outage:
                    self.fault_controller.queue_pending({"tracking_id": tracking_id})
                    self._record_audit(
                        "outage_queued",
                        payer_id,
                        tracking_id,
                        amt,
                        cur,
                        "Transaction queued during simulated network outage.",
                    )
                    return tx
                self._record_audit(
                    "payment_failed",
                    payer_id,
                    tracking_id,
                    amt,
                    cur,
                    f"Outage failure: {self.fault_controller.outage_reason}",
                )
                return tx

            flags = self.risk_engine.evaluate(
                subject_id=payer_id,
                tracking_id=tracking_id,
                amount=amt,
                currency=cur,
                is_duplicate_retry=False,
            )

            tx = PaymentTransaction(
                tracking_id=tracking_id,
                idempotency_key=idempotency_key,
                payer_id=payer_id,
                source_account_id=source_account_id,
                destination_account_id=merchant.account_id,
                merchant_id=merchant.merchant_id,
                merchant_name=merchant.name,
                bank_id=merchant.bank_id,
                psp_id=merchant.psp_id,
                channel=channel,
                instrument=instrument,
                amount=amt,
                currency=cur,
                fee_split=fee_split,
                status=TransactionStatus.PENDING,
                timestamp=now_iso,
                date_iso=day,
                fraud_flags=[f.value for f in flags],
                metadata=copy.deepcopy(metadata or {}),
            )

            self._settle_transaction(tx, merchant, bank, psp)
            self.transactions[tracking_id] = tx
            self.idempotency_records[idempotency_key] = IdempotencyRecord(
                idempotency_key=idempotency_key,
                fingerprint=fp,
                tracking_id=tracking_id,
                status=tx.status.value,
                created_at=now_iso,
            )
            return tx

    def _settle_transaction(
        self,
        tx: PaymentTransaction,
        merchant: MerchantNode,
        bank: BankNode,
        psp: PSPNode,
    ) -> None:
        """Atomically debit payer and credit merchant/fee accounts (or mark failed with zero loss)."""
        total_debit = quantize_money(tx.amount + tx.fee_split.total_fee)
        try:
            self.banking.debit(tx.source_account_id, total_debit)
        except InsufficientFundsError as exc:
            tx.status = TransactionStatus.FAILED
            tx.failure_reason = str(exc)
            self._record_audit(
                "payment_failed",
                tx.payer_id,
                tx.tracking_id,
                tx.amount,
                tx.currency,
                f"Failed before debit settled: {exc}",
            )
            return

        # Credit merchant net, network fee, PSP fee, and bank interchange.
        self.banking.credit(merchant.account_id, tx.fee_split.merchant_net)
        if tx.fee_split.network_fee > Decimal("0.00") and self.banking.has_account(self.network_fee_account_id):
            self.banking.credit(self.network_fee_account_id, tx.fee_split.network_fee)
        elif tx.fee_split.network_fee > Decimal("0.00"):
            self.banking.credit(bank.settlement_account_id, tx.fee_split.network_fee)

        if tx.fee_split.psp_fee > Decimal("0.00"):
            self.banking.credit(psp.fee_account_id, tx.fee_split.psp_fee)
        if tx.fee_split.interchange_fee > Decimal("0.00"):
            self.banking.credit(bank.settlement_account_id, tx.fee_split.interchange_fee)

        tx.status = TransactionStatus.SUCCEEDED
        daily_key = (tx.payer_id, tx.date_iso)
        self._daily_totals[daily_key] = quantize_money(
            self._daily_totals.get(daily_key, Decimal("0.00")) + tx.amount
        )
        self._record_audit(
            "payment_succeeded",
            tx.payer_id,
            tx.tracking_id,
            tx.amount,
            tx.currency,
            f"Settled to {merchant.name} ({merchant.account_id})",
            {"fee": decimal_str(tx.fee_split.total_fee)},
        )

    def cancel_pending(self, tracking_id: str, actor_id: str = "system") -> PaymentTransaction:
        with self.concurrency.global_lock:
            tx = self.transactions.get(tracking_id)
            if tx is None:
                raise ValidationError(f"Unknown transaction: {tracking_id}")
            if tx.status != TransactionStatus.PENDING:
                raise ValidationError(f"Only pending transactions can be cancelled; got {tx.status.value}.")
            tx.status = TransactionStatus.CANCELLED
            tx.failure_reason = f"Cancelled by {actor_id}"
            self.idempotency_records[tx.idempotency_key].status = tx.status.value
            self._record_audit("payment_cancelled", actor_id, tracking_id, tx.amount, tx.currency, "Cancelled pending tx.")
            return tx

    def reverse_transaction(self, tracking_id: str, reason: str = "Requested reversal") -> PaymentTransaction:
        """Reverse a succeeded transaction atomically and refund total debit (amount + fees)."""
        with self.concurrency.global_lock:
            tx = self.transactions.get(tracking_id)
            if tx is None:
                raise ValidationError(f"Unknown transaction: {tracking_id}")
            if tx.status == TransactionStatus.REVERSED:
                return tx  # Idempotent reversal
            if tx.status != TransactionStatus.SUCCEEDED:
                raise ValidationError(f"Cannot reverse transaction in status '{tx.status.value}'.")

            merchant = self.merchants[tx.merchant_id]
            bank = self.banks[tx.bank_id]
            psp = self.psps[tx.psp_id]

            # Pull funds back from merchant and fee recipients.
            self.banking.debit(merchant.account_id, tx.fee_split.merchant_net)
            if tx.fee_split.network_fee > Decimal("0.00"):
                acct = self.network_fee_account_id if self.banking.has_account(self.network_fee_account_id) else bank.settlement_account_id
                self.banking.debit(acct, tx.fee_split.network_fee)
            if tx.fee_split.psp_fee > Decimal("0.00"):
                self.banking.debit(psp.fee_account_id, tx.fee_split.psp_fee)
            if tx.fee_split.interchange_fee > Decimal("0.00"):
                self.banking.debit(bank.settlement_account_id, tx.fee_split.interchange_fee)

            total_refund = quantize_money(tx.amount + tx.fee_split.total_fee)
            self.banking.credit(tx.source_account_id, total_refund)
            tx.status = TransactionStatus.REVERSED
            tx.failure_reason = reason
            self.idempotency_records[tx.idempotency_key].status = tx.status.value

            reversal_id = generate_id("REV")
            tx.reversed_tracking_id = reversal_id
            self._record_audit(
                "payment_reversed",
                tx.merchant_id,
                tracking_id,
                total_refund,
                tx.currency,
                f"Reversed ({reversal_id}): {reason}",
            )
            return tx

    def open_dispute(self, tracking_id: str, opened_by: str, reason: str) -> DisputeCase:
        if tracking_id not in self.transactions:
            raise ValidationError(f"Unknown transaction: {tracking_id}")
        case = DisputeCase(
            dispute_id=generate_id("DSP"),
            tracking_id=tracking_id,
            opened_by=opened_by,
            reason=reason,
        )
        self.disputes[case.dispute_id] = case
        return case

    def resolve_dispute(self, dispute_id: str, approve_refund: bool, note: str = "") -> DisputeCase:
        with self.concurrency.global_lock:
            case = self.disputes.get(dispute_id)
            if case is None:
                raise ValidationError(f"Unknown dispute: {dispute_id}")
            if case.status != "open":
                return case
            if approve_refund:
                self.reverse_transaction(case.tracking_id, reason=f"Dispute {dispute_id}: {note or case.reason}")
                case.status = "resolved_refunded"
            else:
                case.status = "rejected"
            case.resolution_note = note
            return case

    def recover_and_reconcile(self) -> ReconciliationReport:
        """End simulated outage and reconcile queued pending transactions at most once."""
        with self.concurrency.global_lock:
            self.fault_controller.end_outage()
            pending_items = self.fault_controller.drain_pending()
            recovered = 0
            failed = 0
            skipped = 0
            details: List[str] = []
            for item in pending_items:
                tid = item["tracking_id"]
                tx = self.transactions.get(tid)
                if tx is None:
                    skipped += 1
                    details.append(f"SKIP missing {tid}")
                    continue
                if tx.status != TransactionStatus.PENDING:
                    skipped += 1
                    details.append(f"SKIP already {tx.status.value} {tid}")
                    continue
                merchant = self.merchants[tx.merchant_id]
                bank = self.banks[tx.bank_id]
                psp = self.psps[tx.psp_id]
                self._settle_transaction(tx, merchant, bank, psp)
                self.idempotency_records[tx.idempotency_key].status = tx.status.value
                if tx.status == TransactionStatus.SUCCEEDED:
                    recovered += 1
                    details.append(f"RECOVERED {tid}")
                else:
                    failed += 1
                    details.append(f"FAILED {tid}: {tx.failure_reason}")
            report = ReconciliationReport(
                report_id=generate_id("REC"),
                recovered_count=recovered,
                failed_count=failed,
                skipped_already_applied=skipped,
                details=details,
            )
            self.fault_controller.reports.append(report)
            return report

    def search_transactions(
        self,
        *,
        date_iso: Optional[str] = None,
        min_amount: Optional[Decimal] = None,
        max_amount: Optional[Decimal] = None,
        payment_type: Optional[str] = None,
        payer_id: Optional[str] = None,
    ) -> List[PaymentTransaction]:
        min_d = quantize_money(min_amount) if min_amount is not None else None
        max_d = quantize_money(max_amount) if max_amount is not None else None
        p_type = payment_type.strip().lower() if payment_type else None
        results: List[PaymentTransaction] = []
        for tx in self.transactions.values():
            if date_iso and tx.date_iso != date_iso:
                continue
            if min_d is not None and tx.amount < min_d:
                continue
            if max_d is not None and tx.amount > max_d:
                continue
            if p_type and tx.channel.value.lower() != p_type:
                continue
            if payer_id and tx.payer_id != payer_id:
                continue
            results.append(tx)
        return sorted(results, key=lambda item: item.timestamp)

    def to_dict(self) -> Dict[str, Any]:
        with self.concurrency.global_lock:
            return {
                "network_fee_account_id": self.network_fee_account_id,
                "network_fee_rate": str(self.network_fee_rate),
                "interchange_rate": str(self.interchange_rate),
                "min_tx_amount": decimal_str(self.min_tx_amount),
                "max_tx_amount": decimal_str(self.max_tx_amount),
                "daily_limit_per_payer": decimal_str(self.daily_limit_per_payer),
                "banks": {k: v.to_dict() for k, v in self.banks.items()},
                "psps": {k: v.to_dict() for k, v in self.psps.items()},
                "merchants": {k: v.to_dict() for k, v in self.merchants.items()},
                "transactions": {k: v.to_dict() for k, v in self.transactions.items()},
                "idempotency_records": {k: v.to_dict() for k, v in self.idempotency_records.items()},
                "disputes": {k: v.to_dict() for k, v in self.disputes.items()},
                "audit_log": [a.to_dict() for a in self.audit_log],
                "daily_totals": {f"{p}|{d}": decimal_str(v) for (p, d), v in self._daily_totals.items()},
            }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        banking: BankingCreditAdapter,
        central_bank: CentralBankAdapter,
        fault_controller: NetworkFaultController,
        risk_engine: RiskEngine,
        concurrency: ConcurrencyGuard,
    ) -> "PaymentNetwork":
        net = cls(
            banking=banking,
            central_bank=central_bank,
            fault_controller=fault_controller,
            risk_engine=risk_engine,
            concurrency=concurrency,
            network_fee_account_id=data.get("network_fee_account_id", "ACCT-NET-FEE"),
            network_fee_rate=Decimal(str(data.get("network_fee_rate", "0.0020"))),
            interchange_rate=Decimal(str(data.get("interchange_rate", "0.0030"))),
            min_tx_amount=quantize_money(data.get("min_tx_amount", "0.10")),
            max_tx_amount=quantize_money(data.get("max_tx_amount", "25000.00")),
            daily_limit_per_payer=quantize_money(data.get("daily_limit_per_payer", "50000.00")),
        )
        net.banks = {k: BankNode.from_dict(v) for k, v in data.get("banks", {}).items()}
        net.psps = {k: PSPNode.from_dict(v) for k, v in data.get("psps", {}).items()}
        net.merchants = {k: MerchantNode.from_dict(v) for k, v in data.get("merchants", {}).items()}
        net.transactions = {k: PaymentTransaction.from_dict(v) for k, v in data.get("transactions", {}).items()}
        net.idempotency_records = {
            k: IdempotencyRecord.from_dict(v) for k, v in data.get("idempotency_records", {}).items()
        }
        net.disputes = {k: DisputeCase.from_dict(v) for k, v in data.get("disputes", {}).items()}
        net.audit_log = [AuditEvent.from_dict(a) for a in data.get("audit_log", [])]
        for composite, val in data.get("daily_totals", {}).items():
            payer_id, day = composite.split("|", 1)
            net._daily_totals[(payer_id, day)] = quantize_money(val)
        return net
