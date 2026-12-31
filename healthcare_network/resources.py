"""Section F: Equipment & Resource Management with direct facility budget linkage."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import InsufficientStockError, InvalidTransitionError, SCHEMA_VERSION, money, money_to_str
from .facilities import HealthcareFacility


class ResourceCategory(str, Enum):
    CONSUMABLE = "consumable"
    DURABLE = "durable"


class EquipmentStatus(str, Enum):
    OPERATIONAL = "operational"
    UNDER_MAINTENANCE = "under_maintenance"
    OUT_OF_SERVICE = "out_of_service"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


@dataclass
class Supplier:
    supplier_id: str
    name: str
    categories: List[str] = field(default_factory=list)
    lead_time_days: int = 3
    reliability_score: float = 85.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "supplier_id": self.supplier_id,
            "name": self.name,
            "categories": list(self.categories),
            "lead_time_days": self.lead_time_days,
            "reliability_score": self.reliability_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Supplier":
        return cls(
            supplier_id=data["supplier_id"],
            name=data["name"],
            categories=list(data.get("categories", [])),
            lead_time_days=int(data.get("lead_time_days", 3)),
            reliability_score=float(data.get("reliability_score", 85.0)),
        )


@dataclass
class SupplyContract:
    contract_id: str
    facility_id: str
    supplier_id: str
    item_code: str
    unit_price: Decimal
    agreed_max_quantity: int
    discount_rate: Decimal = Decimal("0.00")
    active: bool = True

    def __post_init__(self) -> None:
        self.unit_price = money(self.unit_price)
        self.discount_rate = Decimal(str(self.discount_rate))

    def effective_unit_price(self) -> Decimal:
        factor = Decimal("1.00") - self.discount_rate
        return money(self.unit_price * factor)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "facility_id": self.facility_id,
            "supplier_id": self.supplier_id,
            "item_code": self.item_code,
            "unit_price": money_to_str(self.unit_price),
            "agreed_max_quantity": self.agreed_max_quantity,
            "discount_rate": str(self.discount_rate),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SupplyContract":
        return cls(
            contract_id=data["contract_id"],
            facility_id=data["facility_id"],
            supplier_id=data["supplier_id"],
            item_code=data["item_code"],
            unit_price=money(data["unit_price"]),
            agreed_max_quantity=int(data["agreed_max_quantity"]),
            discount_rate=Decimal(str(data.get("discount_rate", "0.00"))),
            active=bool(data.get("active", True)),
        )


@dataclass
class EquipmentItem:
    """Equipment or consumable item stored in a facility warehouse/department."""

    item_id: str
    facility_id: str
    department_id: str
    item_code: str
    name: str
    category: ResourceCategory
    quantity: int
    reorder_level: int
    unit_cost: Decimal
    utilization_capacity: int = 100
    current_utilization: int = 0
    status: EquipmentStatus = EquipmentStatus.OPERATIONAL
    maintenance_cost_total: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        if isinstance(self.category, str):
            self.category = ResourceCategory(self.category)
        if isinstance(self.status, str):
            self.status = EquipmentStatus(self.status)
        self.unit_cost = money(self.unit_cost)
        self.maintenance_cost_total = money(self.maintenance_cost_total)

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.reorder_level

    @property
    def utilization_ratio(self) -> float:
        if self.utilization_capacity <= 0:
            return 0.0
        return round((self.current_utilization / self.utilization_capacity) * 100.0, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "facility_id": self.facility_id,
            "department_id": self.department_id,
            "item_code": self.item_code,
            "name": self.name,
            "category": self.category.value,
            "quantity": self.quantity,
            "reorder_level": self.reorder_level,
            "unit_cost": money_to_str(self.unit_cost),
            "utilization_capacity": self.utilization_capacity,
            "current_utilization": self.current_utilization,
            "status": self.status.value,
            "maintenance_cost_total": money_to_str(self.maintenance_cost_total),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquipmentItem":
        return cls(
            item_id=data["item_id"],
            facility_id=data["facility_id"],
            department_id=data["department_id"],
            item_code=data["item_code"],
            name=data["name"],
            category=ResourceCategory(data["category"]),
            quantity=int(data["quantity"]),
            reorder_level=int(data["reorder_level"]),
            unit_cost=money(data["unit_cost"]),
            utilization_capacity=int(data.get("utilization_capacity", 100)),
            current_utilization=int(data.get("current_utilization", 0)),
            status=EquipmentStatus(data.get("status", "operational")),
            maintenance_cost_total=money(data.get("maintenance_cost_total", "0.00")),
        )


@dataclass
class PurchaseRequest:
    request_id: str
    facility_id: str
    item_id: str
    supplier_id: str
    quantity: int
    total_cost: Decimal
    status: str = "pending"  # pending, fulfilled, cancelled

    def __post_init__(self) -> None:
        self.total_cost = money(self.total_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "facility_id": self.facility_id,
            "item_id": self.item_id,
            "supplier_id": self.supplier_id,
            "quantity": self.quantity,
            "total_cost": money_to_str(self.total_cost),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PurchaseRequest":
        return cls(
            request_id=data["request_id"],
            facility_id=data["facility_id"],
            item_id=data["item_id"],
            supplier_id=data["supplier_id"],
            quantity=int(data["quantity"]),
            total_cost=money(data["total_cost"]),
            status=data.get("status", "pending"),
        )


@dataclass
class MaintenanceTicket:
    ticket_id: str
    facility_id: str
    item_id: str
    issue_summary: str
    estimated_cost: Decimal
    actual_cost: Decimal = Decimal("0.00")
    status: TicketStatus = TicketStatus.OPEN

    def __post_init__(self) -> None:
        self.estimated_cost = money(self.estimated_cost)
        self.actual_cost = money(self.actual_cost)
        if isinstance(self.status, str):
            self.status = TicketStatus(self.status)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "facility_id": self.facility_id,
            "item_id": self.item_id,
            "issue_summary": self.issue_summary,
            "estimated_cost": money_to_str(self.estimated_cost),
            "actual_cost": money_to_str(self.actual_cost),
            "status": self.status.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceTicket":
        return cls(
            ticket_id=data["ticket_id"],
            facility_id=data["facility_id"],
            item_id=data["item_id"],
            issue_summary=data["issue_summary"],
            estimated_cost=money(data["estimated_cost"]),
            actual_cost=money(data.get("actual_cost", "0.00")),
            status=TicketStatus(data.get("status", "open")),
        )


class ResourceManager:
    """Manages warehouse inventory, contracts, purchase requests, and repairs."""

    def __init__(self) -> None:
        self.items: Dict[str, EquipmentItem] = {}
        self.suppliers: Dict[str, Supplier] = {}
        self.contracts: Dict[str, SupplyContract] = {}
        self.purchase_requests: Dict[str, PurchaseRequest] = {}
        self.maintenance_tickets: Dict[str, MaintenanceTicket] = {}
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def add_supplier(self, supplier: Supplier) -> None:
        self.suppliers[supplier.supplier_id] = supplier

    def add_contract(self, contract: SupplyContract) -> None:
        self.contracts[contract.contract_id] = contract

    def add_item(self, item: EquipmentItem, facility: Optional[HealthcareFacility] = None) -> None:
        self.items[item.item_id] = item
        if facility is not None:
            facility.attach_equipment(item.item_id)

    def consume_item(self, item_id: str, amount: int) -> Dict[str, Any]:
        """Consume stock for consumables or record utilization for durable equipment."""
        if amount <= 0:
            raise ValueError("amount must be positive.")
        item = self.items[item_id]
        if item.category == ResourceCategory.CONSUMABLE:
            if item.quantity < amount:
                raise InsufficientStockError(
                    f"Consumable {item.name} ({item_id}) has {item.quantity}, needs {amount}."
                )
            item.quantity -= amount
            item.current_utilization = min(item.utilization_capacity, item.current_utilization + amount)
        else:
            if item.status != EquipmentStatus.OPERATIONAL:
                raise InvalidTransitionError(
                    f"Durable equipment {item.name} ({item_id}) is {item.status.value}."
                )
            item.current_utilization = min(item.utilization_capacity, item.current_utilization + amount)
        return {
            "item_id": item_id,
            "remaining_quantity": item.quantity,
            "low_stock": item.is_low_stock,
            "utilization_ratio": item.utilization_ratio,
        }

    def get_shortage_alerts(self, facility_id: Optional[str] = None) -> List[Dict[str, Any]]:
        alerts: List[Dict[str, Any]] = []
        for item in self.items.values():
            if facility_id and item.facility_id != facility_id:
                continue
            if item.is_low_stock:
                alerts.append({
                    "item_id": item.item_id,
                    "item_code": item.item_code,
                    "item_name": item.name,
                    "facility_id": item.facility_id,
                    "quantity": item.quantity,
                    "reorder_level": item.reorder_level,
                    "category": item.category.value,
                })
        return alerts

    def _resolve_unit_price(self, facility_id: str, supplier_id: str, item: EquipmentItem) -> Decimal:
        for contract in self.contracts.values():
            if (
                contract.active
                and contract.facility_id == facility_id
                and contract.supplier_id == supplier_id
                and contract.item_code == item.item_code
            ):
                return contract.effective_unit_price()
        return item.unit_cost

    def create_purchase_request(
        self,
        facility_id: str,
        item_id: str,
        supplier_id: str,
        quantity: int,
    ) -> PurchaseRequest:
        if quantity <= 0:
            raise ValueError("Purchase quantity must be positive.")
        item = self.items[item_id]
        unit_price = self._resolve_unit_price(facility_id, supplier_id, item)
        total_cost = money(unit_price * Decimal(quantity))
        req = PurchaseRequest(
            request_id=self._next_id("PO"),
            facility_id=facility_id,
            item_id=item_id,
            supplier_id=supplier_id,
            quantity=quantity,
            total_cost=total_cost,
        )
        self.purchase_requests[req.request_id] = req
        return req

    def fulfill_purchase_request(
        self,
        request_id: str,
        facility: HealthcareFacility,
    ) -> PurchaseRequest:
        req = self.purchase_requests[request_id]
        if req.status != "pending":
            raise InvalidTransitionError(f"Purchase request {request_id} is already {req.status}.")
        facility.deduct_funds(req.total_cost)
        item = self.items[req.item_id]
        item.quantity += req.quantity
        req.status = "fulfilled"
        return req

    def open_maintenance_ticket(
        self,
        item_id: str,
        issue_summary: str,
        estimated_cost: Decimal,
    ) -> MaintenanceTicket:
        item = self.items[item_id]
        item.status = EquipmentStatus.UNDER_MAINTENANCE
        ticket = MaintenanceTicket(
            ticket_id=self._next_id("MNT"),
            facility_id=item.facility_id,
            item_id=item_id,
            issue_summary=issue_summary,
            estimated_cost=money(estimated_cost),
            status=TicketStatus.OPEN,
        )
        self.maintenance_tickets[ticket.ticket_id] = ticket
        return ticket

    def resolve_maintenance_ticket(
        self,
        ticket_id: str,
        facility: HealthcareFacility,
        actual_cost: Optional[Decimal] = None,
    ) -> MaintenanceTicket:
        ticket = self.maintenance_tickets[ticket_id]
        if ticket.status == TicketStatus.RESOLVED:
            raise InvalidTransitionError(f"Ticket {ticket_id} is already resolved.")
        cost = money(actual_cost if actual_cost is not None else ticket.estimated_cost)
        facility.deduct_funds(cost)
        item = self.items[ticket.item_id]
        item.maintenance_cost_total = money(item.maintenance_cost_total + cost)
        item.status = EquipmentStatus.OPERATIONAL
        ticket.actual_cost = cost
        ticket.status = TicketStatus.RESOLVED
        return ticket

    def total_maintenance_cost(self, facility_id: Optional[str] = None) -> Decimal:
        total = Decimal("0.00")
        for item in self.items.values():
            if facility_id and item.facility_id != facility_id:
                continue
            total += item.maintenance_cost_total
        return money(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "items": {k: v.to_dict() for k, v in self.items.items()},
            "suppliers": {k: v.to_dict() for k, v in self.suppliers.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "purchase_requests": {k: v.to_dict() for k, v in self.purchase_requests.items()},
            "maintenance_tickets": {k: v.to_dict() for k, v in self.maintenance_tickets.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResourceManager":
        mgr = cls()
        mgr._seq = int(data.get("seq", 0))
        mgr.items = {k: EquipmentItem.from_dict(v) for k, v in data.get("items", {}).items()}
        mgr.suppliers = {k: Supplier.from_dict(v) for k, v in data.get("suppliers", {}).items()}
        mgr.contracts = {k: SupplyContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        mgr.purchase_requests = {
            k: PurchaseRequest.from_dict(v) for k, v in data.get("purchase_requests", {}).items()
        }
        mgr.maintenance_tickets = {
            k: MaintenanceTicket.from_dict(v) for k, v in data.get("maintenance_tickets", {}).items()
        }
        return mgr
