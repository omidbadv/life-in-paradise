"""Lightweight deterministic registry for all 1,000 administrative regions.

Covers 500 independent provinces (`province_001`..`province_500`) and
500 separate states (`state_001`..`state_500`) with O(1) dictionary lookups.
Zero external dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Dict, List, Optional, Tuple


PROVINCE_COUNT = 500
STATE_COUNT = 500
TOTAL_REGIONS = PROVINCE_COUNT + STATE_COUNT

CLIMATE_ZONES: Tuple[str, ...] = (
    "temperate",
    "arid",
    "semi_arid",
    "coastal_humid",
    "alpine",
    "subtropical",
)

CLIMATE_LABELS_FA: Dict[str, str] = {
    "temperate": "معتدل",
    "arid": "خشک",
    "semi_arid": "نیمه‌خشک",
    "coastal_humid": "ساحلی مرطوب",
    "alpine": "کوهستانی",
    "subtropical": "نیمه‌گرمسیری",
}


@dataclass(slots=True)
class RegionSpec:
    """Immutable metadata for a single province or state."""

    region_id: str
    kind: str  # "province" or "state"
    index: int  # 1..500 within kind
    name_fa: str
    name_en: str
    is_coastal: bool
    climate_zone: str
    population: int
    gdp_index: float  # 0.5 .. 2.0 relative economic weight
    latitude: float
    longitude: float


class NationRegistry:
    """Fast O(1) registry of all 500 provinces and 500 states."""

    def __init__(self, regions: List[RegionSpec]) -> None:
        self._regions: List[RegionSpec] = list(regions)
        self._by_id: Dict[str, RegionSpec] = {r.region_id: r for r in self._regions}
        self._provinces: List[RegionSpec] = [r for r in self._regions if r.kind == "province"]
        self._states: List[RegionSpec] = [r for r in self._regions if r.kind == "state"]
        self._coastal: List[RegionSpec] = [r for r in self._regions if r.is_coastal]
        self._coastal_by_kind: Dict[str, List[RegionSpec]] = {
            "province": [r for r in self._provinces if r.is_coastal],
            "state": [r for r in self._states if r.is_coastal],
        }

    def __len__(self) -> int:
        return len(self._regions)

    def __contains__(self, region_id: object) -> bool:
        return region_id in self._by_id

    @property
    def regions(self) -> List[RegionSpec]:
        return self._regions

    @property
    def provinces(self) -> List[RegionSpec]:
        return self._provinces

    @property
    def states(self) -> List[RegionSpec]:
        return self._states

    @property
    def coastal_regions(self) -> List[RegionSpec]:
        return self._coastal

    def get(self, region_id: str) -> Optional[RegionSpec]:
        return self._by_id.get(region_id)

    def require(self, region_id: str) -> RegionSpec:
        region = self._by_id.get(region_id)
        if region is None:
            raise KeyError(f"Unknown region_id: {region_id!r}")
        return region

    def all_ids(self) -> List[str]:
        return list(self._by_id.keys())

    def nearest_coastal_region(self, region_id: str) -> RegionSpec:
        """Return region itself if coastal, otherwise a deterministic coastal peer."""
        spec = self.require(region_id)
        if spec.is_coastal:
            return spec
        pool = self._coastal_by_kind.get(spec.kind) or self._coastal
        if not pool:
            return spec
        # Fast O(1) deterministic bucket selection avoids O(N) distance scans per region
        return pool[(spec.index - 1) % len(pool)]


def build_nation_registry(seed: int = 42) -> NationRegistry:
    """Deterministically build all 500 independent provinces + 500 separate states."""
    rng = random.Random(seed)
    regions: List[RegionSpec] = []

    for kind, count, prefix_fa, prefix_en in (
        ("province", PROVINCE_COUNT, "استان", "Province"),
        ("state", STATE_COUNT, "ایالت", "State"),
    ):
        for idx in range(1, count + 1):
            region_id = f"{kind}_{idx:03d}"
            # Guarantee ~28% coastal regions across both provinces and states
            is_coastal = (idx % 4 == 0) or (rng.random() < 0.08)
            climate = (
                "coastal_humid"
                if is_coastal and rng.random() < 0.55
                else rng.choice(CLIMATE_ZONES)
            )
            population = rng.randint(120_000, 4_200_000)
            gdp_index = round(rng.uniform(0.55, 1.95), 3)
            lat = round(rng.uniform(22.0, 46.0), 3)
            lon = round(rng.uniform(44.0, 68.0), 3)
            regions.append(
                RegionSpec(
                    region_id=region_id,
                    kind=kind,
                    index=idx,
                    name_fa=f"{prefix_fa} {idx:03d}",
                    name_en=f"{prefix_en} {idx:03d}",
                    is_coastal=is_coastal,
                    climate_zone=climate,
                    population=population,
                    gdp_index=gdp_index,
                    latitude=lat,
                    longitude=lon,
                )
            )

    return NationRegistry(regions)


def wrap_external_registry(external_registry: object) -> NationRegistry:
    """Adapt an existing `nation_registry` object if it exposes `regions` or `all_ids()`."""
    if isinstance(external_registry, NationRegistry):
        return external_registry
    if hasattr(external_registry, "regions"):
        raw = getattr(external_registry, "regions")
        items = list(raw.values()) if isinstance(raw, dict) else list(raw)
        converted: List[RegionSpec] = []
        for idx, item in enumerate(items, start=1):
            if isinstance(item, RegionSpec):
                converted.append(item)
            else:
                rid = str(getattr(item, "region_id", getattr(item, "id", f"province_{idx:03d}")))
                kind = str(getattr(item, "kind", "state" if rid.startswith("state_") else "province"))
                converted.append(
                    RegionSpec(
                        region_id=rid,
                        kind=kind,
                        index=int(getattr(item, "index", idx)),
                        name_fa=str(getattr(item, "name_fa", rid)),
                        name_en=str(getattr(item, "name_en", rid)),
                        is_coastal=bool(getattr(item, "is_coastal", False)),
                        climate_zone=str(getattr(item, "climate_zone", "temperate")),
                        population=int(getattr(item, "population", 500_000)),
                        gdp_index=float(getattr(item, "gdp_index", 1.0)),
                        latitude=float(getattr(item, "latitude", 35.0)),
                        longitude=float(getattr(item, "longitude", 51.0)),
                    )
                )
        if converted:
            return NationRegistry(converted)
    return build_nation_registry()
