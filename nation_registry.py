"""Shared deterministic nation registry for omidbadv/life-in-paradise.

Generates all 500 independent provinces (province_001..province_500)
and all 500 separate states (state_001..state_500) = 1,000 administrative regions total.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Literal

REGION_COUNT_PROVINCES = 500
REGION_COUNT_STATES = 500
TOTAL_REGIONS = REGION_COUNT_PROVINCES + REGION_COUNT_STATES

CLIMATE_ZONES = (
    "temperate",
    "humid_coastal",
    "alpine_snow",
    "arid_desert",
    "semi_arid",
)

URBAN_TIERS = ("metro", "urban", "semi_urban", "rural")

_FA_PREFIXES = (
    "آباد", "دره", "کوه", "دشت", "ساحل",
    "سبز", "کهربا", "خزر", "آفتاب", "زرین",
    "پارادایس", "سپهر", "فیروزه", "الماس", "نیلوفر",
    "بام", "ارغوان", "چشمه", "نگین", "شفق",
)

_EN_PREFIXES = (
    "Amber", "Azure", "Cedar", "Crown", "Dawn",
    "Emerald", "Frost", "Golden", "Harbor", "Horizon",
    "Jade", "Maple", "North", "Oasis", "Paradise",
    "Peak", "Pine", "River", "Silver", "Sunvale",
)

RegionKind = Literal["province", "state"]


@dataclass(frozen=True)
class RegionRecord:
    """Metadata for a single independent province or separate state."""

    region_id: str
    region_kind: RegionKind
    index: int  # 1..500 within its kind
    name_fa: str
    name_en: str
    capital_id: str
    capital_name_fa: str
    capital_name_en: str
    climate_zone: str
    urban_tier: str
    corridor_id: str
    latitude: float
    longitude: float
    population: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "region_id": self.region_id,
            "region_kind": self.region_kind,
            "index": self.index,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "capital_id": self.capital_id,
            "capital_name_fa": self.capital_name_fa,
            "capital_name_en": self.capital_name_en,
            "climate_zone": self.climate_zone,
            "urban_tier": self.urban_tier,
            "corridor_id": self.corridor_id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "population": self.population,
        }


def build_nation_registry(seed: int = 42) -> List[RegionRecord]:
    """Deterministically build 500 independent provinces + 500 separate states (1,000 total)."""
    rng = random.Random(seed)
    regions: List[RegionRecord] = []

    for kind in ("province", "state"):
        count = REGION_COUNT_PROVINCES if kind == "province" else REGION_COUNT_STATES
        kind_fa = "استان" if kind == "province" else "ایالت"
        kind_en = "Province" if kind == "province" else "State"

        for idx in range(1, count + 1):
            region_id = f"{kind}_{idx:03d}"
            p_fa = _FA_PREFIXES[(idx - 1) % len(_FA_PREFIXES)]
            p_en = _EN_PREFIXES[(idx - 1) % len(_EN_PREFIXES)]
            climate = CLIMATE_ZONES[(idx - 1) % len(CLIMATE_ZONES)]
            tier_mod = idx % 10
            if tier_mod == 1:
                tier = "metro"
                pop = rng.randint(180000, 420000)
            elif tier_mod in (2, 3, 4):
                tier = "urban"
                pop = rng.randint(75000, 179999)
            elif tier_mod in (5, 6, 7):
                tier = "semi_urban"
                pop = rng.randint(35000, 74999)
            else:
                tier = "rural"
                pop = rng.randint(12000, 34999)

            # 50 regional interconnection corridors (each links 10 provinces + 10 states)
            corridor_num = ((idx - 1) // 10) + 1
            corridor_id = f"corridor_{corridor_num:02d}"

            # Spread deterministically across Paradise's coordinate grid
            lat_base = 26.0 if kind == "province" else 33.5
            lat = round(lat_base + ((idx - 1) // 25) * 0.35 + rng.uniform(-0.12, 0.12), 4)
            lon = round(44.0 + ((idx - 1) % 25) * 0.65 + rng.uniform(-0.18, 0.18), 4)

            capital_id = f"city_{region_id}"
            regions.append(
                RegionRecord(
                    region_id=region_id,
                    region_kind=kind,  # type: ignore[arg-type]
                    index=idx,
                    name_fa=f"{kind_fa} {p_fa} {idx}",
                    name_en=f"{p_en} {kind_en} {idx}",
                    capital_id=capital_id,
                    capital_name_fa=f"شهر {p_fa} {idx}",
                    capital_name_en=f"{p_en} City {idx}",
                    climate_zone=climate,
                    urban_tier=tier,
                    corridor_id=corridor_id,
                    latitude=lat,
                    longitude=lon,
                    population=pop,
                )
            )

    return regions


def get_region_index(seed: int = 42) -> Dict[str, RegionRecord]:
    """Return a dict mapping region_id -> RegionRecord for all 1,000 regions."""
    return {r.region_id: r for r in build_nation_registry(seed=seed)}
