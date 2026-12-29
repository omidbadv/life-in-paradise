"""National Strategic, Tech & Civic Sectors (`national_sectors`) for `life-in-paradise`.

Covers ALL 500 independent provinces (`province_001`..`province_500`) and
ALL 500 separate states (`state_001`..`state_500`) — 1,000 administrative regions total.
"""

from .accessibility import AccessibilityHub, Announcement, format_number_label
from .aerospace import AerospaceFacility, AerospaceSubsystem, SatelliteMission
from .ai_hubs import AIHub, AIHubsSubsystem, AIService
from .charities_ngos import CharityNGO, CharitiesNGOsSubsystem, CrisisCampaign
from .defense import DefenseBase, DefenseBranch, DefenseSubsystem, ReliefDeployment
from .engine import NationalSectorsManager, SCHEMA_VERSION
from .knowledge_companies import KnowledgeCompany, KnowledgeCompaniesSubsystem
from .registry import (
    NationRegistry,
    PROVINCE_COUNT,
    RegionSpec,
    STATE_COUNT,
    TOTAL_REGIONS,
    build_nation_registry,
    wrap_external_registry,
)

__all__ = [
    "SCHEMA_VERSION",
    "PROVINCE_COUNT",
    "STATE_COUNT",
    "TOTAL_REGIONS",
    "NationalSectorsManager",
    "NationRegistry",
    "RegionSpec",
    "build_nation_registry",
    "wrap_external_registry",
    "AccessibilityHub",
    "Announcement",
    "format_number_label",
    "DefenseSubsystem",
    "DefenseBranch",
    "DefenseBase",
    "ReliefDeployment",
    "AerospaceSubsystem",
    "AerospaceFacility",
    "SatelliteMission",
    "AIHubsSubsystem",
    "AIHub",
    "AIService",
    "KnowledgeCompaniesSubsystem",
    "KnowledgeCompany",
    "CharitiesNGOsSubsystem",
    "CharityNGO",
    "CrisisCampaign",
]
