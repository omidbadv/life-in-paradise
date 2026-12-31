"""Clean adapter hooks for sibling ecology packages in life-in-paradise.

Sibling packages:
- ecology_natural_biomes/
- ecology_climate_water/
- ecology_energy_grid/
- ecology_waste_circular/

Each adapter provides a no-op / default implementation when the sibling
package is not wired in, and can be subclassed or injected with callbacks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable, Dict, Optional


@dataclass
class NaturalBiomesAdapter:
    """Hook for ecology_natural_biomes/."""

    on_habitat_restored: Optional[Callable[[str, str, Decimal], Dict[str, Any]]] = None
    on_species_population_changed: Optional[Callable[[str, int, str], None]] = None

    def notify_habitat_restored(
        self, area_id: str, restoration_type: str, improvement: Decimal
    ) -> Dict[str, Any]:
        if self.on_habitat_restored:
            return self.on_habitat_restored(area_id, restoration_type, improvement)
        return {
            "source": "ecology_natural_biomes",
            "status": "stubbed",
            "area_id": area_id,
            "restoration_type": restoration_type,
            "improvement": str(improvement),
        }

    def notify_species_change(self, species_id: str, population: int, zone_id: str) -> None:
        if self.on_species_population_changed:
            self.on_species_population_changed(species_id, population, zone_id)


@dataclass
class ClimateWaterAdapter:
    """Hook for ecology_climate_water/."""

    on_water_quality_update: Optional[Callable[[str, Decimal], None]] = None
    on_emissions_change: Optional[Callable[[str, Decimal], None]] = None
    climate_stress_provider: Optional[Callable[[], Decimal]] = None

    def report_water_quality(self, zone_id: str, water_index: Decimal) -> None:
        if self.on_water_quality_update:
            self.on_water_quality_update(zone_id, water_index)

    def report_emissions(self, source_id: str, co2_tons: Decimal) -> None:
        if self.on_emissions_change:
            self.on_emissions_change(source_id, co2_tons)

    def get_climate_stress(self) -> Decimal:
        if self.climate_stress_provider:
            return self.climate_stress_provider()
        return Decimal("0.00")


@dataclass
class EnergyGridAdapter:
    """Hook for ecology_energy_grid/."""

    on_clean_energy_incentive: Optional[Callable[[str, Decimal], Dict[str, Any]]] = None
    clean_share_provider: Optional[Callable[[str], Decimal]] = None

    def apply_clean_energy_incentive(self, city_id: str, amount: Decimal) -> Dict[str, Any]:
        if self.on_clean_energy_incentive:
            return self.on_clean_energy_incentive(city_id, amount)
        return {
            "source": "ecology_energy_grid",
            "status": "stubbed",
            "city_id": city_id,
            "incentive": str(amount),
        }

    def get_clean_energy_share(self, city_id: str) -> Decimal:
        if self.clean_share_provider:
            return self.clean_share_provider(city_id)
        return Decimal("35.00")


@dataclass
class WasteCircularAdapter:
    """Hook for ecology_waste_circular/."""

    on_recycling_grant: Optional[Callable[[str, Decimal], Dict[str, Any]]] = None
    on_waste_violation: Optional[Callable[[str, Decimal, Decimal], None]] = None
    recycling_rate_provider: Optional[Callable[[str], Decimal]] = None

    def issue_recycling_grant(self, city_id: str, amount: Decimal) -> Dict[str, Any]:
        if self.on_recycling_grant:
            return self.on_recycling_grant(city_id, amount)
        return {
            "source": "ecology_waste_circular",
            "status": "stubbed",
            "city_id": city_id,
            "grant": str(amount),
        }

    def report_waste_violation(
        self, entity_id: str, waste_tons: Decimal, limit_tons: Decimal
    ) -> None:
        if self.on_waste_violation:
            self.on_waste_violation(entity_id, waste_tons, limit_tons)

    def get_recycling_rate(self, city_id: str) -> Decimal:
        if self.recycling_rate_provider:
            return self.recycling_rate_provider(city_id)
        return Decimal("28.00")


@dataclass
class EcologyAdapterHub:
    """Aggregates all four sibling ecology package adapters."""

    natural_biomes: NaturalBiomesAdapter = field(default_factory=NaturalBiomesAdapter)
    climate_water: ClimateWaterAdapter = field(default_factory=ClimateWaterAdapter)
    energy_grid: EnergyGridAdapter = field(default_factory=EnergyGridAdapter)
    waste_circular: WasteCircularAdapter = field(default_factory=WasteCircularAdapter)

    def status_summary(self) -> Dict[str, bool]:
        return {
            "ecology_natural_biomes": self.natural_biomes.on_habitat_restored is not None,
            "ecology_climate_water": (
                self.climate_water.on_water_quality_update is not None
                or self.climate_water.on_emissions_change is not None
            ),
            "ecology_energy_grid": self.energy_grid.on_clean_energy_incentive is not None,
            "ecology_waste_circular": self.waste_circular.on_recycling_grant is not None,
        }
