"""Accessible bilingual (fa/en) NPC generator and autonomous AI package."""

from .ai import Decision, NPCDecisionEngine, WeatherState
from .dialogue import DialogueEngine, DialogueResponse
from .generator import JOBS_CATALOG, LOCATIONS_CATALOG, NPCGenerator
from .manager import PopulationManager
from .profiles import (
    SCHEMA_VERSION,
    ActivityLogEntry,
    LocationRef,
    Needs,
    NPCProfile,
    RelationshipState,
    ScheduleSlot,
    VALID_ACTIVITIES,
    VALID_MOODS,
    VALID_VEHICLES,
    validate_schema_version,
)

__all__ = [
    "SCHEMA_VERSION",
    "VALID_ACTIVITIES",
    "VALID_MOODS",
    "VALID_VEHICLES",
    "ActivityLogEntry",
    "Decision",
    "DialogueEngine",
    "DialogueResponse",
    "JOBS_CATALOG",
    "LOCATIONS_CATALOG",
    "LocationRef",
    "Needs",
    "NPCDecisionEngine",
    "NPCGenerator",
    "NPCProfile",
    "PopulationManager",
    "RelationshipState",
    "ScheduleSlot",
    "WeatherState",
    "validate_schema_version",
]
