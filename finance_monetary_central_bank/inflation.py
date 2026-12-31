"""Section 3: Deterministic Inflation, CPI Basket & Purchasing Power Engine.

No random noise is used anywhere in this module. Every change in inflation, CPI,
and purchasing power is derived deterministically from supply/demand gap,
production cost growth, wage growth, monetary conditions, and regional variance,
guarded by an anti-spike damping circuit breaker.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

from .common import (
    DecimalLike,
    HUNDRED,
    ONE,
    SCHEMA_VERSION,
    ZERO,
    dec_to_str,
    quantize_money,
    quantize_rate,
    to_decimal,
)


@dataclass(frozen=True)
class BasketItem:
    """Weighted good or service inside a fictional CPI basket."""

    item_id: str
    name_en: str
    name_fa: str
    category: str
    weight: Decimal  # Positive weight; basket normalizes weights internally
    base_price: Decimal
    current_price: Decimal

    def __post_init__(self) -> None:
        w = to_decimal(self.weight, label=f"basket[{self.item_id}].weight")
        bp = to_decimal(self.base_price, label=f"basket[{self.item_id}].base_price")
        cp = to_decimal(self.current_price, label=f"basket[{self.item_id}].current_price")
        if w <= ZERO:
            raise ValueError(f"Basket item {self.item_id} weight must be positive.")
        if bp <= ZERO or cp <= ZERO:
            raise ValueError(f"Basket item {self.item_id} prices must be positive.")
        object.__setattr__(self, "weight", w)
        object.__setattr__(self, "base_price", quantize_money(bp, 2))
        object.__setattr__(self, "current_price", quantize_money(cp, 2))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "category": self.category,
            "weight": dec_to_str(self.weight),
            "base_price": dec_to_str(self.base_price),
            "current_price": dec_to_str(self.current_price),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BasketItem":
        return cls(
            item_id=str(data["item_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            category=str(data["category"]),
            weight=to_decimal(data["weight"], label="weight"),
            base_price=to_decimal(data["base_price"], label="base_price"),
            current_price=to_decimal(data["current_price"], label="current_price"),
        )


class CPIBasket:
    """Weighted Consumer Price Index basket (base CPI = 100.0000)."""

    def __init__(self, items: Sequence[BasketItem]) -> None:
        if not items:
            raise ValueError("CPIBasket must contain at least one item.")
        self._items: Dict[str, BasketItem] = {i.item_id: i for i in items}

    @property
    def items(self) -> List[BasketItem]:
        return [self._items[k] for k in sorted(self._items.keys())]

    def compute_cpi(self) -> Decimal:
        total_w = sum((i.weight for i in self._items.values()), ZERO)
        weighted_ratio_sum = sum(
            (i.weight * (i.current_price / i.base_price) for i in self._items.values()),
            ZERO,
        )
        return quantize_rate((weighted_ratio_sum / total_w) * HUNDRED, precision=4)

    def apply_inflation_pct(self, inflation_pct: DecimalLike, category_multipliers: Optional[Mapping[str, DecimalLike]] = None) -> Decimal:
        """Advance basket prices deterministically by `inflation_pct` (e.g. 2.50 means +2.50%)."""
        inf = to_decimal(inflation_pct, label="inflation_pct")
        updated: Dict[str, BasketItem] = {}
        for k, item in self._items.items():
            mult = ONE
            if category_multipliers and item.category in category_multipliers:
                mult = to_decimal(category_multipliers[item.category], label=f"mult[{item.category}]")
            factor = ONE + (inf * mult) / HUNDRED
            if factor < Decimal("0.50"):
                factor = Decimal("0.50")
            new_price = quantize_money(item.current_price * factor, 2)
            if new_price < Decimal("0.01"):
                new_price = Decimal("0.01")
            updated[k] = BasketItem(
                item_id=item.item_id,
                name_en=item.name_en,
                name_fa=item.name_fa,
                category=item.category,
                weight=item.weight,
                base_price=item.base_price,
                current_price=new_price,
            )
        self._items = updated
        return self.compute_cpi()

    def to_dict(self) -> Dict[str, Any]:
        return {"items": [i.to_dict() for i in self.items]}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CPIBasket":
        return cls([BasketItem.from_dict(i) for i in data["items"]])


def build_default_cpi_basket() -> CPIBasket:
    """Default strictly fictional weighted CPI basket for Paradise residents."""
    return CPIBasket([
        BasketItem("FOOD_STAPLE", "Bakery & Produce", "نان و محصولات تازه", "food", Decimal("0.28"), Decimal("10.00"), Decimal("10.00")),
        BasketItem("HOUSING_RENT", "City Housing Rent", "اجاره مسکن شهری", "housing", Decimal("0.30"), Decimal("100.00"), Decimal("100.00")),
        BasketItem("ENERGY_UTIL", "Grid Power & Water", "برق و آب شبکه", "utilities", Decimal("0.12"), Decimal("25.00"), Decimal("25.00")),
        BasketItem("TRANSIT_PASS", "Transit Pass", "کارت حمل‌ونقل", "transport", Decimal("0.10"), Decimal("15.00"), Decimal("15.00")),
        BasketItem("HEALTH_BASIC", "Clinic & Pharmacy", "کلینیک و داروخانه", "healthcare", Decimal("0.10"), Decimal("40.00"), Decimal("40.00")),
        BasketItem("EDU_CULTURE", "Books & Leisure", "کتاب و سرگرمی", "culture", Decimal("0.10"), Decimal("20.00"), Decimal("20.00")),
    ])


@dataclass(frozen=True)
class InflationDrivers:
    """Explicit deterministic macroeconomic inputs to the inflation formula."""

    supply_demand_gap_pct: Decimal = ZERO
    production_cost_growth_pct: Decimal = ZERO
    wage_growth_pct: Decimal = ZERO
    policy_interest_rate_pct: Decimal = Decimal("4.00")
    neutral_rate_pct: Decimal = Decimal("4.00")
    money_supply_growth_pct: Decimal = ZERO
    regional_variance_pct: Decimal = ZERO

    def __post_init__(self) -> None:
        for attr in (
            "supply_demand_gap_pct",
            "production_cost_growth_pct",
            "wage_growth_pct",
            "policy_interest_rate_pct",
            "neutral_rate_pct",
            "money_supply_growth_pct",
            "regional_variance_pct",
        ):
            object.__setattr__(self, attr, to_decimal(getattr(self, attr), label=attr))


@dataclass(frozen=True)
class InflationSnapshot:
    """Archived record of inflation, CPI, purchasing power, and damping status."""

    tick: int
    country_code: str
    raw_inflation_pct: Decimal
    applied_inflation_pct: Decimal
    damping_triggered: bool
    cpi: Decimal
    purchasing_power_index: Decimal
    annualized_estimate_pct: Decimal
    wage_adjustment_hint_pct: Decimal
    credit_rate_spread_hint_pct: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "country_code": self.country_code,
            "raw_inflation_pct": dec_to_str(self.raw_inflation_pct),
            "applied_inflation_pct": dec_to_str(self.applied_inflation_pct),
            "damping_triggered": self.damping_triggered,
            "cpi": dec_to_str(self.cpi),
            "purchasing_power_index": dec_to_str(self.purchasing_power_index),
            "annualized_estimate_pct": dec_to_str(self.annualized_estimate_pct),
            "wage_adjustment_hint_pct": dec_to_str(self.wage_adjustment_hint_pct),
            "credit_rate_spread_hint_pct": dec_to_str(self.credit_rate_spread_hint_pct),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InflationSnapshot":
        return cls(
            tick=int(data["tick"]),
            country_code=str(data["country_code"]),
            raw_inflation_pct=to_decimal(data["raw_inflation_pct"], label="raw_inflation_pct"),
            applied_inflation_pct=to_decimal(data["applied_inflation_pct"], label="applied_inflation_pct"),
            damping_triggered=bool(data["damping_triggered"]),
            cpi=to_decimal(data["cpi"], label="cpi"),
            purchasing_power_index=to_decimal(data["purchasing_power_index"], label="purchasing_power_index"),
            annualized_estimate_pct=to_decimal(data["annualized_estimate_pct"], label="annualized_estimate_pct"),
            wage_adjustment_hint_pct=to_decimal(data["wage_adjustment_hint_pct"], label="wage_adjustment_hint_pct"),
            credit_rate_spread_hint_pct=to_decimal(data["credit_rate_spread_hint_pct"], label="credit_rate_spread_hint_pct"),
        )


class InflationMarketHooks(Protocol):
    """Typed hook interface feeding inflation outcomes to wages, savings, credit, and capital markets."""

    def on_inflation_update(self, snapshot: InflationSnapshot) -> None:
        ...


class InflationEngine:
    """Deterministic inflation, CPI basket, and purchasing-power simulator with circuit breaker."""

    def __init__(
        self,
        *,
        country_code: str = "PAR",
        basket: Optional[CPIBasket] = None,
        base_inflation_pct: DecimalLike = Decimal("0.20"),
        max_tick_step_pct: DecimalLike = Decimal("2.50"),
        min_tick_inflation_pct: DecimalLike = Decimal("-2.00"),
        max_tick_inflation_pct: DecimalLike = Decimal("8.00"),
        regional_bias_pct: DecimalLike = ZERO,
    ) -> None:
        self.country_code = country_code.upper()
        self.basket = basket or build_default_cpi_basket()
        self.base_inflation_pct = to_decimal(base_inflation_pct, label="base_inflation_pct")
        self.max_tick_step_pct = to_decimal(max_tick_step_pct, label="max_tick_step_pct")
        self.min_tick_inflation_pct = to_decimal(min_tick_inflation_pct, label="min_tick_inflation_pct")
        self.max_tick_inflation_pct = to_decimal(max_tick_inflation_pct, label="max_tick_inflation_pct")
        self.regional_bias_pct = to_decimal(regional_bias_pct, label="regional_bias_pct")
        self._last_inflation_pct: Decimal = self.base_inflation_pct
        self._history: List[InflationSnapshot] = []
        self._hooks: List[InflationMarketHooks] = []

    def register_hook(self, hook: InflationMarketHooks) -> None:
        self._hooks.append(hook)

    @property
    def history(self) -> Tuple[InflationSnapshot, ...]:
        return tuple(self._history)

    @property
    def current_cpi(self) -> Decimal:
        return self.basket.compute_cpi()

    @property
    def current_purchasing_power_index(self) -> Decimal:
        cpi = self.current_cpi
        if cpi <= ZERO:
            return ZERO
        return quantize_rate((HUNDRED * HUNDRED) / cpi, precision=4)

    @property
    def latest_inflation_pct(self) -> Decimal:
        return self._last_inflation_pct

    def compute_raw_inflation(self, drivers: InflationDrivers) -> Decimal:
        """Deterministic weighted inflation formula (zero random noise)."""
        # Weighting:
        #   + 0.35 * supply_demand_gap_pct
        #   + 0.30 * production_cost_growth_pct
        #   + 0.25 * wage_growth_pct
        #   + 0.15 * money_supply_growth_pct
        #   - 0.20 * (policy_interest_rate_pct - neutral_rate_pct)
        #   + regional_variance_pct + regional_bias_pct + base_inflation_pct
        rate_gap = drivers.policy_interest_rate_pct - drivers.neutral_rate_pct
        raw = (
            self.base_inflation_pct
            + Decimal("0.35") * drivers.supply_demand_gap_pct
            + Decimal("0.30") * drivers.production_cost_growth_pct
            + Decimal("0.25") * drivers.wage_growth_pct
            + Decimal("0.15") * drivers.money_supply_growth_pct
            - Decimal("0.20") * rate_gap
            + drivers.regional_variance_pct
            + self.regional_bias_pct
        )
        return quantize_rate(raw, precision=4)

    def step(
        self,
        *,
        tick: int,
        drivers: InflationDrivers,
        category_multipliers: Optional[Mapping[str, DecimalLike]] = None,
    ) -> InflationSnapshot:
        """Advance inflation & CPI by one deterministic tick with anti-spike circuit breaker."""
        raw = self.compute_raw_inflation(drivers)
        damping_triggered = False

        # Circuit breaker 1: cap per-tick jump magnitude from previous tick
        delta = raw - self._last_inflation_pct
        applied = raw
        if delta > self.max_tick_step_pct:
            applied = self._last_inflation_pct + self.max_tick_step_pct
            damping_triggered = True
        elif delta < -self.max_tick_step_pct:
            applied = self._last_inflation_pct - self.max_tick_step_pct
            damping_triggered = True

        # Circuit breaker 2: clamp to sane hard bounds
        if applied > self.max_tick_inflation_pct:
            applied = self.max_tick_inflation_pct
            damping_triggered = True
        elif applied < self.min_tick_inflation_pct:
            applied = self.min_tick_inflation_pct
            damping_triggered = True

        applied = quantize_rate(applied, precision=4)
        self._last_inflation_pct = applied

        cpi = self.basket.apply_inflation_pct(applied, category_multipliers=category_multipliers)
        ppi = quantize_rate((HUNDRED * HUNDRED) / cpi, precision=4)
        annualized = quantize_rate(applied * Decimal("12"), precision=4)
        wage_hint = quantize_rate(applied * Decimal("0.80"), precision=4)
        credit_hint = quantize_rate(applied * Decimal("0.60"), precision=4)

        snap = InflationSnapshot(
            tick=tick,
            country_code=self.country_code,
            raw_inflation_pct=raw,
            applied_inflation_pct=applied,
            damping_triggered=damping_triggered,
            cpi=cpi,
            purchasing_power_index=ppi,
            annualized_estimate_pct=annualized,
            wage_adjustment_hint_pct=wage_hint,
            credit_rate_spread_hint_pct=credit_hint,
        )
        self._history.append(snap)
        for hook in self._hooks:
            hook.on_inflation_update(snap)
        return snap

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "country_code": self.country_code,
            "basket": self.basket.to_dict(),
            "base_inflation_pct": dec_to_str(self.base_inflation_pct),
            "max_tick_step_pct": dec_to_str(self.max_tick_step_pct),
            "min_tick_inflation_pct": dec_to_str(self.min_tick_inflation_pct),
            "max_tick_inflation_pct": dec_to_str(self.max_tick_inflation_pct),
            "regional_bias_pct": dec_to_str(self.regional_bias_pct),
            "last_inflation_pct": dec_to_str(self._last_inflation_pct),
            "history": [h.to_dict() for h in self._history],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InflationEngine":
        eng = cls(
            country_code=str(data["country_code"]),
            basket=CPIBasket.from_dict(data["basket"]),
            base_inflation_pct=data.get("base_inflation_pct", "0.20"),
            max_tick_step_pct=data.get("max_tick_step_pct", "2.50"),
            min_tick_inflation_pct=data.get("min_tick_inflation_pct", "-2.00"),
            max_tick_inflation_pct=data.get("max_tick_inflation_pct", "8.00"),
            regional_bias_pct=data.get("regional_bias_pct", "0"),
        )
        eng._last_inflation_pct = to_decimal(data.get("last_inflation_pct", "0.20"), label="last_inflation_pct")
        eng._history = [InflationSnapshot.from_dict(h) for h in data.get("history", [])]
        return eng
