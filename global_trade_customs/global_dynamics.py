"""Section G: Regional & Global Trade dynamics.

Includes regional markets, fictional free-trade agreements (zero/reduced tariffs),
dynamic tariffs, exporter competition, foreign demand shifts, global supply shifts,
raw material shortages, dynamic price changes, weather impact on production,
transport impact on trade, diplomatic relation impact, and autonomous NPC-company-to-NPC-company trades.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter
from .goods_market import GlobalGoodsMarket
from .models import D, ZERO, clamp_decimal, dec_to_str, make_id, q_money, q_qty, q_rate


@dataclass
class FreeTradeAgreement:
    fta_id: str
    name: str
    member_countries: List[str]
    tariff_multiplier: Decimal  # 0.00 = zero tariff, 0.25 = 75% discount
    active: bool = True

    def covers(self, country_a: str, country_b: str) -> bool:
        return self.active and country_a in self.member_countries and country_b in self.member_countries

    def to_dict(self) -> Dict[str, object]:
        return {
            "fta_id": self.fta_id,
            "name": self.name,
            "member_countries": list(self.member_countries),
            "tariff_multiplier": dec_to_str(self.tariff_multiplier),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "FreeTradeAgreement":
        return cls(
            fta_id=str(data["fta_id"]),
            name=str(data["name"]),
            member_countries=[str(x) for x in data.get("member_countries", [])],  # type: ignore[union-attr]
            tariff_multiplier=q_rate(data["tariff_multiplier"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class NPCTradeExecution:
    npc_trade_id: str
    day: int
    seller_company: str
    seller_country: str
    buyer_company: str
    buyer_country: str
    good_id: str
    quantity: Decimal
    unit_price: Decimal
    tariff_rate: Decimal
    total_value: Decimal
    currency: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "npc_trade_id": self.npc_trade_id,
            "day": self.day,
            "seller_company": self.seller_company,
            "seller_country": self.seller_country,
            "buyer_company": self.buyer_company,
            "buyer_country": self.buyer_country,
            "good_id": self.good_id,
            "quantity": dec_to_str(self.quantity),
            "unit_price": dec_to_str(self.unit_price),
            "tariff_rate": dec_to_str(self.tariff_rate),
            "total_value": dec_to_str(self.total_value),
            "currency": self.currency,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "NPCTradeExecution":
        return cls(
            npc_trade_id=str(data["npc_trade_id"]),
            day=int(data["day"]),
            seller_company=str(data["seller_company"]),
            seller_country=str(data["seller_country"]),
            buyer_company=str(data["buyer_company"]),
            buyer_country=str(data["buyer_country"]),
            good_id=str(data["good_id"]),
            quantity=q_qty(data["quantity"]),
            unit_price=q_money(data["unit_price"]),
            tariff_rate=q_rate(data["tariff_rate"]),
            total_value=q_money(data["total_value"]),
            currency=str(data["currency"]),
        )


class GlobalTradeDynamics:
    """Handles FTAs, dynamic tariffs, macro shocks, weather/transport impacts, and NPC trades."""

    def __init__(self) -> None:
        self.regional_markets: Dict[str, List[str]] = {
            "Central Meridian": ["ARI", "SOL"],
            "Maritime Pact": ["VEL", "NOR", "ARI"],
        }
        self.base_tariff_by_category: Dict[str, Decimal] = {}
        self.ftas: Dict[str, FreeTradeAgreement] = {}
        self.weather_impact: Dict[str, Decimal] = {}  # country_id -> production multiplier
        self.transport_impact: Decimal = Decimal("1.000000")  # global freight cost multiplier
        self.shortage_multipliers: Dict[str, Decimal] = {}  # category -> price multiplier
        self.npc_trades: List[NPCTradeExecution] = []
        self._npc_counter = 0

    def seed_defaults(self) -> None:
        self.ftas["FTA-MERIDIAN"] = FreeTradeAgreement(
            fta_id="FTA-MERIDIAN",
            name="Meridian Free Trade Accord",
            member_countries=["ARI", "VEL"],
            tariff_multiplier=Decimal("0.200000"),  # 80% tariff discount
            active=True,
        )
        self.ftas["FTA-SOLIS-ZERO"] = FreeTradeAgreement(
            fta_id="FTA-SOLIS-ZERO",
            name="Solis-Nordhaven Zero Duty Pact",
            member_countries=["SOL", "NOR"],
            tariff_multiplier=Decimal("0.000000"),  # Zero tariff
            active=True,
        )

    def get_base_tariff(self, category: str) -> Decimal:
        return self.base_tariff_by_category.get(category, Decimal("0.080000"))  # 8% default

    def set_category_tariff(self, category: str, rate: Decimal) -> None:
        self.base_tariff_by_category[category] = clamp_decimal(q_rate(rate), Decimal("0"), Decimal("1.000000"))

    def effective_tariff_rate(
        self,
        category: str,
        origin_country: str,
        destination_country: str,
        diplomacy: DiplomacyAdapter,
    ) -> Decimal:
        """Compute dynamic tariff incorporating base rate, FTAs, and bilateral relations."""
        if origin_country == destination_country:
            return Decimal("0.000000")
        base = self.get_base_tariff(category)
        # Apply strongest FTA discount
        fta_mult = diplomacy.get_fta_tariff_modifier(origin_country, destination_country)
        for fta in self.ftas.values():
            if fta.covers(origin_country, destination_country):
                fta_mult = min(fta_mult, fta.tariff_multiplier)
        rel_mult = diplomacy.relation_tariff_multiplier(origin_country, destination_country)
        effective = q_rate(base * fta_mult * rel_mult)
        return clamp_decimal(effective, Decimal("0.000000"), Decimal("1.000000"))

    def apply_weather_shock(
        self,
        country_id: str,
        production_multiplier: Decimal,
        goods_market: GlobalGoodsMarket,
    ) -> List[str]:
        """Apply weather impact on production volume and recalculate prices for affected goods."""
        mult = clamp_decimal(q_rate(production_multiplier), Decimal("0.200000"), Decimal("1.800000"))
        self.weather_impact[country_id] = mult
        affected: List[str] = []
        price_factor = q_rate(Decimal("1.000000") / mult) if mult < Decimal("1") else Decimal("1.000000")
        for g in goods_market.list_goods(producer_country_id=country_id):
            if g.category in ("agricultural_products", "food_products", "building_materials", "industrial_raw_materials"):
                g.production_volume = q_qty(g.production_volume * mult)
                shortage = self.shortage_multipliers.get(g.category, Decimal("1.000000"))
                goods_market.recalculate_price(g.good_id, weather_factor=price_factor, shortage_factor=shortage)
                affected.append(g.good_id)
        return affected

    def apply_transport_shock(self, freight_multiplier: Decimal) -> Decimal:
        """Adjust global freight cost multiplier (e.g., port congestion or fuel spike)."""
        self.transport_impact = clamp_decimal(q_rate(freight_multiplier), Decimal("0.500000"), Decimal("3.000000"))
        return self.transport_impact

    def apply_raw_material_shortage(
        self,
        category: str,
        price_multiplier: Decimal,
        goods_market: GlobalGoodsMarket,
    ) -> List[str]:
        mult = clamp_decimal(q_rate(price_multiplier), Decimal("1.000000"), Decimal("3.000000"))
        self.shortage_multipliers[category] = mult
        affected: List[str] = []
        for g in goods_market.list_goods(category=category):
            goods_market.recalculate_price(g.good_id, shortage_factor=mult)
            affected.append(g.good_id)
        return affected

    def shift_foreign_demand(self, good_id: str, delta_qty: Decimal, goods_market: GlobalGoodsMarket) -> Decimal:
        g = goods_market.get_good(good_id)
        g.demand = max(Decimal("0"), q_qty(g.demand + D(delta_qty)))
        shortage = self.shortage_multipliers.get(g.category, Decimal("1.000000"))
        return goods_market.recalculate_price(good_id, shortage_factor=shortage)

    def competition_discount_factor(self, num_exporters: int) -> Decimal:
        """More competing exporters push unit offers modestly lower."""
        if num_exporters <= 1:
            return Decimal("1.000000")
        discount = Decimal(min(num_exporters - 1, 10)) * Decimal("0.015")
        return q_rate(Decimal("1.000000") - discount)

    def run_autonomous_npc_trades(
        self,
        day: int,
        goods_market: GlobalGoodsMarket,
        diplomacy: DiplomacyAdapter,
        country_ids: List[str],
    ) -> List[NPCTradeExecution]:
        """Execute deterministic autonomous NPC-company-to-NPC-company trades."""
        executed: List[NPCTradeExecution] = []
        if len(country_ids) < 2:
            return executed
        goods = goods_market.list_goods()
        if not goods:
            return executed
        # Pick up to 2 goods deterministically using day index
        picks = [goods[day % len(goods)]]
        if len(goods) > 1:
            picks.append(goods[(day + 3) % len(goods)])

        for idx, g in enumerate(picks):
            seller_country = g.producer_country_id
            candidates = [c for c in country_ids if c != seller_country]
            if not candidates:
                continue
            buyer_country = candidates[(day + idx) % len(candidates)]
            qty = q_qty(Decimal("10") + Decimal((day + idx) % 15))
            if g.production_volume < qty:
                continue
            t_rate = self.effective_tariff_rate(g.category, seller_country, buyer_country, diplomacy)
            unit_price = g.market_price or g.base_price
            goods_val = q_money(unit_price * qty)
            total_val = q_money(goods_val * (Decimal("1") + t_rate))
            goods_market.adjust_stock(g.good_id, -qty)
            g.demand = q_qty(g.demand + qty)
            self._npc_counter += 1
            rec = NPCTradeExecution(
                npc_trade_id=make_id("NPC", self._npc_counter),
                day=day,
                seller_company=f"{seller_country} Trade Corp",
                seller_country=seller_country,
                buyer_company=f"{buyer_country} Import Guild",
                buyer_country=buyer_country,
                good_id=g.good_id,
                quantity=qty,
                unit_price=unit_price,
                tariff_rate=t_rate,
                total_value=total_val,
                currency=g.currency,
            )
            self.npc_trades.append(rec)
            executed.append(rec)
        return executed

    def to_dict(self) -> Dict[str, object]:
        return {
            "regional_markets": {k: list(v) for k, v in sorted(self.regional_markets.items())},
            "base_tariff_by_category": {k: dec_to_str(v) for k, v in sorted(self.base_tariff_by_category.items())},
            "ftas": {k: v.to_dict() for k, v in sorted(self.ftas.items())},
            "weather_impact": {k: dec_to_str(v) for k, v in sorted(self.weather_impact.items())},
            "transport_impact": dec_to_str(self.transport_impact),
            "shortage_multipliers": {k: dec_to_str(v) for k, v in sorted(self.shortage_multipliers.items())},
            "npc_counter": self._npc_counter,
            "npc_trades": [t.to_dict() for t in self.npc_trades],
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self.regional_markets = {
            k: [str(x) for x in v] for k, v in data.get("regional_markets", {}).items()  # type: ignore[union-attr]
        }
        self.base_tariff_by_category = {
            k: q_rate(v) for k, v in data.get("base_tariff_by_category", {}).items()  # type: ignore[union-attr]
        }
        self.ftas = {
            k: FreeTradeAgreement.from_dict(v) for k, v in data.get("ftas", {}).items()  # type: ignore[union-attr]
        }
        self.weather_impact = {
            k: q_rate(v) for k, v in data.get("weather_impact", {}).items()  # type: ignore[union-attr]
        }
        self.transport_impact = q_rate(data.get("transport_impact", "1.000000"))
        self.shortage_multipliers = {
            k: q_rate(v) for k, v in data.get("shortage_multipliers", {}).items()  # type: ignore[union-attr]
        }
        self._npc_counter = int(data.get("npc_counter", 0))
        self.npc_trades = [NPCTradeExecution.from_dict(v) for v in data.get("npc_trades", [])]  # type: ignore[union-attr]
