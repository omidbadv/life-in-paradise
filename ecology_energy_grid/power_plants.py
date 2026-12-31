"""Section A: Power Generation Sources — 8 Fictional Power Plant Types.

All costs, efficiencies, lifespans, and emissions indices are strictly fictional in-world game data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import WeatherSnapshot
from .types_and_decimal import (
    clamp_decimal,
    dec_str,
    q_energy,
    q_money,
    q_ratio,
    to_decimal,
)


class PlantType(str, Enum):
    THERMAL = "thermal"
    GAS = "gas"
    HYDROELECTRIC = "hydroelectric"
    SOLAR = "solar"
    WIND = "wind"
    GEOTHERMAL = "geothermal"
    BIOMASS = "biomass"
    ENERGY_STORAGE = "energy_storage"


RENEWABLE_PLANT_TYPES = {
    PlantType.HYDROELECTRIC,
    PlantType.SOLAR,
    PlantType.WIND,
    PlantType.GEOTHERMAL,
    PlantType.BIOMASS,
}


@dataclass(frozen=True)
class PlantSpec:
    """Default fictional technical and Decimal economic blueprint for a plant type."""

    plant_type: PlantType
    display_name_en: str
    display_name_fa: str
    default_efficiency: Decimal         # 0.0 - 1.0
    default_lifespan_years: int
    maintenance_interval_days: int
    capex_per_mw: Decimal               # Fictional game currency per MW
    fixed_maintenance_per_mw_month: Decimal
    fuel_cost_per_mwh: Decimal
    emissions_index_per_mwh: Decimal    # Fictional 0-1000 scale units/MWh
    is_renewable: bool
    dispatchable: bool


PLANT_SPECS: Dict[PlantType, PlantSpec] = {
    PlantType.THERMAL: PlantSpec(
        plant_type=PlantType.THERMAL,
        display_name_en="Thermal Coal-Steam Plant",
        display_name_fa="نیروگاه حرارتی بخار",
        default_efficiency=Decimal("0.3800"),
        default_lifespan_years=35,
        maintenance_interval_days=90,
        capex_per_mw=Decimal("1800000.00"),
        fixed_maintenance_per_mw_month=Decimal("4200.00"),
        fuel_cost_per_mwh=Decimal("46.00"),
        emissions_index_per_mwh=Decimal("820.0000"),
        is_renewable=False,
        dispatchable=True,
    ),
    PlantType.GAS: PlantSpec(
        plant_type=PlantType.GAS,
        display_name_en="Combined-Cycle Gas Turbine",
        display_name_fa="نیروگاه گازی سیکل ترکیبی",
        default_efficiency=Decimal("0.5600"),
        default_lifespan_years=30,
        maintenance_interval_days=120,
        capex_per_mw=Decimal("1100000.00"),
        fixed_maintenance_per_mw_month=Decimal("2600.00"),
        fuel_cost_per_mwh=Decimal("52.50"),
        emissions_index_per_mwh=Decimal("410.0000"),
        is_renewable=False,
        dispatchable=True,
    ),
    PlantType.HYDROELECTRIC: PlantSpec(
        plant_type=PlantType.HYDROELECTRIC,
        display_name_en="Hydroelectric Dam",
        display_name_fa="نیروگاه برق‌آبی",
        default_efficiency=Decimal("0.8800"),
        default_lifespan_years=60,
        maintenance_interval_days=180,
        capex_per_mw=Decimal("2600000.00"),
        fixed_maintenance_per_mw_month=Decimal("2200.00"),
        fuel_cost_per_mwh=Decimal("0.00"),
        emissions_index_per_mwh=Decimal("18.0000"),
        is_renewable=True,
        dispatchable=True,
    ),
    PlantType.SOLAR: PlantSpec(
        plant_type=PlantType.SOLAR,
        display_name_en="Solar PV Farm",
        display_name_fa="نیروگاه خورشیدی فتوولتائیک",
        default_efficiency=Decimal("0.2200"),
        default_lifespan_years=25,
        maintenance_interval_days=150,
        capex_per_mw=Decimal("950000.00"),
        fixed_maintenance_per_mw_month=Decimal("1250.00"),
        fuel_cost_per_mwh=Decimal("0.00"),
        emissions_index_per_mwh=Decimal("12.0000"),
        is_renewable=True,
        dispatchable=False,
    ),
    PlantType.WIND: PlantSpec(
        plant_type=PlantType.WIND,
        display_name_en="Wind Turbine Park",
        display_name_fa="مزرعه توربین بادی",
        default_efficiency=Decimal("0.4500"),
        default_lifespan_years=25,
        maintenance_interval_days=120,
        capex_per_mw=Decimal("1350000.00"),
        fixed_maintenance_per_mw_month=Decimal("2100.00"),
        fuel_cost_per_mwh=Decimal("0.00"),
        emissions_index_per_mwh=Decimal("10.0000"),
        is_renewable=True,
        dispatchable=False,
    ),
    PlantType.GEOTHERMAL: PlantSpec(
        plant_type=PlantType.GEOTHERMAL,
        display_name_en="Geothermal Station",
        display_name_fa="نیروگاه زمین‌گرمایی",
        default_efficiency=Decimal("0.1800"),
        default_lifespan_years=40,
        maintenance_interval_days=150,
        capex_per_mw=Decimal("3200000.00"),
        fixed_maintenance_per_mw_month=Decimal("3100.00"),
        fuel_cost_per_mwh=Decimal("0.00"),
        emissions_index_per_mwh=Decimal("45.0000"),
        is_renewable=True,
        dispatchable=True,
    ),
    PlantType.BIOMASS: PlantSpec(
        plant_type=PlantType.BIOMASS,
        display_name_en="Biomass Cogeneration Plant",
        display_name_fa="نیروگاه زیست‌توده",
        default_efficiency=Decimal("0.3400"),
        default_lifespan_years=28,
        maintenance_interval_days=100,
        capex_per_mw=Decimal("2100000.00"),
        fixed_maintenance_per_mw_month=Decimal("3400.00"),
        fuel_cost_per_mwh=Decimal("29.00"),
        emissions_index_per_mwh=Decimal("140.0000"),
        is_renewable=True,
        dispatchable=True,
    ),
    PlantType.ENERGY_STORAGE: PlantSpec(
        plant_type=PlantType.ENERGY_STORAGE,
        display_name_en="Energy Storage Plant",
        display_name_fa="نیروگاه ذخیره‌سازی انرژی",
        default_efficiency=Decimal("0.9000"),
        default_lifespan_years=15,
        maintenance_interval_days=90,
        capex_per_mw=Decimal("1400000.00"),
        fixed_maintenance_per_mw_month=Decimal("1900.00"),
        fuel_cost_per_mwh=Decimal("0.00"),
        emissions_index_per_mwh=Decimal("8.0000"),
        is_renewable=False,
        dispatchable=True,
    ),
}


@dataclass
class PowerPlant:
    """An individual power plant operating in the smart grid."""

    plant_id: str
    name: str
    plant_type: PlantType
    capacity_mw: Decimal
    efficiency: Decimal
    maintenance_cost_monthly: Decimal
    fuel_cost_per_mwh: Decimal
    lifespan_years: int
    age_years: Decimal = Decimal("0.0")
    maintenance_interval_days: int = 120
    days_since_maintenance: int = 0
    is_online: bool = True
    health_ratio: Decimal = Decimal("1.0000")
    owner_company_id: Optional[str] = None
    manager_id: Optional[str] = None
    node_id: Optional[str] = None
    expansion_history: List[Dict[str, str]] = field(default_factory=list)

    @property
    def spec(self) -> PlantSpec:
        return PLANT_SPECS[self.plant_type]

    @property
    def is_renewable(self) -> bool:
        return self.plant_type in RENEWABLE_PLANT_TYPES

    @property
    def remaining_lifespan_years(self) -> Decimal:
        rem = Decimal(self.lifespan_years) - self.age_years
        return max(Decimal("0.0"), rem)

    @property
    def maintenance_due(self) -> bool:
        return self.days_since_maintenance >= self.maintenance_interval_days

    def effective_output_mw(
        self,
        weather: Optional[WeatherSnapshot] = None,
        throttle_ratio: Decimal = Decimal("1.0"),
    ) -> Decimal:
        """Compute current available MW considering online status, health, weather, and throttling."""
        if not self.is_online:
            return Decimal("0.000")
        weather_mult = Decimal("1.0000")
        if weather is not None:
            if self.plant_type == PlantType.SOLAR:
                weather_mult = weather.solar_factor()
            elif self.plant_type == PlantType.WIND:
                weather_mult = weather.wind_factor()
            elif self.plant_type == PlantType.HYDROELECTRIC:
                weather_mult = weather.hydro_factor()

        throttle = clamp_decimal(to_decimal(throttle_ratio), Decimal("0"), Decimal("1.0"))
        output = self.capacity_mw * self.health_ratio * weather_mult * throttle
        return q_energy(output)

    def operating_cost_for_mwh(self, mwh: Decimal) -> Decimal:
        """Variable fuel/operating Decimal cost for generating given MWh."""
        return q_money(to_decimal(mwh) * self.fuel_cost_per_mwh)

    def expand_capacity(self, additional_mw: Decimal, day: int = 0) -> Decimal:
        """Expand plant nameplate capacity and return Decimal capex cost."""
        add_mw = q_energy(to_decimal(additional_mw))
        if add_mw <= Decimal("0"):
            raise ValueError("additional_mw must be positive")
        capex = q_money(add_mw * self.spec.capex_per_mw * Decimal("0.85"))
        self.capacity_mw = q_energy(self.capacity_mw + add_mw)
        self.maintenance_cost_monthly = q_money(
            self.capacity_mw * self.spec.fixed_maintenance_per_mw_month
        )
        self.expansion_history.append(
            {
                "day": str(day),
                "added_mw": dec_str(add_mw),
                "capex": dec_str(capex),
            }
        )
        return capex

    def perform_maintenance(self) -> Decimal:
        """Perform scheduled maintenance, restoring health ratio and returning Decimal cost."""
        cost = q_money(self.maintenance_cost_monthly * Decimal("0.50"))
        self.days_since_maintenance = 0
        self.health_ratio = Decimal("1.0000")
        if self.remaining_lifespan_years > Decimal("0"):
            self.is_online = True
        return cost

    def advance_days(self, days: int) -> None:
        """Advance equipment age and wear."""
        if days <= 0:
            return
        self.days_since_maintenance += days
        self.age_years = q_ratio(self.age_years + Decimal(days) / Decimal("365"))
        if self.maintenance_due:
            degradation = Decimal("0.0020") * Decimal(
                max(1, self.days_since_maintenance - self.maintenance_interval_days)
            )
            self.health_ratio = q_ratio(
                clamp_decimal(self.health_ratio - degradation, Decimal("0.5000"), Decimal("1.0000"))
            )
        if self.remaining_lifespan_years <= Decimal("0"):
            self.is_online = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plant_id": self.plant_id,
            "name": self.name,
            "plant_type": self.plant_type.value,
            "capacity_mw": dec_str(self.capacity_mw),
            "efficiency": dec_str(self.efficiency),
            "maintenance_cost_monthly": dec_str(self.maintenance_cost_monthly),
            "fuel_cost_per_mwh": dec_str(self.fuel_cost_per_mwh),
            "lifespan_years": self.lifespan_years,
            "age_years": dec_str(self.age_years),
            "maintenance_interval_days": self.maintenance_interval_days,
            "days_since_maintenance": self.days_since_maintenance,
            "is_online": self.is_online,
            "health_ratio": dec_str(self.health_ratio),
            "owner_company_id": self.owner_company_id,
            "manager_id": self.manager_id,
            "node_id": self.node_id,
            "expansion_history": list(self.expansion_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PowerPlant":
        return cls(
            plant_id=str(data["plant_id"]),
            name=str(data["name"]),
            plant_type=PlantType(data["plant_type"]),
            capacity_mw=q_energy(data["capacity_mw"]),
            efficiency=q_ratio(data["efficiency"]),
            maintenance_cost_monthly=q_money(data["maintenance_cost_monthly"]),
            fuel_cost_per_mwh=q_money(data["fuel_cost_per_mwh"]),
            lifespan_years=int(data["lifespan_years"]),
            age_years=q_ratio(data.get("age_years", "0")),
            maintenance_interval_days=int(data.get("maintenance_interval_days", 120)),
            days_since_maintenance=int(data.get("days_since_maintenance", 0)),
            is_online=bool(data.get("is_online", True)),
            health_ratio=q_ratio(data.get("health_ratio", "1.0000")),
            owner_company_id=data.get("owner_company_id"),
            manager_id=data.get("manager_id"),
            node_id=data.get("node_id"),
            expansion_history=list(data.get("expansion_history", [])),
        )


def create_power_plant(
    plant_id: str,
    name: str,
    plant_type: PlantType,
    capacity_mw: Any,
    owner_company_id: Optional[str] = None,
    node_id: Optional[str] = None,
    manager_id: Optional[str] = None,
) -> PowerPlant:
    """Factory creating a PowerPlant pre-filled from its fictional PlantSpec."""
    spec = PLANT_SPECS[plant_type]
    cap = q_energy(capacity_mw)
    if cap <= Decimal("0"):
        raise ValueError("capacity_mw must be positive")
    return PowerPlant(
        plant_id=plant_id,
        name=name,
        plant_type=plant_type,
        capacity_mw=cap,
        efficiency=spec.default_efficiency,
        maintenance_cost_monthly=q_money(cap * spec.fixed_maintenance_per_mw_month),
        fuel_cost_per_mwh=spec.fuel_cost_per_mwh,
        lifespan_years=spec.default_lifespan_years,
        maintenance_interval_days=spec.maintenance_interval_days,
        owner_company_id=owner_company_id,
        node_id=node_id,
        manager_id=manager_id,
    )
