"""Section E: Handicrafts & Traditional Arts — 8 crafts, workshops, raw materials, export adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import GlobalTradeCustomsAdapter
from .models import ZERO, clamp_score, dec_str, require_positive, to_decimal


class CraftType(str, Enum):
    """The 8 traditional handicraft disciplines."""

    POTTERY = "pottery"
    WOODWORK = "woodwork"
    WEAVING_TEXTILES = "weaving_textiles"
    CARPET_WEAVING = "carpet_weaving"
    ARTISTIC_METALWORK = "artistic_metalwork"
    JEWELRY_MAKING = "jewelry_making"
    PAPER_ARTS = "paper_arts"
    DECORATIVE_ITEMS = "decorative_items"


@dataclass
class CraftItem:
    """Handcrafted item produced by an artisan workshop."""

    item_id: str
    name: str
    craft_type: CraftType
    workshop_id: str
    materials_used: List[str]
    unit_cost: Decimal
    unit_price: Decimal
    stock: int = 0
    description: str = ""

    def __post_init__(self) -> None:
        self.unit_cost = require_positive(self.unit_cost, "unit cost")
        self.unit_price = require_positive(self.unit_price, "unit price")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "craft_type": self.craft_type.value,
            "workshop_id": self.workshop_id,
            "materials_used": list(self.materials_used),
            "unit_cost": dec_str(self.unit_cost),
            "unit_price": dec_str(self.unit_price),
            "stock": self.stock,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CraftItem":
        return cls(
            item_id=data["item_id"],
            name=data["name"],
            craft_type=CraftType(data["craft_type"]),
            workshop_id=data["workshop_id"],
            materials_used=list(data.get("materials_used", [])),
            unit_cost=to_decimal(data["unit_cost"]),
            unit_price=to_decimal(data["unit_price"]),
            stock=int(data.get("stock", 0)),
            description=data.get("description", ""),
        )


@dataclass
class CraftWorkshop:
    """Artisan workshop with raw materials, skill training, shop sales, and export revenue."""

    workshop_id: str
    name: str
    craft_type: CraftType
    master_artisan: str
    skill_level: float = 50.0
    raw_materials: Dict[str, int] = field(default_factory=dict)
    shop_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    export_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    material_expenses: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.skill_level = clamp_score(self.skill_level)
        self.shop_revenue = to_decimal(self.shop_revenue)
        self.export_revenue = to_decimal(self.export_revenue)
        self.material_expenses = to_decimal(self.material_expenses)

    def buy_materials(self, material_name: str, quantity: int, unit_cost: Decimal) -> Decimal:
        if quantity <= 0:
            raise ValueError("Material quantity must be positive")
        cost = to_decimal(require_positive(unit_cost, "material unit cost") * quantity)
        self.raw_materials[material_name] = self.raw_materials.get(material_name, 0) + quantity
        self.material_expenses = to_decimal(self.material_expenses + cost)
        return cost

    def train_apprentice(self, hours: int) -> float:
        if hours <= 0:
            raise ValueError("Hours must be positive")
        gain = min(15.0, round(hours * 0.4, 2))
        self.skill_level = clamp_score(self.skill_level + gain)
        return self.skill_level

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workshop_id": self.workshop_id,
            "name": self.name,
            "craft_type": self.craft_type.value,
            "master_artisan": self.master_artisan,
            "skill_level": self.skill_level,
            "raw_materials": dict(self.raw_materials),
            "shop_revenue": dec_str(self.shop_revenue),
            "export_revenue": dec_str(self.export_revenue),
            "material_expenses": dec_str(self.material_expenses),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CraftWorkshop":
        return cls(
            workshop_id=data["workshop_id"],
            name=data["name"],
            craft_type=CraftType(data["craft_type"]),
            master_artisan=data["master_artisan"],
            skill_level=float(data.get("skill_level", 50.0)),
            raw_materials=dict(data.get("raw_materials", {})),
            shop_revenue=to_decimal(data.get("shop_revenue", "0.00")),
            export_revenue=to_decimal(data.get("export_revenue", "0.00")),
            material_expenses=to_decimal(data.get("material_expenses", "0.00")),
        )


class HandicraftsSystem:
    """Manages 8 traditional crafts, custom orders, exhibitions, and export hooks."""

    def __init__(self, trade_adapter: Optional[GlobalTradeCustomsAdapter] = None) -> None:
        self.workshops: Dict[str, CraftWorkshop] = {}
        self.items: Dict[str, CraftItem] = {}
        self.exhibitions: List[Dict[str, str]] = []
        self.custom_orders: List[Dict[str, str]] = []
        self.exports: List[Dict[str, Any]] = []
        self.trade_adapter = trade_adapter

    def register_workshop(self, workshop: CraftWorkshop) -> CraftWorkshop:
        self.workshops[workshop.workshop_id] = workshop
        return workshop

    def produce_item(self, item: CraftItem, quantity: int) -> CraftItem:
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        workshop = self.workshops[item.workshop_id]
        for mat in item.materials_used:
            avail = workshop.raw_materials.get(mat, 0)
            if avail < quantity:
                raise ValueError(f"Workshop {workshop.name} lacks '{mat}' ({avail} < {quantity})")
        for mat in item.materials_used:
            workshop.raw_materials[mat] -= quantity
        item.stock += quantity
        self.items[item.item_id] = item
        return item

    def sell_in_shop(self, item_id: str, quantity: int = 1) -> Decimal:
        item = self.items[item_id]
        if quantity <= 0 or item.stock < quantity:
            raise ValueError(f"Cannot sell {quantity} of {item.name}")
        revenue = to_decimal(item.unit_price * quantity)
        item.stock -= quantity
        workshop = self.workshops[item.workshop_id]
        workshop.shop_revenue = to_decimal(workshop.shop_revenue + revenue)
        return revenue

    def place_custom_order(self, order_id: str, workshop_id: str, item_desc: str, price: Decimal) -> Dict[str, str]:
        workshop = self.workshops[workshop_id]
        fee = require_positive(price, "custom order price")
        workshop.shop_revenue = to_decimal(workshop.shop_revenue + fee)
        order = {
            "order_id": order_id,
            "workshop_id": workshop_id,
            "item_desc": item_desc,
            "price": dec_str(fee),
        }
        self.custom_orders.append(order)
        return order

    def host_sales_exhibition(self, title: str, workshop_ids: List[str], sales_total: Decimal) -> Dict[str, str]:
        total = require_positive(sales_total, "exhibition sales")
        per_workshop = to_decimal(total / max(1, len(workshop_ids)))
        for wid in workshop_ids:
            if wid in self.workshops:
                self.workshops[wid].shop_revenue = to_decimal(self.workshops[wid].shop_revenue + per_workshop)
        rec = {"title": title, "sales_total": dec_str(total), "participants": str(len(workshop_ids))}
        self.exhibitions.append(rec)
        return rec

    def export_item(
        self,
        shipment_id: str,
        item_id: str,
        quantity: int,
        destination_region: str,
        export_markup: Decimal = Decimal("1.25"),
    ) -> Dict[str, Any]:
        """Export handcrafted goods via `global_trade_customs/` adapter hook."""
        item = self.items[item_id]
        if quantity <= 0 or item.stock < quantity:
            raise ValueError(f"Insufficient stock to export {quantity} of {item.name}")
        revenue = to_decimal(item.unit_price * quantity * to_decimal(export_markup))
        item.stock -= quantity
        workshop = self.workshops[item.workshop_id]
        workshop.export_revenue = to_decimal(workshop.export_revenue + revenue)

        customs_result = {"status": "no_adapter", "shipment_id": shipment_id}
        if self.trade_adapter:
            customs_result = self.trade_adapter.declare_handicraft_export(
                shipment_id=shipment_id,
                craft_type=item.craft_type.value,
                item_name=item.name,
                quantity=quantity,
                declared_value=revenue,
                destination_region=destination_region,
            )

        record = {
            "shipment_id": shipment_id,
            "item_id": item_id,
            "item_name": item.name,
            "craft_type": item.craft_type.value,
            "quantity": quantity,
            "destination_region": destination_region,
            "revenue": dec_str(revenue),
            "customs": customs_result,
        }
        self.exports.append(record)
        return record

    def total_export_revenue(self) -> Decimal:
        total = ZERO
        for w in self.workshops.values():
            total = to_decimal(total + w.export_revenue)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workshops": {k: v.to_dict() for k, v in self.workshops.items()},
            "items": {k: v.to_dict() for k, v in self.items.items()},
            "exhibitions": list(self.exhibitions),
            "custom_orders": list(self.custom_orders),
            "exports": list(self.exports),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HandicraftsSystem":
        sys = cls()
        for k, v in data.get("workshops", {}).items():
            sys.workshops[k] = CraftWorkshop.from_dict(v)
        for k, v in data.get("items", {}).items():
            sys.items[k] = CraftItem.from_dict(v)
        sys.exhibitions = list(data.get("exhibitions", []))
        sys.custom_orders = list(data.get("custom_orders", []))
        sys.exports = list(data.get("exports", []))
        return sys
