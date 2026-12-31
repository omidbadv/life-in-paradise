"""Section J: Final End-to-End Acceptance Scenario.

Player (sighted: is_blind=False) joins a club, becomes a member, trains,
competes, progresses onto a pro team, signs a Decimal contract, and competes
in a major international event — while NPC teams play independent matches,
league standings update, dynamic sports news publishes strictly verified
headlines, and club revenues (Decimal) compute accurately.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict

from .adapters import UnifiedSportsAdapters, build_default_adapters, seed_integrated_world
from .event_manager import EventManager
from .major_events import seed_all_13_major_events
from .media import SportsMediaNetwork
from .models import (
    AthleteState,
    ClubMembership,
    MatchRecord,
    NewsType,
    SimulationWorld,
    SponsorDeal,
    money,
)
from .news_engine import DynamicSportsNewsEngine
from .npc_ai import AutonomousSportsAI


@dataclass
class AcceptanceResult:
    world: SimulationWorld
    media: SportsMediaNetwork
    news_engine: DynamicSportsNewsEngine
    event_manager: EventManager
    summary: Dict[str, str | int | bool]


def run_final_acceptance_scenario(
    adapters: UnifiedSportsAdapters | None = None,
) -> AcceptanceResult:
    ad = adapters or build_default_adapters()
    world = seed_integrated_world(ad)
    seed_all_13_major_events(world)

    media = SportsMediaNetwork()
    news_engine = DynamicSportsNewsEngine()
    event_mgr = EventManager()
    ai = AutonomousSportsAI(seed=2026)

    # 1. Player joins a club (sighted by default: is_blind=False)
    player_id = "PLY-001"
    home_club = world.clubs["CLB-001"]
    home_team = world.teams[home_club.team_ids[0]]
    player = AthleteState(
        athlete_id=player_id,
        name="Omid Azad",
        sport="football",
        age=22,
        skill=Decimal("64.00"),
        club_id=home_club.club_id,
        team_id=None,
        is_player=True,
        is_blind=False,
    )
    world.athletes[player_id] = player

    # 2. Player becomes a club member
    mem_fee = money("120.00")
    world.memberships["MEM-PLY-001"] = ClubMembership(
        membership_id="MEM-PLY-001",
        athlete_id=player_id,
        club_id=home_club.club_id,
        tier="academy",
        monthly_fee=mem_fee,
        joined_date=world.current_date,
    )
    home_club.membership_revenue = money(home_club.membership_revenue + mem_fee)
    home_club.cash_balance = money(home_club.cash_balance + mem_fee)

    # 3. Player trains across multiple sessions and improves skill
    initial_skill = player.skill
    for _ in range(8):
        ad.athlete_dev.train_athlete(world, player_id, Decimal("1.10"))

    # 4. Player progresses onto the pro team and signs a Decimal contract
    player.team_id = home_team.team_id
    home_team.roster_ids.append(player_id)
    contract = ai.negotiate_contract(
        world,
        player_id,
        home_club.club_id,
        salary=Decimal("42000.00"),
        term_months=36,
        signing_bonus=Decimal("8500.00"),
    )

    # 5. Player competes in a pro league match
    away_team = world.teams["TM-002"]
    player_match = MatchRecord(
        match_id="MCH-PLY-0001",
        league_id="LG-FTB-01",
        event_id="EVT-MCH-PLY-0001",
        sport="football",
        home_team_id=home_team.team_id,
        away_team_id=away_team.team_id,
        home_score=3,
        away_score=1,
        stadium_id=home_club.stadium_id or "STD-001",
        date="2026-06-12",
        attendance=39400,
        ticket_revenue=money(Decimal("39400") * Decimal("32.00")),
        is_player_involved=True,
    )
    ad.leagues_pro.record_match(world, player_match)

    # 6. Register an equipment sale, product launch, sponsor deal, and coach hiring
    ad.business_economy.record_equipment_sale(world, Decimal("18500.00"))
    ad.business_economy.register_sponsor_deal(
        world,
        SponsorDeal(
            deal_id="SPN-PLY-001",
            sponsor_business_id="BIZ-001",
            target_club_id=home_club.club_id,
            amount=Decimal("250000.00"),
            start_date="2026-06-14",
            duration_months=12,
        ),
    )
    world.record_event(
        event_id="EVT-PRD-001",
        event_type=NewsType.PRODUCT_LAUNCH,
        summary="Aurelia Athletic Gear launched AeroStride 2026 match boots",
        payload={"business_id": "BIZ-001", "product": "AeroStride 2026"},
        date="2026-06-14",
    )
    world.record_event(
        event_id="EVT-CCH-001",
        event_type=NewsType.COACH_HIRING,
        summary="Solstice Athletic Club appointed Coach Rowan Vance as head tactician",
        payload={"club_id": "CLB-002", "coach": "Rowan Vance"},
        date="2026-06-15",
    )
    ad.individual_outdoor.record_outdoor_mark(
        world,
        record_id="REC-OUT-001",
        sport="athletics",
        category="400m Sprint",
        athlete_id="ATH-002",
        value=Decimal("44.18"),
        unit="seconds",
    )
    world.record_event(
        event_id="EVT-TBL-001",
        event_type=NewsType.LEAGUE_TABLE_SHIFT,
        summary="Veridian Harbor FC moved to 1st place in Paradise Premier Football League",
        payload={"league_id": "LG-FTB-01", "leader": home_team.team_id},
        date="2026-06-16",
    )

    # 7. NPC autonomous cycles run independently while player is away
    for day in range(17, 25):
        world.current_date = f"2026-06-{day:02d}"
        ai.run_daily_cycle(world, ad, player_present=False)

    # NPC founds a new club & academy
    ai.npc_found_club(world, "Zephyr Bay United", "Coral Haven", "volleyball", "STD-003")

    # 8. Player competes in a major international event (Azure Meridian International Cup)
    intl_ev_id = "MEV-04"
    event_mgr.register_participant(world, intl_ev_id, player_id)
    event_mgr.register_team(world, intl_ev_id, home_team.team_id)
    event_mgr.register_team(world, intl_ev_id, away_team.team_id)
    event_mgr.assign_officials(world, intl_ev_id, ["REF-101", "REF-102"])
    event_mgr.assign_staff(world, intl_ev_id, ["STF-01", "STF-02", "STF-03"])
    event_mgr.sell_tickets(world, intl_ev_id, 41200)
    event_mgr.record_result(
        world,
        intl_ev_id,
        discipline="football_final",
        participant_id=player_id,
        participant_name=player.name,
        team_or_nation=home_club.name,
        rank=1,
        score_display="2-0",
        medal="gold",
    )
    event_mgr.generate_economic_report(
        world,
        intl_ev_id,
        sponsorship_revenue=Decimal("620000.00"),
        broadcast_revenue=Decimal("840000.00"),
        nights=5,
    )
    event_mgr.archive_event(world, intl_ev_id)

    # 9. Produce media coverage and publish strictly verified dynamic news
    media.produce_league_intro(world, "LG-FTB-01")
    media.produce_athlete_interview(world, player_id)
    media.produce_athlete_spotlight(world, player_id)
    media.produce_match_analysis(world, player_match)
    media.create_live_audio_broadcast(world, player_match, minute=90)

    published_count = news_engine.publish_all_pending(world)

    summary: Dict[str, str | int | bool] = {
        "player_name": player.name,
        "player_is_blind": player.is_blind,
        "player_initial_skill": str(initial_skill),
        "player_final_skill": str(player.skill),
        "contract_salary": str(contract.salary),
        "contract_bonus": str(contract.signing_bonus),
        "home_club_total_revenue": str(home_club.total_revenue),
        "home_club_net_profit": str(home_club.net_profit),
        "matches_total": len(world.matches),
        "news_published": published_count,
        "all_news_verified": all(n.verified for n in world.news_items),
        "international_event_net_profit": str(
            world.major_events[intl_ev_id].economic_report.net_profit
            if world.major_events[intl_ev_id].economic_report
            else Decimal("0.00")
        ),
        "media_shows_produced": len(media.shows),
    }

    return AcceptanceResult(
        world=world,
        media=media,
        news_engine=news_engine,
        event_manager=event_mgr,
        summary=summary,
    )
