"""Section C: Imports workflow.

Covers import request, foreign supplier selection, good & quantity, contract price & terms,
freight cost, insurance cost, in-world tariff calculation, order registration, approval,
shipment registration, route tracking, country arrival, delivery to importer,
final payment settlement, and trade records.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .models import D, ZERO, dec_to_str, make_id, q_money, q_qty, q_rate


@dataclass
class ImportOrder:
    import_id: str
    importer_country_id: str
    importer_company: str
    supplier_country_id: str
    supplier_company: str
    good_id: str
    category: str
    quantity: Decimal
    unit_price: Decimal
    currency: str
    incoterm: str  # "FOB", "CIF", "DDP"
    freight_cost: Decimal
    insurance_cost: Decimal
    tariff_rate: Decimal
    tariff_amount: Decimal
    customs_fee: Decimal
    order_reg_id: str
    day_created: int
    status: str = "requested"
    shipment_id: Optional[str] = None
    route_events: List[str] = field(default_factory=list)
    payment_settled: bool = False

    @property
    def base_goods_value(self) -> Decimal:
        return q_money(self.unit_price * self.quantity)

    @property
    def landed_cost(self) -> Decimal:
        """Total landed cost = base + freight + insurance + tariff + customs fee."""
        return q_money(
            self.base_goods_value
            + self.freight_cost
            + self.insurance_cost
            + self.tariff_amount
            + self.customs_fee
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "import_id": self.import_id,
            "importer_country_id": self.importer_country_id,
            "importer_company": self.importer_company,
            "supplier_country_id": self.supplier_country_id,
            "supplier_company": self.supplier_company,
            "good_id": self.good_id,
            "category": self.category,
            "quantity": dec_to_str(self.quantity),
            "unit_price": dec_to_str(self.unit_price),
            "currency": self.currency,
            "incoterm": self.incoterm,
            "freight_cost": dec_to_str(self.freight_cost),
            "insurance_cost": dec_to_str(self.insurance_cost),
            "tariff_rate": dec_to_str(self.tariff_rate),
            "tariff_amount": dec_to_str(self.tariff_amount),
            "customs_fee": dec_to_str(self.customs_fee),
            "landed_cost": dec_to_str(self.landed_cost),
            "order_reg_id": self.order_reg_id,
            "day_created": self.day_created,
            "status": self.status,
            "shipment_id": self.shipment_id,
            "route_events": list(self.route_events),
            "payment_settled": self.payment_settled,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "ImportOrder":
        return cls(
            import_id=str(data["import_id"]),
            importer_country_id=str(data["importer_country_id"]),
            importer_company=str(data["importer_company"]),
            supplier_country_id=str(data["supplier_country_id"]),
            supplier_company=str(data["supplier_company"]),
            good_id=str(data["good_id"]),
            category=str(data["category"]),
            quantity=q_qty(data["quantity"]),
            unit_price=q_money(data["unit_price"]),
            currency=str(data["currency"]),
            incoterm=str(data.get("incoterm", "CIF")),
            freight_cost=q_money(data["freight_cost"]),
            insurance_cost=q_money(data["insurance_cost"]),
            tariff_rate=q_rate(data["tariff_rate"]),
            tariff_amount=q_money(data["tariff_amount"]),
            customs_fee=q_money(data["customs_fee"]),
            order_reg_id=str(data["order_reg_id"]),
            day_created=int(data["day_created"]),
            status=str(data.get("status", "requested")),
            shipment_id=str(data["shipment_id"]) if data.get("shipment_id") else None,
            route_events=[str(x) for x in data.get("route_events", [])],  # type: ignore[union-attr]
            payment_settled=bool(data.get("payment_settled", False)),
        )


class ImportManager:
    """Manages the complete lifecycle of import orders."""

    def __init__(self) -> None:
        self.orders: Dict[str, ImportOrder] = {}
        self._counter = 0

    def create_request(
        self,
        importer_country_id: str,
        importer_company: str,
        supplier_country_id: str,
        supplier_company: str,
        good_id: str,
        category: str,
        quantity: Decimal,
        unit_price: Decimal,
        currency: str,
        order_reg_id: str,
        day: int,
        incoterm: str = "CIF",
        freight_cost: Decimal = ZERO,
        insurance_cost: Decimal = ZERO,
        tariff_rate: Decimal = Decimal("0.050000"),
        customs_fee: Decimal = ZERO,
    ) -> ImportOrder:
        self._counter += 1
        qty = q_qty(quantity)
        u_price = q_money(unit_price)
        base_val = q_money(qty * u_price)
        freight = q_money(freight_cost)
        insurance = q_money(insurance_cost)
        t_rate = q_rate(tariff_rate)
        # Tariff assessed on CIF value (base + freight + insurance)
        cif_val = q_money(base_val + freight + insurance)
        tariff_amt = q_money(cif_val * t_rate)
        order = ImportOrder(
            import_id=make_id("IMP", self._counter),
            importer_country_id=importer_country_id,
            importer_company=importer_company,
            supplier_country_id=supplier_country_id,
            supplier_company=supplier_company,
            good_id=good_id,
            category=category,
            quantity=qty,
            unit_price=u_price,
            currency=currency,
            incoterm=incoterm,
            freight_cost=freight,
            insurance_cost=insurance,
            tariff_rate=t_rate,
            tariff_amount=tariff_amt,
            customs_fee=q_money(customs_fee),
            order_reg_id=order_reg_id,
            day_created=day,
            status="requested",
            route_events=[f"Day {day}: Import requested from {supplier_company} ({supplier_country_id})"],
        )
        self.orders[order.import_id] = order
        return order

    def approve_order(self, import_id: str, day: int) -> ImportOrder:
        order = self.orders[import_id]
        order.status = "approved"
        order.route_events.append(f"Day {day}: Order registration {order.order_reg_id} approved")
        return order

    def register_shipment(self, import_id: str, shipment_id: str, day: int) -> ImportOrder:
        order = self.orders[import_id]
        order.shipment_id = shipment_id
        order.status = "in_transit"
        order.route_events.append(f"Day {day}: Shipment {shipment_id} registered and dispatched")
        return order

    def mark_arrived(self, import_id: str, customs_id: str, day: int) -> ImportOrder:
        order = self.orders[import_id]
        order.status = "arrived_customs"
        order.route_events.append(f"Day {day}: Arrived at destination customs {customs_id}")
        return order

    def set_customs_fee(self, import_id: str, fee: Decimal) -> ImportOrder:
        order = self.orders[import_id]
        order.customs_fee = q_money(fee)
        return order

    def mark_delivered(self, import_id: str, day: int) -> ImportOrder:
        order = self.orders[import_id]
        order.status = "delivered"
        order.route_events.append(f"Day {day}: Delivered to importer {order.importer_company}")
        return order

    def settle_payment(self, import_id: str, day: int) -> ImportOrder:
        order = self.orders[import_id]
        order.payment_settled = True
        order.status = "settled"
        order.route_events.append(f"Day {day}: Final payment settled ({order.landed_cost} {order.currency})")
        return order

    def list_orders(self, country_id: Optional[str] = None) -> List[ImportOrder]:
        items = list(self.orders.values())
        if country_id:
            items = [o for o in items if o.importer_country_id == country_id]
        return sorted(items, key=lambda x: x.import_id)

    def to_dict(self) -> Dict[str, object]:
        return {
            "counter": self._counter,
            "orders": {k: v.to_dict() for k, v in sorted(self.orders.items())},
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self._counter = int(data.get("counter", 0))
        self.orders = {k: ImportOrder.from_dict(v) for k, v in data.get("orders", {}).items()}  # type: ignore[union-attr]
