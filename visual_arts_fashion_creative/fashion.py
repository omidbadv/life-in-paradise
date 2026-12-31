"""Section D: Fashion & Apparel — brands, houses, runway, stores, and non-visual design/shopping.

ALL fashion brands, houses, and collections are strictly fictional / in-world.
Player clothing design and shopping are 100% text/voice/screen-reader ready
without any visual dependency (no custom TTS engine forced).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .i18n import LiveAnnouncement, announce_text
from .models import ZERO, dec_str, require_positive, to_decimal


@dataclass
class Garment:
    """A fictional garment with rich non-visual attributes for screen readers."""

    garment_id: str
    name: str
    brand_name: str
    category: str  # coat | tunic | trousers | dress | scarf | suit | jacket
    season: str
    fabric: str
    texture_desc: str
    color_name: str
    fit_desc: str
    care_instructions: str
    sizes_available: List[str]
    price: Decimal
    stock: int = 10
    designed_by: str = ""
    is_custom: bool = False

    def __post_init__(self) -> None:
        self.price = require_positive(self.price, "garment price")

    def accessible_summary(self, lang: str = "en") -> str:
        """Return a complete non-visual text description suitable for screen readers/voice."""
        if lang == "fa":
            return (
                f"{self.name} از برند خیالی {self.brand_name} | "
                f"دسته: {self.category} | پارچه: {self.fabric} ({self.texture_desc}) | "
                f"رنگ: {self.color_name} | فرم: {self.fit_desc} | "
                f"فصل: {self.season} | سایزها: {', '.join(self.sizes_available)} | "
                f"قیمت: {dec_str(self.price)} | موجودی: {self.stock} | نگهداری: {self.care_instructions}"
            )
        return (
            f"{self.name} by fictional house {self.brand_name} | "
            f"Category: {self.category} | Fabric: {self.fabric} ({self.texture_desc}) | "
            f"Color: {self.color_name} | Fit: {self.fit_desc} | "
            f"Season: {self.season} | Sizes: {', '.join(self.sizes_available)} | "
            f"Price: {dec_str(self.price)} | Stock: {self.stock} | Care: {self.care_instructions}"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "garment_id": self.garment_id,
            "name": self.name,
            "brand_name": self.brand_name,
            "category": self.category,
            "season": self.season,
            "fabric": self.fabric,
            "texture_desc": self.texture_desc,
            "color_name": self.color_name,
            "fit_desc": self.fit_desc,
            "care_instructions": self.care_instructions,
            "sizes_available": list(self.sizes_available),
            "price": dec_str(self.price),
            "stock": self.stock,
            "designed_by": self.designed_by,
            "is_custom": self.is_custom,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Garment":
        return cls(
            garment_id=data["garment_id"],
            name=data["name"],
            brand_name=data["brand_name"],
            category=data["category"],
            season=data["season"],
            fabric=data["fabric"],
            texture_desc=data["texture_desc"],
            color_name=data["color_name"],
            fit_desc=data["fit_desc"],
            care_instructions=data.get("care_instructions", "Gentle wash"),
            sizes_available=list(data.get("sizes_available", ["S", "M", "L"])),
            price=to_decimal(data["price"]),
            stock=int(data.get("stock", 10)),
            designed_by=data.get("designed_by", ""),
            is_custom=bool(data.get("is_custom", False)),
        )


@dataclass
class FashionHouse:
    """Fictional fashion house combining design, seasonal collections, and revenue."""

    house_id: str
    brand_name: str
    lead_designer: str
    specialty: str
    manufacturer_name: str
    store_name: str
    tailor_shop_name: str
    revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    ad_contract_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    seasonal_collections: Dict[str, List[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.revenue = to_decimal(self.revenue)
        self.ad_contract_revenue = to_decimal(self.ad_contract_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "house_id": self.house_id,
            "brand_name": self.brand_name,
            "lead_designer": self.lead_designer,
            "specialty": self.specialty,
            "manufacturer_name": self.manufacturer_name,
            "store_name": self.store_name,
            "tailor_shop_name": self.tailor_shop_name,
            "revenue": dec_str(self.revenue),
            "ad_contract_revenue": dec_str(self.ad_contract_revenue),
            "seasonal_collections": {k: list(v) for k, v in self.seasonal_collections.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FashionHouse":
        return cls(
            house_id=data["house_id"],
            brand_name=data["brand_name"],
            lead_designer=data["lead_designer"],
            specialty=data["specialty"],
            manufacturer_name=data["manufacturer_name"],
            store_name=data["store_name"],
            tailor_shop_name=data["tailor_shop_name"],
            revenue=to_decimal(data.get("revenue", "0.00")),
            ad_contract_revenue=to_decimal(data.get("ad_contract_revenue", "0.00")),
            seasonal_collections={
                k: list(v) for k, v in data.get("seasonal_collections", {}).items()
            },
        )


@dataclass
class RunwayShow:
    """Live runway show and fashion expo event with NPC models and photographers."""

    show_id: str
    title: str
    house_id: str
    season: str
    npc_models: List[str]
    npc_photographers: List[str]
    garment_ids: List[str]
    ticket_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    expo_booth_fee: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.ticket_revenue = to_decimal(self.ticket_revenue)
        self.expo_booth_fee = to_decimal(self.expo_booth_fee)

    def narrate(self, garments: Dict[str, Garment], lang: str = "en") -> str:
        """Provide a vivid, fully non-visual narration of the runway show."""
        lines: List[str] = []
        if lang == "fa":
            lines.append(f"نمایش زنده مد «{self.title}» — فصل {self.season}")
            lines.append(f"مدل‌ها: {', '.join(self.npc_models)} | عکاسان: {', '.join(self.npc_photographers)}")
        else:
            lines.append(f"Live Runway Show: '{self.title}' — {self.season} Season")
            lines.append(f"Models: {', '.join(self.npc_models)} | Photographers: {', '.join(self.npc_photographers)}")
        for idx, gid in enumerate(self.garment_ids, start=1):
            g = garments.get(gid)
            if g:
                prefix = f"نگاه {idx}: " if lang == "fa" else f"Look {idx}: "
                lines.append(prefix + g.accessible_summary(lang))
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "show_id": self.show_id,
            "title": self.title,
            "house_id": self.house_id,
            "season": self.season,
            "npc_models": list(self.npc_models),
            "npc_photographers": list(self.npc_photographers),
            "garment_ids": list(self.garment_ids),
            "ticket_revenue": dec_str(self.ticket_revenue),
            "expo_booth_fee": dec_str(self.expo_booth_fee),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RunwayShow":
        return cls(
            show_id=data["show_id"],
            title=data["title"],
            house_id=data["house_id"],
            season=data["season"],
            npc_models=list(data.get("npc_models", [])),
            npc_photographers=list(data.get("npc_photographers", [])),
            garment_ids=list(data.get("garment_ids", [])),
            ticket_revenue=to_decimal(data.get("ticket_revenue", "0.00")),
            expo_booth_fee=to_decimal(data.get("expo_booth_fee", "0.00")),
        )


@dataclass
class AdContract:
    """Fictional brand advertising contract."""

    contract_id: str
    house_id: str
    brand_partner: str
    fee: Decimal
    campaign_name: str

    def __post_init__(self) -> None:
        self.fee = require_positive(self.fee, "ad contract fee")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "house_id": self.house_id,
            "brand_partner": self.brand_partner,
            "fee": dec_str(self.fee),
            "campaign_name": self.campaign_name,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AdContract":
        return cls(
            contract_id=data["contract_id"],
            house_id=data["house_id"],
            brand_partner=data["brand_partner"],
            fee=to_decimal(data["fee"]),
            campaign_name=data["campaign_name"],
        )


class FashionSystem:
    """Apparel market, houses, manufacturing, tailor orders, runway, and non-visual shopping."""

    def __init__(self) -> None:
        self.houses: Dict[str, FashionHouse] = {}
        self.garments: Dict[str, Garment] = {}
        self.runway_shows: Dict[str, RunwayShow] = {}
        self.ad_contracts: Dict[str, AdContract] = {}
        self.orders: List[Dict[str, str]] = []

    def register_house(self, house: FashionHouse) -> FashionHouse:
        self.houses[house.house_id] = house
        return house

    def manufacture_garment(
        self,
        house_id: str,
        garment: Garment,
        units: int = 10,
    ) -> Garment:
        """Manufacture garments for a seasonal collection inside a fashion house."""
        if units <= 0:
            raise ValueError("Manufactured units must be positive")
        house = self.houses[house_id]
        garment.stock = units
        self.garments[garment.garment_id] = garment
        house.seasonal_collections.setdefault(garment.season, [])
        if garment.garment_id not in house.seasonal_collections[garment.season]:
            house.seasonal_collections[garment.season].append(garment.garment_id)
        return garment

    def player_design_custom_garment(
        self,
        garment_id: str,
        house_id: str,
        designer_name: str,
        name: str,
        category: str,
        fabric: str,
        texture_desc: str,
        color_name: str,
        fit_desc: str,
        size: str,
        season: str = "Autumn",
        care_instructions: str = "Cool hand wash",
        unit_price: Decimal = Decimal("145.00"),
        lang: str = "en",
    ) -> Dict[str, Any]:
        """Fully non-visual, voice/screen-reader-ready custom clothing design flow."""
        house = self.houses[house_id]
        garment = Garment(
            garment_id=garment_id,
            name=name,
            brand_name=house.brand_name,
            category=category,
            season=season,
            fabric=fabric,
            texture_desc=texture_desc,
            color_name=color_name,
            fit_desc=fit_desc,
            care_instructions=care_instructions,
            sizes_available=[size],
            price=unit_price,
            stock=1,
            designed_by=designer_name,
            is_custom=True,
        )
        self.garments[garment_id] = garment
        house.seasonal_collections.setdefault(season, []).append(garment_id)
        summary = garment.accessible_summary(lang)
        announcement: LiveAnnouncement = announce_text(
            f"Custom garment designed at {house.tailor_shop_name}: {summary}",
            f"لباس سفارشی در خیاطی {house.tailor_shop_name} طراحی شد: {summary}",
            lang=lang,
            aria_live="polite",
        )
        return {
            "garment": garment,
            "summary": summary,
            "announcement": announcement,
        }

    def list_accessible_catalog(
        self,
        lang: str = "en",
        category: Optional[str] = None,
        max_price: Optional[Decimal] = None,
    ) -> List[str]:
        """Return text-only, screen-reader-ready catalog entries for shopping."""
        results: List[str] = []
        for g in self.garments.values():
            if g.stock <= 0:
                continue
            if category and g.category.lower() != category.lower():
                continue
            if max_price is not None and g.price > to_decimal(max_price):
                continue
            results.append(g.accessible_summary(lang))
        return results

    def player_purchase_garment(
        self,
        garment_id: str,
        buyer_name: str,
        size: str,
        quantity: int = 1,
        lang: str = "en",
    ) -> Dict[str, Any]:
        """Non-visual checkout flow for buying clothing."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        garment = self.garments[garment_id]
        if size not in garment.sizes_available:
            raise ValueError(f"Size '{size}' unavailable; choose from {garment.sizes_available}")
        if garment.stock < quantity:
            raise ValueError(f"Insufficient stock for {garment.name}")

        total = to_decimal(garment.price * quantity)
        garment.stock -= quantity

        # Attribute revenue to matching house
        for house in self.houses.values():
            if house.brand_name == garment.brand_name:
                house.revenue = to_decimal(house.revenue + total)
                break

        order = {
            "buyer": buyer_name,
            "garment_id": garment_id,
            "name": garment.name,
            "size": size,
            "quantity": str(quantity),
            "total_price": dec_str(total),
        }
        self.orders.append(order)
        announcement = announce_text(
            f"Purchase confirmed for {buyer_name}: {quantity}x {garment.name}, size {size}, total {dec_str(total)}.",
            f"خرید برای {buyer_name} تایید شد: {quantity} عدد {garment.name}، سایز {size}، مبلغ کل {dec_str(total)}.",
            lang=lang,
            aria_live="assertive",
        )
        return {"order": order, "total": total, "announcement": announcement}

    def host_runway_show(self, show: RunwayShow) -> RunwayShow:
        self.runway_shows[show.show_id] = show
        house = self.houses[show.house_id]
        net = to_decimal(show.ticket_revenue - show.expo_booth_fee)
        if net > ZERO:
            house.revenue = to_decimal(house.revenue + net)
        return show

    def sign_ad_contract(self, contract: AdContract) -> AdContract:
        self.ad_contracts[contract.contract_id] = contract
        house = self.houses[contract.house_id]
        house.ad_contract_revenue = to_decimal(house.ad_contract_revenue + contract.fee)
        house.revenue = to_decimal(house.revenue + contract.fee)
        return contract

    def to_dict(self) -> Dict[str, Any]:
        return {
            "houses": {k: v.to_dict() for k, v in self.houses.items()},
            "garments": {k: v.to_dict() for k, v in self.garments.items()},
            "runway_shows": {k: v.to_dict() for k, v in self.runway_shows.items()},
            "ad_contracts": {k: v.to_dict() for k, v in self.ad_contracts.items()},
            "orders": list(self.orders),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FashionSystem":
        sys = cls()
        for k, v in data.get("houses", {}).items():
            sys.houses[k] = FashionHouse.from_dict(v)
        for k, v in data.get("garments", {}).items():
            sys.garments[k] = Garment.from_dict(v)
        for k, v in data.get("runway_shows", {}).items():
            sys.runway_shows[k] = RunwayShow.from_dict(v)
        for k, v in data.get("ad_contracts", {}).items():
            sys.ad_contracts[k] = AdContract.from_dict(v)
        sys.orders = list(data.get("orders", []))
        return sys
