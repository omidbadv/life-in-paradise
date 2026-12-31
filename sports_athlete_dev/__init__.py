"""Global Sports Master Mission — Package 03: ``sports_athlete_dev``.

Athlete Development, Training Academies & Professional Careers for
``omidbadv/life-in-paradise``.

Pure Python standard library, exact ``Decimal`` financial accounting,
``schema_version = 1`` delta JSON persistence, bilingual ``fa``/``en`` support
with ``dir="rtl"/"ltr"`` and ``aria-live`` metadata, sighted-by-default
characters (``is_blind=False``), and strictly fictional/general in-game health mechanics.
"""

from .academies import AcademyType, SportsAcademy, build_default_academies, found_personal_academy
from .adapters import (
    AdapterRegistry,
    DefaultHealthSystemAdapter,
    DefaultSportsInfrastructureAdapter,
    DefaultSportsLeaguesProAdapter,
)
from .athlete_profile import AthleteProfile, CareerEvent, PersonalRecord
from .coaches import Coach, CoachContract, CoachEvaluation, LicenseTier, build_default_staff
from .health_readiness import HealthReadinessState, RESTRICTION_THRESHOLD, REST_NEED_THRESHOLD
from .models import (
    Language,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    format_aria_announcement,
    render_aria_html_span,
    t,
    text_direction,
)
from .pathway import ORDERED_STAGES, PathwayStage, ProgressionPathway
from .pro_career import ClubContract, CommercialDeal, ProCareer
from .skills import AthleticSkillSet, CoreSkillKey, SkillProgress
from .training_cycle import Certificate, LifecycleStage, ProgressLogEntry, TrainingCycleManager, TrainingPlan

__all__ = [
    "SCHEMA_VERSION",
    "Language",
    "text_direction",
    "format_aria_announcement",
    "render_aria_html_span",
    "t",
    "compute_delta",
    "apply_delta",
    "AdapterRegistry",
    "DefaultSportsInfrastructureAdapter",
    "DefaultSportsLeaguesProAdapter",
    "DefaultHealthSystemAdapter",
    "AthleteProfile",
    "PersonalRecord",
    "CareerEvent",
    "CoreSkillKey",
    "SkillProgress",
    "AthleticSkillSet",
    "AcademyType",
    "SportsAcademy",
    "build_default_academies",
    "found_personal_academy",
    "Coach",
    "CoachContract",
    "CoachEvaluation",
    "LicenseTier",
    "build_default_staff",
    "HealthReadinessState",
    "REST_NEED_THRESHOLD",
    "RESTRICTION_THRESHOLD",
    "LifecycleStage",
    "TrainingPlan",
    "ProgressLogEntry",
    "Certificate",
    "TrainingCycleManager",
    "ClubContract",
    "CommercialDeal",
    "ProCareer",
    "PathwayStage",
    "ORDERED_STAGES",
    "ProgressionPathway",
]
