"""Section B: Global Goods Market — all 18 required categories."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Mapping, Optional, Tuple

from .models import D, clamp_decimal, dec_to_str, q_money, q_qty, q_rate

# Canonical 18 categories in fixed order
GOOD_CATEGORIES: Tuple[Tuple[str, str, str], ...] = (
    ("agricultural_products", "Agricultural Products", "محصولات کشاورزی"),
    ("food_products", "Food Products", "محصولات غذایی"),
    ("industrial_raw_materials", "Industrial Raw Materials", "مواد اولیه صنعتی"),
    ("metals", "Metals", "فلزات"),
    ("electronics", "Electronics", "الکترونیک"),
    ("machinery", "Machinery", "ماشین‌آلات"),
    ("vehicles_auto_parts", "Vehicles & Auto Parts", "خودرو و قطعات"),
    ("home_appliances", "Home Appliances", "لوازم خانگی"),
    ("textiles_apparel", "Textiles & Apparel", "منسوجات و پوشاک"),
    ("fictional_pharmaceuticals", "Fictional Pharmaceuticals", "داروهای تخیلی"),
    ("medical_equipment", "Medical Equipment", "تجهیزات پزشکی"),
    ("tech_products", "Tech Products", "محصولات فناوری"),
    ("software", "Software", "نرم‌افزار"),
    ("transport_equipment", "Transport Equipment", "تجهیزات حمل‌ونقل"),
    ("building_materials", "Building Materials", "مصالح ساختمانی"),
    ("cultural_goods", "Cultural Goods", "کالاهای فرهنگی"),
    ("sports_equipment", "Sports Equipment", "تجهیزات ورزشی"),
    ("consumer_goods", "Consumer Goods", "کالاهای مصرفی"),
)

CATEGORY_KEYS: Tuple[str, ...] = tuple(item[0] for item in GOOD_CATEGORIES)


@dataclass
class GoodListing:
    """Market listing for a global good."""

    good_id: str
    category: str
    name_en: str
    name_fa: str
    producer_country_id: str
    base_price: Decimal
    production_volume: Decimal
    quality: Decimal  # 1..100
    demand: Decimal
    supply_capacity: Decimal
    currency: str = "ARD"
    market_price: Optional[Decimal] = None

    def __post_init__(self) -> None:
        if self.category not in CATEGORY_KEYS:
            raise ValueError(f"Unknown good category: {self.category}")
        self.base_price = q_money(self.base_price)
        self.production_volume = q_qty(self.production_volume)
        self.quality = clamp_decimal(q_money(self.quality), Decimal("1.00"), Decimal("100.00"))
        self.demand = q_qty(self.demand)
        self.supply_capacity = q_qty(self.supply_capacity)
        if self.market_price is None:
            self.market_price = self.base_price
        else:
            self.market_price = q_money(self.market_price)

    @property
    def utilization_ratio(self) -> Decimal:
        if self.supply_capacity <= Decimal("0"):
            return Decimal("1.000000")
        return q_rate(self.demand / self.supply_capacity)

    def to_dict(self) -> Dict[str, str]:
        return {
            "good_id": self.good_id,
            "category": self.category,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "producer_country_id": self.producer_country_id,
            "base_price": dec_to_str(self.base_price),
            "production_volume": dec_to_str(self.production_volume),
            "quality": dec_to_str(self.quality),
            "demand": dec_to_str(self.demand),
            "supply_capacity": dec_to_str(self.supply_capacity),
            "currency": self.currency,
            "market_price": dec_to_str(self.market_price or self.base_price),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, str]) -> "GoodListing":
        return cls(
            good_id=str(data["good_id"]),
            category=str(data["category"]),
            name_en=str(data["name_en"]),
            name_fa=str(data.get("name_fa", data["name_en"])),
            producer_country_id=str(data["producer_country_id"]),
            base_price=q_money(data["base_price"]),
            production_volume=q_qty(data["production_volume"]),
            quality=q_money(data["quality"]),
            demand=q_qty(data["demand"]),
            supply_capacity=q_qty(data["supply_capacity"]),
            currency=str(data.get("currency", "ARD")),
            market_price=q_money(data.get("market_price", data["base_price"])),
        )


class GlobalGoodsMarket:
    """Registry and dynamic pricing engine for the 18 global good categories."""

    def __init__(self) -> None:
        self._goods: Dict[str, GoodListing] = {}
        self.categories: Tuple[Tuple[str, str, str], ...] = GOOD_CATEGORIES

    def register_good(self, listing: GoodListing) -> GoodListing:
        self._goods[listing.good_id] = listing
        return listing

    def get_good(self, good_id: str) -> GoodListing:
        if good_id not in self._goods:
            raise KeyError(f"Good not found: {good_id}")
        return self._goods[good_id]

    def list_goods(self, category: Optional[str] = None, producer_country_id: Optional[str] = None) -> List[GoodListing]:
        items = list(self._goods.values())
        if category is not None:
            items = [g for g in items if g.category == category]
        if producer_country_id is not None:
            items = [g for g in items if g.producer_country_id == producer_country_id]
        return sorted(items, key=lambda x: x.good_id)

    def covered_categories(self) -> List[str]:
        return sorted({g.category for g in self._goods.values()})

    def seed_default_catalog(self) -> None:
        """Populate one representative fictional good for each of the 18 categories."""
        defaults = [
            ("G-AGR-01", "agricultural_products", "Golden Saffron Grain", "غله زعفران طلایی", "ARI", "18.50", "5000", "92", "3800", "6000", "ARD"),
            ("G-FOO-01", "food_products", "Sun-Dried Olive Preserve", "کنسرو زیتون آفتابی", "ARI", "12.00", "4200", "88", "3400", "5000", "ARD"),
            ("G-RAW-01", "industrial_raw_materials", "Refined Silica Polymer", "پلیمر سیلیس تصفیه‌شده", "SOL", "42.00", "3500", "85", "3200", "4000", "SLD"),
            ("G-MET-01", "metals", "Alloy Titanium Ingot", "شمش آلیاژ تیتانیوم", "VEL", "145.00", "2200", "91", "1900", "2600", "VLR"),
            ("G-ELC-01", "electronics", "Aurora Sensor Module", "ماژول حسگر آرورا", "VEL", "210.00", "1800", "94", "1700", "2100", "VLR"),
            ("G-MAC-01", "machinery", "Precision CNC Spindle", "اسپیندل دقیق CNC", "VEL", "1850.00", "300", "90", "260", "360", "VLR"),
            ("G-VEH-01", "vehicles_auto_parts", "Hybrid Drive Axle", "محور محرک هیبریدی", "VEL", "620.00", "900", "89", "820", "1100", "VLR"),
            ("G-APP-01", "home_appliances", "Eco Inverter Fridge", "یخچال اینورتر اکو", "SOL", "540.00", "1100", "84", "950", "1300", "SLD"),
            ("G-TEX-01", "textiles_apparel", "Merino Weave Fabric", "پارچه بافت مرینو", "ARI", "28.00", "6500", "87", "5100", "7000", "ARD"),
            ("G-PHA-01", "fictional_pharmaceuticals", "VitaCell Recovery Tonic", "تونیک بازسازی ویتاسل", "SOL", "95.00", "1400", "93", "1250", "1600", "SLD"),
            ("G-MED-01", "medical_equipment", "PulseOptic Scanner", "اسکنر پالس‌اپتیک", "VEL", "2400.00", "180", "96", "150", "220", "VLR"),
            ("G-TEC-01", "tech_products", "MeshLink Router Pro", "روتر مش‌لینک پرو", "VEL", "165.00", "2400", "92", "2200", "2700", "VLR"),
            ("G-SOF-01", "software", "TradeLedger Enterprise Suite", "بسته نرم‌افزار تریدلجر", "NOR", "390.00", "9999", "95", "4000", "12000", "NHD"),
            ("G-TRN-01", "transport_equipment", "Modular Cargo Container", "کانتینر بار ماژولار", "SOL", "1250.00", "450", "86", "400", "550", "SLD"),
            ("G-BLD-01", "building_materials", "Basalt Fiber Panels", "پنل الیاف بازالت", "ARI", "58.00", "3800", "83", "3100", "4500", "ARD"),
            ("G-CUL-01", "cultural_goods", "Hand-Loomed Ceramic Set", "سرویس سرامیک دست‌ساز", "ARI", "74.00", "1600", "94", "1300", "1800", "ARD"),
            ("G-SPT-01", "sports_equipment", "Carbon Trail Frame", "فریم دوچرخه کربن", "NOR", "310.00", "850", "90", "760", "1000", "NHD"),
            ("G-CON-01", "consumer_goods", "Solar Desk Lamp", "چراغ مطالعه خورشیدی", "SOL", "36.00", "5200", "85", "4400", "6000", "SLD"),
        ]
        for row in defaults:
            self.register_good(
                GoodListing(
                    good_id=row[0],
                    category=row[1],
                    name_en=row[2],
                    name_fa=row[3],
                    producer_country_id=row[4],
                    base_price=D(row[5]),
                    production_volume=D(row[6]),
                    quality=D(row[7]),
                    demand=D(row[8]),
                    supply_capacity=D(row[9]),
                    currency=row[10],
                )
            )

    def adjust_stock(self, good_id: str, delta_qty: Decimal) -> Decimal:
        """Adjust available production_volume safely (never below 0)."""
        good = self.get_good(good_id)
        new_vol = q_qty(good.production_volume + D(delta_qty))
        if new_vol < Decimal("0"):
            raise ValueError(f"Insufficient production volume for {good_id}: {good.production_volume}")
        good.production_volume = new_vol
        return new_vol

    def recalculate_price(
        self,
        good_id: str,
        weather_factor: Decimal = Decimal("1"),
        shortage_factor: Decimal = Decimal("1"),
    ) -> Decimal:
        """Recalculate market_price from demand/supply ratio, weather, and shortages."""
        good = self.get_good(good_id)
        ratio = good.utilization_ratio
        # Smooth multiplier bounded between 0.65 and 2.50
        ds_mult = clamp_decimal(Decimal("0.85") + (ratio * Decimal("0.30")), Decimal("0.65"), Decimal("2.50"))
        new_price = q_money(good.base_price * ds_mult * D(weather_factor) * D(shortage_factor))
        good.market_price = max(Decimal("0.01"), new_price)
        return good.market_price

    def to_dict(self) -> Dict[str, Dict[str, str]]:
        return {gid: g.to_dict() for gid, g in sorted(self._goods.items())}

    def load_dict(self, data: Mapping[str, Mapping[str, str]]) -> None:
        self._goods = {gid: GoodListing.from_dict(v) for gid, v in data.items()}
