"""Section H: Supply Chain & Logistics.

Covers all required routes:
- factory -> exporter
- producer -> foreign buyer
- seaport -> distribution center
- cargo airport -> distribution center
- rail -> customs
- warehouses -> imports

Includes multi-leg delivery, shipment delay handling, inventory management,
fictional cargo damage logging (Decimal write-down), and landed-cost calculation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .models import D, ZERO, dec_to_str, make_id, q_money, q_qty, q_rate

ROUTE_TYPES = (
    "factory_to_exporter",
    "producer_to_foreign_buyer",
    "seaport_to_distribution_center",
    "cargo_airport_to_distribution_center",
    "rail_to_customs",
    "warehouse_to_imports",
)


@dataclass
class RouteLeg:
    leg_id: str
    route_type: str
    origin: str
    destination: str
    mode: str  # "road", "sea", "air", "rail"
    base_days: int
    base_cost: Decimal
    delay_days: int = 0
    delay_reason: str = ""
    status: str = "scheduled"  # scheduled | in_transit | delayed | completed

    @property
    def total_days(self) -> int:
        return self.base_days + self.delay_days

    def to_dict(self) -> Dict[str, object]:
        return {
            "leg_id": self.leg_id,
            "route_type": self.route_type,
            "origin": self.origin,
            "destination": self.destination,
            "mode": self.mode,
            "base_days": self.base_days,
            "base_cost": dec_to_str(self.base_cost),
            "delay_days": self.delay_days,
            "delay_reason": self.delay_reason,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "RouteLeg":
        return cls(
            leg_id=str(data["leg_id"]),
            route_type=str(data["route_type"]),
            origin=str(data["origin"]),
            destination=str(data["destination"]),
            mode=str(data["mode"]),
            base_days=int(data["base_days"]),
            base_cost=q_money(data["base_cost"]),
            delay_days=int(data.get("delay_days", 0)),
            delay_reason=str(data.get("delay_reason", "")),
            status=str(data.get("status", "scheduled")),
        )


@dataclass
class DamageClaim:
    claim_id: str
    shipment_id: str
    good_id: str
    damaged_quantity: Decimal
    unit_value: Decimal
    write_down_amount: Decimal
    description: str
    day: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "claim_id": self.claim_id,
            "shipment_id": self.shipment_id,
            "good_id": self.good_id,
            "damaged_quantity": dec_to_str(self.damaged_quantity),
            "unit_value": dec_to_str(self.unit_value),
            "write_down_amount": dec_to_str(self.write_down_amount),
            "description": self.description,
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "DamageClaim":
        return cls(
            claim_id=str(data["claim_id"]),
            shipment_id=str(data["shipment_id"]),
            good_id=str(data["good_id"]),
            damaged_quantity=q_qty(data["damaged_quantity"]),
            unit_value=q_money(data["unit_value"]),
            write_down_amount=q_money(data["write_down_amount"]),
            description=str(data["description"]),
            day=int(data["day"]),
        )


@dataclass
class Shipment:
    shipment_id: str
    good_id: str
    quantity: Decimal
    unit_price: Decimal
    currency: str
    legs: List[RouteLeg] = field(default_factory=list)
    insurance_cost: Decimal = ZERO
    damage_write_down: Decimal = ZERO
    current_leg_index: int = 0
    status: str = "created"  # created | in_transit | delayed | arrived | delivered

    @property
    def freight_total(self) -> Decimal:
        return q_money(sum((leg.base_cost for leg in self.legs), ZERO))

    @property
    def total_delay_days(self) -> int:
        return sum(leg.delay_days for leg in self.legs)

    @property
    def total_eta_days(self) -> int:
        return sum(leg.total_days for leg in self.legs)

    @property
    def net_quantity(self) -> Decimal:
        return q_qty(self.quantity)

    def to_dict(self) -> Dict[str, object]:
        return {
            "shipment_id": self.shipment_id,
            "good_id": self.good_id,
            "quantity": dec_to_str(self.quantity),
            "unit_price": dec_to_str(self.unit_price),
            "currency": self.currency,
            "legs": [leg.to_dict() for leg in self.legs],
            "insurance_cost": dec_to_str(self.insurance_cost),
            "damage_write_down": dec_to_str(self.damage_write_down),
            "freight_total": dec_to_str(self.freight_total),
            "total_delay_days": self.total_delay_days,
            "total_eta_days": self.total_eta_days,
            "current_leg_index": self.current_leg_index,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Shipment":
        return cls(
            shipment_id=str(data["shipment_id"]),
            good_id=str(data["good_id"]),
            quantity=q_qty(data["quantity"]),
            unit_price=q_money(data["unit_price"]),
            currency=str(data["currency"]),
            legs=[RouteLeg.from_dict(x) for x in data.get("legs", [])],  # type: ignore[union-attr]
            insurance_cost=q_money(data.get("insurance_cost", "0.00")),
            damage_write_down=q_money(data.get("damage_write_down", "0.00")),
            current_leg_index=int(data.get("current_leg_index", 0)),
            status=str(data.get("status", "created")),
        )


def calculate_landed_cost(
    base_value: Decimal,
    freight_cost: Decimal,
    insurance_cost: Decimal,
    tariff_amount: Decimal,
    customs_fee: Decimal,
    damage_write_down: Decimal = ZERO,
) -> Decimal:
    """Authoritative Decimal landed cost calculation."""
    return q_money(
        q_money(base_value)
        + q_money(freight_cost)
        + q_money(insurance_cost)
        + q_money(tariff_amount)
        + q_money(customs_fee)
        - q_money(damage_write_down)
    )


class SupplyChainManager:
    """Multi-leg shipment routing, delay handling, inventory, and cargo damage claims."""

    def __init__(self) -> None:
        self.shipments: Dict[str, Shipment] = {}
        self.damage_claims: List[DamageClaim] = []
        # inventory[warehouse_id][good_id] = quantity
        self.inventory: Dict[str, Dict[str, Decimal]] = {}
        self._ship_counter = 0
        self._leg_counter = 0
        self._claim_counter = 0

    def create_shipment(
        self,
        good_id: str,
        quantity: Decimal,
        unit_price: Decimal,
        currency: str,
        insurance_cost: Decimal = ZERO,
    ) -> Shipment:
        self._ship_counter += 1
        ship = Shipment(
            shipment_id=make_id("SHP", self._ship_counter),
            good_id=good_id,
            quantity=q_qty(quantity),
            unit_price=q_money(unit_price),
            currency=currency,
            insurance_cost=q_money(insurance_cost),
        )
        self.shipments[ship.shipment_id] = ship
        return ship

    def add_leg(
        self,
        shipment_id: str,
        route_type: str,
        origin: str,
        destination: str,
        mode: str,
        base_days: int,
        base_cost: Decimal,
        freight_multiplier: Decimal = Decimal("1.000000"),
    ) -> RouteLeg:
        if route_type not in ROUTE_TYPES:
            raise ValueError(f"Unsupported route_type: {route_type}")
        ship = self.shipments[shipment_id]
        self._leg_counter += 1
        adj_cost = q_money(D(base_cost) * D(freight_multiplier))
        leg = RouteLeg(
            leg_id=make_id("LEG", self._leg_counter),
            route_type=route_type,
            origin=origin,
            destination=destination,
            mode=mode,
            base_days=base_days,
            base_cost=adj_cost,
        )
        ship.legs.append(leg)
        return leg

    def record_delay(self, shipment_id: str, leg_index: int, delay_days: int, reason: str) -> RouteLeg:
        ship = self.shipments[shipment_id]
        leg = ship.legs[leg_index]
        leg.delay_days += max(0, int(delay_days))
        leg.delay_reason = reason
        leg.status = "delayed"
        ship.status = "delayed"
        return leg

    def advance_leg(self, shipment_id: str) -> str:
        ship = self.shipments[shipment_id]
        if not ship.legs:
            ship.status = "delivered"
            return ship.status
        if ship.current_leg_index < len(ship.legs):
            ship.legs[ship.current_leg_index].status = "completed"
            ship.current_leg_index += 1
        if ship.current_leg_index >= len(ship.legs):
            ship.status = "delivered"
        else:
            ship.legs[ship.current_leg_index].status = "in_transit"
            ship.status = "in_transit"
        return ship.status

    def log_cargo_damage(
        self,
        shipment_id: str,
        damaged_quantity: Decimal,
        description: str,
        day: int,
    ) -> DamageClaim:
        ship = self.shipments[shipment_id]
        dmg_qty = q_qty(damaged_quantity)
        if dmg_qty < Decimal("0") or dmg_qty > ship.quantity:
            raise ValueError("Damaged quantity must be between 0 and shipment quantity.")
        write_down = q_money(dmg_qty * ship.unit_price)
        ship.quantity = q_qty(ship.quantity - dmg_qty)
        ship.damage_write_down = q_money(ship.damage_write_down + write_down)
        self._claim_counter += 1
        claim = DamageClaim(
            claim_id=make_id("DMG", self._claim_counter),
            shipment_id=shipment_id,
            good_id=ship.good_id,
            damaged_quantity=dmg_qty,
            unit_value=ship.unit_price,
            write_down_amount=write_down,
            description=description,
            day=day,
        )
        self.damage_claims.append(claim)
        return claim

    def receive_inventory(self, warehouse_id: str, good_id: str, quantity: Decimal) -> Decimal:
        wh = self.inventory.setdefault(warehouse_id, {})
        new_qty = q_qty(wh.get(good_id, Decimal("0")) + D(quantity))
        wh[good_id] = new_qty
        return new_qty

    def withdraw_inventory(self, warehouse_id: str, good_id: str, quantity: Decimal) -> Decimal:
        wh = self.inventory.setdefault(warehouse_id, {})
        cur = wh.get(good_id, Decimal("0"))
        qty = q_qty(quantity)
        if cur < qty:
            raise ValueError(f"Insufficient inventory in {warehouse_id} for {good_id}: {cur} < {qty}")
        wh[good_id] = q_qty(cur - qty)
        return wh[good_id]

    def get_inventory(self, warehouse_id: str, good_id: str) -> Decimal:
        return q_qty(self.inventory.get(warehouse_id, {}).get(good_id, Decimal("0")))

    def to_dict(self) -> Dict[str, object]:
        return {
            "ship_counter": self._ship_counter,
            "leg_counter": self._leg_counter,
            "claim_counter": self._claim_counter,
            "shipments": {k: v.to_dict() for k, v in sorted(self.shipments.items())},
            "damage_claims": [c.to_dict() for c in self.damage_claims],
            "inventory": {
                wid: {gid: dec_to_str(qty) for gid, qty in sorted(items.items())}
                for wid, items in sorted(self.inventory.items())
            },
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self._ship_counter = int(data.get("ship_counter", 0))
        self._leg_counter = int(data.get("leg_counter", 0))
        self._claim_counter = int(data.get("claim_counter", 0))
        self.shipments = {k: Shipment.from_dict(v) for k, v in data.get("shipments", {}).items()}  # type: ignore[union-attr]
        self.damage_claims = [DamageClaim.from_dict(v) for v in data.get("damage_claims", [])]  # type: ignore[union-attr]
        self.inventory = {
            wid: {gid: q_qty(qty) for gid, qty in items.items()}  # type: ignore[union-attr]
            for wid, items in data.get("inventory", {}).items()  # type: ignore[union-attr]
        }
