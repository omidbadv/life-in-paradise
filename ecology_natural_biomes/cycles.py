"""Section E: Natural Cycles — water cycle, flora growth, canopy shifts, and bounded Lotka-Volterra dynamics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from .adapters import WeatherSnapshot
from .biomes import BiomeProfile
from .flora import FloraStand, PlantSpecies, apply_invasive_pressure
from .models import Season, clamp
from .wildlife import AnimalSpecies, DailyActivityPhase, TrophicRole, WildlifePopulation


@dataclass
class CycleStepReport:
    """Telemetry summary produced for one biome on one simulation tick."""

    biome_id: str
    tick: int
    season: Season
    water_availability: float
    vegetation_density: float
    canopy_density: float
    total_wildlife: int
    invasive_penalty: float
    health_score: float


def update_water_cycle(biome: BiomeProfile, weather: WeatherSnapshot) -> float:
    """Simulate precipitation, surface runoff, evaporation, and aquifer/soil storage."""
    water = biome.water
    precip_norm = clamp(weather.rainfall_mm / 35.0, 0.0, 1.0)
    temp_evap_factor = clamp((weather.temperature_c + 5.0) / 38.0, 0.25, 1.35)
    canopy_shade_reduction = 1.0 - 0.35 * biome.canopy_density

    runoff_mm = weather.rainfall_mm * biome.base_runoff_coeff * (1.0 - 0.25 * biome.vegetation_density)
    evap_mm = (
        (3.8 + 4.5 * biome.base_evap_coeff)
        * temp_evap_factor
        * canopy_shade_reduction
        * (1.0 - 0.30 * (weather.humidity_pct / 100.0))
    )
    recharge = precip_norm * biome.aquifer_recharge_coeff * (0.65 + 0.35 * biome.vegetation_density)

    surface_delta = 0.22 * precip_norm - (runoff_mm / 42.0) - (evap_mm / 58.0)
    soil_delta = 0.26 * precip_norm - (evap_mm / 52.0) - 0.025 * (1.0 - biome.vegetation_density)
    aquifer_delta = recharge - (0.045 if weather.is_drought else 0.014)

    water.surface_water_level = round(clamp(water.surface_water_level + surface_delta, 0.02, 1.0), 4)
    water.soil_moisture = round(clamp(water.soil_moisture + soil_delta, 0.02, 1.0), 4)
    water.aquifer_level = round(clamp(water.aquifer_level + aquifer_delta, 0.05, 1.0), 4)
    water.last_precipitation_mm = round(weather.rainfall_mm, 3)
    water.last_runoff_mm = round(runoff_mm, 3)
    water.last_evaporation_mm = round(evap_mm, 3)

    return water.availability_index()


def step_flora_cycle(
    biome: BiomeProfile,
    flora_stands: List[FloraStand],
    plant_catalog: Dict[str, PlantSpecies],
    weather: WeatherSnapshot,
) -> float:
    """Update all plant stands in a biome, compute invasive pressure, and refresh canopy."""
    water_idx = biome.water.availability_index()
    active_stands = [s for s in flora_stands if s.biome_id == biome.biome_id]
    for stand in active_stands:
        species = plant_catalog.get(stand.species_id)
        if species:
            stand.step(
                species=species,
                season=weather.season,
                water_availability=water_idx,
                temperature_c=weather.temperature_c,
                habitat_integrity=biome.habitat_integrity,
                is_drought=weather.is_drought,
            )

    invasive_penalty = apply_invasive_pressure(active_stands, plant_catalog)
    if active_stands:
        biome.vegetation_density = round(
            clamp(sum(s.density for s in active_stands) / len(active_stands)), 4
        )
        biome.canopy_density = round(
            clamp(sum(s.canopy_density for s in active_stands) / len(active_stands)), 4
        )
    return invasive_penalty


def step_wildlife_cycle(
    biome: BiomeProfile,
    populations: List[WildlifePopulation],
    animal_catalog: Dict[str, AnimalSpecies],
    weather: WeatherSnapshot,
    phase: DailyActivityPhase = DailyActivityPhase.DAY,
) -> List[Tuple[str, str, int]]:
    """Bounded Lotka-Volterra-like dynamics coupled to water, vegetation, and migration.

    Returns list of migration transfers: (species_id, target_biome_id, moved_count).
    """
    water_idx = biome.water.availability_index()
    biome_pops = [p for p in populations if p.biome_id == biome.biome_id]
    pop_by_species: Dict[str, WildlifePopulation] = {p.species_id: p for p in biome_pops}
    migrations: List[Tuple[str, str, int]] = []

    for pop in biome_pops:
        sp = animal_catalog.get(pop.species_id)
        if not sp:
            continue

        pop.last_birth_count = 0
        pop.last_migration_count = 0

        # Water & habitat coupling
        water_support = clamp(water_idx / max(0.15, sp.water_need), 0.15, 1.35)
        veg_support = clamp(biome.vegetation_density / 0.55, 0.20, 1.30)
        habitat_support = clamp(biome.habitat_integrity, 0.25, 1.0)

        # Effective carrying capacity shrinks under drought or habitat degradation
        eff_capacity = max(
            4,
            int(round(pop.carrying_capacity * min(water_support, 1.15) * habitat_support)),
        )

        # Predator/prey coupling (bounded Lotka-Volterra term)
        if sp.trophic_role == TrophicRole.PREDATOR and sp.prey_species_ids:
            prey_total = sum(
                pop_by_species[pid].count for pid in sp.prey_species_ids if pid in pop_by_species
            )
            food_support = clamp(prey_total / max(15.0, pop.count * 2.8), 0.20, 1.35)
        elif sp.trophic_role in (TrophicRole.HERBIVORE, TrophicRole.POLLINATOR):
            food_support = veg_support
        else:
            food_support = 0.55 * veg_support + 0.45 * water_support

        predation_pressure = 0.0
        if sp.trophic_role in (TrophicRole.HERBIVORE, TrophicRole.OMNIVORE):
            predators = [
                p.count
                for p in biome_pops
                if (
                    animal_catalog.get(p.species_id)
                    and sp.species_id in animal_catalog[p.species_id].prey_species_ids
                )
            ]
            if predators and pop.count > 0:
                predation_pressure = clamp(sum(predators) / max(30.0, pop.count * 3.5), 0.0, 0.18)

        # Bounded logistic growth minus mortality & predation
        growth_factor = sp.reproduction_rate * water_support * food_support * (
            1.0 - (pop.count / max(1, eff_capacity))
        )
        drought_penalty = 0.09 * biome.environmental_sensitivity if weather.is_drought else 0.0
        mortality = sp.mortality_rate + predation_pressure + drought_penalty

        # Rare species receive mild natural protection boost inside intact habitats
        if sp.is_protected and biome.habitat_integrity > 0.75:
            mortality *= 0.70

        delta = pop.count * (growth_factor - mortality)
        raw_next = pop.count + int(round(delta))
        min_floor = 2 if sp.is_protected and pop.count > 0 else 0
        next_count = max(min_floor, min(int(eff_capacity * 1.15), raw_next))

        if next_count > pop.count:
            pop.last_birth_count = next_count - pop.count
        pop.count = next_count

        # Seasonal migration trigger
        target_biome = sp.migration_target(weather.season)
        is_migrating = False
        if sp.is_migratory and target_biome and target_biome != biome.biome_id and pop.count > 8:
            moved = max(1, int(pop.count * 0.22))
            pop.count -= moved
            pop.last_migration_count = moved
            migrations.append((sp.species_id, target_biome, moved))
            is_migrating = True

        pop.decide_behavior(sp, phase, water_idx, is_migrating)

    return migrations


def step_biome_cycles(
    biome: BiomeProfile,
    flora_stands: List[FloraStand],
    plant_catalog: Dict[str, PlantSpecies],
    populations: List[WildlifePopulation],
    animal_catalog: Dict[str, AnimalSpecies],
    weather: WeatherSnapshot,
    phase: DailyActivityPhase = DailyActivityPhase.DAY,
) -> Tuple[CycleStepReport, List[Tuple[str, str, int]]]:
    """Execute one full ecological cycle step for a biome."""
    biome.current_season = weather.season
    water_idx = update_water_cycle(biome, weather)
    invasive_penalty = step_flora_cycle(biome, flora_stands, plant_catalog, weather)
    migrations = step_wildlife_cycle(biome, populations, animal_catalog, weather, phase)
    health = biome.recompute_health()
    total_wildlife = sum(p.count for p in populations if p.biome_id == biome.biome_id)

    report = CycleStepReport(
        biome_id=biome.biome_id,
        tick=weather.tick,
        season=weather.season,
        water_availability=water_idx,
        vegetation_density=biome.vegetation_density,
        canopy_density=biome.canopy_density,
        total_wildlife=total_wildlife,
        invasive_penalty=invasive_penalty,
        health_score=health,
    )
    return report, migrations
