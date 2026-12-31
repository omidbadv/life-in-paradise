"""Section D: Materials & Building Market (15 materials, supply chain, invoices, shortages, freight)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from .core import dec_to_str, money, pick_text, str_to_dec


class MaterialType(str, Enum):
    CEMENT = "cement"
    STEEL = "steel"
    CONCRETE = "concrete"
    BRICK = "brick"
    STONE = "stone"
    GLASS = "glass"
    WOOD = "wood"
    INSULATION = "insulation"
    PAINT = "paint"
    ELECTRICAL_EQUIPMENT = "electrical_equipment"
    PLUMBING_EQUIPMENT = "plumbing_equipment"
    HVAC = "hvac"
    DOORS_WINDOWS = "doors_windows"
    FACADE_MATERIALS = "facade_materials"
    SAFETY_EQUIPMENT = "safety_equipment"


class SupplyChainRole(str, Enum):
    FACTORY = "factory"
    WHOLESALER = "wholesaler"
    RETAILER = "retailer"
    WAREHOUSE = "warehouse"
    SUPPLIER = "supplier"


MATERIAL_SPECS: dict[MaterialType, dict[str, str | Decimal]] = {
    MaterialType.CEMENT: {"en": "Cement", "fa": "سیمان", "unit": "ton", "base_price": Decimal("115.00")},
    MaterialType.STEEL: {"en": "Steel", "fa": "فولاد / میلگرد", "unit": "ton", "base_price": Decimal("880.00")},
    MaterialType.CONCRETE: {"en": "Ready-Mix Concrete", "fa": "بتن آماده", "unit": "m3", "base_price": Decimal("95.00")},
    MaterialType.BRICK: {"en": "Brick", "fa": "آجر", "unit": "pallet", "base_price": Decimal("68.00")},
    MaterialType.STONE: {"en": "Stone", "fa": "سنگ", "unit": "m2", "base_price": Decimal("42.00")},
    MaterialType.GLASS: {"en": "Glass", "fa": "شیشه", "unit": "m2", "base_price": Decimal("55.00")},
    MaterialType.WOOD: {"en": "Wood / Timber", "fa": "چوب", "unit": "m3", "base_price": Decimal("320.00")},
    MaterialType.INSULATION: {"en": "Insulation", "fa": "عایق", "unit": "roll", "base_price": Decimal("48.00")},
    MaterialType.PAINT: {"en": "Paint", "fa": "رنگ", "unit": "drum", "base_price": Decimal("72.00")},
    MaterialType.ELECTRICAL_EQUIPMENT: {"en": "Electrical Equipment", "fa": "تجهیزات برقی", "unit": "kit", "base_price": Decimal("420.00")},
    MaterialType.PLUMBING_EQUIPMENT: {"en": "Plumbing Equipment", "fa": "تجهیزات لوله‌کشی", "unit": "kit", "base_price": Decimal("360.00")},
    MaterialType.HVAC: {"en": "HVAC System", "fa": "سیستم تهویه مطبوع", "unit": "unit", "base_price": Decimal("1250.00")},
    MaterialType.DOORS_WINDOWS: {"en": "Doors & Windows", "fa": "درب و پنجره", "unit": "set", "base_price": Decimal("290.00")},
    MaterialType.FACADE_MATERIALS: {"en": "Facade Materials", "fa": "مصالح نما", "unit": "m2", "base_price": Decimal("64.00")},
    MaterialType.SAFETY_EQUIPMENT: {"en": "General Safety Equipment", "fa": "تجهیزات ایمنی عمومی", "unit": "kit", "base_price": Decimal("140.00")},
}


@dataclass
class SupplyChainNode:
    """Represents a factory, wholesaler, retailer, warehouse, or supplier."""

    node_id: str
    name: str
    role: SupplyChainRole
    location: str
    freight_rate_per_unit: Decimal = Decimal("4.50")

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = SupplyChainRole(self.role)
        self.freight_rate_per_unit = money(self.freight_rate_per_unit)

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "role": self.role.value,
            "location": self.location,
            "freight_rate_per_unit": dec_to_str(self.freight_rate_per_unit),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SupplyChainNode":
        return cls(
            node_id=data["node_id"],
            name=data["name"],
            role=SupplyChainRole(data["role"]),
            location=data["location"],
            freight_rate_per_unit=str_to_dec(data.get("freight_rate_per_unit", "4.50")),
        )


@dataclass
class MaterialInvoice:
    """Invoice generated for a fulfilled purchase order."""

    invoice_id: str
    po_id: str
    project_id: str
    supplier_node_id: str
    material: MaterialType
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    freight_cost: Decimal
    total: Decimal

    def __post_init__(self) -> None:
        if isinstance(self.material, str):
            self.material = MaterialType(self.material)
        self.unit_price = money(self.unit_price)
        self.subtotal = money(self.subtotal)
        self.freight_cost = money(self.freight_cost)
        self.total = money(self.total)

    def to_dict(self) -> dict:
        return {
            "invoice_id": self.invoice_id,
            "po_id": self.po_id,
            "project_id": self.project_id,
            "supplier_node_id": self.supplier_node_id,
            "material": self.material.value,
            "quantity": self.quantity,
            "unit_price": dec_to_str(self.unit_price),
            "subtotal": dec_to_str(self.subtotal),
            "freight_cost": dec_to_str(self.freight_cost),
            "total": dec_to_str(self.total),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MaterialInvoice":
        return cls(
            invoice_id=data["invoice_id"],
            po_id=data["po_id"],
            project_id=data["project_id"],
            supplier_node_id=data["supplier_node_id"],
            material=MaterialType(data["material"]),
            quantity=int(data["quantity"]),
            unit_price=str_to_dec(data["unit_price"]),
            subtotal=str_to_dec(data["subtotal"]),
            freight_cost=str_to_dec(data["freight_cost"]),
            total=str_to_dec(data["total"]),
        )


@dataclass
class PurchaseOrder:
    po_id: str
    project_id: str
    supplier_node_id: str
    material: MaterialType
    requested_qty: int
    delivered_qty: int
    unit_price: Decimal
    freight_cost: Decimal
    status: str  # fulfilled, backordered, shortage
    invoice_id: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.material, str):
            self.material = MaterialType(self.material)
        self.unit_price = money(self.unit_price)
        self.freight_cost = money(self.freight_cost)

    def to_dict(self) -> dict:
        return {
            "po_id": self.po_id,
            "project_id": self.project_id,
            "supplier_node_id": self.supplier_node_id,
            "material": self.material.value,
            "requested_qty": self.requested_qty,
            "delivered_qty": self.delivered_qty,
            "unit_price": dec_to_str(self.unit_price),
            "freight_cost": dec_to_str(self.freight_cost),
            "status": self.status,
            "invoice_id": self.invoice_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PurchaseOrder":
        return cls(
            po_id=data["po_id"],
            project_id=data["project_id"],
            supplier_node_id=data["supplier_node_id"],
            material=MaterialType(data["material"]),
            requested_qty=int(data["requested_qty"]),
            delivered_qty=int(data["delivered_qty"]),
            unit_price=str_to_dec(data["unit_price"]),
            freight_cost=str_to_dec(data["freight_cost"]),
            status=data["status"],
            invoice_id=data.get("invoice_id"),
        )


class MaterialMarket:
    """Tracks prices, stock levels, supply-chain nodes, purchase orders, and invoices."""

    def __init__(self) -> None:
        self.prices: dict[MaterialType, Decimal] = {
            m: money(spec["base_price"]) for m, spec in MATERIAL_SPECS.items()
        }
        self.stock: dict[MaterialType, int] = {m: 2000 for m in MaterialType}
        self.nodes: dict[str, SupplyChainNode] = {}
        self.purchase_orders: list[PurchaseOrder] = []
        self.invoices: list[MaterialInvoice] = []
        self.price_history: list[dict[str, str]] = []
        self._po_seq = 1
        self._inv_seq = 1

    def label(self, material: MaterialType, lang: str = "en") -> str:
        spec = MATERIAL_SPECS[material]
        return pick_text(lang, str(spec["en"]), str(spec["fa"]))

    def register_node(self, node: SupplyChainNode) -> None:
        self.nodes[node.node_id] = node

    def apply_price_change(self, material: MaterialType, pct_change: Decimal, reason: str = "") -> Decimal:
        """Adjust material unit price by a percentage (e.g. Decimal('12.5') for +12.5%)."""
        old_price = self.prices[material]
        factor = Decimal("1.00") + (Decimal(str(pct_change)) / Decimal("100.00"))
        new_price = money(max(Decimal("1.00"), old_price * factor))
        self.prices[material] = new_price
        self.price_history.append(
            {
                "material": material.value,
                "old_price": dec_to_str(old_price),
                "new_price": dec_to_str(new_price),
                "pct_change": str(pct_change),
                "reason": reason,
            }
        )
        return new_price

    def restock(self, material: MaterialType, qty: int) -> int:
        self.stock[material] = self.stock.get(material, 0) + max(0, int(qty))
        return self.stock[material]

    def set_stock(self, material: MaterialType, qty: int) -> None:
        self.stock[material] = max(0, int(qty))

    def place_order(
        self,
        project_id: str,
        material: MaterialType,
        qty: int,
        supplier_node_id: str | None = None,
        distance_km: int = 25,
    ) -> tuple[PurchaseOrder, MaterialInvoice | None, int]:
        """Fulfill a material order. Returns (purchase_order, invoice_or_none, shortage_qty)."""
        node = None
        if supplier_node_id and supplier_node_id in self.nodes:
            node = self.nodes[supplier_node_id]
        elif self.nodes:
            node = next(iter(self.nodes.values()))
        node_id = node.node_id if node else "SUP-DEFAULT"
        rate = node.freight_rate_per_unit if node else Decimal("4.50")

        available = self.stock.get(material, 0)
        delivered = min(available, qty)
        shortage = max(0, qty - delivered)
        self.stock[material] = available - delivered

        unit_price = self.prices[material]
        freight_cost = money(
            (Decimal(delivered) * rate) + (Decimal(distance_km) * Decimal("2.25") if delivered > 0 else Decimal("0.00"))
        )
        po_id = f"PO-{self._po_seq:04d}"
        self._po_seq += 1

        status = "fulfilled" if shortage == 0 else ("shortage" if delivered > 0 else "backordered")
        invoice: MaterialInvoice | None = None
        invoice_id: str | None = None
        if delivered > 0:
            subtotal = money(unit_price * Decimal(delivered))
            total = money(subtotal + freight_cost)
            invoice_id = f"INV-{self._inv_seq:04d}"
            self._inv_seq += 1
            invoice = MaterialInvoice(
                invoice_id=invoice_id,
                po_id=po_id,
                project_id=project_id,
                supplier_node_id=node_id,
                material=material,
                quantity=delivered,
                unit_price=unit_price,
                subtotal=subtotal,
                freight_cost=freight_cost,
                total=total,
            )
            self.invoices.append(invoice)

        po = PurchaseOrder(
            po_id=po_id,
            project_id=project_id,
            supplier_node_id=node_id,
            material=material,
            requested_qty=qty,
            delivered_qty=delivered,
            unit_price=unit_price,
            freight_cost=freight_cost,
            status=status,
            invoice_id=invoice_id,
        )
        self.purchase_orders.append(po)
        return po, invoice, shortage

    def consume_for_project(
        self,
        project_id: str,
        requirements: dict[MaterialType, int],
        supplier_node_id: str | None = None,
    ) -> dict:
        """Order & consume a batch of materials; returns cost, shortages, and invoices."""
        total_material_cost = Decimal("0.00")
        total_freight_cost = Decimal("0.00")
        shortages: dict[MaterialType, int] = {}
        invoices: list[MaterialInvoice] = []
        orders: list[PurchaseOrder] = []

        for material, qty in requirements.items():
            po, inv, shortage = self.place_order(project_id, material, qty, supplier_node_id)
            orders.append(po)
            if inv:
                invoices.append(inv)
                total_material_cost += inv.subtotal
                total_freight_cost += inv.freight_cost
            if shortage > 0:
                shortages[material] = shortage

        return {
            "material_cost": money(total_material_cost),
            "freight_cost": money(total_freight_cost),
            "total_cost": money(total_material_cost + total_freight_cost),
            "shortages": shortages,
            "invoices": invoices,
            "orders": orders,
        }

    def to_dict(self) -> dict:
        return {
            "prices": {m.value: dec_to_str(p) for m, p in self.prices.items()},
            "stock": {m.value: q for m, q in self.stock.items()},
            "nodes": {k: v.to_dict() for k, v in self.nodes.items()},
            "purchase_orders": [p.to_dict() for p in self.purchase_orders],
            "invoices": [i.to_dict() for i in self.invoices],
            "price_history": list(self.price_history),
            "po_seq": self._po_seq,
            "inv_seq": self._inv_seq,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MaterialMarket":
        market = cls()
        for k, v in data.get("prices", {}).items():
            market.prices[MaterialType(k)] = str_to_dec(v)
        for k, v in data.get("stock", {}).items():
            market.stock[MaterialType(k)] = int(v)
        market.nodes = {k: SupplyChainNode.from_dict(v) for k, v in data.get("nodes", {}).items()}
        market.purchase_orders = [PurchaseOrder.from_dict(p) for p in data.get("purchase_orders", [])]
        market.invoices = [MaterialInvoice.from_dict(i) for i in data.get("invoices", [])]
        market.price_history = list(data.get("price_history", []))
        market._po_seq = int(data.get("po_seq", 1))
        market._inv_seq = int(data.get("inv_seq", 1))
        return market


def build_default_market() -> MaterialMarket:
    """Create a starter material market with all 5 supply chain node roles."""
    market = MaterialMarket()
    nodes = [
        SupplyChainNode("SUP-01", "Zagros Cement Factory", SupplyChainRole.FACTORY, "Industrial Belt East", Decimal("3.20")),
        SupplyChainNode("SUP-02", "Paradise Building Wholesale", SupplyChainRole.WHOLESALER, "Trade District 2", Decimal("4.00")),
        SupplyChainNode("SUP-03", "City Materials Retail", SupplyChainRole.RETAILER, "Downtown 7", Decimal("5.50")),
        SupplyChainNode("SUP-04", "Central Depot Warehouse", SupplyChainRole.WAREHOUSE, "Logistics Park 3", Decimal("3.50")),
        SupplyChainNode("SUP-05", "Parsian Site Supplier", SupplyChainRole.SUPPLIER, "West Ring 11", Decimal("4.75")),
    ]
    for n in nodes:
        market.register_node(n)
    return market
