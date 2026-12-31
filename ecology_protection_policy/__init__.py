"""ecology_protection_policy — Package 05 for omidbadv/life-in-paradise.

Strictly fictional / in-world environmental protection, natural resources,
monitoring, nature restoration, green policy, and environmental jobs simulation.
"""

from .adapters import (
    ClimateWaterAdapter,
    EcologyAdapterHub,
    EnergyGridAdapter,
    NaturalBiomesAdapter,
    WasteCircularAdapter,
)
from .common import (
    SCHEMA_VERSION,
    CharacterProfile,
    PolicyEvent,
    apply_delta,
    compute_delta,
    dumps_delta_package,
    loads_delta_package,
    money,
)
from .demo import run_acceptance_demo
from .green_policy import (
    AnnualSustainabilityReport,
    CityGreenProfile,
    GreenPolicyMeasure,
    GreenPolicySystem,
    GreenPolicyType,
)
from .i18n import get_aria_live, get_dir, t, wrap_accessible_line
from .institutions import (
    EnvironmentalInstitution,
    InstitutionRegistry,
    InstitutionType,
    NationalProgram,
    RegionalPerformanceReport,
)
from .jobs import EnvironmentalJobId, EnvironmentalJobRole, JobCatalog
from .laws_enforcement import (
    EIAAssessment,
    EnvironmentalLaw,
    LawDomain,
    LawsEnforcementSystem,
    Permit,
    ViolationReport,
)
from .monitoring import MonitoringSystem, MonitoringZone, PollutionReport, PollutionSource
from .natural_resources import NaturalResourceRegistry, NaturalResourceReserve, ResourceCategory
from .protected_areas import (
    NPCRanger,
    ProtectedArea,
    ProtectedAreaRegistry,
    ProtectedAreaType,
    ProtectedSpeciesRecord,
)
from .restoration import RestorationProject, RestorationRegistry, RestorationType
from .simulation import EcologyProtectionPolicyState

__all__ = [
    "SCHEMA_VERSION",
    "CharacterProfile",
    "PolicyEvent",
    "money",
    "compute_delta",
    "apply_delta",
    "dumps_delta_package",
    "loads_delta_package",
    "get_dir",
    "get_aria_live",
    "t",
    "wrap_accessible_line",
    "EcologyAdapterHub",
    "NaturalBiomesAdapter",
    "ClimateWaterAdapter",
    "EnergyGridAdapter",
    "WasteCircularAdapter",
    "InstitutionType",
    "EnvironmentalInstitution",
    "NationalProgram",
    "RegionalPerformanceReport",
    "InstitutionRegistry",
    "ProtectedAreaType",
    "ProtectedSpeciesRecord",
    "NPCRanger",
    "ProtectedArea",
    "ProtectedAreaRegistry",
    "ResourceCategory",
    "NaturalResourceReserve",
    "NaturalResourceRegistry",
    "LawDomain",
    "EnvironmentalLaw",
    "Permit",
    "EIAAssessment",
    "ViolationReport",
    "LawsEnforcementSystem",
    "PollutionSource",
    "MonitoringZone",
    "PollutionReport",
    "MonitoringSystem",
    "RestorationType",
    "RestorationProject",
    "RestorationRegistry",
    "GreenPolicyType",
    "GreenPolicyMeasure",
    "CityGreenProfile",
    "AnnualSustainabilityReport",
    "GreenPolicySystem",
    "EnvironmentalJobId",
    "EnvironmentalJobRole",
    "JobCatalog",
    "EcologyProtectionPolicyState",
    "run_acceptance_demo",
]
