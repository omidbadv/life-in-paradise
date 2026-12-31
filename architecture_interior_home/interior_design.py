"""Section C: Interior Design & Furniture — catalog, variants, Decimal pricing, workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from .core import money, money_to_str
from .spaces import Room


class FurnitureCategory(str, Enum):
    """12 core furniture & interior design categories."""

    SOFA_SEATING = "sofa_seating"
    TABLES_CHAIRS = "tables_chairs"
    BED = "bed"
    WARDROBE = "wardrobe"
    BOOKSHELF = "bookshelf"
    CURTAINS = "curtains"
    RUG_CARPET = "rug_carpet"
    LIGHTING_FIXTURE = "lighting_fixture"
    DECOR = "decor"
    KITCHEN_FIXTURE = "kitchen_fixture"
    AUDIO_EQUIPMENT = "audio_equipment"
    ENTERTAINMENT = "entertainment"


class DecorationStyle(str, Enum):
    MODERN = "modern"
    CLASSIC = "classic"
    MINIMAL = "minimal"
    TRADITIONAL = "traditional"
    INDUSTRIAL = "industrial"
    SCANDINAVIAN = "scandinavian"
    ECLECTIC = "eclectic"


@dataclass
class FurnitureCatalogItem:
    sku: str
    category: FurnitureCategory
    name_en: str
    name_fa: str
    base_price: Decimal
    style: DecorationStyle
    color_variants: List[str]
    quality_rating: float  # 1.0 to 10.0
    comfort_bonus: float
    acoustic_damping: float  # 0.0 to 1.0

    def __post_init__(self) -> None:
        self.base_price = money(self.base_price)


FURNITURE_CATALOG: Dict[str, FurnitureCatalogItem] = {
    "FURN-SOFA-MOD": FurnitureCatalogItem(
        "FURN-SOFA-MOD", FurnitureCategory.SOFA_SEATING,
        "Modular 3-Seat Sofa", "مبل سه‌نفره مدولار",
        money("1250.00"), DecorationStyle.MODERN,
        ["charcoal", "warm_beige", "navy", "olive"], 8.5, 9.0, 0.35,
    ),
    "FURN-TABLE-OAK": FurnitureCatalogItem(
        "FURN-TABLE-OAK", FurnitureCategory.TABLES_CHAIRS,
        "Solid Oak Dining Table & 6 Chairs", "میز ناهارخوری بلوط با ۶ صندلی",
        money("980.00"), DecorationStyle.SCANDINAVIAN,
        ["natural_oak", "walnut", "espresso"], 8.0, 7.5, 0.12,
    ),
    "FURN-BED-QUEEN": FurnitureCatalogItem(
        "FURN-BED-QUEEN", FurnitureCategory.BED,
        "Queen Upholstered Bed Frame", "تخت‌خواب دونفره پارچه‌ای",
        money("1100.00"), DecorationStyle.MINIMAL,
        ["linen_gray", "sand", "slate_blue"], 8.8, 9.5, 0.40,
    ),
    "FURN-WARD-SLIDE": FurnitureCatalogItem(
        "FURN-WARD-SLIDE", FurnitureCategory.WARDROBE,
        "Sliding Mirror Wardrobe", "کمد لباس ریلی آینه‌دار",
        money("860.00"), DecorationStyle.MODERN,
        ["white_matte", "light_oak", "graphite"], 8.2, 6.0, 0.25,
    ),
    "FURN-BOOK-TALL": FurnitureCatalogItem(
        "FURN-BOOK-TALL", FurnitureCategory.BOOKSHELF,
        "Floor-to-Ceiling Bookshelf", "قفسه کتاب تمام‌قد",
        money("420.00"), DecorationStyle.CLASSIC,
        ["mahogany", "walnut", "white"], 7.8, 5.5, 0.30,
    ),
    "FURN-CURT-LINEN": FurnitureCatalogItem(
        "FURN-CURT-LINEN", FurnitureCategory.CURTAINS,
        "Blackout Linen Curtains", "پرده کتان ضخیم",
        money("240.00"), DecorationStyle.MINIMAL,
        ["ivory", "sage", "stone", "taupe"], 7.5, 6.5, 0.45,
    ),
    "FURN-RUG-PERSIAN": FurnitureCatalogItem(
        "FURN-RUG-PERSIAN", FurnitureCategory.RUG_CARPET,
        "Hand-Knotted Persian Rug (6m2)", "فرش دستباف ایرانی ۶ متری",
        money("1650.00"), DecorationStyle.TRADITIONAL,
        ["crimson_navy", "cream_indigo", "saffron_brown"], 9.5, 8.8, 0.60,
    ),
    "FURN-LIGHT-PENDANT": FurnitureCatalogItem(
        "FURN-LIGHT-PENDANT", FurnitureCategory.LIGHTING_FIXTURE,
        "Warm Brass Pendant Chandelier", "لوستر آویز برنجی نور گرم",
        money("310.00"), DecorationStyle.INDUSTRIAL,
        ["matte_brass", "black_steel", "copper"], 8.0, 7.0, 0.05,
    ),
    "FURN-DECOR-VASE": FurnitureCatalogItem(
        "FURN-DECOR-VASE", FurnitureCategory.DECOR,
        "Ceramic Sculptural Vase & Wall Art", "گلدان سرامیکی و تابلوی هنری",
        money("165.00"), DecorationStyle.ECLECTIC,
        ["terracotta", "cobalt", "off_white"], 7.2, 5.0, 0.05,
    ),
    "FURN-KITCH-ISLAND": FurnitureCatalogItem(
        "FURN-KITCH-ISLAND", FurnitureCategory.KITCHEN_FIXTURE,
        "Quartz Kitchen Island Counter", "جزیره آشپزخانه سنگ کوارتز",
        money("2100.00"), DecorationStyle.MODERN,
        ["calacatta_white", "concrete_gray", "matte_black"], 9.0, 7.5, 0.08,
    ),
    "FURN-AUDIO-HIFI": FurnitureCatalogItem(
        "FURN-AUDIO-HIFI", FurnitureCategory.AUDIO_EQUIPMENT,
        "Acoustic Studio Monitor Pair", "جفت اسپیکر مانیتور استودیویی",
        money("640.00"), DecorationStyle.INDUSTRIAL,
        ["matte_black", "walnut_veneer"], 8.7, 7.8, 0.15,
    ),
    "FURN-ENT-CONSOLE": FurnitureCatalogItem(
        "FURN-ENT-CONSOLE", FurnitureCategory.ENTERTAINMENT,
        "Media Console & Game Dock", "میز تلویزیون و کنسول سرگرمی",
        money("530.00"), DecorationStyle.MODERN,
        ["smoked_oak", "matte_black", "white_ash"], 8.1, 8.2, 0.10,
    ),
}


@dataclass
class FurnitureInstance:
    instance_id: str
    sku: str
    category: FurnitureCategory
    name_en: str
    name_fa: str
    style: DecorationStyle
    color: str
    purchase_price: Decimal
    installed_room_id: str
    quality_rating: float
    comfort_bonus: float
    acoustic_damping: float
    condition: float = 100.0
    upgrade_level: int = 1

    def __post_init__(self) -> None:
        self.purchase_price = money(self.purchase_price)
        if isinstance(self.category, str):
            self.category = FurnitureCategory(self.category)
        if isinstance(self.style, str):
            self.style = DecorationStyle(self.style)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "sku": self.sku,
            "category": self.category.value,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "style": self.style.value,
            "color": self.color,
            "purchase_price": money_to_str(self.purchase_price),
            "installed_room_id": self.installed_room_id,
            "quality_rating": self.quality_rating,
            "comfort_bonus": self.comfort_bonus,
            "acoustic_damping": self.acoustic_damping,
            "condition": self.condition,
            "upgrade_level": self.upgrade_level,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FurnitureInstance":
        return cls(
            instance_id=data["instance_id"],
            sku=data["sku"],
            category=FurnitureCategory(data["category"]),
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            style=DecorationStyle(data["style"]),
            color=data["color"],
            purchase_price=money(data["purchase_price"]),
            installed_room_id=data["installed_room_id"],
            quality_rating=float(data.get("quality_rating", 7.0)),
            comfort_bonus=float(data.get("comfort_bonus", 5.0)),
            acoustic_damping=float(data.get("acoustic_damping", 0.1)),
            condition=float(data.get("condition", 100.0)),
            upgrade_level=int(data.get("upgrade_level", 1)),
        )


class InteriorDesignManager:
    """Manages furniture ownership, placement, moves, replacements, and upgrades."""

    def __init__(self, items: Optional[Dict[str, FurnitureInstance]] = None) -> None:
        self.items: Dict[str, FurnitureInstance] = items or {}

    def buy_furniture(
        self,
        sku: str,
        room: Room,
        color: Optional[str] = None,
        instance_id: Optional[str] = None,
    ) -> FurnitureInstance:
        if sku not in FURNITURE_CATALOG:
            raise KeyError(f"Unknown furniture SKU: {sku}")
        cat = FURNITURE_CATALOG[sku]
        chosen_color = color if color in cat.color_variants else cat.color_variants[0]
        fid = instance_id or f"furn_{uuid.uuid4().hex[:8]}"
        inst = FurnitureInstance(
            instance_id=fid,
            sku=cat.sku,
            category=cat.category,
            name_en=cat.name_en,
            name_fa=cat.name_fa,
            style=cat.style,
            color=chosen_color,
            purchase_price=cat.base_price,
            installed_room_id=room.room_id,
            quality_rating=cat.quality_rating,
            comfort_bonus=cat.comfort_bonus,
            acoustic_damping=cat.acoustic_damping,
        )
        self.items[fid] = inst
        if fid not in room.furniture_ids:
            room.furniture_ids.append(fid)
        return inst

    def move_furniture(self, instance_id: str, from_room: Room, to_room: Room) -> FurnitureInstance:
        inst = self.items[instance_id]
        if instance_id in from_room.furniture_ids:
            from_room.furniture_ids.remove(instance_id)
        if instance_id not in to_room.furniture_ids:
            to_room.furniture_ids.append(instance_id)
        inst.installed_room_id = to_room.room_id
        return inst

    def replace_furniture(
        self,
        old_instance_id: str,
        new_sku: str,
        room: Room,
        color: Optional[str] = None,
    ) -> Dict[str, Any]:
        old_inst = self.items.pop(old_instance_id)
        if old_instance_id in room.furniture_ids:
            room.furniture_ids.remove(old_instance_id)
        trade_in = money(old_inst.purchase_price * Decimal("0.35"))
        new_inst = self.buy_furniture(new_sku, room, color=color)
        net_cost = money(max(Decimal("0.00"), new_inst.purchase_price - trade_in))
        return {
            "removed_id": old_instance_id,
            "new_item": new_inst,
            "trade_in_credit": trade_in,
            "net_cost": net_cost,
        }

    def upgrade_furniture(self, instance_id: str) -> Dict[str, Any]:
        inst = self.items[instance_id]
        upgrade_cost = money(inst.purchase_price * Decimal("0.25"))
        inst.upgrade_level += 1
        inst.quality_rating = min(10.0, round(inst.quality_rating + 0.6, 2))
        inst.comfort_bonus = min(10.0, round(inst.comfort_bonus + 0.5, 2))
        inst.condition = 100.0
        inst.purchase_price = money(inst.purchase_price + upgrade_cost)
        return {
            "instance_id": instance_id,
            "upgrade_level": inst.upgrade_level,
            "upgrade_cost": upgrade_cost,
            "quality_rating": inst.quality_rating,
        }

    def remove_furniture(self, instance_id: str, room: Room) -> Optional[FurnitureInstance]:
        if instance_id in room.furniture_ids:
            room.furniture_ids.remove(instance_id)
        return self.items.pop(instance_id, None)

    def calculate_room_design_score(self, room_id: str) -> Dict[str, Any]:
        room_items = [i for i in self.items.values() if i.installed_room_id == room_id]
        if not room_items:
            return {"room_id": room_id, "score": 0.0, "acoustic_damping": 0.0, "item_count": 0}
        avg_q = sum(i.quality_rating for i in room_items) / len(room_items)
        avg_c = sum(i.comfort_bonus for i in room_items) / len(room_items)
        damping = min(0.9, round(sum(i.acoustic_damping for i in room_items), 2))
        styles = {i.style for i in room_items}
        cohesion_bonus = 1.0 if len(styles) == 1 else (0.4 if len(styles) == 2 else 0.0)
        score = min(100.0, round((avg_q * 5.0 + avg_c * 4.0 + cohesion_bonus * 10.0), 2))
        return {
            "room_id": room_id,
            "score": score,
            "acoustic_damping": damping,
            "item_count": len(room_items),
            "styles": sorted(s.value for s in styles),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"items": {fid: inst.to_dict() for fid, inst in self.items.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InteriorDesignManager":
        items = {
            fid: FurnitureInstance.from_dict(raw)
            for fid, raw in data.get("items", {}).items()
        }
        return cls(items=items)
