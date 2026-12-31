"""Package 02: Universities, Vocational Education & Career Pathways for life-in-paradise."""

from .academics import AcademicManager, CourseEnrollment, Diploma, StudentDossier, ThesisRecord
from .campus_life import CampusEvent, CampusLifeManager, DormRoom, StudentAssociation
from .career_pathways import CareerPathwaysManager, EmploymentRecord, JobPosting, Resume
from .cli import run_cli, run_end_to_end_demo
from .core import (
    SCHEMA_VERSION,
    AccessibilityManager,
    Announcement,
    CharacterProfile,
    I18nText,
    apply_delta,
    compute_delta,
    lang_direction,
    money,
)
from .faculty import REQUIRED_11_STAFF_ROLES, FacultyManager, StaffMember
from .languages import LEARNABLE_LANGUAGES, LanguageEducationManager, LanguageProfile, LanguageTeacher
from .majors import REQUIRED_34_MAJORS, CourseDef, MajorDef, build_default_major_catalog
from .network import (
    UNIVERSITY_TYPES,
    Campus,
    Faculty,
    GovernanceProfile,
    IndustryPartnership,
    University,
    UniversityNetwork,
    build_default_university_network,
)
from .vocational import (
    REQUIRED_15_VOCATIONAL_AREAS,
    VocationalCenter,
    VocationalCourse,
    VocationalEnrollment,
    VocationalManager,
)
from .world import UniversityVocationalSystem

__all__ = [
    "SCHEMA_VERSION",
    "AccessibilityManager",
    "Announcement",
    "CharacterProfile",
    "I18nText",
    "apply_delta",
    "compute_delta",
    "lang_direction",
    "money",
    "UNIVERSITY_TYPES",
    "Campus",
    "Faculty",
    "GovernanceProfile",
    "IndustryPartnership",
    "University",
    "UniversityNetwork",
    "build_default_university_network",
    "REQUIRED_34_MAJORS",
    "CourseDef",
    "MajorDef",
    "build_default_major_catalog",
    "AcademicManager",
    "CourseEnrollment",
    "Diploma",
    "StudentDossier",
    "ThesisRecord",
    "CampusEvent",
    "CampusLifeManager",
    "DormRoom",
    "StudentAssociation",
    "REQUIRED_15_VOCATIONAL_AREAS",
    "VocationalCenter",
    "VocationalCourse",
    "VocationalEnrollment",
    "VocationalManager",
    "LEARNABLE_LANGUAGES",
    "LanguageEducationManager",
    "LanguageProfile",
    "LanguageTeacher",
    "CareerPathwaysManager",
    "EmploymentRecord",
    "JobPosting",
    "Resume",
    "REQUIRED_11_STAFF_ROLES",
    "FacultyManager",
    "StaffMember",
    "UniversityVocationalSystem",
    "run_cli",
    "run_end_to_end_demo",
]
