"""Central simulation engine tying together Sections A–G with schema_version=1 delta JSON save/load."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import BankingAdapter, CityAdapter, ClimateWaterAdapter, JobsAdapter, WeatherSnapshot
from .clean_energy import CleanEnergyTracker, calculate_fictional_incentive, evaluate_energy_mix
from .companies import EnergyCompany, PowerPurchaseContract, update_market_competition
from .consumers import ConsumerAccount
from .grid import ElectricityGrid, GridBalanceReport
from .i18n import format_aria_announcement
from .power_plants import PowerPlant
from .storage import (
    EnergyStorageUnit,
    absorb_renewable_surplus,
    dispatch_storage_for_peak_shaving,
)
from .types_and_decimal import (
    Character,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    q_energy,
    q_money,
)


@dataclass
class EnergySimulationEngine:
    """Cohesive orchestrator for plants, grid, companies, consumers, storage, clean energy, and jobs."""

    grid: ElectricityGrid
    plants: Dict[str, PowerPlant] = field(default_factory=dict)
    companies: Dict[str, EnergyCompany] = field(default_factory=dict)
    contracts: Dict[str, PowerPurchaseContract] = field(default_factory=dict)
    consumers: Dict[str, ConsumerAccount] = field(default_factory=dict)
    storage_units: Dict[str, EnergyStorageUnit] = field(default_factory=dict)
    characters: Dict[str, Character] = field(default_factory=dict)
    clean_tracker: CleanEnergyTracker = field(default_factory=CleanEnergyTracker)
    climate_adapter: ClimateWaterAdapter = field(default_factory=ClimateWaterAdapter)
    city_adapter: CityAdapter = field(default_factory=CityAdapter)
    jobs_adapter: JobsAdapter = field(default_factory=JobsAdapter)
    banking_adapter: BankingAdapter = field(default_factory=BankingAdapter)
    day: int = 1

    def add_plant(self, plant: PowerPlant) -> None:
        self.plants[plant.plant_id] = plant

    def add_company(self, company: EnergyCompany) -> None:
        self.companies[company.company_id] = company

    def add_consumer(self, consumer: ConsumerAccount) -> None:
        self.consumers[consumer.consumer_id] = consumer

    def add_storage(self, unit: EnergyStorageUnit) -> None:
        self.storage_units[unit.storage_id] = unit

    def add_character(self, character: Character) -> None:
        self.characters[character.character_id] = character

    def add_contract(self, contract: PowerPurchaseContract) -> None:
        self.contracts[contract.contract_id] = contract

    def total_available_generation(
        self,
        weather: Optional[WeatherSnapshot] = None,
    ) -> tuple[Decimal, Dict[str, Decimal]]:
        snap = weather or self.climate_adapter.fetch_weather()
        per_plant: Dict[str, Decimal] = {}
        total = Decimal("0.000")
        for pid, plant in self.plants.items():
            mw = plant.effective_output_mw(weather=snap)
            per_plant[pid] = mw
            total = q_energy(total + mw)
        return total, per_plant

    def total_consumer_demand(
        self,
        hour: int = 12,
        weather: Optional[WeatherSnapshot] = None,
        surge_multiplier: Any = "1.0",
    ) -> Decimal:
        snap = weather or self.climate_adapter.fetch_weather()
        total = sum(
            (
                c.current_demand_mw(hour=hour, weather=snap, surge_multiplier=surge_multiplier)
                for c in self.consumers.values()
            ),
            Decimal("0.000"),
        )
        return q_energy(total)

    def simulate_hour(
        self,
        hour: int = 12,
        surge_multiplier: Any = "1.0",
        auto_load_shed_ratio: Any = "0.0",
        locale: str = "en",
        period_label: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run one coordinated hourly tick across weather, plants, storage, DSM, grid, and clean mix."""
        weather = self.climate_adapter.fetch_weather()
        gross_gen_mw, per_plant_mw = self.total_available_generation(weather=weather)
        base_load_mw = self.total_consumer_demand(hour=3, weather=weather, surge_multiplier="1.0")
        demand_mw = self.total_consumer_demand(
            hour=hour, weather=weather, surge_multiplier=surge_multiplier
        )

        loss_pct = self.grid.weighted_loss_percent()
        net_gen_before_storage = q_energy(gross_gen_mw * (Decimal("1") - loss_pct / Decimal("100")))
        storage_list = list(self.storage_units.values())
        storage_discharged_mw = Decimal("0.000")
        storage_charged_mw = Decimal("0.000")
        extra_announcements: List[Dict[str, str]] = []

        if net_gen_before_storage >= demand_mw:
            surplus = q_energy(net_gen_before_storage - demand_mw)
            storage_charged_mw = absorb_renewable_surplus(storage_list, surplus_mw=surplus, hours="1.0")
        else:
            deficit = q_energy(demand_mw - net_gen_before_storage)
            storage_discharged_mw = dispatch_storage_for_peak_shaving(
                storage_list, deficit_mw=deficit, hours="1.0"
            )
            if storage_discharged_mw > Decimal("0"):
                extra_announcements.append(
                    format_aria_announcement(
                        "storage_discharging",
                        locale=locale,
                        politeness="polite",
                        mw=str(storage_discharged_mw),
                    )
                )
            remaining_deficit = q_energy(max(Decimal("0"), deficit - storage_discharged_mw))
            shed_ratio = Decimal(str(auto_load_shed_ratio))
            if remaining_deficit > Decimal("0") and shed_ratio > Decimal("0"):
                for consumer in self.consumers.values():
                    if not consumer.is_critical:
                        consumer.activate_load_shedding(shed_ratio)
                demand_mw = self.total_consumer_demand(
                    hour=hour, weather=weather, surge_multiplier=surge_multiplier
                )

        report: GridBalanceReport = self.grid.evaluate_balance(
            gross_generation_mw=gross_gen_mw,
            demand_mw=demand_mw,
            base_load_mw=base_load_mw,
            storage_discharge_mw=storage_discharged_mw,
            locale=locale,
        )
        report.announcements = extra_announcements + report.announcements

        mix_report = evaluate_energy_mix(
            generation_by_plant_mwh=per_plant_mw,
            plants=self.plants,
            reduction_program_bonus=self.clean_tracker.active_reduction_bonus,
        )
        if period_label:
            self.clean_tracker.record_snapshot(period_label, mix_report)

        # Record clean incentives for owning companies
        incentives_this_hour = Decimal("0.00")
        for pid, mwh in per_plant_mw.items():
            plant = self.plants[pid]
            inc = calculate_fictional_incentive(plant, mwh)
            if inc > Decimal("0"):
                incentives_this_hour = q_money(incentives_this_hour + inc)
                self.clean_tracker.record_incentive_disbursed(inc)
                if plant.owner_company_id and plant.owner_company_id in self.companies:
                    self.companies[plant.owner_company_id].record_incentive(inc)

        update_market_competition(self.companies)

        return {
            "grid_report": report,
            "energy_mix": mix_report,
            "storage_discharged_mw": storage_discharged_mw,
            "storage_charged_mw": storage_charged_mw,
            "incentives_this_hour": incentives_this_hour,
            "generation_by_plant_mw": per_plant_mw,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "day": self.day,
            "weather": self.climate_adapter.last_snapshot.to_dict(),
            "grid": self.grid.to_dict(),
            "plants": {k: v.to_dict() for k, v in self.plants.items()},
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "consumers": {k: v.to_dict() for k, v in self.consumers.items()},
            "storage_units": {k: v.to_dict() for k, v in self.storage_units.items()},
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "clean_tracker": self.clean_tracker.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnergySimulationEngine":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version={version!r}; expected {SCHEMA_VERSION}"
            )
        engine = cls(grid=ElectricityGrid.from_dict(data["grid"]))
        engine.day = int(data.get("day", 1))
        if "weather" in data:
            engine.climate_adapter.set_snapshot(WeatherSnapshot.from_dict(data["weather"]))
        engine.plants = {k: PowerPlant.from_dict(v) for k, v in data.get("plants", {}).items()}
        engine.companies = {
            k: EnergyCompany.from_dict(v) for k, v in data.get("companies", {}).items()
        }
        engine.contracts = {
            k: PowerPurchaseContract.from_dict(v) for k, v in data.get("contracts", {}).items()
        }
        engine.consumers = {
            k: ConsumerAccount.from_dict(v) for k, v in data.get("consumers", {}).items()
        }
        engine.storage_units = {
            k: EnergyStorageUnit.from_dict(v) for k, v in data.get("storage_units", {}).items()
        }
        engine.characters = {
            k: Character.from_dict(v) for k, v in data.get("characters", {}).items()
        }
        if "clean_tracker" in data:
            engine.clean_tracker = CleanEnergyTracker.from_dict(data["clean_tracker"])
        return engine

    def export_delta(self, baseline_state: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(baseline_state, self.to_dict())

    @classmethod
    def restore_from_delta(
        cls,
        baseline_state: Dict[str, Any],
        delta_payload: Dict[str, Any],
    ) -> "EnergySimulationEngine":
        merged = apply_delta(baseline_state, delta_payload)
        return cls.from_dict(merged)
