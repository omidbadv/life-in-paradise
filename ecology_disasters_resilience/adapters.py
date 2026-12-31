"""Clean typed adapter bridges linking Ecology Packages 01-05.

Packages bridged:
- Package 01: ecology_natural_biomes
- Package 02: ecology_climate_water
- Package 03: ecology_energy_grid
- Package 04: ecology_waste_circular
- Package 05: ecology_protection_policy

These adapters provide default in-memory state when Packages 01-05 are not
mounted in the current repo checkout, and accept custom implementations
matching the Protocols when integrated into the full monorepo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Protocol, runtime_checkable

from .models import D, clamp, q2


# ---------------------------------------------------------------------------
# Package 01: ecology_natural_biomes
# ---------------------------------------------------------------------------

@dataclass
class BiomeRecord:
    biome_id: str
    name: str
    area_km2: float
    health_index: float  # 0..100
    vegetation_density: float  # 0..100
    species_count: int
    protected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "biome_id": self.biome_id,
            "name": self.name,
            "area_km2": round(self.area_km2, 2),
            "health_index": round(self.health_index, 2),
            "vegetation_density": round(self.vegetation_density, 2),
            "species_count": self.species_count,
            "protected": self.protected,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BiomeRecord":
        return cls(
            biome_id=str(data["biome_id"]),
            name=str(data["name"]),
            area_km2=float(data["area_km2"]),
            health_index=float(data["health_index"]),
            vegetation_density=float(data["vegetation_density"]),
            species_count=int(data["species_count"]),
            protected=bool(data.get("protected", False)),
        )


@runtime_checkable
class NaturalBiomesAdapter(Protocol):
    def get_biomes(self) -> List[BiomeRecord]: ...
    def get_total_species_count(self) -> int: ...
    def apply_habitat_impact(self, biome_id: str, health_delta: float, species_delta: int = 0) -> None: ...
    def advance_growth_tick(self, rainfall_mm: float, temperature_c: float) -> Dict[str, Any]: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def load_dict(self, data: Dict[str, Any]) -> None: ...


class DefaultNaturalBiomesAdapter:
    """Standalone typed adapter implementing Package 01 mechanics."""

    def __init__(self, biomes: List[BiomeRecord] | None = None) -> None:
        self.biomes: List[BiomeRecord] = biomes if biomes is not None else [
            BiomeRecord("biome_forest", "Temperate Pine Forest", 142.5, 84.0, 81.0, 128, protected=True),
            BiomeRecord("biome_wetland", "River Delta Wetland", 58.0, 76.0, 72.0, 94, protected=True),
            BiomeRecord("biome_grassland", "Highland Steppe Grassland", 210.0, 71.0, 65.0, 72, protected=False),
            BiomeRecord("biome_mountain", "Northern Ridge Alpine", 95.0, 88.0, 58.0, 61, protected=True),
            BiomeRecord("biome_coastal", "Estuary Coastal Belt", 44.0, 69.0, 52.0, 83, protected=False),
        ]

    def get_biomes(self) -> List[BiomeRecord]:
        return list(self.biomes)

    def get_total_species_count(self) -> int:
        return sum(b.species_count for b in self.biomes)

    def apply_habitat_impact(self, biome_id: str, health_delta: float, species_delta: int = 0) -> None:
        for b in self.biomes:
            if b.biome_id == biome_id:
                b.health_index = clamp(b.health_index + health_delta)
                b.vegetation_density = clamp(b.vegetation_density + health_delta * 0.65)
                b.species_count = max(1, b.species_count + species_delta)
                return

    def advance_growth_tick(self, rainfall_mm: float, temperature_c: float) -> Dict[str, Any]:
        # Optimal growth near 12-26 C and 20-80 mm/tick
        moisture_factor = 1.0 if 15.0 <= rainfall_mm <= 90.0 else (-0.8 if rainfall_mm < 5.0 else 0.2)
        temp_factor = 1.0 if 10.0 <= temperature_c <= 28.0 else -0.7
        net = (moisture_factor + temp_factor) * 0.6
        fauna_shifts = 0
        for b in self.biomes:
            old_health = b.health_index
            b.vegetation_density = clamp(b.vegetation_density + net)
            b.health_index = clamp(b.health_index + net * 0.5)
            if b.health_index - old_health > 0.2:
                b.species_count += 1
                fauna_shifts += 1
            elif b.health_index - old_health < -0.5 and b.species_count > 10:
                b.species_count -= 1
                fauna_shifts -= 1
        return {
            "vegetation_delta_avg": round(net, 3),
            "fauna_net_shift": fauna_shifts,
            "total_species": self.get_total_species_count(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"biomes": [b.to_dict() for b in self.biomes]}

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.biomes = [BiomeRecord.from_dict(x) for x in data.get("biomes", [])]


# ---------------------------------------------------------------------------
# Package 02: ecology_climate_water
# ---------------------------------------------------------------------------

@dataclass
class WaterSource:
    source_id: str
    name: str
    source_type: str  # reservoir, river, aquifer, desalination
    capacity_m3: Decimal
    current_volume_m3: Decimal
    quality_index: float  # 0..100
    operational: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "name": self.name,
            "source_type": self.source_type,
            "capacity_m3": str(q2(self.capacity_m3)),
            "current_volume_m3": str(q2(self.current_volume_m3)),
            "quality_index": round(self.quality_index, 2),
            "operational": self.operational,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WaterSource":
        return cls(
            source_id=str(data["source_id"]),
            name=str(data["name"]),
            source_type=str(data["source_type"]),
            capacity_m3=D(data["capacity_m3"]),
            current_volume_m3=D(data["current_volume_m3"]),
            quality_index=float(data["quality_index"]),
            operational=bool(data.get("operational", True)),
        )


@runtime_checkable
class ClimateWaterAdapter(Protocol):
    temperature_c: float
    rainfall_mm: float
    wind_speed_kmh: float
    soil_moisture_pct: float
    drought_index: float

    def get_water_sources(self) -> List[WaterSource]: ...
    def total_water_reserve_m3(self) -> Decimal: ...
    def total_water_capacity_m3(self) -> Decimal: ...
    def water_reserve_pct(self) -> float: ...
    def apply_rainfall(self, rainfall_mm: float) -> Decimal: ...
    def consume_water(self, volume_m3: Decimal) -> Dict[str, Any]: ...
    def set_rationing_multiplier(self, multiplier: float) -> None: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def load_dict(self, data: Dict[str, Any]) -> None: ...


class DefaultClimateWaterAdapter:
    """Standalone typed adapter implementing Package 02 mechanics."""

    def __init__(self, sources: List[WaterSource] | None = None) -> None:
        self.temperature_c: float = 21.5
        self.rainfall_mm: float = 18.0
        self.wind_speed_kmh: float = 14.0
        self.soil_moisture_pct: float = 54.0
        self.drought_index: float = 18.0  # 0..100
        self.rationing_multiplier: float = 1.0
        self.sources: List[WaterSource] = sources if sources is not None else [
            WaterSource("ws_reservoir", "North Valley Reservoir", "reservoir", D("1200000"), D("890000"), 86.0),
            WaterSource("ws_river", "Green River Intake", "river", D("650000"), D("470000"), 80.0),
            WaterSource("ws_aquifer", "Central Deep Aquifer", "aquifer", D("900000"), D("680000"), 88.0),
            WaterSource("ws_desal", "Coast Desalination Plant", "desalination", D("300000"), D("210000"), 92.0),
        ]

    def get_water_sources(self) -> List[WaterSource]:
        return list(self.sources)

    def total_water_reserve_m3(self) -> Decimal:
        return q2(sum((s.current_volume_m3 for s in self.sources if s.operational), Decimal("0")))

    def total_water_capacity_m3(self) -> Decimal:
        return q2(sum((s.capacity_m3 for s in self.sources), Decimal("0")))

    def water_reserve_pct(self) -> float:
        cap = self.total_water_capacity_m3()
        if cap <= 0:
            return 0.0
        return round(float((self.total_water_reserve_m3() / cap) * Decimal("100")), 2)

    def apply_rainfall(self, rainfall_mm: float) -> Decimal:
        self.rainfall_mm = max(0.0, rainfall_mm)
        inflow_total = Decimal("0")
        for s in self.sources:
            if not s.operational:
                continue
            factor = Decimal("420") if s.source_type in ("reservoir", "river") else Decimal("120")
            inflow = q2(D(self.rainfall_mm) * factor)
            new_vol = min(s.capacity_m3, s.current_volume_m3 + inflow)
            inflow_total += new_vol - s.current_volume_m3
            s.current_volume_m3 = q2(new_vol)
        self.soil_moisture_pct = clamp(self.soil_moisture_pct + (rainfall_mm - 12.0) * 0.35)
        self.drought_index = clamp(self.drought_index - (rainfall_mm - 8.0) * 0.45)
        return q2(inflow_total)

    def set_rationing_multiplier(self, multiplier: float) -> None:
        self.rationing_multiplier = max(0.4, min(1.0, multiplier))

    def consume_water(self, volume_m3: Decimal) -> Dict[str, Any]:
        adjusted = q2(D(volume_m3) * D(self.rationing_multiplier))
        remaining = adjusted
        supplied = Decimal("0")
        for s in self.sources:
            if not s.operational or remaining <= 0:
                continue
            draw = min(s.current_volume_m3, remaining)
            s.current_volume_m3 = q2(s.current_volume_m3 - draw)
            supplied += draw
            remaining -= draw
        shortage = q2(remaining)
        if shortage > 0:
            self.drought_index = clamp(self.drought_index + 6.0)
        return {
            "requested_m3": str(q2(volume_m3)),
            "adjusted_m3": str(adjusted),
            "supplied_m3": str(q2(supplied)),
            "shortage_m3": str(shortage),
            "reserve_pct": self.water_reserve_pct(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "temperature_c": round(self.temperature_c, 2),
            "rainfall_mm": round(self.rainfall_mm, 2),
            "wind_speed_kmh": round(self.wind_speed_kmh, 2),
            "soil_moisture_pct": round(self.soil_moisture_pct, 2),
            "drought_index": round(self.drought_index, 2),
            "rationing_multiplier": round(self.rationing_multiplier, 3),
            "sources": [s.to_dict() for s in self.sources],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.temperature_c = float(data.get("temperature_c", 21.5))
        self.rainfall_mm = float(data.get("rainfall_mm", 18.0))
        self.wind_speed_kmh = float(data.get("wind_speed_kmh", 14.0))
        self.soil_moisture_pct = float(data.get("soil_moisture_pct", 54.0))
        self.drought_index = float(data.get("drought_index", 18.0))
        self.rationing_multiplier = float(data.get("rationing_multiplier", 1.0))
        self.sources = [WaterSource.from_dict(x) for x in data.get("sources", [])]


# ---------------------------------------------------------------------------
# Package 03: ecology_energy_grid
# ---------------------------------------------------------------------------

@dataclass
class PowerPlant:
    plant_id: str
    name: str
    energy_type: str  # solar, wind, hydro, gas, battery
    capacity_mw: Decimal
    current_output_mw: Decimal
    operational: bool = True
    emission_factor: float = 0.0  # tCO2/MWh

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plant_id": self.plant_id,
            "name": self.name,
            "energy_type": self.energy_type,
            "capacity_mw": str(q2(self.capacity_mw)),
            "current_output_mw": str(q2(self.current_output_mw)),
            "operational": self.operational,
            "emission_factor": self.emission_factor,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PowerPlant":
        return cls(
            plant_id=str(data["plant_id"]),
            name=str(data["name"]),
            energy_type=str(data["energy_type"]),
            capacity_mw=D(data["capacity_mw"]),
            current_output_mw=D(data["current_output_mw"]),
            operational=bool(data.get("operational", True)),
            emission_factor=float(data.get("emission_factor", 0.0)),
        )


@runtime_checkable
class EnergyGridAdapter(Protocol):
    grid_stability_pct: float
    outage_active: bool
    simulated_consumption_mw: Decimal

    def get_power_plants(self) -> List[PowerPlant]: ...
    def total_capacity_mw(self) -> Decimal: ...
    def operational_capacity_mw(self) -> Decimal: ...
    def dispatch(self, demand_mw: Decimal) -> Dict[str, Any]: ...
    def add_capacity(self, plant: PowerPlant) -> None: ...
    def trigger_outage(self, capacity_loss_pct: float) -> None: ...
    def restore_grid(self) -> None: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def load_dict(self, data: Dict[str, Any]) -> None: ...


class DefaultEnergyGridAdapter:
    """Standalone typed adapter implementing Package 03 mechanics."""

    def __init__(self, plants: List[PowerPlant] | None = None) -> None:
        self.grid_stability_pct: float = 95.0
        self.outage_active: bool = False
        self.simulated_consumption_mw: Decimal = D("410.00")
        self.capacity_derate_factor: float = 1.0
        self.plants: List[PowerPlant] = plants if plants is not None else [
            PowerPlant("pp_solar_1", "Sunfield Solar Park", "solar", D("180"), D("145"), True, 0.0),
            PowerPlant("pp_wind_1", "Ridge Wind Farm", "wind", D("140"), D("110"), True, 0.0),
            PowerPlant("pp_hydro_1", "North Dam Hydro", "hydro", D("160"), D("120"), True, 0.0),
            PowerPlant("pp_gas_1", "Reserve Peaker Plant", "gas", D("150"), D("35"), True, 0.42),
            PowerPlant("pp_bat_1", "Metro Storage Array", "battery", D("70"), D("0"), True, 0.0),
        ]

    def get_power_plants(self) -> List[PowerPlant]:
        return list(self.plants)

    def total_capacity_mw(self) -> Decimal:
        return q2(sum((p.capacity_mw for p in self.plants), Decimal("0")))

    def operational_capacity_mw(self) -> Decimal:
        raw = sum((p.capacity_mw for p in self.plants if p.operational), Decimal("0"))
        return q2(raw * D(self.capacity_derate_factor))

    def add_capacity(self, plant: PowerPlant) -> None:
        self.plants.append(plant)

    def dispatch(self, demand_mw: Decimal) -> Dict[str, Any]:
        demand = q2(demand_mw)
        self.simulated_consumption_mw = demand
        avail = self.operational_capacity_mw()
        supplied = min(demand, avail)
        deficit = q2(max(Decimal("0"), demand - supplied))
        remaining = supplied
        for p in self.plants:
            if not p.operational or remaining <= 0:
                p.current_output_mw = Decimal("0.00")
                continue
            max_p = q2(p.capacity_mw * D(self.capacity_derate_factor))
            out = min(max_p, remaining)
            p.current_output_mw = q2(out)
            remaining -= out
        if deficit > 0:
            self.grid_stability_pct = clamp(self.grid_stability_pct - 12.0)
            self.outage_active = True
        else:
            reserve_ratio = float((avail - supplied) / avail) if avail > 0 else 0.0
            self.grid_stability_pct = clamp(75.0 + reserve_ratio * 25.0)
            if self.capacity_derate_factor >= 0.99:
                self.outage_active = False
        return {
            "demand_mw": str(demand),
            "available_mw": str(avail),
            "supplied_mw": str(q2(supplied)),
            "deficit_mw": str(deficit),
            "grid_stability_pct": round(self.grid_stability_pct, 2),
            "outage_active": self.outage_active,
        }

    def trigger_outage(self, capacity_loss_pct: float) -> None:
        loss = max(0.0, min(0.9, capacity_loss_pct / 100.0))
        self.capacity_derate_factor = max(0.1, round(self.capacity_derate_factor * (1.0 - loss), 3))
        self.grid_stability_pct = clamp(self.grid_stability_pct - capacity_loss_pct * 0.6)
        self.outage_active = True

    def restore_grid(self) -> None:
        self.capacity_derate_factor = 1.0
        for p in self.plants:
            p.operational = True
        self.grid_stability_pct = max(self.grid_stability_pct, 92.0)
        self.outage_active = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grid_stability_pct": round(self.grid_stability_pct, 2),
            "outage_active": self.outage_active,
            "simulated_consumption_mw": str(q2(self.simulated_consumption_mw)),
            "capacity_derate_factor": self.capacity_derate_factor,
            "plants": [p.to_dict() for p in self.plants],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.grid_stability_pct = float(data.get("grid_stability_pct", 95.0))
        self.outage_active = bool(data.get("outage_active", False))
        self.simulated_consumption_mw = D(data.get("simulated_consumption_mw", "410.00"))
        self.capacity_derate_factor = float(data.get("capacity_derate_factor", 1.0))
        self.plants = [PowerPlant.from_dict(x) for x in data.get("plants", [])]


# ---------------------------------------------------------------------------
# Package 04: ecology_waste_circular
# ---------------------------------------------------------------------------

@runtime_checkable
class WasteCircularAdapter(Protocol):
    collected_waste_tons: float
    recycled_waste_tons: float
    landfill_waste_tons: float
    recycling_centers: int
    pollution_index: float  # 0..100 (higher = worse)

    def collect_and_process(self, generated_tons: float) -> Dict[str, Any]: ...
    def recycling_rate_pct(self) -> float: ...
    def add_pollution(self, delta: float) -> None: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def load_dict(self, data: Dict[str, Any]) -> None: ...


class DefaultWasteCircularAdapter:
    """Standalone typed adapter implementing Package 04 mechanics."""

    def __init__(self) -> None:
        self.collected_waste_tons: float = 1240.0
        self.recycled_waste_tons: float = 694.4
        self.landfill_waste_tons: float = 545.6
        self.recycling_centers: int = 4
        self.pollution_index: float = 24.5

    def recycling_rate_pct(self) -> float:
        if self.collected_waste_tons <= 0:
            return 0.0
        return round((self.recycled_waste_tons / self.collected_waste_tons) * 100.0, 2)

    def collect_and_process(self, generated_tons: float) -> Dict[str, Any]:
        tons = max(0.0, generated_tons)
        capacity_factor = min(0.78, 0.42 + self.recycling_centers * 0.05)
        recycled = tons * capacity_factor
        landfill = tons - recycled
        self.collected_waste_tons += tons
        self.recycled_waste_tons += recycled
        self.landfill_waste_tons += landfill
        self.pollution_index = clamp(self.pollution_index + landfill * 0.015 - recycled * 0.008)
        return {
            "generated_tons": round(tons, 2),
            "recycled_tons": round(recycled, 2),
            "landfill_tons": round(landfill, 2),
            "recycling_rate_pct": self.recycling_rate_pct(),
            "pollution_index": round(self.pollution_index, 2),
        }

    def add_pollution(self, delta: float) -> None:
        self.pollution_index = clamp(self.pollution_index + delta)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "collected_waste_tons": round(self.collected_waste_tons, 2),
            "recycled_waste_tons": round(self.recycled_waste_tons, 2),
            "landfill_waste_tons": round(self.landfill_waste_tons, 2),
            "recycling_centers": self.recycling_centers,
            "pollution_index": round(self.pollution_index, 2),
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.collected_waste_tons = float(data.get("collected_waste_tons", 0.0))
        self.recycled_waste_tons = float(data.get("recycled_waste_tons", 0.0))
        self.landfill_waste_tons = float(data.get("landfill_waste_tons", 0.0))
        self.recycling_centers = int(data.get("recycling_centers", 4))
        self.pollution_index = float(data.get("pollution_index", 24.5))


# ---------------------------------------------------------------------------
# Package 05: ecology_protection_policy
# ---------------------------------------------------------------------------

@dataclass
class ConservationProject:
    project_id: str
    name: str
    biome_id: str
    budget: Decimal
    progress_pct: float = 0.0
    completed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "biome_id": self.biome_id,
            "budget": str(q2(self.budget)),
            "progress_pct": round(self.progress_pct, 2),
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConservationProject":
        return cls(
            project_id=str(data["project_id"]),
            name=str(data["name"]),
            biome_id=str(data["biome_id"]),
            budget=D(data["budget"]),
            progress_pct=float(data.get("progress_pct", 0.0)),
            completed=bool(data.get("completed", False)),
        )


@runtime_checkable
class ProtectionPolicyAdapter(Protocol):
    protected_areas_count: int
    environmental_laws: List[str]
    air_quality_index: float  # 0..100 (higher = cleaner)
    water_quality_index: float  # 0..100 (higher = cleaner)
    green_budget_allocated: Decimal

    def get_projects(self) -> List[ConservationProject]: ...
    def start_restoration_project(self, project: ConservationProject) -> None: ...
    def advance_projects(self, delta_pct: float = 20.0) -> List[str]: ...
    def env_quality_composite(self) -> float: ...
    def to_dict(self) -> Dict[str, Any]: ...
    def load_dict(self, data: Dict[str, Any]) -> None: ...


class DefaultProtectionPolicyAdapter:
    """Standalone typed adapter implementing Package 05 mechanics."""

    def __init__(self) -> None:
        self.protected_areas_count: int = 3
        self.environmental_laws: List[str] = [
            "Clean Air Emissions Standard",
            "Watershed Protection Act",
            "Urban Tree Canopy Mandate",
        ]
        self.air_quality_index: float = 81.0
        self.water_quality_index: float = 84.0
        self.green_budget_allocated: Decimal = D("4500000.00")
        self.projects: List[ConservationProject] = [
            ConservationProject("cp_wetland_1", "Delta Reed Restoration", "biome_wetland", D("850000"), 60.0, False),
            ConservationProject("cp_forest_1", "Pine Corridor Reforestation", "biome_forest", D("1200000"), 100.0, True),
            ConservationProject("cp_coastal_1", "Estuary Mangrove Buffer", "biome_coastal", D("950000"), 40.0, False),
        ]

    def get_projects(self) -> List[ConservationProject]:
        return list(self.projects)

    def start_restoration_project(self, project: ConservationProject) -> None:
        self.projects.append(project)
        self.green_budget_allocated = q2(self.green_budget_allocated + project.budget)

    def advance_projects(self, delta_pct: float = 20.0) -> List[str]:
        completed_now: List[str] = []
        for p in self.projects:
            if not p.completed:
                p.progress_pct = clamp(p.progress_pct + delta_pct)
                if p.progress_pct >= 100.0:
                    p.completed = True
                    completed_now.append(p.project_id)
                    self.air_quality_index = clamp(self.air_quality_index + 2.5)
                    self.water_quality_index = clamp(self.water_quality_index + 2.0)
        return completed_now

    def env_quality_composite(self) -> float:
        return round((self.air_quality_index * 0.5) + (self.water_quality_index * 0.5), 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "protected_areas_count": self.protected_areas_count,
            "environmental_laws": list(self.environmental_laws),
            "air_quality_index": round(self.air_quality_index, 2),
            "water_quality_index": round(self.water_quality_index, 2),
            "green_budget_allocated": str(q2(self.green_budget_allocated)),
            "projects": [p.to_dict() for p in self.projects],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.protected_areas_count = int(data.get("protected_areas_count", 3))
        self.environmental_laws = list(data.get("environmental_laws", []))
        self.air_quality_index = float(data.get("air_quality_index", 81.0))
        self.water_quality_index = float(data.get("water_quality_index", 84.0))
        self.green_budget_allocated = D(data.get("green_budget_allocated", "0"))
        self.projects = [ConservationProject.from_dict(x) for x in data.get("projects", [])]


@dataclass
class EcologyPackagesBundle:
    """Typed container connecting Ecology Packages 01-05."""

    biomes: NaturalBiomesAdapter = field(default_factory=DefaultNaturalBiomesAdapter)
    climate_water: ClimateWaterAdapter = field(default_factory=DefaultClimateWaterAdapter)
    energy_grid: EnergyGridAdapter = field(default_factory=DefaultEnergyGridAdapter)
    waste_circular: WasteCircularAdapter = field(default_factory=DefaultWasteCircularAdapter)
    protection_policy: ProtectionPolicyAdapter = field(default_factory=DefaultProtectionPolicyAdapter)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ecology_natural_biomes": self.biomes.to_dict(),
            "ecology_climate_water": self.climate_water.to_dict(),
            "ecology_energy_grid": self.energy_grid.to_dict(),
            "ecology_waste_circular": self.waste_circular.to_dict(),
            "ecology_protection_policy": self.protection_policy.to_dict(),
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        if "ecology_natural_biomes" in data:
            self.biomes.load_dict(data["ecology_natural_biomes"])
        if "ecology_climate_water" in data:
            self.climate_water.load_dict(data["ecology_climate_water"])
        if "ecology_energy_grid" in data:
            self.energy_grid.load_dict(data["ecology_energy_grid"])
        if "ecology_waste_circular" in data:
            self.waste_circular.load_dict(data["ecology_waste_circular"])
        if "ecology_protection_policy" in data:
            self.protection_policy.load_dict(data["ecology_protection_policy"])
