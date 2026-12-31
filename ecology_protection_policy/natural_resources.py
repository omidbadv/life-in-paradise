"""Section C: Natural Resources — 6 Categories (fictional / in-world).

Categories:
1. forest_reserves
2. water_resources
3. mineral_resources
4. natural_lands
5. soil_reserves
6. fisheries
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import clamp_dec, d2s, dec, s2d


class ResourceCategory(str, Enum):
    FOREST_RESERVES = "forest_reserves"
    WATER_RESOURCES = "water_resources"
    MINERAL_RESOURCES = "mineral_resources"
    NATURAL_LANDS = "natural_lands"
    SOIL_RESERVES = "soil_reserves"
    FISHERIES = "fisheries"


@dataclass
class ConsumptionLogEntry:
    tick: int
    entity_id: str
    amount: Decimal
    permitted: bool
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "entity_id": self.entity_id,
            "amount": d2s(self.amount),
            "permitted": self.permitted,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConsumptionLogEntry":
        return cls(
            tick=int(data["tick"]),
            entity_id=str(data["entity_id"]),
            amount=s2d(data["amount"]),
            permitted=bool(data["permitted"]),
            note=str(data.get("note", "")),
        )


@dataclass
class NaturalResourceReserve:
    resource_id: str
    name_en: str
    name_fa: str
    category: ResourceCategory
    region: str
    unit: str
    stock: Decimal
    max_stock: Decimal
    renewability_index: Decimal  # 0 (non-renewable) to 100 (rapidly renewable)
    extraction_quota_per_tick: Decimal
    extracted_this_tick: Decimal = Decimal("0.00")
    regeneration_rate_per_tick: Decimal = Decimal("0.00")
    regeneration_program_active: bool = False
    consumption_log: List[ConsumptionLogEntry] = field(default_factory=list)

    def remaining_quota(self) -> Decimal:
        return max(Decimal("0.00"), dec(self.extraction_quota_per_tick - self.extracted_this_tick))

    def extract(
        self, tick: int, entity_id: str, amount: Decimal, note: str = ""
    ) -> Dict[str, Any]:
        """Attempt resource extraction with strict quota oversight."""
        amt = dec(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Extraction amount must be positive.")
        over_quota = self.extracted_this_tick + amt > self.extraction_quota_per_tick
        insufficient = amt > self.stock
        if over_quota or insufficient:
            reason = "quota_exceeded" if over_quota else "insufficient_stock"
            self.consumption_log.append(
                ConsumptionLogEntry(tick, entity_id, amt, False, note=reason)
            )
            return {
                "allowed": False,
                "reason": reason,
                "remaining_quota": d2s(self.remaining_quota()),
                "stock": d2s(self.stock),
            }
        self.stock = dec(self.stock - amt)
        self.extracted_this_tick = dec(self.extracted_this_tick + amt)
        self.consumption_log.append(
            ConsumptionLogEntry(tick, entity_id, amt, True, note=note)
        )
        return {
            "allowed": True,
            "reason": "ok",
            "remaining_quota": d2s(self.remaining_quota()),
            "stock": d2s(self.stock),
        }

    def set_regeneration_program(self, active: bool) -> None:
        self.regeneration_program_active = active

    def tick(self) -> Decimal:
        """Apply natural + program regeneration and reset per-tick quota counter."""
        regen = self.regeneration_rate_per_tick
        if self.regeneration_program_active and self.renewability_index > Decimal("0.00"):
            regen = dec(regen * Decimal("1.50"))
        self.stock = min(self.max_stock, dec(self.stock + regen))
        self.extracted_this_tick = Decimal("0.00")
        return self.stock

    def balance_pct(self) -> Decimal:
        if self.max_stock <= Decimal("0.00"):
            return Decimal("0.00")
        return clamp_dec((self.stock / self.max_stock) * Decimal("100"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "category": self.category.value,
            "region": self.region,
            "unit": self.unit,
            "stock": d2s(self.stock),
            "max_stock": d2s(self.max_stock),
            "renewability_index": d2s(self.renewability_index),
            "extraction_quota_per_tick": d2s(self.extraction_quota_per_tick),
            "extracted_this_tick": d2s(self.extracted_this_tick),
            "regeneration_rate_per_tick": d2s(self.regeneration_rate_per_tick),
            "regeneration_program_active": self.regeneration_program_active,
            "consumption_log": [e.to_dict() for e in self.consumption_log],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NaturalResourceReserve":
        return cls(
            resource_id=str(data["resource_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            category=ResourceCategory(data["category"]),
            region=str(data["region"]),
            unit=str(data["unit"]),
            stock=s2d(data["stock"]),
            max_stock=s2d(data["max_stock"]),
            renewability_index=s2d(data["renewability_index"]),
            extraction_quota_per_tick=s2d(data["extraction_quota_per_tick"]),
            extracted_this_tick=s2d(data.get("extracted_this_tick", "0.00")),
            regeneration_rate_per_tick=s2d(data.get("regeneration_rate_per_tick", "0.00")),
            regeneration_program_active=bool(data.get("regeneration_program_active", False)),
            consumption_log=[
                ConsumptionLogEntry.from_dict(e) for e in data.get("consumption_log", [])
            ],
        )


@dataclass
class NaturalResourceRegistry:
    reserves: Dict[str, NaturalResourceReserve] = field(default_factory=dict)

    def register(self, reserve: NaturalResourceReserve) -> None:
        self.reserves[reserve.resource_id] = reserve

    def get(self, resource_id: str) -> Optional[NaturalResourceReserve]:
        return self.reserves.get(resource_id)

    def inventory_balance(self) -> Dict[str, str]:
        return {rid: d2s(r.stock) for rid, r in self.reserves.items()}

    def tick_all(self) -> Dict[str, str]:
        return {rid: d2s(r.tick()) for rid, r in self.reserves.items()}

    def to_dict(self) -> Dict[str, Any]:
        return {"reserves": {k: v.to_dict() for k, v in self.reserves.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NaturalResourceRegistry":
        return cls(
            reserves={
                k: NaturalResourceReserve.from_dict(v)
                for k, v in data.get("reserves", {}).items()
            }
        )


def build_default_resources() -> NaturalResourceRegistry:
    """Create one default reserve for each of the 6 natural resource categories."""
    reg = NaturalResourceRegistry()
    defaults = [
        NaturalResourceReserve(
            "res_forest", "Northern Timber & Canopy", "ذخایر جنگلی شمال",
            ResourceCategory.FOREST_RESERVES, "north_valley", "hectares",
            dec("50000.00"), dec("60000.00"), dec("75.00"), dec("250.00"),
            regeneration_rate_per_tick=dec("120.00"),
        ),
        NaturalResourceReserve(
            "res_water", "Central Aquifer & Basin", "منابع آب حوزه مرکزی",
            ResourceCategory.WATER_RESOURCES, "central_basin", "megaliters",
            dec("120000.00"), dec("150000.00"), dec("80.00"), dec("2000.00"),
            regeneration_rate_per_tick=dec("900.00"),
        ),
        NaturalResourceReserve(
            "res_mineral", "Ironstone Ridge Deposits", "ذخایر معدنی آهن‌سنگ",
            ResourceCategory.MINERAL_RESOURCES, "highlands", "tons",
            dec("85000.00"), dec("100000.00"), dec("0.00"), dec("400.00"),
            regeneration_rate_per_tick=dec("0.00"),
        ),
        NaturalResourceReserve(
            "res_lands", "Protected Natural Lands", "اراضی طبیعی ملی",
            ResourceCategory.NATURAL_LANDS, "national", "hectares",
            dec("90000.00"), dec("95000.00"), dec("55.00"), dec("150.00"),
            regeneration_rate_per_tick=dec("40.00"),
        ),
        NaturalResourceReserve(
            "res_soil", "Fertile Valley Topsoil", "ذخایر خاک حاصلخیز",
            ResourceCategory.SOIL_RESERVES, "north_valley", "tons",
            dec("70000.00"), dec("80000.00"), dec("45.00"), dec("300.00"),
            regeneration_rate_per_tick=dec("90.00"),
        ),
        NaturalResourceReserve(
            "res_fisheries", "West Bay Fisheries Stock", "ذخایر شیلات خلیج غربی",
            ResourceCategory.FISHERIES, "coastal_west", "tons",
            dec("32000.00"), dec("45000.00"), dec("70.00"), dec("350.00"),
            regeneration_rate_per_tick=dec("180.00"),
        ),
    ]
    for r in defaults:
        reg.register(r)
    return reg
