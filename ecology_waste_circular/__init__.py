"""Planet, Ecology & Sustainable Civilization Master Mission — Package 04.

Waste Management, Recycling & Circular Economy (`ecology_waste_circular`).
Strictly fictional in-world game data with Decimal arithmetic, schema_version=1
delta JSON persistence, bilingual en/fa RTL/LTR support, and NVDA-friendly CLI.
"""

from .core import (
    SCHEMA_VERSION,
    AriaAnnouncement,
    CharacterProfile,
    apply_delta,
    compute_delta,
    get_direction,
    get_locale_meta,
    money,
)
from .waste_types import DEFAULT_WASTE_CATEGORIES, WasteCatalog, WasteCategory
from .collection import WasteAuthority
from .recycling_plants import PLANT_TYPES, RecyclingNetwork, RecyclingPlant
from .circular_economy import CircularEconomyEngine, FeedstockSupplyContract
from .companies import COMPANY_TYPES, WasteMarket, WasteServiceCompany
from .reuse_repair import FACILITY_TYPES, RepairableItem, ReuseRepairNetwork
from .indicators import EnvironmentalIndicatorEngine, EnvironmentalMetrics
from .npc_behavior import CitizenBehaviorSimulator, DistrictBehaviorProfile
from .demo import CitySimulationState, build_solstice_harbor_state, run_acceptance_demo

__all__ = [
    "SCHEMA_VERSION",
    "AriaAnnouncement",
    "CharacterProfile",
    "apply_delta",
    "compute_delta",
    "get_direction",
    "get_locale_meta",
    "money",
    "DEFAULT_WASTE_CATEGORIES",
    "WasteCatalog",
    "WasteCategory",
    "WasteAuthority",
    "PLANT_TYPES",
    "RecyclingNetwork",
    "RecyclingPlant",
    "CircularEconomyEngine",
    "FeedstockSupplyContract",
    "COMPANY_TYPES",
    "WasteMarket",
    "WasteServiceCompany",
    "FACILITY_TYPES",
    "RepairableItem",
    "ReuseRepairNetwork",
    "EnvironmentalIndicatorEngine",
    "EnvironmentalMetrics",
    "CitizenBehaviorSimulator",
    "DistrictBehaviorProfile",
    "CitySimulationState",
    "build_solstice_harbor_state",
    "run_acceptance_demo",
]
