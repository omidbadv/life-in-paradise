"""Package 03: ecology_energy_grid — Energy Industry, Power Plants & Smart Electricity Network."""

from .adapters import (
    BankingAdapter,
    CityAdapter,
    ClimateWaterAdapter,
    JobsAdapter,
    WeatherSnapshot,
)
from .clean_energy import (
    CleanEnergyTracker,
    FICTIONAL_INCENTIVE_PER_MWH,
    calculate_fictional_incentive,
    evaluate_energy_mix,
    source_cost_comparison,
)
from .companies import (
    CompanyType,
    EnergyCompany,
    PowerPurchaseContract,
    found_player_company,
    update_market_competition,
)
from .consumers import (
    ConsumerAccount,
    ConsumerSector,
    ElectricityBill,
    daily_load_factor,
)
from .engine import EnergySimulationEngine
from .grid import ElectricityGrid, GridBalanceReport, GridNode, TransmissionLine
from .i18n import format_aria_announcement, get_direction, translate
from .jobs import (
    ENERGY_JOB_ROLES,
    EnergyJobRole,
    get_energy_role,
    get_promotion_role,
    list_energy_roles,
)
from .power_plants import (
    PLANT_SPECS,
    PlantSpec,
    PlantType,
    PowerPlant,
    RENEWABLE_PLANT_TYPES,
    create_power_plant,
)
from .storage import (
    EnergyStorageUnit,
    StorageTier,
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
    q_ratio,
    to_decimal,
)

__all__ = [
    "SCHEMA_VERSION",
    "Character",
    "to_decimal",
    "q_money",
    "q_energy",
    "q_ratio",
    "compute_delta",
    "apply_delta",
    "get_direction",
    "translate",
    "format_aria_announcement",
    "WeatherSnapshot",
    "ClimateWaterAdapter",
    "CityAdapter",
    "JobsAdapter",
    "BankingAdapter",
    "PlantType",
    "PlantSpec",
    "PLANT_SPECS",
    "RENEWABLE_PLANT_TYPES",
    "PowerPlant",
    "create_power_plant",
    "GridNode",
    "TransmissionLine",
    "GridBalanceReport",
    "ElectricityGrid",
    "CompanyType",
    "PowerPurchaseContract",
    "EnergyCompany",
    "found_player_company",
    "update_market_competition",
    "ConsumerSector",
    "ElectricityBill",
    "ConsumerAccount",
    "daily_load_factor",
    "StorageTier",
    "EnergyStorageUnit",
    "dispatch_storage_for_peak_shaving",
    "absorb_renewable_surplus",
    "FICTIONAL_INCENTIVE_PER_MWH",
    "source_cost_comparison",
    "calculate_fictional_incentive",
    "evaluate_energy_mix",
    "CleanEnergyTracker",
    "EnergyJobRole",
    "ENERGY_JOB_ROLES",
    "list_energy_roles",
    "get_energy_role",
    "get_promotion_role",
    "EnergySimulationEngine",
]
