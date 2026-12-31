"""Section B: Protected Areas — 6 Types (fictional / in-world).

Types:
1. national_park
2. wildlife_sanctuary
3. biosphere_reserve (fictional)
4. marine_protected_area
5. protected_forest
6. protected_wetland
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import clamp_dec, d2s, dec, s2d


class ProtectedAreaType(str, Enum):
    NATIONAL_PARK = "national_park"
    WILDLIFE_SANCTUARY = "wildlife_sanctuary"
    BIOSPHERE_RESERVE = "biosphere_reserve"
    MARINE_PROTECTED_AREA = "marine_protected_area"
    PROTECTED_FOREST = "protected_forest"
    PROTECTED_WETLAND = "protected_wetland"


@dataclass
class ProtectedSpeciesRecord:
    species_id: str
    name_en: str
    name_fa: str
    population: int
    target_population: int
    conservation_status: str = "vulnerable"  # "stable", "vulnerable", "endangered"

    def health_pct(self) -> Decimal:
        if self.target_population <= 0:
            return Decimal("100.00")
        return clamp_dec((Decimal(self.population) / Decimal(self.target_population)) * Decimal("100"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "species_id": self.species_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "population": self.population,
            "target_population": self.target_population,
            "conservation_status": self.conservation_status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProtectedSpeciesRecord":
        return cls(
            species_id=str(data["species_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            population=int(data["population"]),
            target_population=int(data["target_population"]),
            conservation_status=str(data.get("conservation_status", "vulnerable")),
        )


@dataclass
class NPCRanger:
    ranger_id: str
    name: str
    patrol_zone: str
    vigilance: Decimal = Decimal("80.00")
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ranger_id": self.ranger_id,
            "name": self.name,
            "patrol_zone": self.patrol_zone,
            "vigilance": d2s(self.vigilance),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NPCRanger":
        return cls(
            ranger_id=str(data["ranger_id"]),
            name=str(data["name"]),
            patrol_zone=str(data["patrol_zone"]),
            vigilance=s2d(data.get("vigilance", "80.00")),
            active=bool(data.get("active", True)),
        )


@dataclass
class ProtectedArea:
    area_id: str
    name_en: str
    name_fa: str
    area_type: ProtectedAreaType
    region: str
    hectares: Decimal
    tourism_capacity: int
    current_visitors: int = 0
    restrictions: List[str] = field(default_factory=list)
    rangers: Dict[str, NPCRanger] = field(default_factory=dict)
    species: Dict[str, ProtectedSpeciesRecord] = field(default_factory=dict)
    linked_restoration_ids: List[str] = field(default_factory=list)
    habitat_health_index: Decimal = Decimal("65.00")

    def admit_visitors(self, count: int) -> bool:
        """Enforce tourism carrying capacity."""
        if count < 0:
            raise ValueError("Visitor count cannot be negative.")
        if self.current_visitors + count > self.tourism_capacity:
            return False
        self.current_visitors += count
        return True

    def release_visitors(self, count: int) -> None:
        self.current_visitors = max(0, self.current_visitors - max(0, count))

    def assign_ranger(self, ranger: NPCRanger) -> None:
        self.rangers[ranger.ranger_id] = ranger

    def add_species(self, record: ProtectedSpeciesRecord) -> None:
        self.species[record.species_id] = record

    def link_restoration_project(self, project_id: str) -> None:
        if project_id not in self.linked_restoration_ids:
            self.linked_restoration_ids.append(project_id)

    def ranger_protection_bonus(self) -> Decimal:
        active = [r for r in self.rangers.values() if r.active]
        if not active:
            return Decimal("-0.50")
        avg_vig = sum((r.vigilance for r in active), Decimal("0.00")) / Decimal(len(active))
        return dec(Decimal(len(active)) * Decimal("0.20") + (avg_vig / Decimal("200.00")))

    def visitor_pressure(self) -> Decimal:
        if self.tourism_capacity <= 0:
            return Decimal("0.00")
        ratio = Decimal(self.current_visitors) / Decimal(self.tourism_capacity)
        if ratio > Decimal("0.85"):
            return dec((ratio - Decimal("0.85")) * Decimal("4.00"))
        return Decimal("0.00")

    def tick(self, restoration_boost: Decimal = Decimal("0.00")) -> Dict[str, Any]:
        """Advance habitat health and tracked wildlife population by one tick."""
        delta_health = dec(
            self.ranger_protection_bonus() + restoration_boost - self.visitor_pressure()
        )
        self.habitat_health_index = clamp_dec(self.habitat_health_index + delta_health)

        species_changes: Dict[str, int] = {}
        for sp_id, sp in self.species.items():
            if self.habitat_health_index >= Decimal("70.00") and sp.population < sp.target_population:
                gain = max(1, int(sp.population * 0.04))
                sp.population = min(sp.target_population, sp.population + gain)
                species_changes[sp_id] = gain
            elif self.habitat_health_index < Decimal("40.00") and sp.population > 1:
                loss = max(1, int(sp.population * 0.03))
                sp.population = max(1, sp.population - loss)
                species_changes[sp_id] = -loss
            else:
                species_changes[sp_id] = 0

            if sp.health_pct() >= Decimal("85.00"):
                sp.conservation_status = "stable"
            elif sp.health_pct() >= Decimal("50.00"):
                sp.conservation_status = "vulnerable"
            else:
                sp.conservation_status = "endangered"

        return {
            "area_id": self.area_id,
            "habitat_health_index": d2s(self.habitat_health_index),
            "delta_health": d2s(delta_health),
            "species_changes": species_changes,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "area_id": self.area_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "area_type": self.area_type.value,
            "region": self.region,
            "hectares": d2s(self.hectares),
            "tourism_capacity": self.tourism_capacity,
            "current_visitors": self.current_visitors,
            "restrictions": list(self.restrictions),
            "rangers": {k: v.to_dict() for k, v in self.rangers.items()},
            "species": {k: v.to_dict() for k, v in self.species.items()},
            "linked_restoration_ids": list(self.linked_restoration_ids),
            "habitat_health_index": d2s(self.habitat_health_index),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProtectedArea":
        return cls(
            area_id=str(data["area_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            area_type=ProtectedAreaType(data["area_type"]),
            region=str(data["region"]),
            hectares=s2d(data["hectares"]),
            tourism_capacity=int(data["tourism_capacity"]),
            current_visitors=int(data.get("current_visitors", 0)),
            restrictions=list(data.get("restrictions", [])),
            rangers={k: NPCRanger.from_dict(v) for k, v in data.get("rangers", {}).items()},
            species={
                k: ProtectedSpeciesRecord.from_dict(v)
                for k, v in data.get("species", {}).items()
            },
            linked_restoration_ids=list(data.get("linked_restoration_ids", [])),
            habitat_health_index=s2d(data.get("habitat_health_index", "65.00")),
        )


@dataclass
class ProtectedAreaRegistry:
    areas: Dict[str, ProtectedArea] = field(default_factory=dict)

    def register(self, area: ProtectedArea) -> None:
        self.areas[area.area_id] = area

    def get(self, area_id: str) -> Optional[ProtectedArea]:
        return self.areas.get(area_id)

    def list_by_type(self, area_type: ProtectedAreaType) -> List[ProtectedArea]:
        return [a for a in self.areas.values() if a.area_type == area_type]

    def to_dict(self) -> Dict[str, Any]:
        return {"areas": {k: v.to_dict() for k, v in self.areas.items()}}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProtectedAreaRegistry":
        return cls(
            areas={k: ProtectedArea.from_dict(v) for k, v in data.get("areas", {}).items()}
        )


def build_default_protected_areas() -> ProtectedAreaRegistry:
    """Create one sample area for each of the 6 protected area types."""
    reg = ProtectedAreaRegistry()
    samples = [
        ProtectedArea(
            area_id="pa_national_park",
            name_en="Emerald Peak National Park",
            name_fa="پارک ملی قله زمرد",
            area_type=ProtectedAreaType.NATIONAL_PARK,
            region="highlands",
            hectares=dec("42000.00"),
            tourism_capacity=500,
            restrictions=["no_logging", "no_mining", "designated_trails_only"],
            habitat_health_index=dec("74.00"),
        ),
        ProtectedArea(
            area_id="pa_wildlife_sanctuary",
            name_en="Silver Fox Wildlife Sanctuary",
            name_fa="پناهگاه حیات وحش روباه نقره‌ای",
            area_type=ProtectedAreaType.WILDLIFE_SANCTUARY,
            region="north_valley",
            hectares=dec("18500.00"),
            tourism_capacity=120,
            restrictions=["no_hunting", "quiet_zone"],
            habitat_health_index=dec("68.00"),
        ),
        ProtectedArea(
            area_id="pa_biosphere_reserve",
            name_en="Azure Horizon Biosphere Reserve",
            name_fa="ذخیره‌گاه زیست‌کره افق لاجوردی",
            area_type=ProtectedAreaType.BIOSPHERE_RESERVE,
            region="central_basin",
            hectares=dec("65000.00"),
            tourism_capacity=300,
            restrictions=["research_permits_only_in_core", "sustainable_buffer_use"],
            habitat_health_index=dec("71.00"),
        ),
        ProtectedArea(
            area_id="pa_marine_area",
            name_en="Coral Bay Marine Protected Area",
            name_fa="منطقه حفاظت‌شده دریایی خلیج مرجان",
            area_type=ProtectedAreaType.MARINE_PROTECTED_AREA,
            region="coastal_west",
            hectares=dec("29000.00"),
            tourism_capacity=200,
            restrictions=["no_trawling", "no_anchor_on_reef"],
            habitat_health_index=dec("66.00"),
        ),
        ProtectedArea(
            area_id="pa_protected_forest",
            name_en="Cedar Ridge Protected Forest",
            name_fa="جنگل حفاظت‌شده سدر ریج",
            area_type=ProtectedAreaType.PROTECTED_FOREST,
            region="north_valley",
            hectares=dec("31000.00"),
            tourism_capacity=250,
            restrictions=["no_clearcutting", "fire_safety_mandate"],
            habitat_health_index=dec("69.00"),
        ),
        ProtectedArea(
            area_id="pa_protected_wetland",
            name_en="Lotus Marsh Protected Wetland",
            name_fa="تالاب حفاظت‌شده مرداب نیلوفر",
            area_type=ProtectedAreaType.PROTECTED_WETLAND,
            region="central_basin",
            hectares=dec("14000.00"),
            tourism_capacity=150,
            restrictions=["no_drainage", "no_chemical_runoff"],
            habitat_health_index=dec("62.00"),
        ),
    ]
    for area in samples:
        reg.register(area)

    sanctuary = reg.get("pa_wildlife_sanctuary")
    assert sanctuary is not None
    sanctuary.assign_ranger(NPCRanger("rng_01", "Dara K.", "north_ridge", dec("88.00")))
    sanctuary.assign_ranger(NPCRanger("rng_02", "Sara M.", "river_bank", dec("84.00")))
    sanctuary.add_species(
        ProtectedSpeciesRecord("sp_silver_fox", "Silver Fox", "روباه نقره‌ای", 48, 90, "vulnerable")
    )
    sanctuary.add_species(
        ProtectedSpeciesRecord("sp_marsh_owl", "Marsh Owl", "جغد تالاب", 22, 60, "endangered")
    )
    return reg
