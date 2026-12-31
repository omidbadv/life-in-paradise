"""Section J: Complete 3-Country End-to-End Acceptance Scenario.

3 sovereign countries with different currencies & languages:
1. Solaria (SOL) — English (en), currency SLR, UTC+1
2. Parsia Nova (PRV) — Persian (fa), currency PRR, UTC+3
3. Verdantia (VRD) — English/Verdic (en), currency VRD, UTC-5

Flow executed:
- Establish diplomatic ties & embassies across all 3 countries
- Register trading/multinational companies & FX rates
- Sign international trade agreement lowering tariffs
- Produce & export goods from PRV to SOL, arrive at destination, settle multi-currency payment
- Migrate a sighted multicultural NPC (is_blind=False) from PRV to VRD for work
- Host an international tech expo & cultural competition with ticket sales
- Propagate verified event news into the International Media Network
- Attempt hallucinated news publication and verify it is blocked
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .adapters import (
    CountrySnapshot,
    GlobalPackageAdapters,
    MultinationalCompanyRecord,
    TradeShipmentRecord,
)
from .autonomous_world import AutonomousWorldSimulator
from .cli import GlobalAccessibilityCLI
from .cultural_events import CompetitionResult, CulturalEventsManager, CulturalExchangeProgram, ParticipantStay
from .ecosystem_bridge import CrossSystemGlobalBridge
from .events import INTERNATIONAL_EVENT_TYPES, InternationalEvent, InternationalEventRegistry
from .global_npcs import GlobalNPC, GlobalNPCLifecycleManager
from .media import InternationalMediaNetwork
from .models import AuthoritativeEventLog, BilingualText, HallucinatedNewsError
from .news_engine import GroundedWorldNewsEngine


@dataclass
class AcceptanceScenarioBundle:
    adapters: GlobalPackageAdapters
    event_log: AuthoritativeEventLog
    media_network: InternationalMediaNetwork
    news_engine: GroundedWorldNewsEngine
    event_registry: InternationalEventRegistry
    cultural_manager: CulturalEventsManager
    npc_manager: GlobalNPCLifecycleManager
    bridge: CrossSystemGlobalBridge
    simulator: AutonomousWorldSimulator
    cli: GlobalAccessibilityCLI
    summary: dict[str, Any]


def run_three_country_acceptance_scenario() -> AcceptanceScenarioBundle:
    adapters = GlobalPackageAdapters()
    event_log = AuthoritativeEventLog()
    media_network = InternationalMediaNetwork()
    media_network.bootstrap_default_network()
    news_engine = GroundedWorldNewsEngine(event_log, media_network)
    event_registry = InternationalEventRegistry(event_log)
    cultural_manager = CulturalEventsManager(event_log)
    npc_manager = GlobalNPCLifecycleManager()
    bridge = CrossSystemGlobalBridge(
        adapters=adapters,
        event_log=event_log,
        media_network=media_network,
        news_engine=news_engine,
        event_registry=event_registry,
        cultural_manager=cultural_manager,
        npc_manager=npc_manager,
    )
    simulator = AutonomousWorldSimulator(bridge=bridge)
    cli = GlobalAccessibilityCLI(bridge=bridge, lang="en")

    # 1. Countries with distinct currencies & languages
    countries = [
        CountrySnapshot("SOL", "Solaria", "سولاریا", "Helios", "SOL/Helios", 1, "en", "SLR", 12_500_000, Decimal("420000000000.00")),
        CountrySnapshot("PRV", "Parsia Nova", "پارسیا نووا", "Tehran Nova", "PRV/Tehran_Nova", 3, "fa", "PRR", 18_200_000, Decimal("310000000000.00")),
        CountrySnapshot("VRD", "Verdantia", "وردانتیا", "Port Azure", "VRD/Port_Azure", -5, "en", "VDT", 8_900_000, Decimal("265000000000.00")),
    ]
    for c in countries:
        adapters.world_countries.upsert_country(c)

    # 2. FX rates (Decimal exact)
    adapters.multinationals_finance.set_fx_rate("USD", "SLR", Decimal("1.250000"))
    adapters.multinationals_finance.set_fx_rate("USD", "PRR", Decimal("4.000000"))
    adapters.multinationals_finance.set_fx_rate("USD", "VDT", Decimal("0.800000"))

    # 3. Diplomatic ties & embassies
    adapters.diplomacy.establish_relation("SOL", "PRV", "embassy_open", embassy_open=True)
    adapters.diplomacy.establish_relation("PRV", "VRD", "embassy_open", embassy_open=True)
    adapters.diplomacy.establish_relation("SOL", "VRD", "embassy_open", embassy_open=True)

    # 4. Trading & multinational companies
    c_sol = adapters.multinationals_finance.register_company(
        MultinationalCompanyRecord("CMP-SOL-01", "Helios Imports Ltd.", "SOL", ["SOL", "VRD"], "SLR", Decimal("500000.00"), Decimal("120000.00"), 240)
    )
    c_prv = adapters.multinationals_finance.register_company(
        MultinationalCompanyRecord("CMP-PRV-01", "Atlas Solar Manufacturing", "PRV", ["PRV", "SOL"], "PRR", Decimal("900000.00"), Decimal("300000.00"), 410)
    )
    c_vrd = adapters.multinationals_finance.register_company(
        MultinationalCompanyRecord("CMP-VRD-01", "Azure BioTech Corp", "VRD", ["VRD", "SOL"], "VDT", Decimal("750000.00"), Decimal("200000.00"), 185)
    )

    # 5. Sign international agreement lowering tariff
    agreed_tariff = bridge.apply_diplomacy_to_trade(
        "PRV", "SOL", "AGR-SOL-PRV-2026", "Clean Energy Corridor Pact", tick=1
    )

    # 6. Produce & export goods PRV -> SOL, arrive & settle multi-currency payment
    shipment = TradeShipmentRecord(
        shipment_id="SHP-2026-001",
        exporter_country="PRV",
        importer_country="SOL",
        seller_company_id=c_prv.company_id,
        buyer_company_id=c_sol.company_id,
        commodity="solar_inverters",
        quantity=Decimal("100.00"),
        unit_price_currency="USD",
        total_value=Decimal("50000.00"),
        tariff_rate=agreed_tariff,
    )
    settlement = bridge.execute_trade_fx_settlement(shipment, tick=2)

    # 7. Sighted multicultural NPC migrates from PRV to VRD for work
    npc = GlobalNPC(
        npc_id="NPC-001",
        full_name="Sina Rahimi",
        birth_country="PRV",
        upbringing_country="PRV",
        current_country="PRV",
        current_city="Tehran Nova",
        citizenships=["PRV"],
        learned_languages=["fa", "en"],
        is_blind=False,
    )
    npc.study_abroad("SOL", "Helios Polytechnic", tick=0)
    npc.add_cross_border_business(c_prv.company_id)
    npc_manager.register(npc)
    migration = bridge.execute_work_migration(
        npc_id="NPC-001",
        to_country="VRD",
        to_city="Port Azure",
        employer_company_id=c_vrd.company_id,
        role="Systems Architect",
        tick=3,
    )

    # 8. Schedule all 15 international event types so the world feels alive
    for idx, ev_type in enumerate(INTERNATIONAL_EVENT_TYPES, start=1):
        host = countries[(idx - 1) % len(countries)]
        event = InternationalEvent(
            event_id=f"EVT-{idx:02d}",
            event_type=ev_type,
            title=BilingualText(
                en=f"{ev_type.replace('_', ' ').title()} 2026",
                fa=f"رویداد {ev_type.replace('_', ' ')} ۲۰۲۶",
            ),
            host_country=host.code,
            city=host.capital,
            venue=f"{host.capital} International Hall",
            start_tick=2 + idx,
            end_tick=4 + idx,
            capacity=500,
            cost_usd=Decimal("25000.00") + Decimal(idx * 1000),
            organizer="World Civilization Forum",
        )
        event.add_participant("CMP-SOL-01")
        event.add_participant("CMP-PRV-01")
        bridge.organization_hosts_event(event)

    # 9. Cultural competition with ticket revenue & tourism boost
    cultural_prog = CulturalExchangeProgram(
        program_id="CULT-SCI-01",
        program_type="science_competition",
        title=BilingualText("Tri-Nation Robotics Olympiad", "المپیاد سه‌کشوری رباتیک"),
        host_country="SOL",
        city="Helios",
        participating_countries=["SOL", "PRV", "VRD"],
        tick=4,
        ticket_price_usd=Decimal("45.00"),
    )
    cultural_prog.add_participant_stay(ParticipantStay("NPC-001", "VRD", Decimal("850.00"), Decimal("420.00")))
    cultural_prog.sell_tickets(120)
    cultural_manager.register_program(cultural_prog)
    cultural_manager.record_result(
        CompetitionResult(
            program_id="CULT-SCI-01",
            winner_id="NPC-001",
            winner_country="VRD",
            runner_up_id="CMP-SOL-01",
            runner_up_country="SOL",
            tick=4,
            notes=BilingualText("Tri-nation robotics finals completed cleanly.", "فینال سه‌کشوری رباتیک با موفقیت برگزار شد."),
        )
    )

    # 10. Propagate verified event news & verify anti-hallucination guard blocks fake events
    published_count = bridge.propagate_media_news()
    blocked_ok = False
    try:
        news_engine.publish_from_event_id("FAKE-EVENT-DOES-NOT-EXIST")
    except HallucinatedNewsError:
        blocked_ok = True

    # 11. Run 10 autonomous ticks to verify away-period progression
    away_summary = simulator.run_away_period(ticks=10, mode="full", raw_shock=Decimal("0.010"))

    summary = {
        "countries": len(adapters.world_countries.list_countries()),
        "diplomatic_relations": len(adapters.diplomacy.list_relations()),
        "agreed_tariff": str(agreed_tariff),
        "settlement": settlement,
        "shipment_status": shipment.status,
        "migrated_npc": npc.npc_id,
        "migrated_npc_is_blind": npc.is_blind,
        "migrated_npc_birth_country": npc.birth_country,
        "migrated_npc_current_country": npc.current_country,
        "migration_record_id": migration.record_id,
        "international_event_types_scheduled": len(event_registry.events),
        "ticket_revenue_usd": str(cultural_manager.total_ticket_revenue_usd()),
        "verified_news_published": published_count,
        "total_news_archive": len(media_network.archive),
        "hallucination_blocked": blocked_ok,
        "away_summary": away_summary.to_dict(),
    }
    return AcceptanceScenarioBundle(
        adapters=adapters,
        event_log=event_log,
        media_network=media_network,
        news_engine=news_engine,
        event_registry=event_registry,
        cultural_manager=cultural_manager,
        npc_manager=npc_manager,
        bridge=bridge,
        simulator=simulator,
        cli=cli,
        summary=summary,
    )
