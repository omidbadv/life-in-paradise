"""Section D: Exports workflow.

Covers exporter registration, export good listing, destination market, sales offer,
negotiation, contract signing, shipment quantity, transport booking, delivery schedule,
customs formalities, dispatch, delivery confirmation, payment receipt (Decimal),
export revenue booking, and company export history.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .models import D, ZERO, dec_to_str, make_id, q_money, q_qty


@dataclass
class ExporterProfile:
    exporter_id: str
    company_name: str
    country_id: str
    license_active: bool = True
    listed_goods: List[str] = field(default_factory=list)
    total_revenue: Decimal = ZERO
    export_history: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "exporter_id": self.exporter_id,
            "company_name": self.company_name,
            "country_id": self.country_id,
            "license_active": self.license_active,
            "listed_goods": list(self.listed_goods),
            "total_revenue": dec_to_str(self.total_revenue),
            "export_history": list(self.export_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "ExporterProfile":
        return cls(
            exporter_id=str(data["exporter_id"]),
            company_name=str(data["company_name"]),
            country_id=str(data["country_id"]),
            license_active=bool(data.get("license_active", True)),
            listed_goods=[str(x) for x in data.get("listed_goods", [])],  # type: ignore[union-attr]
            total_revenue=q_money(data.get("total_revenue", "0.00")),
            export_history=[str(x) for x in data.get("export_history", [])],  # type: ignore[union-attr]
        )


@dataclass
class ExportContract:
    export_id: str
    exporter_id: str
    origin_country_id: str
    destination_country_id: str
    buyer_company: str
    good_id: str
    category: str
    quantity: Decimal
    offered_unit_price: Decimal
    agreed_unit_price: Decimal
    currency: str
    delivery_day: int
    status: str = "offer"  # offer | negotiating | signed | booked | customs_cleared | dispatched | delivered | paid
    transport_ref: Optional[str] = None
    customs_clearance_id: Optional[str] = None
    payment_received: Decimal = ZERO
    notes: List[str] = field(default_factory=list)

    @property
    def contract_value(self) -> Decimal:
        return q_money(self.agreed_unit_price * self.quantity)

    def to_dict(self) -> Dict[str, object]:
        return {
            "export_id": self.export_id,
            "exporter_id": self.exporter_id,
            "origin_country_id": self.origin_country_id,
            "destination_country_id": self.destination_country_id,
            "buyer_company": self.buyer_company,
            "good_id": self.good_id,
            "category": self.category,
            "quantity": dec_to_str(self.quantity),
            "offered_unit_price": dec_to_str(self.offered_unit_price),
            "agreed_unit_price": dec_to_str(self.agreed_unit_price),
            "contract_value": dec_to_str(self.contract_value),
            "currency": self.currency,
            "delivery_day": self.delivery_day,
            "status": self.status,
            "transport_ref": self.transport_ref,
            "customs_clearance_id": self.customs_clearance_id,
            "payment_received": dec_to_str(self.payment_received),
            "notes": list(self.notes),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "ExportContract":
        return cls(
            export_id=str(data["export_id"]),
            exporter_id=str(data["exporter_id"]),
            origin_country_id=str(data["origin_country_id"]),
            destination_country_id=str(data["destination_country_id"]),
            buyer_company=str(data["buyer_company"]),
            good_id=str(data["good_id"]),
            category=str(data["category"]),
            quantity=q_qty(data["quantity"]),
            offered_unit_price=q_money(data["offered_unit_price"]),
            agreed_unit_price=q_money(data["agreed_unit_price"]),
            currency=str(data["currency"]),
            delivery_day=int(data["delivery_day"]),
            status=str(data.get("status", "offer")),
            transport_ref=str(data["transport_ref"]) if data.get("transport_ref") else None,
            customs_clearance_id=str(data["customs_clearance_id"]) if data.get("customs_clearance_id") else None,
            payment_received=q_money(data.get("payment_received", "0.00")),
            notes=[str(x) for x in data.get("notes", [])],  # type: ignore[union-attr]
        )


class ExportManager:
    """Manages exporters, export offers/negotiations/contracts, and revenue booking."""

    def __init__(self) -> None:
        self.exporters: Dict[str, ExporterProfile] = {}
        self.contracts: Dict[str, ExportContract] = {}
        self._exp_counter = 0
        self._ctr_counter = 0

    def register_exporter(self, company_name: str, country_id: str, listed_goods: Optional[List[str]] = None) -> ExporterProfile:
        self._exp_counter += 1
        prof = ExporterProfile(
            exporter_id=make_id("EXP-CO", self._exp_counter),
            company_name=company_name,
            country_id=country_id,
            listed_goods=list(listed_goods) if listed_goods else [],
        )
        self.exporters[prof.exporter_id] = prof
        return prof

    def create_offer(
        self,
        exporter_id: str,
        destination_country_id: str,
        buyer_company: str,
        good_id: str,
        category: str,
        quantity: Decimal,
        offered_unit_price: Decimal,
        currency: str,
        delivery_day: int,
    ) -> ExportContract:
        exporter = self.exporters[exporter_id]
        if good_id not in exporter.listed_goods:
            exporter.listed_goods.append(good_id)
        self._ctr_counter += 1
        unit_p = q_money(offered_unit_price)
        contract = ExportContract(
            export_id=make_id("EXP", self._ctr_counter),
            exporter_id=exporter_id,
            origin_country_id=exporter.country_id,
            destination_country_id=destination_country_id,
            buyer_company=buyer_company,
            good_id=good_id,
            category=category,
            quantity=q_qty(quantity),
            offered_unit_price=unit_p,
            agreed_unit_price=unit_p,
            currency=currency,
            delivery_day=delivery_day,
            status="offer",
            notes=[f"Offer created for {buyer_company} ({destination_country_id})"],
        )
        self.contracts[contract.export_id] = contract
        return contract

    def negotiate(self, export_id: str, counter_unit_price: Decimal, note: str = "") -> ExportContract:
        c = self.contracts[export_id]
        c.agreed_unit_price = q_money(counter_unit_price)
        c.status = "negotiating"
        c.notes.append(note or f"Negotiated unit price to {c.agreed_unit_price} {c.currency}")
        return c

    def sign_contract(self, export_id: str) -> ExportContract:
        c = self.contracts[export_id]
        c.status = "signed"
        c.notes.append(f"Contract signed at {c.contract_value} {c.currency}")
        return c

    def book_transport(self, export_id: str, transport_ref: str) -> ExportContract:
        c = self.contracts[export_id]
        c.transport_ref = transport_ref
        c.status = "booked"
        c.notes.append(f"Transport booked: {transport_ref}")
        return c

    def clear_customs(self, export_id: str, clearance_id: str) -> ExportContract:
        c = self.contracts[export_id]
        c.customs_clearance_id = clearance_id
        c.status = "customs_cleared"
        c.notes.append(f"Export customs cleared: {clearance_id}")
        return c

    def dispatch(self, export_id: str, day: int) -> ExportContract:
        c = self.contracts[export_id]
        c.status = "dispatched"
        c.notes.append(f"Dispatched on day {day}")
        return c

    def confirm_delivery(self, export_id: str, day: int) -> ExportContract:
        c = self.contracts[export_id]
        c.status = "delivered"
        c.notes.append(f"Delivery confirmed on day {day}")
        return c

    def receive_payment(self, export_id: str, amount: Optional[Decimal] = None, day: int = 0) -> ExportContract:
        c = self.contracts[export_id]
        amt = q_money(amount) if amount is not None else c.contract_value
        c.payment_received = q_money(c.payment_received + amt)
        c.status = "paid"
        c.notes.append(f"Payment received on day {day}: {amt} {c.currency}")
        exporter = self.exporters[c.exporter_id]
        exporter.total_revenue = q_money(exporter.total_revenue + amt)
        if c.export_id not in exporter.export_history:
            exporter.export_history.append(c.export_id)
        return c

    def to_dict(self) -> Dict[str, object]:
        return {
            "exp_counter": self._exp_counter,
            "ctr_counter": self._ctr_counter,
            "exporters": {k: v.to_dict() for k, v in sorted(self.exporters.items())},
            "contracts": {k: v.to_dict() for k, v in sorted(self.contracts.items())},
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self._exp_counter = int(data.get("exp_counter", 0))
        self._ctr_counter = int(data.get("ctr_counter", 0))
        self.exporters = {k: ExporterProfile.from_dict(v) for k, v in data.get("exporters", {}).items()}  # type: ignore[union-attr]
        self.contracts = {k: ExportContract.from_dict(v) for k, v in data.get("contracts", {}).items()}  # type: ignore[union-attr]
