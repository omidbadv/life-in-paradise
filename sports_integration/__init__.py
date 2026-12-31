"""Package 06: Sports, Public Wellbeing, System Integration & Final Quality."""

from .acceptance_scenario import run_acceptance_scenario, run_benchmark
from .accessibility import UnifiedAccessibilityManager
from .athletes import AthleteContract, AthleteProfile, AthleticsLeagueManager, CoachProfile, SportsClub
from .dashboards import DeveloperDashboards
from .ecosystem_bridge import (
    DefaultEducationLaborBridge,
    DefaultHealthEconomyBridge,
    DefaultResearchTechBridge,
    EcosystemBridge,
    EducationLaborAdapter,
    HealthEconomyAdapter,
    ResearchTechAdapter,
)
from .facilities import ALL_FACILITY_TYPES, MaintenanceTicket, SportsFacility, SportsInfrastructureManager
from .models import CharacterState, SCHEMA_VERSION, direction_for, money, tr
from .npc_roles_ai import DistantCohortSummary, RoleBasedNPCScheduler, RoleNPC
from .persistence import UnifiedPersistenceManager
from .recreation import ACTIVITY_EFFECTS, PublicRecreationManager

__all__ = [
    "SCHEMA_VERSION",
    "ALL_FACILITY_TYPES",
    "ACTIVITY_EFFECTS",
    "CharacterState",
    "money",
    "tr",
    "direction_for",
    "SportsFacility",
    "MaintenanceTicket",
    "SportsInfrastructureManager",
    "CoachProfile",
    "AthleteProfile",
    "AthleteContract",
    "SportsClub",
    "AthleticsLeagueManager",
    "PublicRecreationManager",
    "EducationLaborAdapter",
    "HealthEconomyAdapter",
    "ResearchTechAdapter",
    "DefaultEducationLaborBridge",
    "DefaultHealthEconomyBridge",
    "DefaultResearchTechBridge",
    "EcosystemBridge",
    "RoleNPC",
    "DistantCohortSummary",
    "RoleBasedNPCScheduler",
    "UnifiedAccessibilityManager",
    "UnifiedPersistenceManager",
    "DeveloperDashboards",
    "run_acceptance_scenario",
    "run_benchmark",
]
