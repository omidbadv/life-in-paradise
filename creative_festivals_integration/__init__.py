"""Creative Civilization Master Mission — Package 06: Festivals, Live Events & Final Integration.

Provides interconnected, pure-stdlib, Decimal-accurate simulation logic for:
- A. 15 City Event Types (`events.py`)
- B. Festival Management (`festival_manager.py`)
- C. Event Economics & Spillovers (`event_economy.py`)
- D. Artist & Audience AI (`npc_ai.py`)
- E. Media & PR (`media_pr.py`)
- F. Cultural Tourism (`cultural_tourism.py`)
- G. Voice-Ready Bilingual Accessibility CLI (`cli.py`)
- H. Cross-System Integration Bridge (`ecosystem_bridge.py`)
- I. Persistence & Backward Compatibility (`persistence.py`)
- J. Acceptance Scenario & Benchmarks (`acceptance_scenario.py`, `benchmarks.py`)
- K. Live Extracted Final Metrics Report (`metrics.py`)
"""

from __future__ import annotations

SCHEMA_VERSION = 1

from .adapters import (
    CreativeEcosystemAdapters,
    CulturalInfrastructureAdapter,
    FilmTheatreMediaAdapter,
    GameDevDigitalEntertainmentAdapter,
    MusicIndustryAdapter,
    VisualArtsFashionCreativeAdapter,
)
from .acceptance_scenario import run_acceptance_scenario
from .benchmarks import run_benchmarks
from .cli import AccessibleFestivalCLI, AudioPreferences
from .cultural_tourism import CulturalTourismEngine, TourismPackage, TourismRoute
from .ecosystem_bridge import EcosystemBridge, IntegrationLinkReport
from .event_economy import EventEconomyEngine, FestivalFinancialReport, SpilloverImpact
from .events import CityEvent, EventRegistry, EventType
from .festival_manager import Festival, FestivalManager
from .media_pr import MediaItem, MediaPREngine
from .metrics import CreativeMetricsSnapshot, extract_live_metrics, render_final_metrics_report
from .models import AriaLiveAnnouncement, LocalizedText, money, safe_decimal
from .npc_ai import ArtistNPC, ArtGroup, AudienceNPC, NPCSimulationEngine
from .persistence import (
    PersistenceStore,
    compute_delta,
    apply_delta,
    migrate_v0_to_v1,
)

__all__ = [
    "SCHEMA_VERSION",
    "AccessibleFestivalCLI",
    "AriaLiveAnnouncement",
    "ArtGroup",
    "ArtistNPC",
    "AudienceNPC",
    "AudioPreferences",
    "CityEvent",
    "CreativeEcosystemAdapters",
    "CreativeMetricsSnapshot",
    "CulturalInfrastructureAdapter",
    "CulturalTourismEngine",
    "EcosystemBridge",
    "EventEconomyEngine",
    "EventRegistry",
    "EventType",
    "Festival",
    "FestivalFinancialReport",
    "FestivalManager",
    "FilmTheatreMediaAdapter",
    "GameDevDigitalEntertainmentAdapter",
    "IntegrationLinkReport",
    "LocalizedText",
    "MediaItem",
    "MediaPREngine",
    "MusicIndustryAdapter",
    "NPCSimulationEngine",
    "PersistenceStore",
    "SpilloverImpact",
    "TourismPackage",
    "TourismRoute",
    "VisualArtsFashionCreativeAdapter",
    "apply_delta",
    "compute_delta",
    "extract_live_metrics",
    "migrate_v0_to_v1",
    "money",
    "render_final_metrics_report",
    "run_acceptance_scenario",
    "run_benchmarks",
    "safe_decimal",
]
