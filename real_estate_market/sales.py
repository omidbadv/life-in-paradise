"""Section C: Buy & Sell Market (search, inspect, viewing, negotiation, offer, contract, settlement, resale)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter, ConstructionAdapter, ConstructionDeedRef
from .models import ZERO, decimal_to_str, quantize_money, quantize_rate, utc_now_iso
from .pricing import DynamicPricingEngine
from .property_types import PropertyType, get_property_type_spec
from .registry import PropertyRecord, PropertyRegistry


@dataclass
class ViewingAppointment:
    appointment_id: str
    property_id: str
    buyer_id: str
    scheduled_at: str
    agent_id: str | None = None
    status: str = "scheduled"

    def to_dict(self) -> dict[str, Any]:
        return {
            "appointment_id": self.appointment_id,
            "property_id": self.property_id,
            "buyer_id": self.buyer_id,
            "scheduled_at": self.scheduled_at,
            "agent_id": self.agent_id,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ViewingAppointment":
        return cls(**dict(data))


@dataclass
class PurchaseOffer:
    offer_id: str
    property_id: str
    buyer_id: str
    seller_id: str
    offered_price: Decimal
    status: str = "pending"  # pending, countered, accepted, rejected, completed
    counter_price: Decimal | None = None
    created_at: str = field(default_factory=utc_now_iso)
    notes: str = ""

    def __post_init__(self) -> None:
        self.offered_price = quantize_money(self.offered_price)
        if self.counter_price is not None:
            self.counter_price = quantize_money(self.counter_price)

    def to_dict(self) -> dict[str, Any]:
        return {
            "offer_id": self.offer_id,
            "property_id": self.property_id,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "offered_price": decimal_to_str(self.offered_price),
            "status": self.status,
            "counter_price": decimal_to_str(self.counter_price) if self.counter_price is not None else None,
            "created_at": self.created_at,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PurchaseOffer":
        return cls(
            offer_id=str(data["offer_id"]),
            property_id=str(data["property_id"]),
            buyer_id=str(data["buyer_id"]),
            seller_id=str(data["seller_id"]),
            offered_price=quantize_money(data["offered_price"]),
            status=str(data.get("status", "pending")),
            counter_price=quantize_money(data["counter_price"]) if data.get("counter_price") is not None else None,
            created_at=str(data.get("created_at", utc_now_iso())),
            notes=str(data.get("notes", "")),
        )


@dataclass
class SaleContract:
    contract_id: str
    offer_id: str
    property_id: str
    seller_id: str
    buyer_id: str
    sale_price: Decimal
    transfer_tax: Decimal
    closing_fee: Decimal
    deed_id: str
    signed_at: str = field(default_factory=utc_now_iso)
    commission_amount: Decimal = ZERO
    commission_recipient: str | None = None

    def __post_init__(self) -> None:
        self.sale_price = quantize_money(self.sale_price)
        self.transfer_tax = quantize_money(self.transfer_tax)
        self.closing_fee = quantize_money(self.closing_fee)
        self.commission_amount = quantize_money(self.commission_amount)

    @property
    def total_buyer_cost(self) -> Decimal:
        return quantize_money(self.sale_price + self.transfer_tax + self.closing_fee)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "offer_id": self.offer_id,
            "property_id": self.property_id,
            "seller_id": self.seller_id,
            "buyer_id": self.buyer_id,
            "sale_price": decimal_to_str(self.sale_price),
            "transfer_tax": decimal_to_str(self.transfer_tax),
            "closing_fee": decimal_to_str(self.closing_fee),
            "deed_id": self.deed_id,
            "signed_at": self.signed_at,
            "commission_amount": decimal_to_str(self.commission_amount),
            "commission_recipient": self.commission_recipient,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SaleContract":
        return cls(
            contract_id=str(data["contract_id"]),
            offer_id=str(data["offer_id"]),
            property_id=str(data["property_id"]),
            seller_id=str(data["seller_id"]),
            buyer_id=str(data["buyer_id"]),
            sale_price=quantize_money(data["sale_price"]),
            transfer_tax=quantize_money(data["transfer_tax"]),
            closing_fee=quantize_money(data["closing_fee"]),
            deed_id=str(data["deed_id"]),
            signed_at=str(data.get("signed_at", utc_now_iso())),
            commission_amount=quantize_money(data.get("commission_amount", "0.00")),
            commission_recipient=data.get("commission_recipient"),
        )


class SalesMarket:
    """Manages property sales, offers, negotiations, tax/fees, and deed transfers."""

    GOVERNMENT_TAX_ACCOUNT = "gov_tax_treasury"
    REGISTRY_FEE_ACCOUNT = "deed_registry_fees"

    def __init__(
        self,
        registry: PropertyRegistry,
        ledger: BankingLedgerAdapter,
        construction: ConstructionAdapter,
        pricing: DynamicPricingEngine,
        closing_fee_rate: Decimal = Decimal("0.0050"),
    ) -> None:
        self.registry = registry
        self.ledger = ledger
        self.construction = construction
        self.pricing = pricing
        self.closing_fee_rate = quantize_rate(closing_fee_rate)
        self.viewings: dict[str, ViewingAppointment] = {}
        self.offers: dict[str, PurchaseOffer] = {}
        self.contracts: dict[str, SaleContract] = {}
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:05d}"

    def search_properties(
        self,
        *,
        city: str | None = None,
        district: str | None = None,
        zoning: str | None = None,
        property_type: PropertyType | str | None = None,
        min_price: Decimal | int | str | None = None,
        max_price: Decimal | int | str | None = None,
        min_area: Decimal | int | str | None = None,
        max_area: Decimal | int | str | None = None,
        only_for_sale: bool = True,
    ) -> list[PropertyRecord]:
        return self.registry.search(
            city=city,
            district=district,
            zoning=zoning,
            property_type=property_type,
            min_price=min_price,
            max_price=max_price,
            min_area=min_area,
            max_area=max_area,
            only_for_sale=only_for_sale,
        )

    def inspect_property(self, property_id: str) -> dict[str, Any]:
        prop = self.registry.require(property_id)
        deed = self.construction.get_deed_for_property(property_id)
        spec = get_property_type_spec(prop.property_type)
        return {
            "property": prop.to_dict(),
            "type_label_en": spec.label_en,
            "type_label_fa": spec.label_fa,
            "deed": deed.to_dict() if deed else None,
        }

    def list_for_sale(self, property_id: str, owner_id: str, asking_price: Decimal | int | str) -> PropertyRecord:
        prop = self.registry.require(property_id)
        if prop.owner_id != owner_id:
            raise PermissionError(f"{owner_id} does not own {property_id}")
        prop.sale_price = quantize_money(asking_price)
        prop.listed_for_sale = True
        return prop

    def schedule_viewing(
        self,
        property_id: str,
        buyer_id: str,
        scheduled_at: str,
        agent_id: str | None = None,
    ) -> ViewingAppointment:
        self.registry.require(property_id)
        appt = ViewingAppointment(
            appointment_id=self._next_id("VIEW"),
            property_id=property_id,
            buyer_id=buyer_id,
            scheduled_at=scheduled_at,
            agent_id=agent_id,
        )
        self.viewings[appt.appointment_id] = appt
        return appt

    def submit_offer(
        self,
        property_id: str,
        buyer_id: str,
        offered_price: Decimal | int | str,
        notes: str = "",
    ) -> PurchaseOffer:
        prop = self.registry.require(property_id)
        if prop.owner_id == buyer_id:
            raise ValueError("Owner cannot submit a purchase offer on their own property")
        offer = PurchaseOffer(
            offer_id=self._next_id("OFF"),
            property_id=property_id,
            buyer_id=buyer_id,
            seller_id=prop.owner_id,
            offered_price=quantize_money(offered_price),
            notes=notes,
        )
        self.offers[offer.offer_id] = offer
        return offer

    def counter_offer(self, offer_id: str, seller_id: str, counter_price: Decimal | int | str) -> PurchaseOffer:
        offer = self.offers[offer_id]
        if offer.seller_id != seller_id:
            raise PermissionError("Only the seller may counter this offer")
        offer.counter_price = quantize_money(counter_price)
        offer.status = "countered"
        return offer

    def accept_offer(self, offer_id: str, actor_id: str) -> PurchaseOffer:
        offer = self.offers[offer_id]
        if offer.status == "countered" and actor_id == offer.buyer_id and offer.counter_price is not None:
            offer.offered_price = offer.counter_price
            offer.status = "accepted"
            return offer
        if offer.status == "pending" and actor_id == offer.seller_id:
            offer.status = "accepted"
            return offer
        raise PermissionError(f"Actor {actor_id} cannot accept offer {offer_id} in status {offer.status}")

    def reject_offer(self, offer_id: str, actor_id: str) -> PurchaseOffer:
        offer = self.offers[offer_id]
        if actor_id not in (offer.seller_id, offer.buyer_id):
            raise PermissionError("Only offer participants may reject this offer")
        offer.status = "rejected"
        return offer

    def sign_and_settle(
        self,
        offer_id: str,
        *,
        commission_rate: Decimal = ZERO,
        commission_recipient: str | None = None,
        reason: str = "sale",
        allow_buyer_overdraft: bool = False,
    ) -> SaleContract:
        offer = self.offers[offer_id]
        if offer.status != "accepted":
            raise ValueError(f"Offer {offer_id} must be accepted before settlement (status={offer.status})")
        prop = self.registry.require(offer.property_id)
        spec = get_property_type_spec(prop.property_type)
        sale_price = quantize_money(offer.offered_price)
        transfer_tax = quantize_money(sale_price * spec.default_tax_rate)
        closing_fee = quantize_money(sale_price * self.closing_fee_rate)
        commission_amount = quantize_money(sale_price * quantize_rate(commission_rate)) if commission_recipient else ZERO

        contract_id = self._next_id("SALE")
        deed_id = self._next_id("DEED")

        # Settle payment from buyer to seller
        self.ledger.transfer(
            from_account=offer.buyer_id,
            to_account=offer.seller_id,
            amount=sale_price,
            category="property_sale",
            reference_id=contract_id,
            description=f"Sale settlement for {prop.property_id}",
            allow_overdraft=allow_buyer_overdraft,
        )
        if transfer_tax > ZERO:
            self.ledger.transfer(
                from_account=offer.buyer_id,
                to_account=self.GOVERNMENT_TAX_ACCOUNT,
                amount=transfer_tax,
                category="transfer_tax",
                reference_id=contract_id,
                description=f"Transfer tax for {prop.property_id}",
                allow_overdraft=allow_buyer_overdraft,
            )
        if closing_fee > ZERO:
            self.ledger.transfer(
                from_account=offer.buyer_id,
                to_account=self.REGISTRY_FEE_ACCOUNT,
                amount=closing_fee,
                category="closing_fee",
                reference_id=contract_id,
                description=f"Deed registration fee for {prop.property_id}",
                allow_overdraft=allow_buyer_overdraft,
            )
        if commission_amount > ZERO and commission_recipient:
            self.ledger.transfer(
                from_account=offer.seller_id,
                to_account=commission_recipient,
                amount=commission_amount,
                category="broker_commission",
                reference_id=contract_id,
                description=f"Broker commission for {prop.property_id}",
                allow_overdraft=True,
            )

        # Deed transfer in construction adapter
        if self.construction.get_deed_for_property(prop.property_id) is None:
            self.construction.record_deed(
                ConstructionDeedRef(
                    deed_id=deed_id,
                    property_id=prop.property_id,
                    parcel_id=prop.parcel_id,
                    owner_id=offer.buyer_id,
                    occupancy_certificate_id=prop.occupancy_certificate_id,
                    occupancy_status="issued" if prop.occupancy_certificate_id else "pending",
                )
            )
        else:
            self.construction.transfer_deed(prop.property_id, offer.buyer_id, deed_id)

        prop.transfer_ownership(
            new_owner_id=offer.buyer_id,
            price=sale_price,
            new_deed_id=deed_id,
            tx_id=contract_id,
            tax_and_fees=transfer_tax + closing_fee,
            reason=reason,
            notes=f"Contract {contract_id}",
        )
        prop.sale_price = sale_price
        offer.status = "completed"

        self.pricing.record_trade_for_index(sale_price, prop.appraised_value)

        contract = SaleContract(
            contract_id=contract_id,
            offer_id=offer_id,
            property_id=prop.property_id,
            seller_id=offer.seller_id,
            buyer_id=offer.buyer_id,
            sale_price=sale_price,
            transfer_tax=transfer_tax,
            closing_fee=closing_fee,
            deed_id=deed_id,
            commission_amount=commission_amount,
            commission_recipient=commission_recipient,
        )
        self.contracts[contract_id] = contract
        return contract

    def to_dict(self) -> dict[str, Any]:
        return {
            "closing_fee_rate": str(self.closing_fee_rate),
            "viewings": {k: v.to_dict() for k, v in self.viewings.items()},
            "offers": {k: v.to_dict() for k, v in self.offers.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "seq": self._seq,
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.closing_fee_rate = quantize_rate(data.get("closing_fee_rate", "0.0050"))
        self.viewings = {k: ViewingAppointment.from_dict(v) for k, v in data.get("viewings", {}).items()}
        self.offers = {k: PurchaseOffer.from_dict(v) for k, v in data.get("offers", {}).items()}
        self.contracts = {k: SaleContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        self._seq = int(data.get("seq", 0))
