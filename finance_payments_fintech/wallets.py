"""Section 3: Digital Wallet.

Supports personal & business wallets linked to character identity (is_blind=False default),
authorized top-ups, atomic P2P wallet transfers, merchant/service payments,
multi-currency balances via CentralBankAdapter FX conversion, limits, and refunds/adjustments
with immutable audit event logs.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .adapters import BankingCreditAdapter, CentralBankAdapter
from .models import (
    AuditEvent,
    CharacterRef,
    IdempotencyConflictError,
    IdempotencyRecord,
    InsufficientFundsError,
    InstrumentType,
    LimitExceededError,
    PaymentChannel,
    SecurityViolationError,
    ValidationError,
    WalletType,
    decimal_str,
    generate_id,
    payload_fingerprint,
    quantize_money,
    today_iso,
    utc_now_iso,
)
from .payment_network import PaymentNetwork, PaymentTransaction


@dataclass
class WalletEntry:
    entry_id: str
    wallet_id: str
    entry_type: str  # topup, p2p_out, p2p_in, merchant_payment, refund, adjustment, fx_exchange
    amount: Decimal
    currency: str
    counterparty_id: str
    tracking_id: str
    timestamp: str
    date_iso: str
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "wallet_id": self.wallet_id,
            "entry_type": self.entry_type,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "counterparty_id": self.counterparty_id,
            "tracking_id": self.tracking_id,
            "timestamp": self.timestamp,
            "date_iso": self.date_iso,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WalletEntry":
        return cls(
            entry_id=data["entry_id"],
            wallet_id=data["wallet_id"],
            entry_type=data["entry_type"],
            amount=quantize_money(data["amount"], allow_negative=True),
            currency=data["currency"],
            counterparty_id=data["counterparty_id"],
            tracking_id=data["tracking_id"],
            timestamp=data["timestamp"],
            date_iso=data["date_iso"],
            note=data.get("note", ""),
        )


@dataclass
class DigitalWallet:
    wallet_id: str
    owner: CharacterRef
    wallet_type: WalletType
    linked_bank_account_id: str
    balances: Dict[str, Decimal] = field(default_factory=dict)
    daily_limit: Decimal = Decimal("10000.00")
    per_tx_limit: Decimal = Decimal("5000.00")
    history: List[WalletEntry] = field(default_factory=list)
    active: bool = True

    def get_balance(self, currency: str = "PRD") -> Decimal:
        return quantize_money(self.balances.get(currency.upper(), Decimal("0.00")))

    def unsafe_direct_set_balance(self, currency: str, amount: Decimal) -> None:
        raise SecurityViolationError(
            f"Direct balance modification on wallet '{self.wallet_id}' is strictly forbidden."
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "wallet_id": self.wallet_id,
            "owner": self.owner.to_dict(),
            "wallet_type": self.wallet_type.value,
            "linked_bank_account_id": self.linked_bank_account_id,
            "balances": {k: decimal_str(v) for k, v in self.balances.items()},
            "daily_limit": decimal_str(self.daily_limit),
            "per_tx_limit": decimal_str(self.per_tx_limit),
            "history": [h.to_dict() for h in self.history],
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DigitalWallet":
        return cls(
            wallet_id=data["wallet_id"],
            owner=CharacterRef.from_dict(data["owner"]),
            wallet_type=WalletType(data["wallet_type"]),
            linked_bank_account_id=data["linked_bank_account_id"],
            balances={k.upper(): quantize_money(v) for k, v in data.get("balances", {}).items()},
            daily_limit=quantize_money(data.get("daily_limit", "10000.00")),
            per_tx_limit=quantize_money(data.get("per_tx_limit", "5000.00")),
            history=[WalletEntry.from_dict(h) for h in data.get("history", [])],
            active=bool(data.get("active", True)),
        )


class WalletManager:
    """Manages personal & business multi-currency digital wallets with strict audit logging."""

    def __init__(
        self,
        banking: BankingCreditAdapter,
        central_bank: CentralBankAdapter,
        network: PaymentNetwork,
    ) -> None:
        self.banking = banking
        self.central_bank = central_bank
        self.network = network
        self.wallets: Dict[str, DigitalWallet] = {}
        self.audit_log: List[AuditEvent] = []
        self._idempotency: Dict[str, IdempotencyRecord] = {}
        self._daily_spent: Dict[Tuple[str, str], Decimal] = {}

    def create_wallet(
        self,
        *,
        wallet_id: str,
        owner: CharacterRef,
        wallet_type: WalletType = WalletType.PERSONAL,
        linked_bank_account_id: str,
        default_currency: str = "PRD",
        daily_limit: Decimal = Decimal("10000.00"),
        per_tx_limit: Decimal = Decimal("5000.00"),
    ) -> DigitalWallet:
        with self.network.concurrency.global_lock:
            if wallet_id in self.wallets:
                raise ValidationError(f"Wallet already exists: {wallet_id}")
            wallet = DigitalWallet(
                wallet_id=wallet_id,
                owner=owner,
                wallet_type=wallet_type,
                linked_bank_account_id=linked_bank_account_id,
                balances={default_currency.upper(): Decimal("0.00")},
                daily_limit=quantize_money(daily_limit),
                per_tx_limit=quantize_money(per_tx_limit),
            )
            self.wallets[wallet_id] = wallet
            self._audit("wallet_created", owner.character_id, wallet_id, Decimal("0.00"), default_currency, "Created wallet.")
            return wallet

    def _audit(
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
                event_id=generate_id("WAUD"),
                timestamp=utc_now_iso(),
                category=category,
                actor_id=actor_id,
                target_id=target_id,
                amount=quantize_money(amount, allow_negative=True),
                currency=currency.upper(),
                description=description,
                metadata=metadata or {},
            )
        )

    def _append_entry(
        self,
        wallet: DigitalWallet,
        entry_type: str,
        amount: Decimal,
        currency: str,
        counterparty_id: str,
        tracking_id: str,
        note: str = "",
    ) -> WalletEntry:
        entry = WalletEntry(
            entry_id=generate_id("WENT"),
            wallet_id=wallet.wallet_id,
            entry_type=entry_type,
            amount=quantize_money(amount, allow_negative=True),
            currency=currency.upper(),
            counterparty_id=counterparty_id,
            tracking_id=tracking_id,
            timestamp=utc_now_iso(),
            date_iso=today_iso(),
            note=note,
        )
        wallet.history.append(entry)
        return entry

    def _check_limits(self, wallet: DigitalWallet, amount: Decimal) -> None:
        if amount > wallet.per_tx_limit:
            raise LimitExceededError(
                f"Amount {decimal_str(amount)} exceeds wallet per-tx limit {decimal_str(wallet.per_tx_limit)}."
            )
        day = today_iso()
        spent = self._daily_spent.get((wallet.wallet_id, day), Decimal("0.00"))
        if spent + amount > wallet.daily_limit:
            raise LimitExceededError(
                f"Wallet daily limit {decimal_str(wallet.daily_limit)} exceeded for {wallet.wallet_id}."
            )

    def top_up(
        self,
        *,
        wallet_id: str,
        amount: Decimal,
        currency: str = "PRD",
        source_account_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> WalletEntry:
        amt = quantize_money(amount, allow_zero=False)
        cur = currency.upper()
        key = idempotency_key or generate_id("WIDM")
        with self.network.concurrency.global_lock:
            wallet = self.wallets.get(wallet_id)
            if wallet is None or not wallet.active:
                raise ValidationError(f"Unknown or inactive wallet: {wallet_id}")
            src = source_account_id or wallet.linked_bank_account_id
            fp = payload_fingerprint({"op": "topup", "wallet_id": wallet_id, "src": src, "amt": decimal_str(amt), "cur": cur})
            if key in self._idempotency:
                rec = self._idempotency[key]
                if rec.fingerprint != fp:
                    raise IdempotencyConflictError("Idempotency key reused with different top-up payload.")
                for entry in wallet.history:
                    if entry.tracking_id == rec.tracking_id:
                        return entry
            self.banking.debit(src, amt)
            wallet.balances[cur] = quantize_money(wallet.get_balance(cur) + amt)
            tid = generate_id("TOP")
            entry = self._append_entry(wallet, "topup", amt, cur, src, tid, "Authorized bank top-up")
            self._idempotency[key] = IdempotencyRecord(key, fp, tid, "succeeded", utc_now_iso())
            self._audit("wallet_topup", wallet.owner.character_id, wallet_id, amt, cur, f"Top-up from {src}")
            return entry

    def transfer_p2p(
        self,
        *,
        from_wallet_id: str,
        to_wallet_id: str,
        amount: Decimal,
        currency: str = "PRD",
        note: str = "",
        idempotency_key: Optional[str] = None,
    ) -> Tuple[WalletEntry, WalletEntry]:
        amt = quantize_money(amount, allow_zero=False)
        cur = currency.upper()
        key = idempotency_key or generate_id("WIDM")
        if from_wallet_id == to_wallet_id:
            raise ValidationError("Cannot transfer to the same wallet.")
        with self.network.concurrency.global_lock:
            src = self.wallets.get(from_wallet_id)
            dst = self.wallets.get(to_wallet_id)
            if src is None or not src.active:
                raise ValidationError(f"Unknown or inactive source wallet: {from_wallet_id}")
            if dst is None or not dst.active:
                raise ValidationError(f"Unknown or inactive destination wallet: {to_wallet_id}")
            fp = payload_fingerprint(
                {"op": "p2p", "from": from_wallet_id, "to": to_wallet_id, "amt": decimal_str(amt), "cur": cur}
            )
            if key in self._idempotency:
                rec = self._idempotency[key]
                if rec.fingerprint != fp:
                    raise IdempotencyConflictError("Idempotency key reused with different P2P transfer payload.")
                out_e = next(e for e in src.history if e.tracking_id == rec.tracking_id)
                in_e = next(e for e in dst.history if e.tracking_id == rec.tracking_id)
                return out_e, in_e

            self._check_limits(src, amt)
            if src.get_balance(cur) < amt:
                raise InsufficientFundsError(
                    f"Wallet {from_wallet_id} has {decimal_str(src.get_balance(cur))} {cur}, needs {decimal_str(amt)}."
                )
            src.balances[cur] = quantize_money(src.get_balance(cur) - amt)
            dst.balances[cur] = quantize_money(dst.get_balance(cur) + amt)
            tid = generate_id("P2P")
            out_entry = self._append_entry(src, "p2p_out", -amt, cur, to_wallet_id, tid, note)
            in_entry = self._append_entry(dst, "p2p_in", amt, cur, from_wallet_id, tid, note)
            day = today_iso()
            self._daily_spent[(from_wallet_id, day)] = quantize_money(
                self._daily_spent.get((from_wallet_id, day), Decimal("0.00")) + amt
            )
            self._idempotency[key] = IdempotencyRecord(key, fp, tid, "succeeded", utc_now_iso())
            self._audit("wallet_p2p", src.owner.character_id, dst.wallet_id, amt, cur, f"P2P {from_wallet_id} -> {to_wallet_id}")
            return out_entry, in_entry

    def convert_currency(
        self,
        *,
        wallet_id: str,
        amount: Decimal,
        from_currency: str,
        to_currency: str,
    ) -> Decimal:
        amt = quantize_money(amount, allow_zero=False)
        src_cur = from_currency.upper()
        dst_cur = to_currency.upper()
        with self.network.concurrency.global_lock:
            wallet = self.wallets.get(wallet_id)
            if wallet is None or not wallet.active:
                raise ValidationError(f"Unknown or inactive wallet: {wallet_id}")
            if wallet.get_balance(src_cur) < amt:
                raise InsufficientFundsError(
                    f"Wallet {wallet_id} has insufficient {src_cur} balance for conversion."
                )
            converted = self.central_bank.convert(amt, src_cur, dst_cur)
            wallet.balances[src_cur] = quantize_money(wallet.get_balance(src_cur) - amt)
            wallet.balances[dst_cur] = quantize_money(wallet.get_balance(dst_cur) + converted)
            tid = generate_id("FX")
            self._append_entry(wallet, "fx_exchange", -amt, src_cur, dst_cur, tid, f"FX to {dst_cur}")
            self._append_entry(wallet, "fx_exchange", converted, dst_cur, src_cur, tid, f"FX from {src_cur}")
            self._audit("wallet_fx", wallet.owner.character_id, wallet_id, converted, dst_cur, f"{amt} {src_cur} -> {converted} {dst_cur}")
            return converted

    def pay_merchant(
        self,
        *,
        wallet_id: str,
        merchant_id: str,
        amount: Decimal,
        currency: str = "PRD",
        idempotency_key: Optional[str] = None,
        channel: PaymentChannel = PaymentChannel.ONLINE,
    ) -> PaymentTransaction:
        amt = quantize_money(amount, allow_zero=False)
        cur = currency.upper()
        key = idempotency_key or generate_id("WIDM")
        with self.network.concurrency.global_lock:
            wallet = self.wallets.get(wallet_id)
            if wallet is None or not wallet.active:
                raise ValidationError(f"Unknown or inactive wallet: {wallet_id}")
            # Check idempotency early via network before touching wallet balance.
            if key in self.network.idempotency_records:
                return self.network.transactions[self.network.idempotency_records[key].tracking_id]

            self._check_limits(wallet, amt)
            merchant = self.network.merchants.get(merchant_id)
            if merchant is None:
                raise ValidationError(f"Unknown merchant: {merchant_id}")
            fee_split = self.network.calculate_fee_split(amt, merchant.psp_id)
            total_needed = quantize_money(amt + fee_split.total_fee)
            if wallet.get_balance(cur) < total_needed:
                raise InsufficientFundsError(
                    f"Wallet {wallet_id} has {decimal_str(wallet.get_balance(cur))} {cur}, needs {decimal_str(total_needed)}."
                )

            # Move wallet funds into linked bank account atomically for settlement through the rail.
            wallet.balances[cur] = quantize_money(wallet.get_balance(cur) - total_needed)
            self.banking.credit(wallet.linked_bank_account_id, total_needed)
            tx = self.network.process_payment(
                idempotency_key=key,
                payer_id=wallet.owner.character_id,
                source_account_id=wallet.linked_bank_account_id,
                merchant_id=merchant_id,
                amount=amt,
                currency=cur,
                channel=channel,
                instrument=InstrumentType.WALLET,
                metadata={"wallet_id": wallet_id},
            )
            if tx.status.value != "succeeded":
                # Roll back funding so zero unrecorded balance loss occurs.
                self.banking.debit(wallet.linked_bank_account_id, total_needed)
                wallet.balances[cur] = quantize_money(wallet.get_balance(cur) + total_needed)
                self._audit("wallet_payment_rollback", wallet.owner.character_id, wallet_id, total_needed, cur, f"Rolled back failed tx {tx.tracking_id}")
                return tx

            day = today_iso()
            self._daily_spent[(wallet_id, day)] = quantize_money(
                self._daily_spent.get((wallet_id, day), Decimal("0.00")) + amt
            )
            self._append_entry(wallet, "merchant_payment", -total_needed, cur, merchant_id, tx.tracking_id, f"Paid {merchant.name}")
            self._audit("wallet_merchant_pay", wallet.owner.character_id, merchant_id, amt, cur, f"Tracking {tx.tracking_id}")
            return tx

    def refund_or_adjust(
        self,
        *,
        wallet_id: str,
        amount: Decimal,
        currency: str = "PRD",
        reason: str,
        actor_id: str = "system_auditor",
        is_refund: bool = True,
        tracking_id: Optional[str] = None,
    ) -> WalletEntry:
        amt = quantize_money(amount, allow_zero=False, allow_negative=not is_refund)
        cur = currency.upper()
        with self.network.concurrency.global_lock:
            wallet = self.wallets.get(wallet_id)
            if wallet is None:
                raise ValidationError(f"Unknown wallet: {wallet_id}")
            new_bal = quantize_money(wallet.get_balance(cur) + amt)
            if new_bal < Decimal("0.00"):
                raise InsufficientFundsError("Corrective adjustment cannot drive wallet balance negative.")
            wallet.balances[cur] = new_bal
            tid = tracking_id or generate_id("WREF" if is_refund else "WADJ")
            entry_type = "refund" if is_refund else "adjustment"
            entry = self._append_entry(wallet, entry_type, amt, cur, actor_id, tid, reason)
            self._audit(f"wallet_{entry_type}", actor_id, wallet_id, amt, cur, reason, {"tracking_id": tid})
            return entry

    def to_dict(self) -> Dict[str, Any]:
        with self.network.concurrency.global_lock:
            return {
                "wallets": {k: v.to_dict() for k, v in self.wallets.items()},
                "audit_log": [a.to_dict() for a in self.audit_log],
                "idempotency": {k: v.to_dict() for k, v in self._idempotency.items()},
                "daily_spent": {f"{w}|{d}": decimal_str(v) for (w, d), v in self._daily_spent.items()},
            }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        banking: BankingCreditAdapter,
        central_bank: CentralBankAdapter,
        network: PaymentNetwork,
    ) -> "WalletManager":
        mgr = cls(banking=banking, central_bank=central_bank, network=network)
        mgr.wallets = {k: DigitalWallet.from_dict(v) for k, v in data.get("wallets", {}).items()}
        mgr.audit_log = [AuditEvent.from_dict(a) for a in data.get("audit_log", [])]
        mgr._idempotency = {k: IdempotencyRecord.from_dict(v) for k, v in data.get("idempotency", {}).items()}
        for composite, val in data.get("daily_spent", {}).items():
            wid, day = composite.split("|", 1)
            mgr._daily_spent[(wid, day)] = quantize_money(val)
        return mgr
