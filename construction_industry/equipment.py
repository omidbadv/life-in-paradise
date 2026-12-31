"""Section E: Machinery & Equipment (purchase, rental, repair, fuel, depreciation, usage logs)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from .core import dec_to_str, money, pick_text, str_to_dec


class EquipmentType(str, Enum):
    CRANE = "crane"
    EXCAVATOR = "excavator"
    DUMP_TRUCK = "dump_truck"
    CONCRETE_MIXER = "concrete_mixer"
    SITE_EQUIPMENT = "site_equipment"
    ENGINEERING_TOOLS = "engineering_tools"
    SURVEYING_GEAR = "surveying_gear"
    ROAD_MACHINERY = "road_machinery"
    MAINTENANCE_GEAR = "maintenance_gear"


EQUIPMENT_SPECS: dict[EquipmentType, dict[str, str | Decimal]] = {
    EquipmentType.CRANE: {
        "en": "Tower / Mobile Crane",
        "fa": "جرثقیل برجی / سیار",
        "purchase_price": Decimal("280000.00"),
        "daily_rental": Decimal("950.00"),
        "fuel_per_hour": Decimal("38.00"),
        "useful_life_hours": Decimal("10000.00"),
    },
    EquipmentType.EXCAVATOR: {
        "en": "Excavator",
        "fa": "بیل مکانیکی",
        "purchase_price": Decimal("165000.00"),
        "daily_rental": Decimal("620.00"),
        "fuel_per_hour": Decimal("32.00"),
        "useful_life_hours": Decimal("8000.00"),
    },
    EquipmentType.DUMP_TRUCK: {
        "en": "Dump / Material Truck",
        "fa": "کامیون حمل مصالح",
        "purchase_price": Decimal("95000.00"),
        "daily_rental": Decimal("340.00"),
        "fuel_per_hour": Decimal("24.00"),
        "useful_life_hours": Decimal("7500.00"),
    },
    EquipmentType.CONCRETE_MIXER: {
        "en": "Concrete Mixer",
        "fa": "بتونیر / میکسر بتن",
        "purchase_price": Decimal("78000.00"),
        "daily_rental": Decimal("280.00"),
        "fuel_per_hour": Decimal("18.00"),
        "useful_life_hours": Decimal("6000.00"),
    },
    EquipmentType.SITE_EQUIPMENT: {
        "en": "Site Equipment",
        "fa": "تجهیزات کارگاهی",
        "purchase_price": Decimal("22000.00"),
        "daily_rental": Decimal("95.00"),
        "fuel_per_hour": Decimal("5.00"),
        "useful_life_hours": Decimal("5000.00"),
    },
    EquipmentType.ENGINEERING_TOOLS: {
        "en": "Engineering Tools",
        "fa": "ابزارهای مهندسی",
        "purchase_price": Decimal("12000.00"),
        "daily_rental": Decimal("55.00"),
        "fuel_per_hour": Decimal("0.00"),
        "useful_life_hours": Decimal("4000.00"),
    },
    EquipmentType.SURVEYING_GEAR: {
        "en": "Surveying & Measuring Gear",
        "fa": "تجهیزات نقشه‌برداری و اندازه‌گیری",
        "purchase_price": Decimal("18500.00"),
        "daily_rental": Decimal("80.00"),
        "fuel_per_hour": Decimal("0.00"),
        "useful_life_hours": Decimal("4500.00"),
    },
    EquipmentType.ROAD_MACHINERY: {
        "en": "Road-Building Machinery",
        "fa": "ماشین‌آلات راه‌سازی",
        "purchase_price": Decimal("210000.00"),
        "daily_rental": Decimal("780.00"),
        "fuel_per_hour": Decimal("40.00"),
        "useful_life_hours": Decimal("8500.00"),
    },
    EquipmentType.MAINTENANCE_GEAR: {
        "en": "Maintenance Gear",
        "fa": "تجهیزات تعمیر و نگهداری",
        "purchase_price": Decimal("9500.00"),
        "daily_rental": Decimal("45.00"),
        "fuel_per_hour": Decimal("2.50"),
        "useful_life_hours": Decimal("4000.00"),
    },
}


@dataclass
class UsageLog:
    project_id: str
    stage_code: str
    hours_used: Decimal
    days_rented: int
    rental_cost: Decimal
    fuel_cost: Decimal
    depreciation_cost: Decimal
    note: str = ""

    def __post_init__(self) -> None:
        self.hours_used = money(self.hours_used)
        self.rental_cost = money(self.rental_cost)
        self.fuel_cost = money(self.fuel_cost)
        self.depreciation_cost = money(self.depreciation_cost)

    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "stage_code": self.stage_code,
            "hours_used": dec_to_str(self.hours_used),
            "days_rented": self.days_rented,
            "rental_cost": dec_to_str(self.rental_cost),
            "fuel_cost": dec_to_str(self.fuel_cost),
            "depreciation_cost": dec_to_str(self.depreciation_cost),
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "UsageLog":
        return cls(
            project_id=data["project_id"],
            stage_code=data["stage_code"],
            hours_used=str_to_dec(data["hours_used"]),
            days_rented=int(data["days_rented"]),
            rental_cost=str_to_dec(data["rental_cost"]),
            fuel_cost=str_to_dec(data["fuel_cost"]),
            depreciation_cost=str_to_dec(data["depreciation_cost"]),
            note=data.get("note", ""),
        )


@dataclass
class EquipmentAsset:
    """Represents a purchased or rented construction machine/tool."""

    asset_id: str
    equipment_type: EquipmentType
    ownership: str  # owned, rented
    purchase_price: Decimal
    book_value: Decimal
    daily_rental_rate: Decimal
    fuel_cost_per_hour: Decimal
    useful_life_hours: Decimal
    total_hours_used: Decimal = Decimal("0.00")
    condition_pct: Decimal = Decimal("100.00")
    repair_cost_total: Decimal = Decimal("0.00")
    usage_logs: list[UsageLog] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.equipment_type, str):
            self.equipment_type = EquipmentType(self.equipment_type)
        self.purchase_price = money(self.purchase_price)
        self.book_value = money(self.book_value)
        self.daily_rental_rate = money(self.daily_rental_rate)
        self.fuel_cost_per_hour = money(self.fuel_cost_per_hour)
        self.useful_life_hours = money(self.useful_life_hours)
        self.total_hours_used = money(self.total_hours_used)
        self.condition_pct = money(self.condition_pct)
        self.repair_cost_total = money(self.repair_cost_total)

    def label(self, lang: str = "en") -> str:
        spec = EQUIPMENT_SPECS[self.equipment_type]
        return pick_text(lang, str(spec["en"]), str(spec["fa"]))

    def to_dict(self) -> dict:
        return {
            "asset_id": self.asset_id,
            "equipment_type": self.equipment_type.value,
            "ownership": self.ownership,
            "purchase_price": dec_to_str(self.purchase_price),
            "book_value": dec_to_str(self.book_value),
            "daily_rental_rate": dec_to_str(self.daily_rental_rate),
            "fuel_cost_per_hour": dec_to_str(self.fuel_cost_per_hour),
            "useful_life_hours": dec_to_str(self.useful_life_hours),
            "total_hours_used": dec_to_str(self.total_hours_used),
            "condition_pct": dec_to_str(self.condition_pct),
            "repair_cost_total": dec_to_str(self.repair_cost_total),
            "usage_logs": [u.to_dict() for u in self.usage_logs],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "EquipmentAsset":
        return cls(
            asset_id=data["asset_id"],
            equipment_type=EquipmentType(data["equipment_type"]),
            ownership=data["ownership"],
            purchase_price=str_to_dec(data["purchase_price"]),
            book_value=str_to_dec(data["book_value"]),
            daily_rental_rate=str_to_dec(data["daily_rental_rate"]),
            fuel_cost_per_hour=str_to_dec(data["fuel_cost_per_hour"]),
            useful_life_hours=str_to_dec(data["useful_life_hours"]),
            total_hours_used=str_to_dec(data.get("total_hours_used", "0.00")),
            condition_pct=str_to_dec(data.get("condition_pct", "100.00")),
            repair_cost_total=str_to_dec(data.get("repair_cost_total", "0.00")),
            usage_logs=[UsageLog.from_dict(u) for u in data.get("usage_logs", [])],
        )


class EquipmentManager:
    """Handles purchase, rental, usage logging, fuel, depreciation, and repair."""

    def __init__(self, assets: dict[str, EquipmentAsset] | None = None) -> None:
        self.assets: dict[str, EquipmentAsset] = assets or {}
        self._seq = len(self.assets) + 1

    def purchase_equipment(self, equipment_type: EquipmentType) -> tuple[EquipmentAsset, Decimal]:
        spec = EQUIPMENT_SPECS[equipment_type]
        asset_id = f"EQ-{self._seq:03d}"
        self._seq += 1
        price = money(spec["purchase_price"])
        asset = EquipmentAsset(
            asset_id=asset_id,
            equipment_type=equipment_type,
            ownership="owned",
            purchase_price=price,
            book_value=price,
            daily_rental_rate=money(spec["daily_rental"]),
            fuel_cost_per_hour=money(spec["fuel_per_hour"]),
            useful_life_hours=money(spec["useful_life_hours"]),
        )
        self.assets[asset_id] = asset
        return asset, price

    def rent_equipment(self, equipment_type: EquipmentType) -> EquipmentAsset:
        spec = EQUIPMENT_SPECS[equipment_type]
        asset_id = f"EQ-{self._seq:03d}"
        self._seq += 1
        price = money(spec["purchase_price"])
        asset = EquipmentAsset(
            asset_id=asset_id,
            equipment_type=equipment_type,
            ownership="rented",
            purchase_price=price,
            book_value=price,
            daily_rental_rate=money(spec["daily_rental"]),
            fuel_cost_per_hour=money(spec["fuel_per_hour"]),
            useful_life_hours=money(spec["useful_life_hours"]),
        )
        self.assets[asset_id] = asset
        return asset

    def log_usage(
        self,
        asset_id: str,
        project_id: str,
        stage_code: str,
        days: int,
        hours_per_day: Decimal = Decimal("8.00"),
        note: str = "",
    ) -> dict[str, Decimal]:
        asset = self.assets[asset_id]
        hours = money(Decimal(days) * money(hours_per_day))
        rental_cost = money(asset.daily_rental_rate * Decimal(days)) if asset.ownership == "rented" else Decimal("0.00")
        fuel_cost = money(asset.fuel_cost_per_hour * hours)
        dep_rate = asset.purchase_price / asset.useful_life_hours
        depreciation_cost = money(dep_rate * hours) if asset.ownership == "owned" else Decimal("0.00")

        asset.total_hours_used = money(asset.total_hours_used + hours)
        if asset.ownership == "owned":
            asset.book_value = money(max(Decimal("0.00"), asset.book_value - depreciation_cost))
        wear = money(hours * Decimal("0.08"))
        asset.condition_pct = money(max(Decimal("10.00"), asset.condition_pct - wear))

        asset.usage_logs.append(
            UsageLog(
                project_id=project_id,
                stage_code=stage_code,
                hours_used=hours,
                days_rented=days if asset.ownership == "rented" else 0,
                rental_cost=rental_cost,
                fuel_cost=fuel_cost,
                depreciation_cost=depreciation_cost,
                note=note,
            )
        )
        return {
            "rental_cost": rental_cost,
            "fuel_cost": fuel_cost,
            "depreciation_cost": depreciation_cost,
            "total_cost": money(rental_cost + fuel_cost + depreciation_cost),
        }

    def repair_equipment(self, asset_id: str, repair_cost: Decimal) -> Decimal:
        asset = self.assets[asset_id]
        cost = money(repair_cost)
        asset.repair_cost_total = money(asset.repair_cost_total + cost)
        asset.condition_pct = Decimal("100.00")
        return cost

    def find_or_rent(self, equipment_type: EquipmentType) -> EquipmentAsset:
        for asset in self.assets.values():
            if asset.equipment_type == equipment_type:
                return asset
        return self.rent_equipment(equipment_type)

    def to_dict(self) -> dict:
        return {
            "assets": {k: v.to_dict() for k, v in self.assets.items()},
            "seq": self._seq,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "EquipmentManager":
        mgr = cls({k: EquipmentAsset.from_dict(v) for k, v in data.get("assets", {}).items()})
        mgr._seq = int(data.get("seq", len(mgr.assets) + 1))
        return mgr
