"""Global Civilization Master Mission — Package 04: global_travel_immigration.

Strictly fictional in-world simulation of international travel, fictional
travel regulations, immigration/residency, autonomous NPC migration,
destination life, international education, and international careers.
"""

from .models import (
    CitizenProfile,
    FICTIONAL_DISCLAIMER_EN,
    FICTIONAL_DISCLAIMER_FA,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    to_decimal,
)
from .adapters import (
    BilateralAgreement,
    DiplomacyAdapter,
    FictionalCity,
    FictionalCountry,
    WorldCountriesAdapter,
)
from .i18n import make_aria_announcement, render_html_aria_snippet, t, text_direction
from .travel import AccommodationBooking, EntryExitStamp, Itinerary, TravelMemory, TravelSystem, TravelTicket
from .permits import PermitApplication, PermitRegulation, PermitSystem
from .immigration import ImmigrationSystem, ResidencyDossier
from .npc_migration import AutonomousNPC, MigrationImpact, NPCMigrationSystem
from .expat_life import ExpatLifeProfile, ExpatLifeSystem
from .intl_education import AcademicEnrollment, IntlEducationSystem, ScholarshipOffer
from .careers import CAREER_ROLES, CareerAssignment, InternationalCareerSystem
from .simulation import GlobalTravelImmigrationSystem

__all__ = [
    "SCHEMA_VERSION",
    "FICTIONAL_DISCLAIMER_EN",
    "FICTIONAL_DISCLAIMER_FA",
    "CitizenProfile",
    "to_decimal",
    "compute_delta",
    "apply_delta",
    "FictionalCity",
    "FictionalCountry",
    "BilateralAgreement",
    "WorldCountriesAdapter",
    "DiplomacyAdapter",
    "t",
    "text_direction",
    "make_aria_announcement",
    "render_html_aria_snippet",
    "TravelTicket",
    "AccommodationBooking",
    "Itinerary",
    "EntryExitStamp",
    "TravelMemory",
    "TravelSystem",
    "PermitRegulation",
    "PermitApplication",
    "PermitSystem",
    "ResidencyDossier",
    "ImmigrationSystem",
    "AutonomousNPC",
    "MigrationImpact",
    "NPCMigrationSystem",
    "ExpatLifeProfile",
    "ExpatLifeSystem",
    "ScholarshipOffer",
    "AcademicEnrollment",
    "IntlEducationSystem",
    "CAREER_ROLES",
    "CareerAssignment",
    "InternationalCareerSystem",
    "GlobalTravelImmigrationSystem",
]
