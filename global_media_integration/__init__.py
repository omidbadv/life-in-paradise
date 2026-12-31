"""Global Civilization Master Mission — Package 06: global_media_integration."""

from .acceptance_scenario import AcceptanceScenarioBundle, run_three_country_acceptance_scenario
from .adapters import (
    CountrySnapshot,
    DiplomaticRelationRecord,
    GlobalPackageAdapters,
    InMemoryDiplomacyAdapter,
    InMemoryMultinationalsFinanceAdapter,
    InMemoryTradeCustomsAdapter,
    InMemoryTravelImmigrationAdapter,
    InMemoryWorldCountriesAdapter,
    MultinationalCompanyRecord,
    TradeShipmentRecord,
    TravelMigrationRecord,
)
from .autonomous_world import AutonomousWorldSimulator, AwayPeriodSummary
from .benchmarks import run_benchmark_suite
from .cli import GlobalAccessibilityCLI
from .cultural_events import CompetitionResult, CulturalEventsManager, CulturalExchangeProgram, ParticipantStay
from .ecosystem_bridge import CrossSystemGlobalBridge
from .events import INTERNATIONAL_EVENT_TYPES, InternationalEvent, InternationalEventRegistry
from .global_npcs import GlobalNPC, GlobalNPCLifecycleManager
from .media import FictionalInterview, InternationalMediaNetwork, MediaOutlet, MediaProgram, NewsArticle
from .metrics import collect_live_metrics, render_metrics_report_markdown
from .models import (
    AriaAnnouncement,
    AuthoritativeEventLog,
    BilingualText,
    HallucinatedNewsError,
    PersistenceError,
    SecurityViolationError,
    ValidationError,
    VerifiedSimulationEvent,
)
from .news_engine import GroundedWorldNewsEngine
from .persistence import (
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    export_world_state,
    load_json_with_recovery,
    migrate_v0_to_v1,
    restore_world_state,
    save_json_with_backup,
)

__all__ = [
    "SCHEMA_VERSION",
    "AcceptanceScenarioBundle",
    "AriaAnnouncement",
    "AuthoritativeEventLog",
    "AutonomousWorldSimulator",
    "AwayPeriodSummary",
    "BilingualText",
    "CompetitionResult",
    "CountrySnapshot",
    "CrossSystemGlobalBridge",
    "CulturalEventsManager",
    "CulturalExchangeProgram",
    "DiplomaticRelationRecord",
    "FictionalInterview",
    "GlobalAccessibilityCLI",
    "GlobalNPC",
    "GlobalNPCLifecycleManager",
    "GlobalPackageAdapters",
    "GroundedWorldNewsEngine",
    "HallucinatedNewsError",
    "INTERNATIONAL_EVENT_TYPES",
    "InMemoryDiplomacyAdapter",
    "InMemoryMultinationalsFinanceAdapter",
    "InMemoryTradeCustomsAdapter",
    "InMemoryTravelImmigrationAdapter",
    "InMemoryWorldCountriesAdapter",
    "InternationalEvent",
    "InternationalEventRegistry",
    "InternationalMediaNetwork",
    "MediaOutlet",
    "MediaProgram",
    "MultinationalCompanyRecord",
    "NewsArticle",
    "ParticipantStay",
    "PersistenceError",
    "SecurityViolationError",
    "TradeShipmentRecord",
    "TravelMigrationRecord",
    "ValidationError",
    "VerifiedSimulationEvent",
    "apply_delta",
    "collect_live_metrics",
    "compute_delta",
    "export_world_state",
    "load_json_with_recovery",
    "migrate_v0_to_v1",
    "render_metrics_report_markdown",
    "restore_world_state",
    "run_benchmark_suite",
    "run_three_country_acceptance_scenario",
    "save_json_with_backup",
]
