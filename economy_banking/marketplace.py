"""Marketplace, regional dynamic pricing, retail/wholesale, P2P barter, and escrow.

Scales lazily across Paradise's 500 provinces + 500 states structure without
pre-allocating unnecessary memory.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import random
from typing import Dict, List, Mapping, Optional, Tuple

from .accessibility import AnnouncementQueue
from .currency import Money, MoneyInput, to_decimal
from .income_tax import TaxSystem

SCHEMA_VERSION = 1

PRODUCT_CATEGORIES: Tuple[str, ...] = (
    "groceries",
    "electronics",
    "tools",
    "kitchen_ingredients",
    "instruments",
    "vehicles",
    "properties",
    "raw_materials",
    "art_works",
)

WEATHER_MODIFIERS: Dict[str, Decimal] = {
    "sunny": Decimal("1.00"),
    "rain": Decimal("1.04"),
    "storm": Decimal("1.18"),
    "drought": Decimal("1.22"),
    "snow": Decimal("1.12"),
}


@dataclass(frozen=True)
class Product:
    """Catalog product or tradable asset."""

    product_id: str
    name_en: str
    name_fa: str
    category: str
    base_price: Money
    unit: str = "unit"
    vat_exempt: bool = False
    perishable: bool = False
    bulk_threshold: int = 10
    bulk_discount_rate: Decimal = Decimal("0.10")

    def to_dict(self) -> Dict[str, object]:
        return {
            "product_id": self.product_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "category": self.category,
            "base_price": self.base_price.to_dict(),
            "unit": self.unit,
            "vat_exempt": self.vat_exempt,
            "perishable": self.perishable,
            "bulk_threshold": self.bulk_threshold,
            "bulk_discount_rate": str(self.bulk_discount_rate),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Product":
        return cls(
            product_id=str(data["product_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            category=str(data["category"]),
            base_price=Money.from_dict(data["base_price"]),  # type: ignore[arg-type]
            unit=str(data.get("unit", "unit")),
            vat_exempt=bool(data.get("vat_exempt", False)),
            perishable=bool(data.get("perishable", False)),
            bulk_threshold=int(data.get("bulk_threshold", 10)),
            bulk_discount_rate=to_decimal(str(data.get("bulk_discount_rate", "0.10"))),
        )


def default_catalog() -> Dict[str, Product]:
    """Curated catalog covering all 9 Paradise product categories."""
    items = [
        Product("GROC-BREAD", "Artisan Bread", "نان تازه", "groceries", Money("3.50", "PRD"), "loaf", vat_exempt=True, perishable=True, bulk_threshold=12),
        Product("GROC-RICE", "Paradise Basmati Rice", "برنج باسماتی پردایس", "groceries", Money("18.00", "PRD"), "bag", vat_exempt=True, bulk_threshold=10),
        Product("ELEC-PHONE", "Accessible Smartphone", "گوشی هوشمند دسترس‌پذیر", "electronics", Money("450.00", "PRD"), "device", bulk_threshold=5, bulk_discount_rate=Decimal("0.08")),
        Product("ELEC-LAPTOP", "Paradise Laptop", "لپ‌تاپ پردایس", "electronics", Money("1200.00", "PRD"), "device", bulk_threshold=5, bulk_discount_rate=Decimal("0.10")),
        Product("TOOL-WRENCH", "Precision Wrench Set", "ست آچار دقیق", "tools", Money("55.00", "PRD"), "set"),
        Product("KITCH-SAFFRON", "Saffron Threads", "زعفران ممتاز", "kitchen_ingredients", Money("42.00", "PRD"), "pack", perishable=False),
        Product("KITCH-OLIVE", "Extra Virgin Olive Oil", "روغن زیتون فرابکر", "kitchen_ingredients", Money("24.00", "PRD"), "bottle", vat_exempt=True),
        Product("INST-GUITAR", "Acoustic Guitar", "گیتار آکوستیک", "instruments", Money("320.00", "PRD"), "instrument", bulk_threshold=4),
        Product("INST-TAR", "Traditional Tar", "تار سنتی", "instruments", Money("480.00", "PRD"), "instrument", bulk_threshold=3),
        Product("VEH-BIKE", "City Commuter Bicycle", "دوچرخه شهری", "vehicles", Money("380.00", "PRD"), "vehicle", bulk_threshold=3, bulk_discount_rate=Decimal("0.07")),
        Product("VEH-CAR", "Electric Sedan", "خودرو سدان برقی", "vehicles", Money("28500.00", "PRD"), "vehicle", bulk_threshold=2, bulk_discount_rate=Decimal("0.05")),
        Product("PROP-APT", "Two-Bedroom Apartment", "آپارتمان دوخوابه", "properties", Money("185000.00", "PRD"), "property", vat_exempt=True, bulk_threshold=2, bulk_discount_rate=Decimal("0.03")),
        Product("RAW-WOOD", "Seasoned Timber", "چوب خشک‌شده", "raw_materials", Money("15.00", "PRD"), "plank", bulk_threshold=20, bulk_discount_rate=Decimal("0.15")),
        Product("RAW-STEEL", "Structural Steel Bar", "میلگرد فولادی", "raw_materials", Money("40.00", "PRD"), "bar", bulk_threshold=20, bulk_discount_rate=Decimal("0.14")),
        Product("ART-CANVAS", "Signed Oil Painting", "تابلوی رنگ روغن امضاشده", "art_works", Money("750.00", "PRD"), "artwork", bulk_threshold=3, bulk_discount_rate=Decimal("0.08")),
    ]
    return {p.product_id: p for p in items}


@dataclass
class RegionalMarketState:
    """Dynamic supply, demand, shortage, and weather state for a province or state."""

    region_id: str  # e.g. "PROV-001" .. "PROV-500" or "STATE-001" .. "STATE-500"
    supply_index: Decimal = Decimal("1.00")
    demand_index: Decimal = Decimal("1.00")
    shortage: bool = False
    weather: str = "sunny"

    def price_multiplier(self) -> Decimal:
        """Compute dynamic regional price multiplier."""
        sd_ratio = self.demand_index / max(Decimal("0.25"), self.supply_index)
        shortage_boost = Decimal("1.30") if self.shortage else Decimal("1.00")
        weather_mod = WEATHER_MODIFIERS.get(self.weather, Decimal("1.00"))
        mult = sd_ratio * shortage_boost * weather_mod
        return max(Decimal("0.55"), min(Decimal("2.80"), mult)).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "region_id": self.region_id,
            "supply_index": str(self.supply_index),
            "demand_index": str(self.demand_index),
            "shortage": self.shortage,
            "weather": self.weather,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "RegionalMarketState":
        return cls(
            region_id=str(data["region_id"]),
            supply_index=to_decimal(str(data.get("supply_index", "1.00"))),
            demand_index=to_decimal(str(data.get("demand_index", "1.00"))),
            shortage=bool(data.get("shortage", False)),
            weather=str(data.get("weather", "sunny")),
        )


@dataclass
class OrderReceipt:
    """Itemized receipt with bulk discount and VAT."""

    receipt_id: str
    buyer_id: str
    seller_id: str
    region_id: str
    product_id: str
    product_name_en: str
    product_name_fa: str
    quantity: int
    unit_price: Money
    subtotal: Money
    discount: Money
    vat: Money
    total: Money

    def describe(self, lang: str = "fa") -> str:
        if lang == "fa":
            return (
                f"رسید سفارش {self.receipt_id}: {self.quantity} عدد {self.product_name_fa}، "
                f"جمع جزء {self.subtotal.format('fa')}، تخفیف {self.discount.format('fa')}، "
                f"مالیات ارزش افزوده {self.vat.format('fa')}، مبلغ کل {self.total.format('fa')}."
            )
        return (
            f"Order receipt {self.receipt_id}: {self.quantity} x {self.product_name_en}, "
            f"subtotal {self.subtotal.format('en')}, discount {self.discount.format('en')}, "
            f"VAT {self.vat.format('en')}, total {self.total.format('en')}."
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "receipt_id": self.receipt_id,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "region_id": self.region_id,
            "product_id": self.product_id,
            "product_name_en": self.product_name_en,
            "product_name_fa": self.product_name_fa,
            "quantity": self.quantity,
            "unit_price": self.unit_price.to_dict(),
            "subtotal": self.subtotal.to_dict(),
            "discount": self.discount.to_dict(),
            "vat": self.vat.to_dict(),
            "total": self.total.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "OrderReceipt":
        return cls(
            receipt_id=str(data["receipt_id"]),
            buyer_id=str(data["buyer_id"]),
            seller_id=str(data["seller_id"]),
            region_id=str(data["region_id"]),
            product_id=str(data["product_id"]),
            product_name_en=str(data["product_name_en"]),
            product_name_fa=str(data["product_name_fa"]),
            quantity=int(data["quantity"]),
            unit_price=Money.from_dict(data["unit_price"]),  # type: ignore[arg-type]
            subtotal=Money.from_dict(data["subtotal"]),  # type: ignore[arg-type]
            discount=Money.from_dict(data["discount"]),  # type: ignore[arg-type]
            vat=Money.from_dict(data["vat"]),  # type: ignore[arg-type]
            total=Money.from_dict(data["total"]),  # type: ignore[arg-type]
        )


@dataclass
class EscrowOrder:
    """Escrow transaction protecting buyer and seller until confirmation or refund."""

    escrow_id: str
    buyer_id: str
    seller_id: str
    product_id: str
    quantity: int
    held_amount: Money
    status: str = "held"  # held | released | refunded

    def to_dict(self) -> Dict[str, object]:
        return {
            "escrow_id": self.escrow_id,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "product_id": self.product_id,
            "quantity": self.quantity,
            "held_amount": self.held_amount.to_dict(),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "EscrowOrder":
        return cls(
            escrow_id=str(data["escrow_id"]),
            buyer_id=str(data["buyer_id"]),
            seller_id=str(data["seller_id"]),
            product_id=str(data["product_id"]),
            quantity=int(data["quantity"]),
            held_amount=Money.from_dict(data["held_amount"]),  # type: ignore[arg-type]
            status=str(data.get("status", "held")),
        )


@dataclass
class TradeOffer:
    """P2P player-NPC barter & negotiation offer."""

    trade_id: str
    proposer_id: str
    counterparty_id: str
    offered_items: Dict[str, int]
    requested_items: Dict[str, int]
    cash_sweetener: Money = field(default_factory=lambda: Money.zero("PRD"))
    status: str = "pending"  # pending | accepted | rejected

    def to_dict(self) -> Dict[str, object]:
        return {
            "trade_id": self.trade_id,
            "proposer_id": self.proposer_id,
            "counterparty_id": self.counterparty_id,
            "offered_items": dict(self.offered_items),
            "requested_items": dict(self.requested_items),
            "cash_sweetener": self.cash_sweetener.to_dict(),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TradeOffer":
        return cls(
            trade_id=str(data["trade_id"]),
            proposer_id=str(data["proposer_id"]),
            counterparty_id=str(data["counterparty_id"]),
            offered_items={k: int(v) for k, v in data.get("offered_items", {}).items()},  # type: ignore[union-attr]
            requested_items={k: int(v) for k, v in data.get("requested_items", {}).items()},  # type: ignore[union-attr]
            cash_sweetener=Money.from_dict(data["cash_sweetener"])  # type: ignore[arg-type]
            if "cash_sweetener" in data
            else Money.zero("PRD"),
            status=str(data.get("status", "pending")),
        )


class Marketplace:
    """Nationwide marketplace with lazy 500-province + 500-state pricing & trading."""

    def __init__(
        self,
        *,
        catalog: Optional[Dict[str, Product]] = None,
        tax_system: Optional[TaxSystem] = None,
        announcements: Optional[AnnouncementQueue] = None,
    ) -> None:
        self.catalog: Dict[str, Product] = catalog if catalog is not None else default_catalog()
        self.tax_system = tax_system
        self.announcements = announcements
        self.regional_states: Dict[str, RegionalMarketState] = {}
        self.inventories: Dict[str, Dict[str, int]] = {}  # actor_id -> product_id -> qty
        self.receipts: List[OrderReceipt] = []
        self.escrows: Dict[str, EscrowOrder] = {}
        self.trades: Dict[str, TradeOffer] = {}
        self._seq: int = 1

    def _next_id(self, prefix: str) -> str:
        ident = f"{prefix}-{self._seq:06d}"
        self._seq += 1
        return ident

    def _emit(self, event_key: str, **kwargs: object) -> None:
        if self.announcements is not None:
            self.announcements.emit(event_key, **kwargs)

    def get_region_state(self, region_id: str) -> RegionalMarketState:
        """Lazily initialize region state (supports PROV-001..500 & STATE-001..500)."""
        if region_id not in self.regional_states:
            self.regional_states[region_id] = RegionalMarketState(region_id=region_id)
        return self.regional_states[region_id]

    def set_region_conditions(
        self,
        region_id: str,
        *,
        supply_index: Optional[MoneyInput] = None,
        demand_index: Optional[MoneyInput] = None,
        shortage: Optional[bool] = None,
        weather: Optional[str] = None,
    ) -> RegionalMarketState:
        st = self.get_region_state(region_id)
        if supply_index is not None:
            st.supply_index = max(Decimal("0.25"), to_decimal(supply_index))
        if demand_index is not None:
            st.demand_index = max(Decimal("0.25"), to_decimal(demand_index))
        if shortage is not None:
            st.shortage = shortage
        if weather is not None:
            st.weather = weather if weather in WEATHER_MODIFIERS else "sunny"
        return st

    def add_inventory(self, actor_id: str, product_id: str, qty: int) -> int:
        if qty < 0:
            raise ValueError("qty must be non-negative.")
        inv = self.inventories.setdefault(actor_id, {})
        inv[product_id] = inv.get(product_id, 0) + qty
        return inv[product_id]

    def get_inventory(self, actor_id: str, product_id: str) -> int:
        return self.inventories.get(actor_id, {}).get(product_id, 0)

    def quote_unit_price(
        self,
        product_id: str,
        region_id: str = "PROV-001",
        *,
        inflation_multiplier: Decimal = Decimal("1"),
    ) -> Money:
        product = self.catalog[product_id]
        state = self.get_region_state(region_id)
        mult = state.price_multiplier() * inflation_multiplier
        return product.base_price * mult

    def buy(
        self,
        buyer_id: str,
        seller_id: str,
        product_id: str,
        quantity: int,
        *,
        region_id: str = "PROV-001",
        inflation_multiplier: Decimal = Decimal("1"),
        tax_period: str = "2026-01",
    ) -> OrderReceipt:
        if quantity <= 0:
            raise ValueError("quantity must be positive.")
        product = self.catalog[product_id]
        seller_qty = self.get_inventory(seller_id, product_id)
        if seller_qty < quantity:
            raise ValueError(f"Seller {seller_id} only has {seller_qty} of {product_id}.")

        unit_price = self.quote_unit_price(
            product_id, region_id=region_id, inflation_multiplier=inflation_multiplier
        )
        subtotal = unit_price * quantity
        discount = Money.zero(subtotal.currency)
        if quantity >= product.bulk_threshold:
            discount = subtotal * product.bulk_discount_rate
        taxable = subtotal - discount
        if self.tax_system is not None:
            vat = self.tax_system.calculate_vat(taxable, region_id=region_id, exempt=product.vat_exempt)
            if vat.amount > 0:
                self.tax_system.record_vat_paid(buyer_id, tax_period, vat)
        else:
            vat = Money.zero(subtotal.currency) if product.vat_exempt else taxable * Decimal("0.09")
        total = taxable + vat

        # Update inventories
        self.inventories[seller_id][product_id] -= quantity
        self.add_inventory(buyer_id, product_id, quantity)

        receipt = OrderReceipt(
            receipt_id=self._next_id("ORD"),
            buyer_id=buyer_id,
            seller_id=seller_id,
            region_id=region_id,
            product_id=product_id,
            product_name_en=product.name_en,
            product_name_fa=product.name_fa,
            quantity=quantity,
            unit_price=unit_price,
            subtotal=subtotal,
            discount=discount,
            vat=vat,
            total=total,
        )
        self.receipts.append(receipt)
        self._emit(
            "market_buy",
            qty=quantity,
            item=product.name_en,
            total=total.format("en"),
            vat=vat.format("en"),
        )
        return receipt

    def create_escrow(
        self,
        buyer_id: str,
        seller_id: str,
        product_id: str,
        quantity: int,
        held_amount: Money,
    ) -> EscrowOrder:
        escrow = EscrowOrder(
            escrow_id=self._next_id("ESC"),
            buyer_id=buyer_id,
            seller_id=seller_id,
            product_id=product_id,
            quantity=quantity,
            held_amount=held_amount,
        )
        self.escrows[escrow.escrow_id] = escrow
        return escrow

    def release_escrow(self, escrow_id: str) -> EscrowOrder:
        esc = self.escrows[escrow_id]
        if esc.status != "held":
            raise ValueError(f"Escrow {escrow_id} is already {esc.status}.")
        esc.status = "released"
        if self.get_inventory(esc.seller_id, esc.product_id) >= esc.quantity:
            self.inventories[esc.seller_id][esc.product_id] -= esc.quantity
            self.add_inventory(esc.buyer_id, esc.product_id, esc.quantity)
        return esc

    def refund_escrow(self, escrow_id: str) -> EscrowOrder:
        esc = self.escrows[escrow_id]
        if esc.status != "held":
            raise ValueError(f"Escrow {escrow_id} is already {esc.status}.")
        esc.status = "refunded"
        self._emit("market_refund", escrow_id=escrow_id, amount=esc.held_amount.format("en"))
        return esc

    def propose_barter(
        self,
        proposer_id: str,
        counterparty_id: str,
        offered_items: Dict[str, int],
        requested_items: Dict[str, int],
        cash_sweetener: Optional[Money] = None,
    ) -> TradeOffer:
        offer = TradeOffer(
            trade_id=self._next_id("TRD"),
            proposer_id=proposer_id,
            counterparty_id=counterparty_id,
            offered_items=dict(offered_items),
            requested_items=dict(requested_items),
            cash_sweetener=cash_sweetener or Money.zero("PRD"),
        )
        self.trades[offer.trade_id] = offer
        return offer

    def evaluate_barter_fairness(
        self, offer: TradeOffer, region_id: str = "PROV-001", tolerance: Decimal = Decimal("0.15")
    ) -> bool:
        """Return True if offered value + cash is within tolerance of requested value."""
        offered_val = offer.cash_sweetener
        for pid, qty in offer.offered_items.items():
            offered_val = offered_val + (self.quote_unit_price(pid, region_id) * qty)
        requested_val = Money.zero(offered_val.currency)
        for pid, qty in offer.requested_items.items():
            requested_val = requested_val + (self.quote_unit_price(pid, region_id) * qty)
        if requested_val.amount <= 0:
            return True
        return offered_val.amount >= requested_val.amount * (Decimal("1") - tolerance)

    def execute_barter(self, trade_id: str, *, region_id: str = "PROV-001") -> bool:
        offer = self.trades[trade_id]
        if offer.status != "pending":
            raise ValueError(f"Trade {trade_id} is already {offer.status}.")
        for pid, qty in offer.offered_items.items():
            if self.get_inventory(offer.proposer_id, pid) < qty:
                offer.status = "rejected"
                return False
        for pid, qty in offer.requested_items.items():
            if self.get_inventory(offer.counterparty_id, pid) < qty:
                offer.status = "rejected"
                return False
        if not self.evaluate_barter_fairness(offer, region_id=region_id):
            offer.status = "rejected"
            return False
        for pid, qty in offer.offered_items.items():
            self.inventories[offer.proposer_id][pid] -= qty
            self.add_inventory(offer.counterparty_id, pid, qty)
        for pid, qty in offer.requested_items.items():
            self.inventories[offer.counterparty_id][pid] -= qty
            self.add_inventory(offer.proposer_id, pid, qty)
        offer.status = "accepted"
        self._emit("market_barter", trade_id=trade_id)
        return True

    def tick_regions(self, rng: random.Random) -> None:
        """Apply bounded deterministic supply/demand/weather drift to active regions."""
        weathers = tuple(WEATHER_MODIFIERS.keys())
        for state in self.regional_states.values():
            ds = Decimal(str(round(rng.uniform(-0.08, 0.08), 4)))
            dd = Decimal(str(round(rng.uniform(-0.08, 0.08), 4)))
            state.supply_index = max(Decimal("0.40"), min(Decimal("1.80"), state.supply_index + ds))
            state.demand_index = max(Decimal("0.40"), min(Decimal("1.80"), state.demand_index + dd))
            state.shortage = state.supply_index < Decimal("0.55")
            if rng.random() < 0.25:
                state.weather = rng.choice(weathers)

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "catalog": {k: v.to_dict() for k, v in self.catalog.items()},
            "regional_states": {k: v.to_dict() for k, v in self.regional_states.items()},
            "inventories": {k: dict(v) for k, v in self.inventories.items()},
            "receipts": [r.to_dict() for r in self.receipts],
            "escrows": {k: v.to_dict() for k, v in self.escrows.items()},
            "trades": {k: v.to_dict() for k, v in self.trades.items()},
            "seq": self._seq,
        }

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, object],
        tax_system: Optional[TaxSystem] = None,
        announcements: Optional[AnnouncementQueue] = None,
    ) -> "Marketplace":
        raw_cat = data.get("catalog", {})
        catalog = (
            {k: Product.from_dict(v) for k, v in raw_cat.items()}  # type: ignore[union-attr]
            if isinstance(raw_cat, Mapping) and raw_cat
            else default_catalog()
        )
        mp = cls(catalog=catalog, tax_system=tax_system, announcements=announcements)
        mp.regional_states = {
            k: RegionalMarketState.from_dict(v) for k, v in data.get("regional_states", {}).items()  # type: ignore[union-attr]
        }
        mp.inventories = {
            k: {pid: int(q) for pid, q in inv.items()}
            for k, inv in data.get("inventories", {}).items()  # type: ignore[union-attr]
        }
        mp.receipts = [OrderReceipt.from_dict(r) for r in data.get("receipts", [])]  # type: ignore[union-attr]
        mp.escrows = {k: EscrowOrder.from_dict(v) for k, v in data.get("escrows", {}).items()}  # type: ignore[union-attr]
        mp.trades = {k: TradeOffer.from_dict(v) for k, v in data.get("trades", {}).items()}  # type: ignore[union-attr]
        mp._seq = int(data.get("seq", 1))
        return mp
