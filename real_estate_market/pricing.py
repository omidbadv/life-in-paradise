"""Section F: Dynamic Pricing Engine with 12 factors, historical series, and anti-bubble/crash clamping."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .models import clamp_decimal, decimal_to_str, quantize_money, quantize_rate, rate_to_str, utc_now_iso
from .property_types import get_property_type_spec
from .registry import PropertyRecord


@dataclass
class MarketPricingFactors:
    """All 12 dynamic pricing factors."""

    location: Decimal = Decimal("1.0000")
    transit_access: Decimal = Decimal("1.0000")
    neighborhood_amenities: Decimal = Decimal("1.0000")
    building_quality: Decimal = Decimal("1.0000")
    building_age_years: int = 0
    population_density: Decimal = Decimal("1.0000")
    housing_demand: Decimal = Decimal("1.0000")
    property_supply: Decimal = Decimal("1.0000")
    rent_yield: Decimal = Decimal("0.0050")
    nearby_construction: Decimal = Decimal("1.0000")
    economic_boom: Decimal = Decimal("1.0000")
    recession: Decimal = Decimal("1.0000")

    def to_dict(self) -> dict[str, Any]:
        return {
            "location": rate_to_str(self.location),
            "transit_access": rate_to_str(self.transit_access),
            "neighborhood_amenities": rate_to_str(self.neighborhood_amenities),
            "building_quality": rate_to_str(self.building_quality),
            "building_age_years": self.building_age_years,
            "population_density": rate_to_str(self.population_density),
            "housing_demand": rate_to_str(self.housing_demand),
            "property_supply": rate_to_str(self.property_supply),
            "rent_yield": rate_to_str(self.rent_yield),
            "nearby_construction": rate_to_str(self.nearby_construction),
            "economic_boom": rate_to_str(self.economic_boom),
            "recession": rate_to_str(self.recession),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MarketPricingFactors":
        return cls(
            location=quantize_rate(data.get("location", "1.0000")),
            transit_access=quantize_rate(data.get("transit_access", "1.0000")),
            neighborhood_amenities=quantize_rate(data.get("neighborhood_amenities", "1.0000")),
            building_quality=quantize_rate(data.get("building_quality", "1.0000")),
            building_age_years=int(data.get("building_age_years", 0)),
            population_density=quantize_rate(data.get("population_density", "1.0000")),
            housing_demand=quantize_rate(data.get("housing_demand", "1.0000")),
            property_supply=quantize_rate(data.get("property_supply", "1.0000")),
            rent_yield=quantize_rate(data.get("rent_yield", "0.0050")),
            nearby_construction=quantize_rate(data.get("nearby_construction", "1.0000")),
            economic_boom=quantize_rate(data.get("economic_boom", "1.0000")),
            recession=quantize_rate(data.get("recession", "1.0000")),
        )


@dataclass
class PriceHistoryPoint:
    """Single historical price series point."""

    timestamp: str
    period: int
    appraised_value: Decimal
    market_index: Decimal
    was_clamped: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "period": self.period,
            "appraised_value": decimal_to_str(self.appraised_value),
            "market_index": rate_to_str(self.market_index),
            "was_clamped": self.was_clamped,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PriceHistoryPoint":
        return cls(
            timestamp=str(data["timestamp"]),
            period=int(data["period"]),
            appraised_value=quantize_money(data["appraised_value"]),
            market_index=quantize_rate(data["market_index"]),
            was_clamped=bool(data.get("was_clamped", False)),
        )


class DynamicPricingEngine:
    """Calculates capped dynamic property valuations and maintains price history."""

    def __init__(
        self,
        max_period_increase_pct: Decimal = Decimal("0.1200"),
        max_period_decrease_pct: Decimal = Decimal("0.1000"),
        market_index: Decimal = Decimal("100.0000"),
    ) -> None:
        self.max_period_increase_pct = quantize_rate(max_period_increase_pct)
        self.max_period_decrease_pct = quantize_rate(max_period_decrease_pct)
        self.market_index = quantize_rate(market_index)
        self.period: int = 0
        self.price_history: dict[str, list[PriceHistoryPoint]] = {}
        self.index_history: list[dict[str, str | int]] = [
            {"period": 0, "index": rate_to_str(self.market_index), "timestamp": utc_now_iso()}
        ]

    def calculate_raw_value(
        self,
        prop: PropertyRecord,
        factors: MarketPricingFactors,
    ) -> Decimal:
        spec = get_property_type_spec(prop.property_type)
        base = spec.base_price_per_sqm * prop.effective_area_sqm

        # Depreciation guard: land does not depreciate; built properties floor at 0.55
        if spec.depreciates:
            age_factor = clamp_decimal(
                Decimal("1.0000") - (Decimal(factors.building_age_years) * spec.annual_depreciation_rate),
                Decimal("0.5500"),
                Decimal("1.0000"),
            )
        else:
            age_factor = Decimal("1.0000")

        # Supply dampens price; demand increases it
        supply_divisor = clamp_decimal(factors.property_supply, Decimal("0.5000"), Decimal("2.5000"))
        demand_supply_ratio = clamp_decimal(
            factors.housing_demand / supply_divisor,
            Decimal("0.6500"),
            Decimal("1.6500"),
        )

        # Rent yield bonus relative to baseline spec yield
        yield_ratio = Decimal("1.0000")
        if spec.monthly_yield_rate > Decimal("0"):
            yield_ratio = clamp_decimal(
                Decimal("0.9000") + (factors.rent_yield / spec.monthly_yield_rate) * Decimal("0.1000"),
                Decimal("0.8500"),
                Decimal("1.2500"),
            )

        macro_factor = clamp_decimal(
            factors.economic_boom * factors.recession,
            Decimal("0.7000"),
            Decimal("1.4000"),
        )

        combined = (
            factors.location
            * factors.transit_access
            * factors.neighborhood_amenities
            * factors.building_quality
            * age_factor
            * factors.population_density
            * demand_supply_ratio
            * yield_ratio
            * factors.nearby_construction
            * macro_factor
        )
        return quantize_money(base * combined)

    def apply_anti_bubble_clamp(
        self,
        previous_value: Decimal,
        proposed_value: Decimal,
    ) -> tuple[Decimal, bool]:
        """Enforce anti-bubble and anti-crash step guards on price movements."""
        prev = quantize_money(previous_value)
        prop_val = quantize_money(proposed_value)
        if prev <= Decimal("0.00"):
            return prop_val, False

        ceiling = quantize_money(prev * (Decimal("1.0000") + self.max_period_increase_pct))
        floor = quantize_money(prev * (Decimal("1.0000") - self.max_period_decrease_pct))
        clamped = clamp_decimal(prop_val, floor, ceiling)
        return clamped, clamped != prop_val

    def revalue_property(
        self,
        prop: PropertyRecord,
        factors: MarketPricingFactors,
        update_rent: bool = True,
    ) -> PriceHistoryPoint:
        """Revalue a single property with clamping and record its historical price point."""
        self.period += 1
        raw_val = self.calculate_raw_value(prop, factors)
        clamped_val, was_clamped = self.apply_anti_bubble_clamp(prop.appraised_value, raw_val)
        prop.appraised_value = clamped_val
        if update_rent:
            spec = get_property_type_spec(prop.property_type)
            prop.monthly_rent = quantize_money(clamped_val * spec.monthly_yield_rate)

        point = PriceHistoryPoint(
            timestamp=utc_now_iso(),
            period=self.period,
            appraised_value=clamped_val,
            market_index=self.market_index,
            was_clamped=was_clamped,
        )
        self.price_history.setdefault(prop.property_id, []).append(point)
        return point

    def record_trade_for_index(self, trade_price: Decimal, appraised_value: Decimal) -> Decimal:
        """Update the market index smoothly from a completed transaction ratio."""
        if appraised_value <= Decimal("0.00"):
            return self.market_index
        ratio = clamp_decimal(trade_price / appraised_value, Decimal("0.8500"), Decimal("1.1500"))
        # Smooth weighted update (10% weight on latest trade)
        delta_factor = Decimal("1.0000") + (ratio - Decimal("1.0000")) * Decimal("0.1000")
        next_index = quantize_rate(self.market_index * delta_factor)
        self.market_index = clamp_decimal(next_index, Decimal("50.0000"), Decimal("300.0000"))
        self.period += 1
        self.index_history.append(
            {
                "period": self.period,
                "index": rate_to_str(self.market_index),
                "timestamp": utc_now_iso(),
            }
        )
        return self.market_index

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_period_increase_pct": rate_to_str(self.max_period_increase_pct),
            "max_period_decrease_pct": rate_to_str(self.max_period_decrease_pct),
            "market_index": rate_to_str(self.market_index),
            "period": self.period,
            "price_history": {
                k: [pt.to_dict() for pt in pts] for k, pts in self.price_history.items()
            },
            "index_history": list(self.index_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DynamicPricingEngine":
        engine = cls(
            max_period_increase_pct=quantize_rate(data.get("max_period_increase_pct", "0.1200")),
            max_period_decrease_pct=quantize_rate(data.get("max_period_decrease_pct", "0.1000")),
            market_index=quantize_rate(data.get("market_index", "100.0000")),
        )
        engine.period = int(data.get("period", 0))
        engine.price_history = {
            k: [PriceHistoryPoint.from_dict(pt) for pt in pts]
            for k, pts in data.get("price_history", {}).items()
        }
        engine.index_history = list(data.get("index_history", []))
        return engine
