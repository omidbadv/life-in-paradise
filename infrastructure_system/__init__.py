"""Nationwide Utilities & Telecom Infrastructure for all 500 provinces and 500 states."""

from .engine import TARIFFS, InfrastructureSystem
from .i18n import UtilityAlert, localize, make_alert
from .models import (
    SCHEMA_VERSION,
    UTILITY_LABELS,
    UTILITY_UNITS,
    BuildingMeter,
    DistributionLink,
    DistrictState,
    FacilityType,
    IncidentSeverity,
    IncidentTicket,
    MaintenanceCrew,
    ServiceStatus,
    TicketStatus,
    UtilityFacility,
    UtilityType,
)
from .topology import (
    REGION_COUNT_PROVINCES,
    REGION_COUNT_STATES,
    TOTAL_REGIONS,
    build_default_topology,
)

__all__ = [
    "SCHEMA_VERSION",
    "REGION_COUNT_PROVINCES",
    "REGION_COUNT_STATES",
    "TOTAL_REGIONS",
    "InfrastructureSystem",
    "UtilityType",
    "FacilityType",
    "ServiceStatus",
    "IncidentSeverity",
    "TicketStatus",
    "UtilityFacility",
    "DistributionLink",
    "DistrictState",
    "BuildingMeter",
    "IncidentTicket",
    "MaintenanceCrew",
    "UtilityAlert",
    "TARIFFS",
    "UTILITY_UNITS",
    "UTILITY_LABELS",
    "build_default_topology",
    "localize",
    "make_alert",
]
