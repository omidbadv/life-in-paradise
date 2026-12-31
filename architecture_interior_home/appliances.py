"""Section D: Home Appliances & Amenities — 15 Types with wear, energy, and Decimal costs."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from .core import money, money_to_str
from .spaces import Room


class ApplianceType(str, Enum):
    """All 15 residential appliance & amenity types."""

    REFRIGERATOR = "refrigerator"
    STOVE_OVEN = "stove_oven"
    WASHING_MACHINE = "washing_machine"
    DISHWASHER = "dishwasher"
    TV = "tv"
    AUDIO_SYSTEM = "audio_system"
    COMPUTER = "computer"
    COOLING = "cooling"
    HEATING = "heating"
    WATER_HEATER = "water_heater"
    LIGHTING = "lighting"
    CLEANING_GEAR = "cleaning_gear"
    SECURITY_SYSTEM = "security_system"
    GARDENING_TOOLS = "gardening_tools"
    REPAIR_TOOLKIT = "repair_toolkit"


@dataclass
class ApplianceSpec:
    appliance_type: ApplianceType
    name_en: str
    name_fa: str
    price: Decimal
    energy_kwh_per_hour: Decimal
    lifespan_hours: float
    maintenance_cost: Decimal
    cue_id: str

    def __post_init__(self) -> None:
        self.price = money(self.price)
        self.maintenance_cost = money(self.maintenance_cost)
        self.energy_kwh_per_hour = Decimal(str(self.energy_kwh_per_hour))


APPLIANCE_SPECS: Dict[ApplianceType, ApplianceSpec] = {
    ApplianceType.REFRIGERATOR: ApplianceSpec(
        ApplianceType.REFRIGERATOR, "Refrigerator", "یخچال و فریزر",
        money("1450.00"), Decimal("0.18"), 25000.0, money("120.00"),
        "appliance.fridge.hum",
    ),
    ApplianceType.STOVE_OVEN: ApplianceSpec(
        ApplianceType.STOVE_OVEN, "Stove / Oven", "اجاق گاز و فر",
        money("920.00"), Decimal("1.80"), 12000.0, money("95.00"),
        "appliance.stove.ignite",
    ),
    ApplianceType.WASHING_MACHINE: ApplianceSpec(
        ApplianceType.WASHING_MACHINE, "Washing Machine", "ماشین لباسشویی",
        money("780.00"), Decimal("1.20"), 8000.0, money("85.00"),
        "appliance.washer.spin",
    ),
    ApplianceType.DISHWASHER: ApplianceSpec(
        ApplianceType.DISHWASHER, "Dishwasher", "ماشین ظرفشویی",
        money("690.00"), Decimal("1.10"), 7500.0, money("75.00"),
        "appliance.dishwasher.wash",
    ),
    ApplianceType.TV: ApplianceSpec(
        ApplianceType.TV, "Smart TV", "تلویزیون هوشمند",
        money("850.00"), Decimal("0.15"), 18000.0, money("70.00"),
        "appliance.tv.on",
    ),
    ApplianceType.AUDIO_SYSTEM: ApplianceSpec(
        ApplianceType.AUDIO_SYSTEM, "Audio System", "سیستم صوتی",
        money("540.00"), Decimal("0.12"), 16000.0, money("55.00"),
        "appliance.audio.chime",
    ),
    ApplianceType.COMPUTER: ApplianceSpec(
        ApplianceType.COMPUTER, "Desktop Computer", "رایانه رومیزی",
        money("1350.00"), Decimal("0.35"), 14000.0, money("110.00"),
        "appliance.pc.fan",
    ),
    ApplianceType.COOLING: ApplianceSpec(
        ApplianceType.COOLING, "Air Conditioning / Cooling", "سیستم سرمایش / کولر",
        money("1600.00"), Decimal("2.40"), 15000.0, money("140.00"),
        "appliance.ac.breeze",
    ),
    ApplianceType.HEATING: ApplianceSpec(
        ApplianceType.HEATING, "Central Heating Unit", "سیستم گرمایش / پکیج",
        money("1750.00"), Decimal("2.10"), 16000.0, money("150.00"),
        "appliance.heater.warm_hum",
    ),
    ApplianceType.WATER_HEATER: ApplianceSpec(
        ApplianceType.WATER_HEATER, "Water Heater", "آبگرمکن",
        money("820.00"), Decimal("1.90"), 14000.0, money("90.00"),
        "appliance.water_heater.boil",
    ),
    ApplianceType.LIGHTING: ApplianceSpec(
        ApplianceType.LIGHTING, "Smart LED Lighting Pack", "مجموعه روشنایی هوشمند",
        money("280.00"), Decimal("0.08"), 30000.0, money("30.00"),
        "appliance.light.click",
    ),
    ApplianceType.CLEANING_GEAR: ApplianceSpec(
        ApplianceType.CLEANING_GEAR, "Vacuum & Cleaning Gear", "جاروبرقی و لوازم نظافت",
        money("340.00"), Decimal("0.90"), 5000.0, money("45.00"),
        "appliance.vacuum.whir",
    ),
    ApplianceType.SECURITY_SYSTEM: ApplianceSpec(
        ApplianceType.SECURITY_SYSTEM, "Standard Home Security System", "سیستم امنیتی استاندارد خانه",
        money("620.00"), Decimal("0.06"), 28000.0, money("65.00"),
        "appliance.security.armed_beep",
    ),
    ApplianceType.GARDENING_TOOLS: ApplianceSpec(
        ApplianceType.GARDENING_TOOLS, "Gardening Toolkit", "ابزار باغبانی",
        money("195.00"), Decimal("0.00"), 6000.0, money("25.00"),
        "appliance.garden.snip",
    ),
    ApplianceType.REPAIR_TOOLKIT: ApplianceSpec(
        ApplianceType.REPAIR_TOOLKIT, "Home Repair Toolkit", "جعبه ابزار تعمیرات خانگی",
        money("160.00"), Decimal("0.00"), 9000.0, money("20.00"),
        "appliance.toolkit.clink",
    ),
}


@dataclass
class Appliance:
    """Installed appliance instance with wear, energy, and Decimal costs."""

    appliance_id: str
    appliance_type: ApplianceType
    name_en: str
    name_fa: str
    price: Decimal
    energy_kwh_per_hour: Decimal
    health: float  # 0.0 to 100.0
    lifespan_hours: float
    installed_room_id: str
    maintenance_cost: Decimal
    hours_used: float = 0.0
    is_broken: bool = False
    is_on: bool = False
    cue_id: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.appliance_type, str):
            self.appliance_type = ApplianceType(self.appliance_type)
        self.price = money(self.price)
        self.maintenance_cost = money(self.maintenance_cost)
        self.energy_kwh_per_hour = Decimal(str(self.energy_kwh_per_hour))
        if not self.cue_id:
            self.cue_id = APPLIANCE_SPECS[self.appliance_type].cue_id

    def use(self, hours: float, wear_multiplier: float = 1.0) -> Decimal:
        """Use appliance for given hours, apply wear, return kWh consumed."""
        if self.is_broken or hours <= 0:
            return Decimal("0.00")
        self.hours_used = round(self.hours_used + hours, 2)
        wear = (hours / max(1.0, self.lifespan_hours)) * 100.0 * wear_multiplier
        self.health = max(0.0, round(self.health - wear, 2))
        if self.health <= 0.0:
            self.health = 0.0
            self.is_broken = True
            self.is_on = False
        kwh = (self.energy_kwh_per_hour * Decimal(str(hours))).quantize(Decimal("0.01"))
        return kwh

    def needs_service(self) -> bool:
        return self.is_broken or self.health < 45.0

    def repair(self, target_health: float = 95.0) -> None:
        self.health = min(100.0, max(self.health, target_health))
        self.is_broken = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "appliance_id": self.appliance_id,
            "appliance_type": self.appliance_type.value,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "price": money_to_str(self.price),
            "energy_kwh_per_hour": str(self.energy_kwh_per_hour),
            "health": self.health,
            "lifespan_hours": self.lifespan_hours,
            "installed_room_id": self.installed_room_id,
            "maintenance_cost": money_to_str(self.maintenance_cost),
            "hours_used": self.hours_used,
            "is_broken": self.is_broken,
            "is_on": self.is_on,
            "cue_id": self.cue_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Appliance":
        return cls(
            appliance_id=data["appliance_id"],
            appliance_type=ApplianceType(data["appliance_type"]),
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            price=money(data["price"]),
            energy_kwh_per_hour=Decimal(str(data["energy_kwh_per_hour"])),
            health=float(data.get("health", 100.0)),
            lifespan_hours=float(data.get("lifespan_hours", 10000.0)),
            installed_room_id=data["installed_room_id"],
            maintenance_cost=money(data["maintenance_cost"]),
            hours_used=float(data.get("hours_used", 0.0)),
            is_broken=bool(data.get("is_broken", False)),
            is_on=bool(data.get("is_on", False)),
            cue_id=data.get("cue_id", ""),
        )


class ApplianceManager:
    """Manages installation, removal, usage, and energy tracking for appliances."""

    def __init__(self, appliances: Optional[Dict[str, Appliance]] = None) -> None:
        self.appliances: Dict[str, Appliance] = appliances or {}

    def install(
        self,
        appliance_type: ApplianceType,
        room: Room,
        appliance_id: Optional[str] = None,
        health: float = 100.0,
    ) -> Appliance:
        spec = APPLIANCE_SPECS[appliance_type]
        aid = appliance_id or f"app_{appliance_type.value}_{uuid.uuid4().hex[:6]}"
        app = Appliance(
            appliance_id=aid,
            appliance_type=appliance_type,
            name_en=spec.name_en,
            name_fa=spec.name_fa,
            price=spec.price,
            energy_kwh_per_hour=spec.energy_kwh_per_hour,
            health=health,
            lifespan_hours=spec.lifespan_hours,
            installed_room_id=room.room_id,
            maintenance_cost=spec.maintenance_cost,
            cue_id=spec.cue_id,
        )
        self.appliances[aid] = app
        if aid not in room.appliance_ids:
            room.appliance_ids.append(aid)
        return app

    def move(self, appliance_id: str, from_room: Room, to_room: Room) -> Appliance:
        app = self.appliances[appliance_id]
        if appliance_id in from_room.appliance_ids:
            from_room.appliance_ids.remove(appliance_id)
        if appliance_id not in to_room.appliance_ids:
            to_room.appliance_ids.append(appliance_id)
        app.installed_room_id = to_room.room_id
        return app

    def uninstall(self, appliance_id: str, room: Room) -> Optional[Appliance]:
        if appliance_id in room.appliance_ids:
            room.appliance_ids.remove(appliance_id)
        return self.appliances.pop(appliance_id, None)

    def find_by_type(self, appliance_type: ApplianceType) -> List[Appliance]:
        return [a for a in self.appliances.values() if a.appliance_type == appliance_type]

    def total_energy_rate(self) -> Decimal:
        total = sum(
            (a.energy_kwh_per_hour for a in self.appliances.values() if a.is_on and not a.is_broken),
            Decimal("0.00"),
        )
        return total.quantize(Decimal("0.01"))

    def to_dict(self) -> Dict[str, Any]:
        return {"appliances": {aid: a.to_dict() for aid, a in self.appliances.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ApplianceManager":
        appliances = {
            aid: Appliance.from_dict(raw)
            for aid, raw in data.get("appliances", {}).items()
        }
        return cls(appliances=appliances)
