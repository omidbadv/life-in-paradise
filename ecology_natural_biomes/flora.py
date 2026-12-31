"""Section C: Flora / Vegetation — native & fictional invasive species, growth, drought dieback, regeneration."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from .models import LocalizedText, Season, clamp


class PlantCategory(str, Enum):
    TREE = "tree"
    SHRUB = "shrub"
    PASTURE_GRASS = "pasture_grass"
    WILDFLOWER = "wildflower"
    AGRICULTURAL_CROP = "agricultural_crop"
    NATIVE = "native"
    INVASIVE = "invasive"  # Strictly fictional in-world invasive species


@dataclass
class PlantSpecies:
    """In-world plant species specification."""

    species_id: str
    name: LocalizedText
    category: PlantCategory
    water_demand: float  # 0.0 to 1.0
    optimal_temp_range: tuple[float, float]
    growing_seasons: List[Season]
    base_growth_rate: float  # per tick when conditions optimal
    drought_dieback_rate: float  # per tick under severe water deficit
    regeneration_rate: float  # recovery rate when water & habitat recover
    canopy_contribution: float  # 0.0 to 1.0
    is_native: bool = True
    is_invasive: bool = False
    spread_rate: float = 0.02  # propagation rate across habitat
    notes: LocalizedText = field(default_factory=lambda: LocalizedText(en="", fa=""))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "species_id": self.species_id,
            "name": self.name.to_dict(),
            "category": self.category.value,
            "water_demand": round(self.water_demand, 4),
            "optimal_temp_range": [
                round(self.optimal_temp_range[0], 2),
                round(self.optimal_temp_range[1], 2),
            ],
            "growing_seasons": [s.value for s in self.growing_seasons],
            "base_growth_rate": round(self.base_growth_rate, 4),
            "drought_dieback_rate": round(self.drought_dieback_rate, 4),
            "regeneration_rate": round(self.regeneration_rate, 4),
            "canopy_contribution": round(self.canopy_contribution, 4),
            "is_native": self.is_native,
            "is_invasive": self.is_invasive,
            "spread_rate": round(self.spread_rate, 4),
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlantSpecies":
        tr = data.get("optimal_temp_range", [10.0, 26.0])
        return cls(
            species_id=str(data["species_id"]),
            name=LocalizedText.from_dict(data["name"]),
            category=PlantCategory(data["category"]),
            water_demand=float(data["water_demand"]),
            optimal_temp_range=(float(tr[0]), float(tr[1])),
            growing_seasons=[Season(s) for s in data.get("growing_seasons", ["spring"])],
            base_growth_rate=float(data["base_growth_rate"]),
            drought_dieback_rate=float(data["drought_dieback_rate"]),
            regeneration_rate=float(data["regeneration_rate"]),
            canopy_contribution=float(data["canopy_contribution"]),
            is_native=bool(data.get("is_native", True)),
            is_invasive=bool(data.get("is_invasive", False)),
            spread_rate=float(data.get("spread_rate", 0.02)),
            notes=LocalizedText.from_dict(data.get("notes", {})),
        )


@dataclass
class FloraStand:
    """Active population stand of a plant species within a biome."""

    biome_id: str
    species_id: str
    density: float  # 0.0 to 1.0 ground cover
    canopy_density: float  # 0.0 to 1.0
    health: float = 0.85  # 0.0 to 1.0
    drought_stress: float = 0.0  # 0.0 to 1.0
    habitat_damage_factor: float = 0.0  # 0.0 to 1.0

    def step(
        self,
        species: PlantSpecies,
        season: Season,
        water_availability: float,
        temperature_c: float,
        habitat_integrity: float,
        is_drought: bool,
    ) -> float:
        """Advance flora stand by one tick and return density delta."""
        old_density = self.density
        self.habitat_damage_factor = clamp(1.0 - habitat_integrity)

        in_season = season in species.growing_seasons
        t_low, t_high = species.optimal_temp_range
        temp_ok = t_low <= temperature_c <= t_high
        temp_factor = 1.0 if temp_ok else 0.45

        water_ratio = water_availability / max(0.10, species.water_demand)
        if water_ratio < 0.72 or is_drought:
            severity = clamp(1.0 - water_ratio + (0.28 if is_drought else 0.0))
            self.drought_stress = clamp(self.drought_stress + 0.12 * severity)
            dieback = species.drought_dieback_rate * severity
            if species.is_invasive:
                # Fictional invasive flora resists moderate drought slightly more
                dieback *= 0.65
            self.density = clamp(self.density - dieback, 0.03, 1.0)
            self.health = clamp(self.health - 0.08 * severity, 0.05, 1.0)
        else:
            # Adequate water supports growth and regeneration
            self.drought_stress = clamp(self.drought_stress - 0.14)
            season_factor = 1.0 if in_season else 0.25
            growth = (
                species.base_growth_rate
                * season_factor
                * temp_factor
                * clamp(water_ratio, 0.5, 1.35)
                * habitat_integrity
            )
            if self.density < 0.40:
                growth += species.regeneration_rate * clamp(water_availability)
            if species.is_invasive:
                growth += species.spread_rate * (1.0 - self.density)
            self.density = clamp(self.density + growth, 0.03, 1.0)
            self.health = clamp(self.health + 0.06 * habitat_integrity, 0.05, 1.0)

        # Habitat destruction directly erodes stand cover
        if self.habitat_damage_factor > 0.05:
            erosion = 0.025 * self.habitat_damage_factor
            self.density = clamp(self.density - erosion, 0.02, 1.0)

        # Canopy tracks density scaled by species canopy contribution
        target_canopy = clamp(self.density * species.canopy_contribution)
        self.canopy_density = round(
            self.canopy_density + 0.35 * (target_canopy - self.canopy_density), 4
        )
        self.density = round(self.density, 4)
        self.health = round(self.health, 4)
        return round(self.density - old_density, 4)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "biome_id": self.biome_id,
            "species_id": self.species_id,
            "density": round(self.density, 4),
            "canopy_density": round(self.canopy_density, 4),
            "health": round(self.health, 4),
            "drought_stress": round(self.drought_stress, 4),
            "habitat_damage_factor": round(self.habitat_damage_factor, 4),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FloraStand":
        return cls(
            biome_id=str(data["biome_id"]),
            species_id=str(data["species_id"]),
            density=float(data["density"]),
            canopy_density=float(data["canopy_density"]),
            health=float(data.get("health", 0.85)),
            drought_stress=float(data.get("drought_stress", 0.0)),
            habitat_damage_factor=float(data.get("habitat_damage_factor", 0.0)),
        )


def apply_invasive_pressure(
    stands: List[FloraStand],
    species_catalog: Dict[str, PlantSpecies],
) -> float:
    """Fictional invasive flora suppresses neighboring native stand density."""
    invasive_load = sum(
        s.density
        for s in stands
        if species_catalog.get(s.species_id) and species_catalog[s.species_id].is_invasive
    )
    if invasive_load <= 0.0:
        return 0.0
    penalty = clamp(0.015 * invasive_load, 0.0, 0.08)
    for stand in stands:
        sp = species_catalog.get(stand.species_id)
        if sp and not sp.is_invasive:
            stand.density = round(clamp(stand.density - penalty, 0.02, 1.0), 4)
    return round(penalty, 4)
