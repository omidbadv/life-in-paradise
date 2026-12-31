"""Section B: Biomes — 8 distinct types with carrying capacity, sensitivity, and food-web chains."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from .models import LocalizedText, Season, clamp


class BiomeType(str, Enum):
    FOREST = "forest"
    MOUNTAIN = "mountain"
    DESERT = "desert"
    COASTAL = "coastal"
    RIVERINE = "riverine"
    WETLAND = "wetland"
    GRASSLAND = "grassland"
    AGRICULTURAL = "agricultural"


@dataclass
class FoodWebLink:
    """Directed trophic interaction between fictional in-world species groups."""

    producer_or_prey: str
    consumer_or_predator: str
    energy_transfer_ratio: float = 0.12
    interaction_type: str = "predation"  # "predation", "herbivory", "pollination", "symbiosis"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "producer_or_prey": self.producer_or_prey,
            "consumer_or_predator": self.consumer_or_predator,
            "energy_transfer_ratio": round(self.energy_transfer_ratio, 4),
            "interaction_type": self.interaction_type,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FoodWebLink":
        return cls(
            producer_or_prey=str(data["producer_or_prey"]),
            consumer_or_predator=str(data["consumer_or_predator"]),
            energy_transfer_ratio=float(data.get("energy_transfer_ratio", 0.12)),
            interaction_type=str(data.get("interaction_type", "predation")),
        )


@dataclass
class BiomeWaterState:
    """Dynamic hydrological reservoirs for a biome."""

    surface_water_level: float = 0.65  # 0.0 to 1.0 normalized
    aquifer_level: float = 0.70  # 0.0 to 1.0 normalized
    soil_moisture: float = 0.60  # 0.0 to 1.0 normalized
    last_precipitation_mm: float = 0.0
    last_runoff_mm: float = 0.0
    last_evaporation_mm: float = 0.0

    def availability_index(self) -> float:
        return round(
            clamp(
                0.45 * self.surface_water_level
                + 0.35 * self.soil_moisture
                + 0.20 * self.aquifer_level
            ),
            4,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "surface_water_level": round(self.surface_water_level, 4),
            "aquifer_level": round(self.aquifer_level, 4),
            "soil_moisture": round(self.soil_moisture, 4),
            "last_precipitation_mm": round(self.last_precipitation_mm, 3),
            "last_runoff_mm": round(self.last_runoff_mm, 3),
            "last_evaporation_mm": round(self.last_evaporation_mm, 3),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BiomeWaterState":
        return cls(
            surface_water_level=float(data.get("surface_water_level", 0.65)),
            aquifer_level=float(data.get("aquifer_level", 0.70)),
            soil_moisture=float(data.get("soil_moisture", 0.60)),
            last_precipitation_mm=float(data.get("last_precipitation_mm", 0.0)),
            last_runoff_mm=float(data.get("last_runoff_mm", 0.0)),
            last_evaporation_mm=float(data.get("last_evaporation_mm", 0.0)),
        )


@dataclass
class BiomeProfile:
    """Dynamic ecological biome state supporting ticks and seasonal shifts."""

    biome_id: str
    biome_type: BiomeType
    name: LocalizedText
    carrying_capacity_fauna: int
    environmental_sensitivity: float  # 0.0 (resilient) to 1.0 (fragile)
    base_runoff_coeff: float
    base_evap_coeff: float
    aquifer_recharge_coeff: float
    plant_species_ids: List[str] = field(default_factory=list)
    animal_species_ids: List[str] = field(default_factory=list)
    food_web: List[FoodWebLink] = field(default_factory=list)
    water: BiomeWaterState = field(default_factory=BiomeWaterState)
    vegetation_density: float = 0.65  # 0.0 to 1.0
    canopy_density: float = 0.50  # 0.0 to 1.0
    habitat_integrity: float = 0.90  # 0.0 to 1.0 (reduced by tourism/destruction)
    current_season: Season = Season.SPRING
    health_score: float = 0.80

    def recompute_health(self) -> float:
        water_idx = self.water.availability_index()
        score = (
            0.38 * self.vegetation_density
            + 0.32 * water_idx
            + 0.20 * self.habitat_integrity
            + 0.10 * self.canopy_density
        )
        self.health_score = round(clamp(score), 4)
        return self.health_score

    def to_dict(self) -> Dict[str, Any]:
        return {
            "biome_id": self.biome_id,
            "biome_type": self.biome_type.value,
            "name": self.name.to_dict(),
            "carrying_capacity_fauna": self.carrying_capacity_fauna,
            "environmental_sensitivity": round(self.environmental_sensitivity, 4),
            "base_runoff_coeff": round(self.base_runoff_coeff, 4),
            "base_evap_coeff": round(self.base_evap_coeff, 4),
            "aquifer_recharge_coeff": round(self.aquifer_recharge_coeff, 4),
            "plant_species_ids": list(self.plant_species_ids),
            "animal_species_ids": list(self.animal_species_ids),
            "food_web": [link.to_dict() for link in self.food_web],
            "water": self.water.to_dict(),
            "vegetation_density": round(self.vegetation_density, 4),
            "canopy_density": round(self.canopy_density, 4),
            "habitat_integrity": round(self.habitat_integrity, 4),
            "current_season": self.current_season.value,
            "health_score": round(self.health_score, 4),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BiomeProfile":
        return cls(
            biome_id=str(data["biome_id"]),
            biome_type=BiomeType(data["biome_type"]),
            name=LocalizedText.from_dict(data["name"]),
            carrying_capacity_fauna=int(data["carrying_capacity_fauna"]),
            environmental_sensitivity=float(data["environmental_sensitivity"]),
            base_runoff_coeff=float(data.get("base_runoff_coeff", 0.25)),
            base_evap_coeff=float(data.get("base_evap_coeff", 0.20)),
            aquifer_recharge_coeff=float(data.get("aquifer_recharge_coeff", 0.18)),
            plant_species_ids=list(data.get("plant_species_ids", [])),
            animal_species_ids=list(data.get("animal_species_ids", [])),
            food_web=[FoodWebLink.from_dict(x) for x in data.get("food_web", [])],
            water=BiomeWaterState.from_dict(data.get("water", {})),
            vegetation_density=float(data.get("vegetation_density", 0.65)),
            canopy_density=float(data.get("canopy_density", 0.50)),
            habitat_integrity=float(data.get("habitat_integrity", 0.90)),
            current_season=Season(data.get("current_season", Season.SPRING.value)),
            health_score=float(data.get("health_score", 0.80)),
        )


BIOME_DEFAULTS: Dict[BiomeType, Dict[str, float]] = {
    BiomeType.FOREST: {"runoff": 0.18, "evap": 0.16, "recharge": 0.28, "sens": 0.55, "veg": 0.78, "canopy": 0.72, "water": 0.68},
    BiomeType.MOUNTAIN: {"runoff": 0.42, "evap": 0.12, "recharge": 0.22, "sens": 0.70, "veg": 0.45, "canopy": 0.25, "water": 0.58},
    BiomeType.DESERT: {"runoff": 0.10, "evap": 0.42, "recharge": 0.08, "sens": 0.80, "veg": 0.22, "canopy": 0.08, "water": 0.24},
    BiomeType.COASTAL: {"runoff": 0.26, "evap": 0.28, "recharge": 0.20, "sens": 0.68, "veg": 0.50, "canopy": 0.28, "water": 0.78},
    BiomeType.RIVERINE: {"runoff": 0.30, "evap": 0.20, "recharge": 0.32, "sens": 0.64, "veg": 0.68, "canopy": 0.42, "water": 0.82},
    BiomeType.WETLAND: {"runoff": 0.14, "evap": 0.24, "recharge": 0.36, "sens": 0.85, "veg": 0.74, "canopy": 0.38, "water": 0.84},
    BiomeType.GRASSLAND: {"runoff": 0.22, "evap": 0.26, "recharge": 0.20, "sens": 0.50, "veg": 0.62, "canopy": 0.12, "water": 0.52},
    BiomeType.AGRICULTURAL: {"runoff": 0.28, "evap": 0.24, "recharge": 0.18, "sens": 0.60, "veg": 0.66, "canopy": 0.18, "water": 0.58},
}


def create_biome(
    biome_id: str,
    biome_type: BiomeType,
    name: LocalizedText,
    carrying_capacity_fauna: int = 500,
    food_web: List[FoodWebLink] | None = None,
) -> BiomeProfile:
    cfg = BIOME_DEFAULTS[biome_type]
    water = BiomeWaterState(
        surface_water_level=cfg["water"],
        aquifer_level=clamp(cfg["water"] + 0.04),
        soil_moisture=clamp(cfg["water"] - 0.05),
    )
    biome = BiomeProfile(
        biome_id=biome_id,
        biome_type=biome_type,
        name=name,
        carrying_capacity_fauna=carrying_capacity_fauna,
        environmental_sensitivity=cfg["sens"],
        base_runoff_coeff=cfg["runoff"],
        base_evap_coeff=cfg["evap"],
        aquifer_recharge_coeff=cfg["recharge"],
        food_web=list(food_web or []),
        water=water,
        vegetation_density=cfg["veg"],
        canopy_density=cfg["canopy"],
    )
    biome.recompute_health()
    return biome
