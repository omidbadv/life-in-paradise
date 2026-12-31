"""Section H — Cross-System Integration Bridge connecting all 12 ecosystem links."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .adapters import CreativeEcosystemAdapters
from .cultural_tourism import CulturalTourismEngine
from .event_economy import EventEconomyEngine
from .events import EventRegistry
from .festival_manager import FestivalManager
from .media_pr import MediaPREngine
from .models import d_to_str, money
from .npc_ai import NPCSimulationEngine


@dataclass(frozen=True, slots=True)
class IntegrationLinkReport:
    """Verification record for one of the 12 cross-system integration links."""

    link_number: int
    link_id: str
    description: str
    active: bool
    metric_value: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "link_number": self.link_number,
            "link_id": self.link_id,
            "description": self.description,
            "active": self.active,
            "metric_value": self.metric_value,
        }


class EcosystemBridge:
    """Verifies and reports all 12 required cross-system creative civilization links."""

    def __init__(
        self,
        adapters: CreativeEcosystemAdapters,
        registry: EventRegistry,
        festivals: FestivalManager,
        economy: EventEconomyEngine,
        npc_engine: NPCSimulationEngine,
        media: MediaPREngine,
        tourism: CulturalTourismEngine,
    ) -> None:
        self.adapters = adapters
        self.registry = registry
        self.festivals = festivals
        self.economy = economy
        self.npc_engine = npc_engine
        self.media = media
        self.tourism = tourism

    def evaluate_all_links(self) -> list[IntegrationLinkReport]:
        """Compute live status and metrics for all 12 cross-system links."""
        all_festivals = self.festivals.all_festivals()
        total_spillover_transit = Decimal("0.00")
        total_festival_rev = Decimal("0.00")
        for fest in all_festivals:
            report = self.economy.evaluate_festival(fest)
            total_spillover_transit += report.spillover.transit
            total_festival_rev += report.total_revenue

        total_creative_bank_flow = money(
            self.adapters.total_base_revenue() + total_festival_rev + self.tourism.total_tourism_revenue()
        )

        links = [
            IntegrationLinkReport(
                1,
                "music_to_education",
                "Music industry linked to conservatory/education programs",
                len(self.adapters.music_industry.studios) > 0 and len(self.adapters.cultural_infrastructure.education_programs) > 0,
                f"{len(self.adapters.cultural_infrastructure.education_programs)} programs",
            ),
            IntegrationLinkReport(
                2,
                "music_to_media",
                "Music industry linked to radio, podcasts & PR previews",
                len(self.adapters.music_industry.radio_channels) > 0 and len(self.media.items) > 0,
                f"{len(self.adapters.music_industry.radio_channels)} radio, {len(self.adapters.music_industry.podcasts)} podcasts",
            ),
            IntegrationLinkReport(
                3,
                "film_to_production_companies",
                "Film sector linked to production companies & cinemas",
                len(self.adapters.film_theatre_media.companies) > 0 and len(self.adapters.film_theatre_media.cinemas) > 0,
                f"{len(self.adapters.film_theatre_media.companies)} companies, {len(self.adapters.film_theatre_media.cinemas)} cinemas",
            ),
            IntegrationLinkReport(
                4,
                "theatre_to_cultural_halls",
                "Theatre companies linked to cultural halls & venues",
                len(self.adapters.cultural_infrastructure.centers) > 0,
                f"{len(self.adapters.cultural_infrastructure.centers)} venues",
            ),
            IntegrationLinkReport(
                5,
                "gamedev_to_tech_firms",
                "Game dev & XR linked to technology partner firms",
                len(self.adapters.game_dev_digital_entertainment.firms) > 0 and len(self.adapters.game_dev_digital_entertainment.tech_partners) > 0,
                f"{len(self.adapters.game_dev_digital_entertainment.tech_partners)} tech partners",
            ),
            IntegrationLinkReport(
                6,
                "art_to_real_estate_galleries",
                "Visual arts linked to gallery real estate spaces",
                len(self.adapters.visual_arts_fashion_creative.gallery_properties) > 0,
                f"{len(self.adapters.visual_arts_fashion_creative.gallery_properties)} gallery spaces",
            ),
            IntegrationLinkReport(
                7,
                "fashion_to_apparel",
                "Fashion sector linked to apparel brands & manufacturing",
                len(self.adapters.visual_arts_fashion_creative.apparel_brands) > 0,
                f"{len(self.adapters.visual_arts_fashion_creative.apparel_brands)} apparel brands",
            ),
            IntegrationLinkReport(
                8,
                "festivals_to_tourism",
                "Festivals linked to cultural tourism routes & packages",
                len(self.tourism.routes) > 0 and len(self.tourism.packages) > 0,
                f"{len(self.tourism.routes)} routes, {len(self.tourism.packages)} packages",
            ),
            IntegrationLinkReport(
                9,
                "events_to_transit",
                "Live events linked to transit spillover & corridors",
                total_spillover_transit > Decimal("0.00") or len(self.tourism.cross_country_links) > 0,
                f"transit_spillover={d_to_str(total_spillover_transit)}",
            ),
            IntegrationLinkReport(
                10,
                "activities_to_economy_banking",
                "All creative activities flow into city economy & banking",
                total_creative_bank_flow > Decimal("0.00"),
                f"total_flow={d_to_str(total_creative_bank_flow)}",
            ),
            IntegrationLinkReport(
                11,
                "artists_to_labor_market",
                "Artists & creative companies generate labor market jobs",
                self.adapters.total_art_jobs() > 0,
                f"{self.adapters.total_art_jobs()} art jobs",
            ),
            IntegrationLinkReport(
                12,
                "npcs_to_autonomous_events",
                "NPCs autonomously select, buy tickets, attend & review events",
                len(self.npc_engine.audiences) > 0 and self.festivals.total_tickets_sold() > 0,
                f"{self.festivals.total_tickets_sold()} tickets sold",
            ),
        ]
        return links

    def all_active(self) -> bool:
        return all(link.active for link in self.evaluate_all_links())
