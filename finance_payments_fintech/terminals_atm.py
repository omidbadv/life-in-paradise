"""Section 2: Terminals & ATMs.

Covers merchant POS terminals, payment instruments (card, mobile, digital device),
ATMs with cash vault inventory & replenishment cycles, public transit/ticketing/municipal
endpoints, and terminal fault/outage/out-of-service states.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .adapters import BankingCreditAdapter, TransitAdapter
from .models import (
    InsufficientFundsError,
    InstrumentType,
    PaymentChannel,
    TerminalStatus,
    TerminalUnavailableError,
    ValidationError,
    decimal_str,
    generate_id,
    quantize_money,
)
from .payment_network import PaymentNetwork, PaymentTransaction


@dataclass
class PaymentInstrument:
    instrument_id: str
    owner_id: str
    account_id: str
    instrument_type: InstrumentType
    label: str
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instrument_id": self.instrument_id,
            "owner_id": self.owner_id,
            "account_id": self.account_id,
            "instrument_type": self.instrument_type.value,
            "label": self.label,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PaymentInstrument":
        return cls(
            instrument_id=data["instrument_id"],
            owner_id=data["owner_id"],
            account_id=data["account_id"],
            instrument_type=InstrumentType(data["instrument_type"]),
            label=data["label"],
            active=bool(data.get("active", True)),
        )


@dataclass
class POSTerminal:
    terminal_id: str
    merchant_id: str
    merchant_account_id: str
    status: TerminalStatus = TerminalStatus.ONLINE
    location_label: str = "Main Counter"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "terminal_id": self.terminal_id,
            "merchant_id": self.merchant_id,
            "merchant_account_id": self.merchant_account_id,
            "status": self.status.value,
            "location_label": self.location_label,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "POSTerminal":
        return cls(
            terminal_id=data["terminal_id"],
            merchant_id=data["merchant_id"],
            merchant_account_id=data["merchant_account_id"],
            status=TerminalStatus(data.get("status", "online")),
            location_label=data.get("location_label", "Main Counter"),
        )


@dataclass
class ATMMachine:
    atm_id: str
    bank_id: str
    location_label: str
    cash_vault: Decimal
    low_cash_threshold: Decimal = Decimal("500.00")
    currency: str = "PRD"
    status: TerminalStatus = TerminalStatus.ONLINE
    replenishment_count: int = 0

    def needs_replenishment(self) -> bool:
        return self.cash_vault < self.low_cash_threshold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "atm_id": self.atm_id,
            "bank_id": self.bank_id,
            "location_label": self.location_label,
            "cash_vault": decimal_str(self.cash_vault),
            "low_cash_threshold": decimal_str(self.low_cash_threshold),
            "currency": self.currency,
            "status": self.status.value,
            "replenishment_count": self.replenishment_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ATMMachine":
        return cls(
            atm_id=data["atm_id"],
            bank_id=data["bank_id"],
            location_label=data["location_label"],
            cash_vault=quantize_money(data["cash_vault"]),
            low_cash_threshold=quantize_money(data.get("low_cash_threshold", "500.00")),
            currency=data.get("currency", "PRD"),
            status=TerminalStatus(data.get("status", "online")),
            replenishment_count=int(data.get("replenishment_count", 0)),
        )


@dataclass
class MunicipalEndpoint:
    endpoint_id: str
    name: str
    merchant_id: str
    endpoint_type: str  # transit, ticketing, municipal
    default_fare: Decimal
    currency: str = "PRD"
    status: TerminalStatus = TerminalStatus.ONLINE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "endpoint_id": self.endpoint_id,
            "name": self.name,
            "merchant_id": self.merchant_id,
            "endpoint_type": self.endpoint_type,
            "default_fare": decimal_str(self.default_fare),
            "currency": self.currency,
            "status": self.status.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MunicipalEndpoint":
        return cls(
            endpoint_id=data["endpoint_id"],
            name=data["name"],
            merchant_id=data["merchant_id"],
            endpoint_type=data["endpoint_type"],
            default_fare=quantize_money(data["default_fare"]),
            currency=data.get("currency", "PRD"),
            status=TerminalStatus(data.get("status", "online")),
        )


class TerminalNetworkManager:
    """Manages POS terminals, payment instruments, ATMs, and municipal/transit endpoints."""

    def __init__(
        self,
        network: PaymentNetwork,
        banking: BankingCreditAdapter,
        transit: TransitAdapter,
    ) -> None:
        self.network = network
        self.banking = banking
        self.transit = transit
        self.instruments: Dict[str, PaymentInstrument] = {}
        self.pos_terminals: Dict[str, POSTerminal] = {}
        self.atms: Dict[str, ATMMachine] = {}
        self.endpoints: Dict[str, MunicipalEndpoint] = {}

    def register_instrument(self, instrument: PaymentInstrument) -> None:
        self.instruments[instrument.instrument_id] = instrument

    def register_pos(self, terminal: POSTerminal) -> None:
        self.pos_terminals[terminal.terminal_id] = terminal

    def register_atm(self, atm: ATMMachine) -> None:
        self.atms[atm.atm_id] = atm

    def register_endpoint(self, endpoint: MunicipalEndpoint) -> None:
        self.endpoints[endpoint.endpoint_id] = endpoint

    def set_pos_status(self, terminal_id: str, status: TerminalStatus) -> None:
        self.pos_terminals[terminal_id].status = status

    def set_atm_status(self, atm_id: str, status: TerminalStatus) -> None:
        self.atms[atm_id].status = status

    def set_endpoint_status(self, endpoint_id: str, status: TerminalStatus) -> None:
        self.endpoints[endpoint_id].status = status

    def pay_pos(
        self,
        *,
        terminal_id: str,
        instrument_id: str,
        amount: Decimal,
        currency: str = "PRD",
        idempotency_key: Optional[str] = None,
    ) -> PaymentTransaction:
        pos = self.pos_terminals.get(terminal_id)
        if pos is None:
            raise ValidationError(f"Unknown POS terminal: {terminal_id}")
        if pos.status != TerminalStatus.ONLINE:
            raise TerminalUnavailableError(f"POS terminal {terminal_id} is {pos.status.value}.")

        inst = self.instruments.get(instrument_id)
        if inst is None or not inst.active:
            raise ValidationError(f"Unknown or inactive payment instrument: {instrument_id}")

        key = idempotency_key or generate_id("IDM")
        return self.network.process_payment(
            idempotency_key=key,
            payer_id=inst.owner_id,
            source_account_id=inst.account_id,
            merchant_id=pos.merchant_id,
            amount=quantize_money(amount, allow_zero=False),
            currency=currency,
            channel=PaymentChannel.IN_PERSON,
            instrument=inst.instrument_type,
            metadata={"terminal_id": terminal_id, "instrument_id": instrument_id},
        )

    def tap_municipal_endpoint(
        self,
        *,
        endpoint_id: str,
        instrument_id: str,
        fare: Optional[Decimal] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        ep = self.endpoints.get(endpoint_id)
        if ep is None:
            raise ValidationError(f"Unknown municipal endpoint: {endpoint_id}")
        if ep.status != TerminalStatus.ONLINE:
            raise TerminalUnavailableError(f"Endpoint {endpoint_id} is {ep.status.value}.")
        inst = self.instruments.get(instrument_id)
        if inst is None or not inst.active:
            raise ValidationError(f"Unknown or inactive payment instrument: {instrument_id}")
        amount = quantize_money(fare if fare is not None else ep.default_fare, allow_zero=False)
        tx = self.network.process_payment(
            idempotency_key=idempotency_key or generate_id("IDM"),
            payer_id=inst.owner_id,
            source_account_id=inst.account_id,
            merchant_id=ep.merchant_id,
            amount=amount,
            currency=ep.currency,
            channel=PaymentChannel.MUNICIPAL,
            instrument=inst.instrument_type,
            metadata={"endpoint_id": endpoint_id, "endpoint_type": ep.endpoint_type},
        )
        ticket = None
        if tx.status.value == "succeeded":
            ticket = self.transit.issue_ticket(endpoint_id, inst.owner_id, tx.tracking_id, amount, ep.currency)
        return {"transaction": tx, "ticket": ticket}

    def atm_balance_inquiry(self, atm_id: str, account_id: str) -> Decimal:
        atm = self.atms.get(atm_id)
        if atm is None:
            raise ValidationError(f"Unknown ATM: {atm_id}")
        if atm.status != TerminalStatus.ONLINE:
            raise TerminalUnavailableError(f"ATM {atm_id} is {atm.status.value}.")
        return self.banking.get_balance(account_id)

    def atm_withdraw(self, atm_id: str, account_id: str, amount: Decimal) -> Dict[str, Any]:
        amt = quantize_money(amount, allow_zero=False)
        with self.network.concurrency.global_lock:
            atm = self.atms.get(atm_id)
            if atm is None:
                raise ValidationError(f"Unknown ATM: {atm_id}")
            if atm.status != TerminalStatus.ONLINE:
                raise TerminalUnavailableError(f"ATM {atm_id} is {atm.status.value}.")
            if atm.cash_vault < amt:
                atm.status = TerminalStatus.OUT_OF_SERVICE
                raise InsufficientFundsError(
                    f"ATM {atm_id} cash vault insufficient ({decimal_str(atm.cash_vault)} {atm.currency})."
                )
            new_balance = self.banking.debit(account_id, amt)
            atm.cash_vault = quantize_money(atm.cash_vault - amt)
            if atm.cash_vault == Decimal("0.00"):
                atm.status = TerminalStatus.OUT_OF_SERVICE
            return {
                "atm_id": atm_id,
                "account_id": account_id,
                "withdrawn": decimal_str(amt),
                "account_balance": decimal_str(new_balance),
                "vault_remaining": decimal_str(atm.cash_vault),
                "low_cash": atm.needs_replenishment(),
            }

    def atm_deposit(self, atm_id: str, account_id: str, amount: Decimal) -> Dict[str, Any]:
        amt = quantize_money(amount, allow_zero=False)
        with self.network.concurrency.global_lock:
            atm = self.atms.get(atm_id)
            if atm is None:
                raise ValidationError(f"Unknown ATM: {atm_id}")
            if atm.status not in (TerminalStatus.ONLINE, TerminalStatus.OUT_OF_SERVICE):
                raise TerminalUnavailableError(f"ATM {atm_id} is {atm.status.value}.")
            new_balance = self.banking.credit(account_id, amt)
            atm.cash_vault = quantize_money(atm.cash_vault + amt)
            if atm.status == TerminalStatus.OUT_OF_SERVICE and atm.cash_vault >= atm.low_cash_threshold:
                atm.status = TerminalStatus.ONLINE
            return {
                "atm_id": atm_id,
                "account_id": account_id,
                "deposited": decimal_str(amt),
                "account_balance": decimal_str(new_balance),
                "vault_remaining": decimal_str(atm.cash_vault),
            }

    def replenish_atm_cash(self, atm_id: str, added_cash: Decimal) -> ATMMachine:
        amt = quantize_money(added_cash, allow_zero=False)
        with self.network.concurrency.global_lock:
            atm = self.atms.get(atm_id)
            if atm is None:
                raise ValidationError(f"Unknown ATM: {atm_id}")
            atm.cash_vault = quantize_money(atm.cash_vault + amt)
            atm.replenishment_count += 1
            if atm.status == TerminalStatus.OUT_OF_SERVICE and atm.cash_vault > Decimal("0.00"):
                atm.status = TerminalStatus.ONLINE
            return atm

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instruments": {k: v.to_dict() for k, v in self.instruments.items()},
            "pos_terminals": {k: v.to_dict() for k, v in self.pos_terminals.items()},
            "atms": {k: v.to_dict() for k, v in self.atms.items()},
            "endpoints": {k: v.to_dict() for k, v in self.endpoints.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        network: PaymentNetwork,
        banking: BankingCreditAdapter,
        transit: TransitAdapter,
    ) -> "TerminalNetworkManager":
        mgr = cls(network=network, banking=banking, transit=transit)
        mgr.instruments = {k: PaymentInstrument.from_dict(v) for k, v in data.get("instruments", {}).items()}
        mgr.pos_terminals = {k: POSTerminal.from_dict(v) for k, v in data.get("pos_terminals", {}).items()}
        mgr.atms = {k: ATMMachine.from_dict(v) for k, v in data.get("atms", {}).items()}
        mgr.endpoints = {k: MunicipalEndpoint.from_dict(v) for k, v in data.get("endpoints", {}).items()}
        return mgr
