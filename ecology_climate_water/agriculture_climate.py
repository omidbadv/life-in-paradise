"""Section G: Agriculture & Climate coupling (yields, Decimal crop prices, rotation)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .schema import AccessibleMessage, HUNDRED, LocalizedText, ZERO, clamp_decimal, dec_str, to_decimal


@dataclass
class CropProfile:
    """In-world crop with climate affinity, water demand, and Decimal market price."""

    crop_id: str
    name: LocalizedText
    ideal_temp_min_c: Decimal
    ideal_temp_max_c: Decimal
    water_demand_mm_day: Decimal
    planting_seasons: List[str]
    harvest_seasons: List[str]
    base_price_per_kg: Decimal
    current_price_per_kg: Decimal
    yield_index_pct: Decimal = Decimal("100.0")
    drought_resilience: Decimal = Decimal("0.50")  # 0 (fragile) to 1 (hardy)
    farm_storage_ml: Decimal = Decimal("120.00")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "crop_id": self.crop_id,
            "name": self.name.to_dict(),
            "ideal_temp_min_c": dec_str(self.ideal_temp_min_c, "0.1"),
            "ideal_temp_max_c": dec_str(self.ideal_temp_max_c, "0.1"),
            "water_demand_mm_day": dec_str(self.water_demand_mm_day, "0.1"),
            "planting_seasons": list(self.planting_seasons),
            "harvest_seasons": list(self.harvest_seasons),
            "base_price_per_kg": dec_str(self.base_price_per_kg, "0.01"),
            "current_price_per_kg": dec_str(self.current_price_per_kg, "0.01"),
            "yield_index_pct": dec_str(self.yield_index_pct, "0.1"),
            "drought_resilience": dec_str(self.drought_resilience, "0.01"),
            "farm_storage_ml": dec_str(self.farm_storage_ml, "0.01"),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CropProfile":
        return cls(
            crop_id=str(data["crop_id"]),
            name=LocalizedText.from_dict(data["name"]),
            ideal_temp_min_c=to_decimal(data["ideal_temp_min_c"], "0.1"),
            ideal_temp_max_c=to_decimal(data["ideal_temp_max_c"], "0.1"),
            water_demand_mm_day=to_decimal(data["water_demand_mm_day"], "0.1"),
            planting_seasons=list(data.get("planting_seasons", [])),
            harvest_seasons=list(data.get("harvest_seasons", [])),
            base_price_per_kg=to_decimal(data["base_price_per_kg"], "0.01"),
            current_price_per_kg=to_decimal(data["current_price_per_kg"], "0.01"),
            yield_index_pct=to_decimal(data.get("yield_index_pct", "100.0"), "0.1"),
            drought_resilience=to_decimal(data.get("drought_resilience", "0.50"), "0.01"),
            farm_storage_ml=to_decimal(data.get("farm_storage_ml", "120.00"), "0.01"),
        )


@dataclass
class AgricultureClimateSystem:
    """Manages crop-climate matching, drought yield loss, rain boost, and price spikes."""

    crops: Dict[str, CropProfile] = field(default_factory=dict)
    active_crop_by_region: Dict[str, str] = field(default_factory=dict)
    rotation_history: List[Dict[str, Any]] = field(default_factory=list)

    def matches_climate(self, crop_id: str, temp_avg_c: Decimal) -> bool:
        crop = self.crops[crop_id]
        return crop.ideal_temp_min_c <= temp_avg_c <= crop.ideal_temp_max_c

    def switch_crop(self, region_id: str, new_crop_id: str, day: int, reason: str = "rotation") -> None:
        if new_crop_id not in self.crops:
            raise KeyError(f"Unknown crop_id: {new_crop_id!r}")
        previous = self.active_crop_by_region.get(region_id)
        self.active_crop_by_region[region_id] = new_crop_id
        self.rotation_history.append(
            {
                "day": day,
                "region_id": region_id,
                "from_crop": previous,
                "to_crop": new_crop_id,
                "reason": reason,
            }
        )

    def step_day(
        self,
        *,
        rainfall_by_region: Dict[str, Decimal],
        drought_severity_by_region: Dict[str, int],
        water_fill_pct: Decimal,
    ) -> Dict[str, Dict[str, Decimal]]:
        results: Dict[str, Dict[str, Decimal]] = {}
        for region_id, crop_id in self.active_crop_by_region.items():
            crop = self.crops[crop_id]
            rain = rainfall_by_region.get(region_id, ZERO)
            drought_sev = drought_severity_by_region.get(region_id, 0)

            yield_delta = ZERO
            if drought_sev > 0:
                loss = Decimal(str(drought_sev)) * Decimal("6.5") * (Decimal("1.00") - crop.drought_resilience * Decimal("0.65"))
                yield_delta -= loss
                crop.farm_storage_ml = clamp_decimal(
                    to_decimal(crop.farm_storage_ml - Decimal(str(drought_sev)) * Decimal("6.0"), "0.01"),
                    ZERO,
                    Decimal("300.00"),
                )
            elif rain >= Decimal("4.0"):
                boost = min(Decimal("6.0"), rain * Decimal("0.35"))
                yield_delta += boost
                crop.farm_storage_ml = clamp_decimal(
                    to_decimal(crop.farm_storage_ml + rain * Decimal("1.5"), "0.01"),
                    ZERO,
                    Decimal("300.00"),
                )

            if water_fill_pct < Decimal("55.0"):
                yield_delta -= (Decimal("55.0") - water_fill_pct) * Decimal("0.18")

            crop.yield_index_pct = clamp_decimal(
                to_decimal(crop.yield_index_pct + yield_delta, "0.1"),
                Decimal("20.0"),
                Decimal("130.0"),
            )

            # Water shortage & yield loss -> Decimal crop price spike coupling
            scarcity_factor = Decimal("1.00") + max(ZERO, (Decimal("100.0") - crop.yield_index_pct) / Decimal("100.0")) * Decimal("1.25")
            if water_fill_pct < Decimal("50.0"):
                scarcity_factor += Decimal("0.20")
            crop.current_price_per_kg = to_decimal(crop.base_price_per_kg * scarcity_factor, "0.01")

            results[region_id] = {
                "yield_index_pct": crop.yield_index_pct,
                "price_per_kg": crop.current_price_per_kg,
                "farm_storage_ml": crop.farm_storage_ml,
            }
        return results

    def status_message(self, day: int) -> AccessibleMessage:
        en_parts = []
        fa_parts = []
        stressed = False
        for region_id, crop_id in sorted(self.active_crop_by_region.items()):
            crop = self.crops[crop_id]
            if crop.yield_index_pct < Decimal("75.0"):
                stressed = True
            en_parts.append(
                f"{region_id}({crop.name.en}): yield {crop.yield_index_pct}%, price {crop.current_price_per_kg}/kg"
            )
            fa_parts.append(
                f"{region_id} ({crop.name.fa}): عملکرد {crop.yield_index_pct}٪، قیمت {crop.current_price_per_kg} به ازای هر کیلو"
            )
        return AccessibleMessage(
            message_id=f"agri-status-d{day}",
            text=LocalizedText(
                en=f"Agriculture report day {day}: " + "; ".join(en_parts) + ".",
                fa=f"گزارش کشاورزی روز {day}: " + "؛ ".join(fa_parts) + ".",
            ),
            aria_live="assertive" if stressed else "polite",
            category="agriculture",
            day=day,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "crops": {cid: c.to_dict() for cid, c in self.crops.items()},
            "active_crop_by_region": dict(self.active_crop_by_region),
            "rotation_history": list(self.rotation_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgricultureClimateSystem":
        return cls(
            crops={cid: CropProfile.from_dict(c) for cid, c in data.get("crops", {}).items()},
            active_crop_by_region=dict(data.get("active_crop_by_region", {})),
            rotation_history=list(data.get("rotation_history", [])),
        )


def create_default_agriculture() -> AgricultureClimateSystem:
    crops = [
        CropProfile(
            crop_id="golden_wheat",
            name=LocalizedText(en="Golden Wheat", fa="گندم طلایی"),
            ideal_temp_min_c=Decimal("14.0"),
            ideal_temp_max_c=Decimal("26.0"),
            water_demand_mm_day=Decimal("5.5"),
            planting_seasons=["autumn", "spring"],
            harvest_seasons=["summer"],
            base_price_per_kg=Decimal("2.40"),
            current_price_per_kg=Decimal("2.40"),
            drought_resilience=Decimal("0.45"),
        ),
        CropProfile(
            crop_id="desert_millet",
            name=LocalizedText(en="Desert Millet", fa="ارزن کویری"),
            ideal_temp_min_c=Decimal("18.0"),
            ideal_temp_max_c=Decimal("36.0"),
            water_demand_mm_day=Decimal("2.8"),
            planting_seasons=["spring", "summer"],
            harvest_seasons=["autumn"],
            base_price_per_kg=Decimal("2.10"),
            current_price_per_kg=Decimal("2.10"),
            drought_resilience=Decimal("0.88"),
        ),
        CropProfile(
            crop_id="coastal_citrus",
            name=LocalizedText(en="Coastal Citrus", fa="مرکبات ساحلی"),
            ideal_temp_min_c=Decimal("15.0"),
            ideal_temp_max_c=Decimal("29.0"),
            water_demand_mm_day=Decimal("6.8"),
            planting_seasons=["spring"],
            harvest_seasons=["autumn", "winter"],
            base_price_per_kg=Decimal("3.80"),
            current_price_per_kg=Decimal("3.80"),
            drought_resilience=Decimal("0.32"),
        ),
    ]
    return AgricultureClimateSystem(
        crops={c.crop_id: c for c in crops},
        active_crop_by_region={
            "marj_basin": "golden_wheat",
            "sarv_highlands": "golden_wheat",
            "neel_coast": "coastal_citrus",
        },
    )
