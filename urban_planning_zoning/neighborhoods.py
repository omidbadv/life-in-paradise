"""Section E: Neighborhood development metrics, livability index, renewal & expansion ticks."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import dec_str, load_json, to_decimal
from .parcels import Parcel

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


@dataclass
class Neighborhood:
    """Neighborhood state tracking demographics, value, amenities, and development status."""

    neighborhood_id: str
    district_id: str
    name_en: str
    name_fa: str
    population_density_per_ha: Decimal
    parcel_count: int
    construction_rate: Decimal  # 0.00 - 100.00 %
    avg_property_value: Decimal
    public_amenities_score: Decimal  # 0.00 - 100.00
    commercial_status_score: Decimal  # 0.00 - 100.00
    service_level_score: Decimal  # 0.00 - 100.00
    green_access_score: Decimal  # 0.00 - 100.00
    is_renewal_zone: bool = False
    is_expansion_zone: bool = False
    livability_index: Decimal = field(default_factory=lambda: Decimal("0.00"))
    tick_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "neighborhood_id": self.neighborhood_id,
            "district_id": self.district_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "population_density_per_ha": dec_str(self.population_density_per_ha),
            "parcel_count": self.parcel_count,
            "construction_rate": dec_str(self.construction_rate),
            "avg_property_value": dec_str(self.avg_property_value),
            "public_amenities_score": dec_str(self.public_amenities_score),
            "commercial_status_score": dec_str(self.commercial_status_score),
            "service_level_score": dec_str(self.service_level_score),
            "green_access_score": dec_str(self.green_access_score),
            "is_renewal_zone": self.is_renewal_zone,
            "is_expansion_zone": self.is_expansion_zone,
            "livability_index": dec_str(self.livability_index),
            "tick_count": self.tick_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Neighborhood":
        return cls(
            neighborhood_id=data["neighborhood_id"],
            district_id=data["district_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            population_density_per_ha=to_decimal(data["population_density_per_ha"]),
            parcel_count=int(data["parcel_count"]),
            construction_rate=to_decimal(data["construction_rate"]),
            avg_property_value=to_decimal(data["avg_property_value"]),
            public_amenities_score=to_decimal(data["public_amenities_score"]),
            commercial_status_score=to_decimal(data["commercial_status_score"]),
            service_level_score=to_decimal(data["service_level_score"]),
            green_access_score=to_decimal(data["green_access_score"]),
            is_renewal_zone=bool(data.get("is_renewal_zone", False)),
            is_expansion_zone=bool(data.get("is_expansion_zone", False)),
            livability_index=to_decimal(data.get("livability_index", "0.00")),
            tick_count=int(data.get("tick_count", 0)),
        )


class NeighborhoodManager:
    """Computes livability and advances gradual neighborhood development using JSON weights."""

    def __init__(self, rules_path: Optional[Path] = None) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        raw = load_json(self.rules_path)
        w = raw.get("neighborhood_weights", {})
        self.amenity_w = to_decimal(w.get("amenity_weight", "0.25"))
        self.service_w = to_decimal(w.get("service_weight", "0.25"))
        self.commercial_w = to_decimal(w.get("commercial_weight", "0.15"))
        self.green_w = to_decimal(w.get("green_weight", "0.20"))
        self.value_w = to_decimal(w.get("value_weight", "0.15"))
        self.renewal_threshold = to_decimal(w.get("renewal_threshold", "55.00"))
        self.expansion_density_threshold = to_decimal(w.get("expansion_density_threshold", "280.00"))

    def compute_livability(self, nb: Neighborhood) -> Decimal:
        # Normalize avg property value loosely against 500,000 cap -> 0..100
        value_score = min(
            Decimal("100.00"),
            to_decimal((nb.avg_property_value / Decimal("5000.00"))),
        )
        score = (
            nb.public_amenities_score * self.amenity_w
            + nb.service_level_score * self.service_w
            + nb.commercial_status_score * self.commercial_w
            + nb.green_access_score * self.green_w
            + value_score * self.value_w
        )
        score = max(Decimal("0.00"), min(Decimal("100.00"), to_decimal(score)))
        nb.livability_index = score
        return score

    def refresh_from_parcels(self, nb: Neighborhood, parcels: List[Parcel]) -> None:
        matching = [p for p in parcels if p.geo.neighborhood_id == nb.neighborhood_id]
        nb.parcel_count = len(matching)
        if matching:
            total_val = sum((p.base_value for p in matching), Decimal("0.00"))
            nb.avg_property_value = to_decimal(total_val / Decimal(str(len(matching))))
            total_srv = sum((p.average_service_score() for p in matching), Decimal("0.00"))
            nb.service_level_score = to_decimal(total_srv / Decimal(str(len(matching))))
        self.compute_livability(nb)
        nb.is_renewal_zone = nb.livability_index < self.renewal_threshold
        nb.is_expansion_zone = nb.population_density_per_ha >= self.expansion_density_threshold

    def development_tick(self, nb: Neighborhood, investment_boost: Decimal = Decimal("0.00")) -> Dict[str, Any]:
        """Advance gradual neighborhood development by one simulation tick."""
        before_livability = self.compute_livability(nb)
        before_value = nb.avg_property_value

        base_step = Decimal("1.50") if nb.is_renewal_zone else Decimal("0.75")
        if nb.is_expansion_zone:
            nb.construction_rate = min(Decimal("100.00"), to_decimal(nb.construction_rate + Decimal("2.00")))
            nb.population_density_per_ha = to_decimal(nb.population_density_per_ha + Decimal("4.00"))
        else:
            nb.construction_rate = min(Decimal("100.00"), to_decimal(nb.construction_rate + Decimal("0.50")))
            nb.population_density_per_ha = to_decimal(nb.population_density_per_ha + Decimal("1.25"))

        boost = max(Decimal("0.00"), to_decimal(investment_boost))
        nb.public_amenities_score = min(Decimal("100.00"), to_decimal(nb.public_amenities_score + base_step + boost))
        nb.service_level_score = min(Decimal("100.00"), to_decimal(nb.service_level_score + base_step * Decimal("0.80") + boost * Decimal("0.50")))
        nb.commercial_status_score = min(Decimal("100.00"), to_decimal(nb.commercial_status_score + base_step * Decimal("0.60")))

        # Property appreciation proportional to livability & investment
        growth_pct = Decimal("0.015") if nb.is_renewal_zone else Decimal("0.008")
        nb.avg_property_value = to_decimal(nb.avg_property_value * (Decimal("1.00") + growth_pct))

        after_livability = self.compute_livability(nb)
        nb.is_renewal_zone = after_livability < self.renewal_threshold
        nb.is_expansion_zone = nb.population_density_per_ha >= self.expansion_density_threshold
        nb.tick_count += 1

        return {
            "neighborhood_id": nb.neighborhood_id,
            "tick": nb.tick_count,
            "livability_before": dec_str(before_livability),
            "livability_after": dec_str(after_livability),
            "avg_value_before": dec_str(before_value),
            "avg_value_after": dec_str(nb.avg_property_value),
            "is_renewal_zone": nb.is_renewal_zone,
            "is_expansion_zone": nb.is_expansion_zone,
        }
