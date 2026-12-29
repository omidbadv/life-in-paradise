"""Accessible, modular creative and artistic life-skills package for Life in Paradise.

Pure-Python implementation (zero external dependencies) with bilingual (`fa`/`en`)
screen-reader support, `aria-live` announcements, deterministic RNG seeding,
and JSON save/load serialization (`schema_version = 1`).
"""

from .accessibility import (
    SCHEMA_VERSION,
    SUPPORTED_LANGUAGES,
    AnnouncementBuffer,
    LiveAnnouncement,
    QualityTier,
    SkillProgress,
    clamp,
    format_aria_live,
    localized,
    score_to_quality_tier,
)
from .acting import (
    ActingGenre,
    ActingRole,
    ActingSystem,
    AgentContract,
    AuditionResult,
    ProductionRecord,
)
from .cooking import (
    CookingMethod,
    CookingSystem,
    Ingredient,
    KitchenTool,
    PreparedDish,
    Recipe,
    RecipeStep,
)
from .design import (
    ArtworkProject,
    ClientCommission,
    DesignDiscipline,
    DesignSystem,
    Exhibition,
)
from .engine import (
    CreativeArtsManager,
    CreativeStats,
    ExternalHooks,
)
from .music import (
    Composition,
    Instrument,
    MusicSystem,
    PerformanceResult,
    PracticeResult,
    NOTE_FREQUENCIES_HZ,
)
from .other_arts import (
    ArtCategory,
    CraftWork,
    DanceChoreography,
    FilmProject,
    LiteraryWork,
    OtherArtsSystem,
)

__version__ = "1.0.0"

__all__ = [
    "SCHEMA_VERSION",
    "SUPPORTED_LANGUAGES",
    "__version__",
    "AnnouncementBuffer",
    "LiveAnnouncement",
    "QualityTier",
    "SkillProgress",
    "clamp",
    "format_aria_live",
    "localized",
    "score_to_quality_tier",
    "CookingMethod",
    "CookingSystem",
    "Ingredient",
    "KitchenTool",
    "PreparedDish",
    "Recipe",
    "RecipeStep",
    "ArtworkProject",
    "ClientCommission",
    "DesignDiscipline",
    "DesignSystem",
    "Exhibition",
    "Instrument",
    "Composition",
    "MusicSystem",
    "PerformanceResult",
    "PracticeResult",
    "NOTE_FREQUENCIES_HZ",
    "ActingGenre",
    "ActingRole",
    "ActingSystem",
    "AgentContract",
    "AuditionResult",
    "ProductionRecord",
    "ArtCategory",
    "CraftWork",
    "DanceChoreography",
    "FilmProject",
    "LiteraryWork",
    "OtherArtsSystem",
    "CreativeArtsManager",
    "CreativeStats",
    "ExternalHooks",
]
