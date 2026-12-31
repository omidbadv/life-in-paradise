"""Section F: Cross-System Global Bridge.

Interconnects:
countries -> cities -> transit -> international travel -> immigration ->
labor market -> MNCs -> global trade -> FX -> banking,
plus diplomacy -> trade, organizations -> events, media -> world news,
global economy -> domestic prices, population growth -> city services,
and culture -> NPC behavior.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .adapters import GlobalPackageAdapters, TradeShipmentRecord, TravelMigrationRecord
from .cultural_events import CulturalEventsManager
from .events import InternationalEvent, InternationalEventRegistry
from .global_npcs import GlobalNPCLifecycleManager
from .media import InternationalMediaNetwork
from .models import AuthoritativeEventLog, BilingualText, VerifiedSimulationEvent, money, utc_now_iso
from .news_engine import GroundedWorldNewsEngine


@dataclass
class BridgeLinkMetrics:
    diplomacy_to_trade_links: int = 0
    organizations_to_events_links: int = 0
    media_to_news_links: int = 0
    economy_to_price_adjustments: int = 0
    population_to_service_adjustments: int = 0
    culture_to_npc_behaviors: int = 0
    travel_to_labor_links: int = 0
    trade_to_fx_settlements: int = 0
    city_service_capacity_index: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "diplomacy_to_trade_links": self.diplomacy_to_trade_links,
            "organizations_to_events_links": self.organizations_to_events_links,
            "media_to_news_links": self.media_to_news_links,
            "economy_to_price_adjustments": self.economy_to_price_adjustments,
            "population_to_service_adjustments": self.population_to_service_adjustments,
            "culture_to_npc_behaviors": self.culture_to_npc_behaviors,
            "travel_to_labor_links": self.travel_to_labor_links,
            "trade_to_fx_settlements": self.trade_to_fx_settlements,
            "city_service_capacity_index": dict(self.city_service_capacity_index),
        }


class CrossSystemGlobalBridge:
    """Orchestrates deterministic cross-system cascades across Packages 01-06."""

    def __init__(
        self,
        adapters: GlobalPackageAdapters,
        event_log: AuthoritativeEventLog,
        media_network: InternationalMediaNetwork,
        news_engine: GroundedWorldNewsEngine,
        event_registry: InternationalEventRegistry,
        cultural_manager: CulturalEventsManager,
        npc_manager: GlobalNPCLifecycleManager,
    ) -> None:
        self.adapters = adapters
        self.event_log = event_log
        self.media_network = media_network
        self.news_engine = news_engine
        self.event_registry = event_registry
        self.cultural_manager = cultural_manager
        self.npc_manager = npc_manager
        self.link_metrics = BridgeLinkMetrics()

    def apply_diplomacy_to_trade(self, country_a: str, country_b: str, agreement_id: str, title: str, tick: int) -> Decimal:
        """Signing a diplomatic trade agreement reduces effective tariff rate and logs a verified event."""
        rel = self.adapters.diplomacy.sign_agreement(country_a, country_b, agreement_id, title)
        discount = Decimal("0.03") if rel.embassy_open else Decimal("0.01")
        new_tariff = max(Decimal("0.00"), money(Decimal("0.05") - discount))
        self.link_metrics.diplomacy_to_trade_links += 1
        self.event_log.record(
            VerifiedSimulationEvent(
                event_id=f"DIP-TRD-{agreement_id}",
                event_type="trade_deal",
                tick=tick,
                timestamp=utc_now_iso(),
                country_code=country_a.upper(),
                city=self._capital_of(country_a),
                actor_ids=[country_a.upper(), country_b.upper()],
                metrics={"agreement_id": agreement_id, "tariff_rate": str(new_tariff)},
                summary=BilingualText(
                    en=f"Agreement '{title}' ({agreement_id}) lowered tariff to {new_tariff} between {country_a} and {country_b}.",
                    fa=f"توافق‌نامه «{title}» ({agreement_id}) تعرفه بین {country_a} و {country_b} را به {new_tariff} کاهش داد.",
                ),
                source_package="global_diplomacy->global_trade_customs",
            )
        )
        return new_tariff

    def execute_trade_fx_settlement(self, shipment: TradeShipmentRecord, tick: int) -> dict[str, str]:
        """Link trade -> destination arrival -> FX conversion -> banking settlement -> verified event."""
        self.adapters.trade_customs.create_shipment(shipment)
        self.adapters.trade_customs.mark_arrived(shipment.shipment_id)
        settlement = self.adapters.multinationals_finance.settle_payment(
            payer_company_id=shipment.buyer_company_id,
            payee_company_id=shipment.seller_company_id,
            amount=shipment.total_value,
            currency=shipment.unit_price_currency,
        )
        self.adapters.trade_customs.mark_settled(shipment.shipment_id)
        self.link_metrics.trade_to_fx_settlements += 1
        self.event_log.record(
            VerifiedSimulationEvent(
                event_id=f"TRD-SET-{shipment.shipment_id}",
                event_type="commodity_price_change",
                tick=tick,
                timestamp=utc_now_iso(),
                country_code=shipment.importer_country,
                city=self._capital_of(shipment.importer_country),
                actor_ids=[shipment.seller_company_id, shipment.buyer_company_id],
                metrics={
                    "commodity": shipment.commodity,
                    "invoice_amount": settlement["invoice_amount"],
                    "invoice_currency": settlement["invoice_currency"],
                    "debited_amount": settlement["debited_amount"],
                    "credited_amount": settlement["credited_amount"],
                },
                summary=BilingualText(
                    en=f"Shipment {shipment.shipment_id} ({shipment.commodity}) arrived in {shipment.importer_country} and settled via FX.",
                    fa=f"محموله {shipment.shipment_id} ({shipment.commodity}) به {shipment.importer_country} رسید و از طریق ارز تسویه شد.",
                ),
                source_package="global_trade_customs->global_multinationals_finance",
            )
        )
        return settlement

    def execute_work_migration(
        self,
        *,
        npc_id: str,
        to_country: str,
        to_city: str,
        employer_company_id: str,
        role: str,
        tick: int,
    ) -> TravelMigrationRecord:
        """Link international travel -> immigration -> labor market -> NPC identity preservation."""
        npc = self.npc_manager.get(npc_id)
        if npc is None:
            raise KeyError(f"NPC not found: {npc_id}")
        origin = npc.current_country
        target_country = self.adapters.world_countries.get_country(to_country)
        new_lang = target_country.language if target_country else None
        npc.migrate_for_work(
            to_country=to_country,
            to_city=to_city,
            employer_company_id=employer_company_id,
            role=role,
            tick=tick,
            new_language=new_lang,
        )
        company = self.adapters.multinationals_finance.get_company(employer_company_id)
        if company is not None:
            company.employees += 1
        rec = TravelMigrationRecord(
            record_id=f"MIG-{npc_id}-{tick}",
            npc_id=npc_id,
            from_country=origin,
            to_country=to_country.upper(),
            record_type="work_migration",
            visa_status="work_permit_approved",
            tick=tick,
        )
        self.adapters.travel_immigration.record_movement(rec)
        self.link_metrics.travel_to_labor_links += 1
        self.event_log.record(
            VerifiedSimulationEvent(
                event_id=f"MIG-EVT-{npc_id}-{tick}",
                event_type="migration_wave",
                tick=tick,
                timestamp=utc_now_iso(),
                country_code=to_country.upper(),
                city=to_city,
                actor_ids=[npc_id, employer_company_id],
                metrics={"from": origin, "to": to_country.upper(), "role": role},
                summary=BilingualText(
                    en=f"{npc.full_name} relocated from {origin} to {to_city}, {to_country.upper()} as {role}.",
                    fa=f"{npc.full_name} برای شغل {role} از {origin} به {to_city} ({to_country.upper()}) مهاجرت کرد.",
                ),
                source_package="global_travel_immigration->labor_market",
            )
        )
        return rec

    def organization_hosts_event(self, event: InternationalEvent) -> InternationalEvent:
        """Link international organizations -> scheduled global events -> news pipeline."""
        self.event_registry.schedule_event(event, record_to_log=True)
        self.link_metrics.organizations_to_events_links += 1
        return event

    def propagate_media_news(self, *, outlet_id: str | None = None) -> int:
        """Link media network -> grounded news engine."""
        articles = self.news_engine.process_new_events(outlet_id=outlet_id)
        self.link_metrics.media_to_news_links += len(articles)
        return len(articles)

    def propagate_economy_to_domestic_prices(self, global_growth_rate: Decimal) -> None:
        """Link global economy shift -> bounded domestic price index adjustment."""
        bounded = max(Decimal("-0.05"), min(Decimal("0.05"), global_growth_rate))
        for country in self.adapters.world_countries.list_countries():
            factor = Decimal("1.00") + (bounded * Decimal("0.35"))
            country.price_index = max(Decimal("50.00"), min(Decimal("300.00"), money(country.price_index * factor)))
            self.link_metrics.economy_to_price_adjustments += 1

    def propagate_population_to_city_services(self) -> None:
        """Link population growth -> city service capacity index."""
        for country in self.adapters.world_countries.list_countries():
            key = f"{country.code}:{country.capital}"
            base_capacity = Decimal(country.population) / Decimal("10000")
            # Smoothly bounded service ratio
            ratio = max(Decimal("0.60"), min(Decimal("1.50"), money(Decimal("1.00") + (Decimal("0.05") if base_capacity > 100 else Decimal("0.00")))))
            self.link_metrics.city_service_capacity_index[key] = str(ratio)
            self.link_metrics.population_to_service_adjustments += 1

    def propagate_culture_to_npc_behavior(self) -> None:
        """Link cultural openness & events -> NPC cross-border social openness."""
        active_boost = Decimal(len(self.cultural_manager.programs)) * Decimal("0.01")
        for country in self.adapters.world_countries.list_countries():
            country.cultural_openness = min(Decimal("1.00"), money(country.cultural_openness + active_boost))
        for npc in self.npc_manager.npcs.values():
            if len(npc.learned_languages) >= 2:
                self.link_metrics.culture_to_npc_behaviors += 1

    def _capital_of(self, country_code: str) -> str:
        c = self.adapters.world_countries.get_country(country_code)
        return c.capital if c else "Capital"
