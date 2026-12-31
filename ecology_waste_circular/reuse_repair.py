"""Section F — Reuse & Repair Ecosystem.

Covers appliance repair shop, second-hand store, equipment repair centers,
spare-parts market, part harvesting/recycling, furniture repair, and general
public electronics repair. Tracks waste-reduction impact (kg) and Decimal
repair cost vs refurbished resale value.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .core import D, SCHEMA_VERSION, kg, money, serialize_with_schema, tr, validate_schema

FACILITY_TYPES: List[str] = [
    "appliance_repair_shop",
    "second_hand_store",
    "equipment_repair_center",
    "spare_parts_market",
    "part_harvesting_unit",
    "furniture_repair",
    "electronics_repair",
]


@dataclass
class RepairableItem:
    item_id: str
    category: str  # appliance, equipment, furniture, electronics, spare_part
    name_en: str
    name_fa: str
    weight_kg: Decimal
    repair_cost: Decimal
    refurbished_resale_value: Decimal
    harvested_parts_kg: Decimal = Decimal("0.000")
    status: str = "intake"  # intake, repaired, harvested, resold

    def net_value_delta(self) -> Decimal:
        """Refurbished resale value minus repair cost."""
        return money(self.refurbished_resale_value - self.repair_cost)

    def localized_name(self, lang: str = "en") -> str:
        return tr(lang, self.name_en, self.name_fa)

    def to_dict(self) -> Dict[str, object]:
        return {
            "item_id": self.item_id,
            "category": self.category,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "weight_kg": str(self.weight_kg),
            "repair_cost": str(self.repair_cost),
            "refurbished_resale_value": str(self.refurbished_resale_value),
            "harvested_parts_kg": str(self.harvested_parts_kg),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RepairableItem":
        return cls(
            item_id=str(data["item_id"]),
            category=str(data["category"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            weight_kg=D(data["weight_kg"]),
            repair_cost=D(data["repair_cost"]),
            refurbished_resale_value=D(data["refurbished_resale_value"]),
            harvested_parts_kg=D(data.get("harvested_parts_kg", "0.000")),
            status=str(data.get("status", "intake")),
        )


@dataclass
class RepairFacility:
    facility_id: str
    facility_type: str
    name_en: str
    name_fa: str
    district: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "facility_id": self.facility_id,
            "facility_type": self.facility_type,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "district": self.district,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "RepairFacility":
        return cls(
            facility_id=str(data["facility_id"]),
            facility_type=str(data["facility_type"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            district=str(data["district"]),
        )


def build_default_repair_facilities() -> List[RepairFacility]:
    return [
        RepairFacility("rep_app_01", "appliance_repair_shop", "FixWell Appliances", "تعمیرات لوازم خانگی فیکس‌ول", "central"),
        RepairFacility("rep_sh_01", "second_hand_store", "ReFound Goods Exchange", "فروشگاه کالای دست‌دوم ریفاند", "old_quarter"),
        RepairFacility("rep_eq_01", "equipment_repair_center", "TorqueCare Equipment Hub", "مرکز تعمیر تجهیزات تورک‌کر", "industrial_east"),
        RepairFacility("rep_sp_01", "spare_parts_market", "SpareLink Market", "بازار قطعات یدکی اسپیرلینک", "harbor"),
        RepairFacility("rep_hv_01", "part_harvesting_unit", "CoreHarvest Disassembly", "واحد جداسازی قطعات کورهاروست", "industrial_east"),
        RepairFacility("rep_fn_01", "furniture_repair", "OakAgain Furniture Studio", "کارگاه تعمیر مبلمان اوک‌اگین", "old_quarter"),
        RepairFacility("rep_el_01", "electronics_repair", "VoltMend Public Repair", "تعمیرگاه عمومی الکترونیک ولتمند", "central"),
    ]


class ReuseRepairNetwork:
    """Coordinates repair, part harvesting, refurbished resale, and waste diversion tracking."""

    def __init__(self, facilities: List[RepairFacility] | None = None) -> None:
        items = facilities if facilities is not None else build_default_repair_facilities()
        self.facilities: Dict[str, RepairFacility] = {f.facility_id: f for f in items}
        self.items: Dict[str, RepairableItem] = {}
        self.spare_parts_stock_kg: Decimal = Decimal("0.000")
        self.total_waste_diverted_kg: Decimal = Decimal("0.000")
        self.total_repair_cost: Decimal = Decimal("0.00")
        self.total_resale_value: Decimal = Decimal("0.00")

    def register_item(self, item: RepairableItem) -> None:
        self.items[item.item_id] = item

    def repair_and_resell(self, item_id: str) -> Dict[str, Decimal]:
        """Repair item if economically viable (or requested) and record waste diversion."""
        item = self.items[item_id]
        item.status = "resold"
        self.total_waste_diverted_kg = kg(self.total_waste_diverted_kg + item.weight_kg)
        self.total_repair_cost = money(self.total_repair_cost + item.repair_cost)
        self.total_resale_value = money(self.total_resale_value + item.refurbished_resale_value)
        return {
            "weight_diverted_kg": item.weight_kg,
            "repair_cost": item.repair_cost,
            "refurbished_resale_value": item.refurbished_resale_value,
            "net_margin": item.net_value_delta(),
        }

    def harvest_parts(self, item_id: str, recovery_ratio: Decimal = Decimal("0.65")) -> Decimal:
        """Disassemble non-viable item into reusable spare parts."""
        item = self.items[item_id]
        recovered = kg(item.weight_kg * D(recovery_ratio))
        item.harvested_parts_kg = recovered
        item.status = "harvested"
        self.spare_parts_stock_kg = kg(self.spare_parts_stock_kg + recovered)
        self.total_waste_diverted_kg = kg(self.total_waste_diverted_kg + recovered)
        return recovered

    def summary(self) -> Dict[str, Decimal]:
        return {
            "total_waste_diverted_kg": self.total_waste_diverted_kg,
            "spare_parts_stock_kg": self.spare_parts_stock_kg,
            "total_repair_cost": self.total_repair_cost,
            "total_resale_value": self.total_resale_value,
            "net_repair_margin": money(self.total_resale_value - self.total_repair_cost),
        }

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "facilities": [f.to_dict() for f in self.facilities.values()],
                "items": [i.to_dict() for i in self.items.values()],
                "spare_parts_stock_kg": str(self.spare_parts_stock_kg),
                "total_waste_diverted_kg": str(self.total_waste_diverted_kg),
                "total_repair_cost": str(self.total_repair_cost),
                "total_resale_value": str(self.total_resale_value),
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "ReuseRepairNetwork":
        validate_schema(data, SCHEMA_VERSION)
        facs = [RepairFacility.from_dict(f) for f in data.get("facilities", [])]  # type: ignore[attr-defined]
        net = cls(facilities=facs)
        for item in data.get("items", []):  # type: ignore[attr-defined]
            net.register_item(RepairableItem.from_dict(item))
        net.spare_parts_stock_kg = D(data.get("spare_parts_stock_kg", "0.000"))
        net.total_waste_diverted_kg = D(data.get("total_waste_diverted_kg", "0.000"))
        net.total_repair_cost = D(data.get("total_repair_cost", "0.00"))
        net.total_resale_value = D(data.get("total_resale_value", "0.00"))
        return net
