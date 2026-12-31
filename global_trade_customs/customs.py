"""Section E: Customs simulation.

Models land, airport, and seaport customs checkpoints with staff,
inbound/outbound shipment logs, customs declarations, fictional commercial documents,
in-world duties/fees (Decimal), inspection status, approve/reject workflow,
wait time, processing capacity limits, bonded/temporary warehouse,
performance reports, and logistics linkage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .models import D, ZERO, dec_to_str, make_id, q_money, q_qty, q_rate

CHECKPOINT_KINDS = ("land", "airport", "seaport")


@dataclass
class BondedItem:
    item_id: str
    declaration_id: str
    good_id: str
    quantity: Decimal
    declared_value: Decimal
    currency: str
    stored_day: int
    daily_storage_fee: Decimal = Decimal("5.00")

    def storage_fee_for_days(self, days: int) -> Decimal:
        return q_money(self.daily_storage_fee * Decimal(max(0, days)))

    def to_dict(self) -> Dict[str, object]:
        return {
            "item_id": self.item_id,
            "declaration_id": self.declaration_id,
            "good_id": self.good_id,
            "quantity": dec_to_str(self.quantity),
            "declared_value": dec_to_str(self.declared_value),
            "currency": self.currency,
            "stored_day": self.stored_day,
            "daily_storage_fee": dec_to_str(self.daily_storage_fee),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "BondedItem":
        return cls(
            item_id=str(data["item_id"]),
            declaration_id=str(data["declaration_id"]),
            good_id=str(data["good_id"]),
            quantity=q_qty(data["quantity"]),
            declared_value=q_money(data["declared_value"]),
            currency=str(data["currency"]),
            stored_day=int(data["stored_day"]),
            daily_storage_fee=q_money(data.get("daily_storage_fee", "5.00")),
        )


@dataclass
class CustomsDeclaration:
    declaration_id: str
    checkpoint_id: str
    shipment_id: str
    direction: str  # "inbound" or "outbound"
    good_id: str
    quantity: Decimal
    declared_value: Decimal
    currency: str
    commercial_docs: List[str]  # e.g., ["commercial_invoice", "packing_list", "bill_of_lading"]
    duty_rate: Decimal
    duty_amount: Decimal
    processing_fee: Decimal
    day_submitted: int
    inspection_status: str = "pending"  # pending | inspecting | approved | rejected | bonded
    rejection_reason: str = ""
    wait_hours: Decimal = Decimal("0.00")

    @property
    def total_fees(self) -> Decimal:
        return q_money(self.duty_amount + self.processing_fee)

    def to_dict(self) -> Dict[str, object]:
        return {
            "declaration_id": self.declaration_id,
            "checkpoint_id": self.checkpoint_id,
            "shipment_id": self.shipment_id,
            "direction": self.direction,
            "good_id": self.good_id,
            "quantity": dec_to_str(self.quantity),
            "declared_value": dec_to_str(self.declared_value),
            "currency": self.currency,
            "commercial_docs": list(self.commercial_docs),
            "duty_rate": dec_to_str(self.duty_rate),
            "duty_amount": dec_to_str(self.duty_amount),
            "processing_fee": dec_to_str(self.processing_fee),
            "total_fees": dec_to_str(self.total_fees),
            "day_submitted": self.day_submitted,
            "inspection_status": self.inspection_status,
            "rejection_reason": self.rejection_reason,
            "wait_hours": dec_to_str(self.wait_hours),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CustomsDeclaration":
        return cls(
            declaration_id=str(data["declaration_id"]),
            checkpoint_id=str(data["checkpoint_id"]),
            shipment_id=str(data["shipment_id"]),
            direction=str(data["direction"]),
            good_id=str(data["good_id"]),
            quantity=q_qty(data["quantity"]),
            declared_value=q_money(data["declared_value"]),
            currency=str(data["currency"]),
            commercial_docs=[str(x) for x in data.get("commercial_docs", [])],  # type: ignore[union-attr]
            duty_rate=q_rate(data["duty_rate"]),
            duty_amount=q_money(data["duty_amount"]),
            processing_fee=q_money(data["processing_fee"]),
            day_submitted=int(data["day_submitted"]),
            inspection_status=str(data.get("inspection_status", "pending")),
            rejection_reason=str(data.get("rejection_reason", "")),
            wait_hours=q_money(data.get("wait_hours", "0.00")),
        )


@dataclass
class CustomsCheckpoint:
    checkpoint_id: str
    country_id: str
    name: str
    kind: str  # "land", "airport", "seaport"
    staff_count: int
    daily_capacity: int
    base_processing_fee: Decimal
    base_wait_hours: Decimal
    processed_today: int = 0
    total_approved: int = 0
    total_rejected: int = 0
    total_fees_collected: Decimal = ZERO
    inbound_log: List[str] = field(default_factory=list)
    outbound_log: List[str] = field(default_factory=list)
    bonded_warehouse: Dict[str, BondedItem] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.kind not in CHECKPOINT_KINDS:
            raise ValueError(f"Unsupported checkpoint kind: {self.kind}")
        self.base_processing_fee = q_money(self.base_processing_fee)
        self.base_wait_hours = q_money(self.base_wait_hours)

    @property
    def current_wait_hours(self) -> Decimal:
        """Dynamic wait time scales up as checkpoint approaches or exceeds capacity."""
        if self.daily_capacity <= 0:
            return q_money(self.base_wait_hours * Decimal("3"))
        util = Decimal(self.processed_today) / Decimal(self.daily_capacity)
        factor = Decimal("1.00") + (util * Decimal("1.50"))
        if self.processed_today >= self.daily_capacity:
            factor += Decimal("1.00")
        return q_money(self.base_wait_hours * factor)

    @property
    def has_capacity(self) -> bool:
        return self.processed_today < self.daily_capacity

    def reset_daily_counter(self) -> None:
        self.processed_today = 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "checkpoint_id": self.checkpoint_id,
            "country_id": self.country_id,
            "name": self.name,
            "kind": self.kind,
            "staff_count": self.staff_count,
            "daily_capacity": self.daily_capacity,
            "base_processing_fee": dec_to_str(self.base_processing_fee),
            "base_wait_hours": dec_to_str(self.base_wait_hours),
            "current_wait_hours": dec_to_str(self.current_wait_hours),
            "processed_today": self.processed_today,
            "total_approved": self.total_approved,
            "total_rejected": self.total_rejected,
            "total_fees_collected": dec_to_str(self.total_fees_collected),
            "inbound_log": list(self.inbound_log),
            "outbound_log": list(self.outbound_log),
            "bonded_warehouse": {k: v.to_dict() for k, v in sorted(self.bonded_warehouse.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CustomsCheckpoint":
        return cls(
            checkpoint_id=str(data["checkpoint_id"]),
            country_id=str(data["country_id"]),
            name=str(data["name"]),
            kind=str(data["kind"]),
            staff_count=int(data["staff_count"]),
            daily_capacity=int(data["daily_capacity"]),
            base_processing_fee=q_money(data["base_processing_fee"]),
            base_wait_hours=q_money(data["base_wait_hours"]),
            processed_today=int(data.get("processed_today", 0)),
            total_approved=int(data.get("total_approved", 0)),
            total_rejected=int(data.get("total_rejected", 0)),
            total_fees_collected=q_money(data.get("total_fees_collected", "0.00")),
            inbound_log=[str(x) for x in data.get("inbound_log", [])],  # type: ignore[union-attr]
            outbound_log=[str(x) for x in data.get("outbound_log", [])],  # type: ignore[union-attr]
            bonded_warehouse={
                k: BondedItem.from_dict(v)
                for k, v in data.get("bonded_warehouse", {}).items()  # type: ignore[union-attr]
            },
        )


class CustomsAuthority:
    """Manages customs checkpoints, declarations, inspections, and bonded warehouses."""

    def __init__(self) -> None:
        self.checkpoints: Dict[str, CustomsCheckpoint] = {}
        self.declarations: Dict[str, CustomsDeclaration] = {}
        self._decl_counter = 0
        self._bond_counter = 0

    def register_checkpoint(self, checkpoint: CustomsCheckpoint) -> CustomsCheckpoint:
        self.checkpoints[checkpoint.checkpoint_id] = checkpoint
        return checkpoint

    def seed_default_checkpoints(self) -> None:
        defaults = [
            CustomsCheckpoint("CUS-ARI-SEA", "ARI", "Ariana Central Seaport Customs", "seaport", 42, 6, Decimal("35.00"), Decimal("8.00")),
            CustomsCheckpoint("CUS-ARI-AIR", "ARI", "Ariana Sky Cargo Customs", "airport", 28, 8, Decimal("55.00"), Decimal("3.00")),
            CustomsCheckpoint("CUS-ARI-LND", "ARI", "Ariana East Rail-Road Gate", "land", 18, 4, Decimal("22.00"), Decimal("5.00")),
            CustomsCheckpoint("CUS-VEL-SEA", "VEL", "Port Veloria Maritime Customs", "seaport", 50, 10, Decimal("40.00"), Decimal("6.00")),
            CustomsCheckpoint("CUS-VEL-AIR", "VEL", "Veloria International Air Customs", "airport", 32, 8, Decimal("60.00"), Decimal("2.50")),
            CustomsCheckpoint("CUS-SOL-SEA", "SOL", "Solis Harbor Customs", "seaport", 36, 7, Decimal("30.00"), Decimal("7.00")),
            CustomsCheckpoint("CUS-SOL-LND", "SOL", "Solis Corridor Land Customs", "land", 20, 5, Decimal("20.00"), Decimal("4.50")),
        ]
        for cp in defaults:
            self.register_checkpoint(cp)

    def submit_declaration(
        self,
        checkpoint_id: str,
        shipment_id: str,
        direction: str,
        good_id: str,
        quantity: Decimal,
        declared_value: Decimal,
        currency: str,
        commercial_docs: List[str],
        duty_rate: Decimal,
        day: int,
    ) -> CustomsDeclaration:
        cp = self.checkpoints[checkpoint_id]
        self._decl_counter += 1
        d_val = q_money(declared_value)
        d_rate = q_rate(duty_rate)
        duty_amt = q_money(d_val * d_rate)
        wait_h = cp.current_wait_hours
        decl = CustomsDeclaration(
            declaration_id=make_id("DEC", self._decl_counter),
            checkpoint_id=checkpoint_id,
            shipment_id=shipment_id,
            direction=direction,
            good_id=good_id,
            quantity=q_qty(quantity),
            declared_value=d_val,
            currency=currency,
            commercial_docs=list(commercial_docs),
            duty_rate=d_rate,
            duty_amount=duty_amt,
            processing_fee=cp.base_processing_fee,
            day_submitted=day,
            inspection_status="inspecting",
            wait_hours=wait_h,
        )
        self.declarations[decl.declaration_id] = decl
        if direction == "inbound":
            cp.inbound_log.append(decl.declaration_id)
        else:
            cp.outbound_log.append(decl.declaration_id)
        return decl

    def process_declaration(
        self,
        declaration_id: str,
        approve: Optional[bool] = None,
        reason: str = "",
        day: int = 0,
    ) -> CustomsDeclaration:
        """Inspect and approve/reject a declaration; overflow moves to bonded warehouse."""
        decl = self.declarations[declaration_id]
        cp = self.checkpoints[decl.checkpoint_id]
        required_docs = {"commercial_invoice", "packing_list"}
        has_docs = required_docs.issubset(set(decl.commercial_docs))

        if not cp.has_capacity:
            # Put into bonded temporary warehouse because daily capacity is full
            decl.inspection_status = "bonded"
            decl.rejection_reason = "Capacity exceeded; moved to bonded warehouse"
            self.store_in_bonded(decl.declaration_id, day=day or decl.day_submitted)
            return decl

        decision = approve if approve is not None else has_docs
        if decision and has_docs:
            decl.inspection_status = "approved"
            cp.processed_today += 1
            cp.total_approved += 1
            cp.total_fees_collected = q_money(cp.total_fees_collected + decl.total_fees)
        else:
            decl.inspection_status = "rejected"
            decl.rejection_reason = reason or "Missing required commercial documents"
            cp.processed_today += 1
            cp.total_rejected += 1
        return decl

    def store_in_bonded(
        self,
        declaration_id: str,
        day: int,
        daily_storage_fee: Decimal = Decimal("5.00"),
    ) -> BondedItem:
        decl = self.declarations[declaration_id]
        cp = self.checkpoints[decl.checkpoint_id]
        self._bond_counter += 1
        item = BondedItem(
            item_id=make_id("BND", self._bond_counter),
            declaration_id=declaration_id,
            good_id=decl.good_id,
            quantity=decl.quantity,
            declared_value=decl.declared_value,
            currency=decl.currency,
            stored_day=day,
            daily_storage_fee=q_money(daily_storage_fee),
        )
        cp.bonded_warehouse[item.item_id] = item
        decl.inspection_status = "bonded"
        return item

    def release_from_bonded(self, checkpoint_id: str, item_id: str, release_day: int) -> Decimal:
        """Release item from bonded warehouse and return accrued storage fee."""
        cp = self.checkpoints[checkpoint_id]
        item = cp.bonded_warehouse.pop(item_id)
        days_stored = max(0, release_day - item.stored_day)
        fee = item.storage_fee_for_days(days_stored)
        cp.total_fees_collected = q_money(cp.total_fees_collected + fee)
        decl = self.declarations.get(item.declaration_id)
        if decl:
            decl.inspection_status = "approved"
        return fee

    def reset_all_daily_counters(self) -> None:
        for cp in self.checkpoints.values():
            cp.reset_daily_counter()

    def performance_report(self, checkpoint_id: str) -> Dict[str, object]:
        cp = self.checkpoints[checkpoint_id]
        return {
            "checkpoint_id": cp.checkpoint_id,
            "name": cp.name,
            "kind": cp.kind,
            "staff_count": cp.staff_count,
            "processed_today": cp.processed_today,
            "daily_capacity": cp.daily_capacity,
            "current_wait_hours": dec_to_str(cp.current_wait_hours),
            "total_approved": cp.total_approved,
            "total_rejected": cp.total_rejected,
            "bonded_count": len(cp.bonded_warehouse),
            "total_fees_collected": dec_to_str(cp.total_fees_collected),
        }

    def to_dict(self) -> Dict[str, object]:
        return {
            "decl_counter": self._decl_counter,
            "bond_counter": self._bond_counter,
            "checkpoints": {k: v.to_dict() for k, v in sorted(self.checkpoints.items())},
            "declarations": {k: v.to_dict() for k, v in sorted(self.declarations.items())},
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self._decl_counter = int(data.get("decl_counter", 0))
        self._bond_counter = int(data.get("bond_counter", 0))
        self.checkpoints = {k: CustomsCheckpoint.from_dict(v) for k, v in data.get("checkpoints", {}).items()}  # type: ignore[union-attr]
        self.declarations = {k: CustomsDeclaration.from_dict(v) for k, v in data.get("declarations", {}).items()}  # type: ignore[union-attr]
