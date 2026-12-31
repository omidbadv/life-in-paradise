"""Section B: Equipment Manufacturing across 13 product categories."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping
import uuid

from .adapters import SportsIndividualOutdoorAdapter
from .ledger import AccountType, AccountingLedger, LedgerLine, ZERO, money


class ProductCategory(str, Enum):
    BALLS = "balls"
    APPAREL = "apparel"
    SHOES = "shoes"
    RACKETS = "rackets"
    BICYCLES = "bicycles"
    SWIMMING_GEAR = "swimming_gear"
    MOUNTAINEERING_GEAR = "mountaineering_gear"
    EQUESTRIAN_GEAR = "equestrian_gear"
    GYM_EQUIPMENT = "gym_equipment"
    TRAINING_GEAR = "training_gear"
    OFFICIATING_GEAR = "officiating_gear"
    COMPETITION_GEAR = "competition_gear"
    VENUE_MAINTENANCE_GEAR = "venue_maintenance_gear"


PRODUCT_CATEGORY_LABELS: dict[ProductCategory, dict[str, str]] = {
    ProductCategory.BALLS: {"en": "Balls", "fa": "توپ"},
    ProductCategory.APPAREL: {"en": "Apparel", "fa": "پوشاک ورزشی"},
    ProductCategory.SHOES: {"en": "Shoes", "fa": "کفش ورزشی"},
    ProductCategory.RACKETS: {"en": "Rackets", "fa": "راکت"},
    ProductCategory.BICYCLES: {"en": "Bicycles", "fa": "دوچرخه"},
    ProductCategory.SWIMMING_GEAR: {"en": "Swimming Gear", "fa": "تجهیزات شنا"},
    ProductCategory.MOUNTAINEERING_GEAR: {"en": "Mountaineering Gear", "fa": "تجهیزات کوهنوردی"},
    ProductCategory.EQUESTRIAN_GEAR: {"en": "Equestrian Gear", "fa": "تجهیزات سوارکاری"},
    ProductCategory.GYM_EQUIPMENT: {"en": "Gym Equipment", "fa": "تجهیزات بدنسازی"},
    ProductCategory.TRAINING_GEAR: {"en": "Training Gear", "fa": "تجهیزات تمرینی"},
    ProductCategory.OFFICIATING_GEAR: {"en": "Officiating Gear", "fa": "تجهیزات داوری"},
    ProductCategory.COMPETITION_GEAR: {"en": "Competition Gear", "fa": "تجهیزات مسابقه"},
    ProductCategory.VENUE_MAINTENANCE_GEAR: {"en": "Venue Maintenance Gear", "fa": "تجهیزات نگهداری سالن و زمین"},
}


@dataclass
class RawMaterial:
    name: str
    unit_cost: Decimal
    quantity_per_unit: Decimal

    def __post_init__(self) -> None:
        self.unit_cost = money(self.unit_cost)
        self.quantity_per_unit = Decimal(str(self.quantity_per_unit))

    @property
    def total_cost(self) -> Decimal:
        return money(self.unit_cost * self.quantity_per_unit)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "unit_cost": str(self.unit_cost),
            "quantity_per_unit": str(self.quantity_per_unit),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RawMaterial:
        return cls(
            name=str(data["name"]),
            unit_cost=money(data["unit_cost"]),
            quantity_per_unit=Decimal(str(data["quantity_per_unit"])),
        )


@dataclass
class ProductSpec:
    sku: str
    name: str
    brand: str
    category: ProductCategory
    retail_price: Decimal
    raw_materials: list[RawMaterial]
    quality_score: int
    labor_overhead_cost: Decimal
    stock_inventory: int = 0
    manufacturer_id: str = ""

    def __post_init__(self) -> None:
        self.retail_price = money(self.retail_price)
        self.labor_overhead_cost = money(self.labor_overhead_cost)
        if not (1 <= self.quality_score <= 100):
            raise ValueError("quality_score must be between 1 and 100.")
        if self.stock_inventory < 0:
            raise ValueError("stock_inventory cannot be negative.")

    @property
    def raw_material_cost(self) -> Decimal:
        return money(sum((m.total_cost for m in self.raw_materials), ZERO))

    @property
    def production_cost(self) -> Decimal:
        return money(self.raw_material_cost + self.labor_overhead_cost)

    @property
    def gross_margin(self) -> Decimal:
        return money(self.retail_price - self.production_cost)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sku": self.sku,
            "name": self.name,
            "brand": self.brand,
            "category": self.category.value,
            "retail_price": str(self.retail_price),
            "raw_materials": [m.to_dict() for m in self.raw_materials],
            "quality_score": self.quality_score,
            "labor_overhead_cost": str(self.labor_overhead_cost),
            "stock_inventory": self.stock_inventory,
            "manufacturer_id": self.manufacturer_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProductSpec:
        return cls(
            sku=str(data["sku"]),
            name=str(data["name"]),
            brand=str(data["brand"]),
            category=ProductCategory(data["category"]),
            retail_price=money(data["retail_price"]),
            raw_materials=[RawMaterial.from_dict(m) for m in data["raw_materials"]],
            quality_score=int(data["quality_score"]),
            labor_overhead_cost=money(data["labor_overhead_cost"]),
            stock_inventory=int(data.get("stock_inventory", 0)),
            manufacturer_id=str(data.get("manufacturer_id", "")),
        )


@dataclass
class Factory:
    factory_id: str
    business_id: str
    name: str
    monthly_capacity: int
    used_capacity: int = 0
    location: str = "New Parsia Industrial Park"

    @property
    def remaining_capacity(self) -> int:
        return max(0, self.monthly_capacity - self.used_capacity)

    def to_dict(self) -> dict[str, Any]:
        return {
            "factory_id": self.factory_id,
            "business_id": self.business_id,
            "name": self.name,
            "monthly_capacity": self.monthly_capacity,
            "used_capacity": self.used_capacity,
            "location": self.location,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Factory:
        return cls(
            factory_id=str(data["factory_id"]),
            business_id=str(data["business_id"]),
            name=str(data["name"]),
            monthly_capacity=int(data["monthly_capacity"]),
            used_capacity=int(data.get("used_capacity", 0)),
            location=str(data.get("location", "New Parsia Industrial Park")),
        )


class ManufacturingEngine:
    """Manages factories, product specifications across 13 categories, and batch production."""

    def __init__(
        self,
        ledger: AccountingLedger,
        outdoor_adapter: SportsIndividualOutdoorAdapter | None = None,
    ) -> None:
        self.ledger = ledger
        self.outdoor_adapter = outdoor_adapter
        self.factories: dict[str, Factory] = {}
        self.products: dict[str, ProductSpec] = {}

    def register_factory(
        self,
        *,
        business_id: str,
        name: str,
        monthly_capacity: int,
        location: str = "New Parsia Industrial Park",
        factory_id: str | None = None,
    ) -> Factory:
        if monthly_capacity <= 0:
            raise ValueError("Factory monthly_capacity must be positive.")
        fid = factory_id or f"FAC-{uuid.uuid4().hex[:8].upper()}"
        factory = Factory(
            factory_id=fid,
            business_id=business_id,
            name=name,
            monthly_capacity=monthly_capacity,
            location=location,
        )
        self.factories[fid] = factory
        return factory

    def register_product(
        self,
        *,
        name: str,
        brand: str,
        category: ProductCategory,
        retail_price: Any,
        raw_materials: list[RawMaterial],
        quality_score: int,
        labor_overhead_cost: Any,
        stock_inventory: int = 0,
        manufacturer_id: str = "",
        sku: str | None = None,
    ) -> ProductSpec:
        outdoor_categories = {
            ProductCategory.MOUNTAINEERING_GEAR,
            ProductCategory.BICYCLES,
            ProductCategory.SWIMMING_GEAR,
            ProductCategory.EQUESTRIAN_GEAR,
        }
        if self.outdoor_adapter and category in outdoor_categories:
            if not self.outdoor_adapter.validate_outdoor_gear(category.value, quality_score):
                raise ValueError(
                    f"Outdoor gear quality_score {quality_score} failed safety validation for {category.value}."
                )
        code = sku or f"SKU-{category.value[:4].upper()}-{uuid.uuid4().hex[:6].upper()}"
        spec = ProductSpec(
            sku=code,
            name=name,
            brand=brand,
            category=category,
            retail_price=money(retail_price),
            raw_materials=raw_materials,
            quality_score=quality_score,
            labor_overhead_cost=money(labor_overhead_cost),
            stock_inventory=stock_inventory,
            manufacturer_id=manufacturer_id,
        )
        self.products[code] = spec
        return spec

    def produce_batch(self, *, factory_id: str, sku: str, quantity: int) -> dict[str, Any]:
        if quantity <= 0:
            raise ValueError("Production quantity must be positive.")
        factory = self.factories[factory_id]
        product = self.products[sku]
        if quantity > factory.remaining_capacity:
            raise ValueError(
                f"Factory {factory.name} lacks capacity: requested={quantity}, "
                f"remaining={factory.remaining_capacity}"
            )
        total_cost = money(product.production_cost * quantity)
        factory.used_capacity += quantity
        product.stock_inventory += quantity
        self.ledger.post(
            entity_id=factory.business_id,
            description=f"Produced {quantity}x {product.name} ({sku})",
            reference_id=sku,
            category="manufacturing",
            lines=[
                LedgerLine("inventory_finished_goods", AccountType.ASSET, debit=total_cost, memo=sku),
                LedgerLine("cash", AccountType.ASSET, credit=total_cost, memo="Raw materials & labor"),
            ],
        )
        return {
            "factory_id": factory_id,
            "sku": sku,
            "quantity": quantity,
            "unit_cost": product.production_cost,
            "total_cost": total_cost,
            "new_stock": product.stock_inventory,
            "remaining_capacity": factory.remaining_capacity,
        }

    def reset_monthly_capacity(self) -> None:
        for factory in self.factories.values():
            factory.used_capacity = 0

    def seed_default_catalog(self, manufacturer_id: str) -> list[ProductSpec]:
        """Populate one strictly fictional sample SKU for each of the 13 product categories."""
        specs_data = [
            (ProductCategory.BALLS, "Kaspian Aero Match Ball", "KaspianGear", "85.00", 88, "12.00", [RawMaterial("Synthetic PU", "18.00", "1.0"), RawMaterial("Latex Bladder", "7.50", "1.0")]),
            (ProductCategory.APPAREL, "Parsia Breathe Pro Jersey", "ParsiaFit", "72.00", 86, "9.50", [RawMaterial("Recycled Poly Mesh", "14.00", "1.0")]),
            (ProductCategory.SHOES, "Zayandeh Sprint Runner", "ZayandehStride", "145.00", 90, "18.00", [RawMaterial("EVA Foam Sole", "22.00", "1.0"), RawMaterial("Knit Upper", "16.50", "1.0")]),
            (ProductCategory.RACKETS, "Alborz Carbon Control Racket", "AlborzAce", "210.00", 92, "24.00", [RawMaterial("Carbon Fiber Frame", "55.00", "1.0"), RawMaterial("Grip Tape", "4.00", "1.0")]),
            (ProductCategory.BICYCLES, "Sorkheh Gravel X9 Bike", "SorkhehCycles", "1150.00", 91, "130.00", [RawMaterial("Alloy Frame", "260.00", "1.0"), RawMaterial("Drivetrain Kit", "185.00", "1.0")]),
            (ProductCategory.SWIMMING_GEAR, "Darya Hydro Tech Kit", "DaryaSwim", "95.00", 85, "11.00", [RawMaterial("Anti-Fog Polymer", "16.00", "1.0"), RawMaterial("Silicone Seal", "9.00", "1.0")]),
            (ProductCategory.MOUNTAINEERING_GEAR, "Damavand Ridge Harness", "DamavandPeak", "180.00", 94, "22.00", [RawMaterial("Reinforced Webbing", "38.00", "1.0"), RawMaterial("Alloy Buckles", "19.00", "1.0")]),
            (ProductCategory.EQUESTRIAN_GEAR, "Sistan Dressage Saddle", "SistanRider", "640.00", 89, "85.00", [RawMaterial("Treated Leather", "180.00", "1.0"), RawMaterial("Tree Frame", "95.00", "1.0")]),
            (ProductCategory.GYM_EQUIPMENT, "Nava Steel Power Rack", "NavaIron", "890.00", 90, "95.00", [RawMaterial("Structural Steel", "280.00", "1.0"), RawMaterial("Powder Coat", "35.00", "1.0")]),
            (ProductCategory.TRAINING_GEAR, "Kharman Agility Cone Set", "KharmanPro", "48.00", 82, "6.00", [RawMaterial("Flexible Polymer", "9.50", "1.0")]),
            (ProductCategory.OFFICIATING_GEAR, "Mizan Match Referee Kit", "MizanOfficial", "115.00", 87, "13.00", [RawMaterial("Acoustic Whistle Alloy", "18.00", "1.0"), RawMaterial("Tech Fabric", "21.00", "1.0")]),
            (ProductCategory.COMPETITION_GEAR, "Arvand Electronic Scoreboard", "ArvandTech", "1450.00", 93, "160.00", [RawMaterial("LED Panel Matrix", "420.00", "1.0"), RawMaterial("Controller Board", "195.00", "1.0")]),
            (ProductCategory.VENUE_MAINTENANCE_GEAR, "Sepahan Turf Aerator Unit", "SepahanGrounds", "980.00", 88, "110.00", [RawMaterial("Hardened Tines", "210.00", "1.0"), RawMaterial("Motor Housing", "175.00", "1.0")]),
        ]
        created: list[ProductSpec] = []
        for idx, (cat, name, brand, price, quality, overhead, mats) in enumerate(specs_data, start=1):
            created.append(
                self.register_product(
                    sku=f"SKU-CAT-{idx:02d}",
                    name=name,
                    brand=brand,
                    category=cat,
                    retail_price=price,
                    raw_materials=mats,
                    quality_score=quality,
                    labor_overhead_cost=overhead,
                    stock_inventory=100,
                    manufacturer_id=manufacturer_id,
                )
            )
        return created

    def to_dict(self) -> dict[str, Any]:
        return {
            "factories": {k: v.to_dict() for k, v in self.factories.items()},
            "products": {k: v.to_dict() for k, v in self.products.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.factories = {k: Factory.from_dict(v) for k, v in data.get("factories", {}).items()}
        self.products = {k: ProductSpec.from_dict(v) for k, v in data.get("products", {}).items()}
