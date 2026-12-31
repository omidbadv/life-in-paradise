"""Creative Civilization Master Mission — Package 02: music_industry."""

from .audio_adapter import (
    AMBIENT_CUES,
    AudioEngineAdapter,
    AudioTrackMetadata,
    SUPPORTED_AUDIO_FORMATS,
)
from .careers import (
    CAREER_ROLES,
    CareerRole,
    assign_career,
    get_career,
    list_careers,
    pay_monthly_salary,
    promote_character,
)
from .daily_music import DailyMusicWorld, NPCMusicProfile
from .demo import run_full_demo
from .education import CLASS_CATALOG, Certificate, Enrollment, MusicClassDef, MusicSchool
from .i18n import announce, format_currency, get_dir, render_cli_banner, t
from .instruments_bands import (
    Band,
    ENSEMBLE_TYPES,
    INSTRUMENT_CATALOG,
    InstrumentBandRegistry,
    InstrumentSpec,
    OwnedInstrument,
)
from .live_performance import (
    LiveConcert,
    LivePerformanceSystem,
    TourOrFestival,
    Venue,
)
from .models import (
    AccessibilityMessage,
    LocalizedText,
    MusicCharacter,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    direction_for_lang,
    q_money,
)
from .state import MusicIndustryState
from .studio_production import (
    CopyrightOwnership,
    FictionalAlbum,
    FictionalTrack,
    ROOM_TYPES,
    RecordLabel,
    RecordingContract,
    StudioBooking,
    StudioProductionSystem,
    StudioRoom,
)

__all__ = [
    "AMBIENT_CUES",
    "AccessibilityMessage",
    "AudioEngineAdapter",
    "AudioTrackMetadata",
    "Band",
    "CAREER_ROLES",
    "CLASS_CATALOG",
    "CareerRole",
    "Certificate",
    "CopyrightOwnership",
    "DailyMusicWorld",
    "ENSEMBLE_TYPES",
    "Enrollment",
    "FictionalAlbum",
    "FictionalTrack",
    "INSTRUMENT_CATALOG",
    "InstrumentBandRegistry",
    "InstrumentSpec",
    "LiveConcert",
    "LivePerformanceSystem",
    "LocalizedText",
    "MusicCharacter",
    "MusicClassDef",
    "MusicIndustryState",
    "MusicSchool",
    "NPCMusicProfile",
    "OwnedInstrument",
    "ROOM_TYPES",
    "RecordLabel",
    "RecordingContract",
    "SCHEMA_VERSION",
    "SUPPORTED_AUDIO_FORMATS",
    "StudioBooking",
    "StudioProductionSystem",
    "StudioRoom",
    "TourOrFestival",
    "Venue",
    "announce",
    "apply_delta",
    "assign_career",
    "compute_delta",
    "direction_for_lang",
    "format_currency",
    "get_career",
    "get_dir",
    "list_careers",
    "pay_monthly_salary",
    "promote_character",
    "q_money",
    "render_cli_banner",
    "run_full_demo",
    "t",
]
