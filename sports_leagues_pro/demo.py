"""Section H: Full-Season Acceptance Demo for sports_leagues_pro.

Builds a strictly fictional Paradise Premier Football League, Challenge Division,
and Domestic Cup with clubs, players, coaches, active contracts, referees, and
fan ecosystem, then simulates a complete deterministic season end-to-end.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Tuple

from .clubs import Club, StaffMember
from .core import (
    SCHEMA_VERSION,
    DefaultStadiumVenueAdapter,
    IntegrationQAEventHook,
    apply_delta,
    compute_delta,
    decimal_to_str,
    to_decimal,
)
from .fans import FanEcosystem
from .leagues import Competition, apply_promotion_relegation
from .match_engine import MatchEngine
from .officiating import OrganizingBoard, Referee, ResultProtest
from .players import Player, PlayerContract, TransferBid, TransferMarket


def _build_fictional_club(
    club_id: str,
    name: str,
    name_fa: str,
    city: str,
    stadium_id: str,
    base_skill: int,
    budget: str,
    reputation: float,
    fan_base: int,
    coach_name: str,
    ceo_name: str,
    sd_name: str,
) -> Club:
    club = Club(
        club_id=club_id,
        name=name,
        name_fa=name_fa,
        sport_id="football",
        host_city=city,
        stadium_id=stadium_id,
        ceo=StaffMember(staff_id=f"ceo_{club_id}", name=ceo_name, role="ceo", skill=base_skill + 2, annual_salary=Decimal("180000.00")),
        sporting_director=StaffMember(staff_id=f"sd_{club_id}", name=sd_name, role="sporting_director", skill=base_skill + 1, annual_salary=Decimal("140000.00")),
        head_coach=StaffMember(staff_id=f"hc_{club_id}", name=coach_name, role="head_coach", skill=base_skill + 3, annual_salary=Decimal("220000.00")),
        assistant_coaches=[
            StaffMember(staff_id=f"ac_{club_id}_1", name=f"Assistant {club_id.upper()} One", role="assistant_coach", skill=base_skill - 2, annual_salary=Decimal("75000.00"))
        ],
        technical_staff=[
            StaffMember(staff_id=f"ts_{club_id}_1", name=f"Analyst {club_id.upper()}", role="technical_staff", skill=base_skill, annual_salary=Decimal("60000.00"))
        ],
        budget=to_decimal(budget),
        fan_base_size=fan_base,
        reputation=reputation,
    )
    positions = ["GK", "DF", "DF", "DF", "DF", "MF", "MF", "MF", "MF", "FW", "FW", "FW", "MF", "DF", "GK", "FW", "MF", "DF"]
    for idx, pos in enumerate(positions, start=1):
        p_skill = max(45, min(92, base_skill + ((idx % 5) - 2) * 3))
        p_age = 19 + (idx * 2) % 16
        player = Player(
            player_id=f"p_{club_id}_{idx:02d}",
            name=f"{name.split()[0]} Athlete {idx}",
            sport_id="football",
            position=pos,
            specialty="playmaker" if pos == "MF" else ("finisher" if pos == "FW" else "defender"),
            skill=p_skill,
            fitness=92 - (idx % 6) * 2,
            sports_age=p_age,
            potential=min(95, p_skill + 8),
            is_blind=False,
            contract=PlayerContract(
                club_id=club_id,
                annual_salary=to_decimal(p_skill * 1100),
                years_remaining=2 + (idx % 3),
                release_clause=to_decimal(p_skill * 15000),
            ),
        )
        club.add_player(player)
    return club


def build_acceptance_world() -> Tuple[
    Dict[str, Club],
    Competition,
    Competition,
    DefaultStadiumVenueAdapter,
    OrganizingBoard,
    FanEcosystem,
    IntegrationQAEventHook,
]:
    """Create a strictly fictional multi-tier league world for acceptance testing."""
    venues = DefaultStadiumVenueAdapter()
    pro_specs = [
        ("solaris", "Solaris Athletic", "اتلتیک سولاریس", "Solara City", "st_solaris", 82, "8500000.00", 88.0, 95000, "Kaveh Naderi", "Mina Parsa", "Darius Zandi"),
        ("meridian", "Meridian Rovers", "روورز مریدیان", "Port Meridian", "st_meridian", 78, "7200000.00", 82.0, 78000, "Soren Bakhtiari", "Leila Razi", "Farhad Jafari"),
        ("aurora", "Aurora United", "یونایتد آرورا", "North Aurora", "st_aurora", 75, "6400000.00", 76.0, 64000, "Ramin Tavakoli", "Nadia Kiani", "Omid Shahrzad"),
        ("cobalt", "Cobalt FC", "اف‌سی کبالت", "Cobalt Bay", "st_cobalt", 72, "5600000.00", 71.0, 52000, "Behnam Kazemi", "Tara Sadeghi", "Vahid Moradi"),
        ("cedar", "Cedar Town", "سدار تاون", "Cedar Heights", "st_cedar", 67, "4800000.00", 63.0, 41000, "Nima Hafezi", "Shirin Bahrami", "Peyman Rahimi"),
        ("amber", "Amber Harbor", "امبر هاربر", "Amber Coast", "st_amber", 63, "4100000.00", 58.0, 33000, "Armin Sohrabi", "Dina Maleki", "Ehsan Farahani"),
    ]
    div2_specs = [
        ("veridian", "Veridian City", "وریدیان سیتی", "Veridia", "st_veridian", 68, "3200000.00", 59.0, 29000, "Sina Ghasemi", "Roya Kamali", "Hamed Mirzaei"),
        ("quartz", "Quartz Sporting", "اسپورتینگ کوارتز", "Quartz Valley", "st_quartz", 65, "2900000.00", 55.0, 24000, "Taha Nikpour", "Setareh Alavi", "Kian Rostami"),
        ("obsidian", "Obsidian Wanderers", "واندررز ابسیدین", "Obsidian Ridge", "st_obsidian", 61, "2500000.00", 50.0, 19000, "Babak Salehi", "Faranak Nouri", "Reza Karimi"),
        ("harbor", "Harbor Crest", "هاربر کرست", "Old Harbor", "st_harbor", 58, "2200000.00", 46.0, 16000, "Milad Yousefi", "Yalda Farhadi", "Saeed Davoudi"),
    ]

    clubs: Dict[str, Club] = {}
    pro_league = Competition(
        competition_id="paradise_pro_1",
        name="Paradise Premier Football League",
        name_fa="لیگ برتر فوتبال پارادایس",
        sport_id="football",
        competition_type="pro_league",
        season_id="2026-27",
        tier=1,
        promotion_spots=0,
        relegation_spots=1,
    )
    div2_league = Competition(
        competition_id="paradise_div_2",
        name="Paradise Challenge Division",
        name_fa="لیگ دسته اول پارادایس",
        sport_id="football",
        competition_type="second_division",
        season_id="2026-27",
        tier=2,
        promotion_spots=1,
        relegation_spots=0,
    )

    for spec in pro_specs:
        c = _build_fictional_club(*spec)
        clubs[c.club_id] = c
        venues.register_venue(c.stadium_id, f"{c.name} Arena", c.host_city, capacity=38000 if c.reputation >= 80 else 26000)
        pro_league.add_club(c)

    for spec in div2_specs:
        c = _build_fictional_club(*spec)
        clubs[c.club_id] = c
        venues.register_venue(c.stadium_id, f"{c.name} Park", c.host_city, capacity=16000)
        div2_league.add_club(c)

    board = OrganizingBoard(board_name="Paradise Sporting Confederation")
    board.register_referee(Referee(referee_id="ref_01", name="Dariush Mohammadi", sport_id="football", skill=86, experience_years=12))
    board.register_referee(Referee(referee_id="ref_02", name="Narges Ebrahimi", sport_id="football", skill=82, experience_years=9))
    board.register_referee(Referee(referee_id="ref_03", name="Hamidreza Azimi", sport_id="football", skill=78, experience_years=7))

    fans = FanEcosystem()
    fans.set_rivalry("solaris", "meridian", 88.0)
    fans.set_rivalry("aurora", "cobalt", 72.0)
    for c in clubs.values():
        fans.register_members(c, int(c.fan_base_size * 0.08), Decimal("40.00"))

    qa_hook = IntegrationQAEventHook()
    return clubs, pro_league, div2_league, venues, board, fans, qa_hook


def run_acceptance_season(seed: int = 2026, locale: str = "en") -> Dict[str, object]:
    """Simulate a full season deterministically and verify archive, promotion/relegation, and delta JSON."""
    clubs, pro_league, div2_league, venues, board, fans, qa_hook = build_acceptance_world()
    engine = MatchEngine()

    pro_league.generate_round_robin_schedule(double_round=True, base_seed=seed)
    div2_league.generate_round_robin_schedule(double_round=True, base_seed=seed + 500)

    baseline_state = {
        "schema_version": SCHEMA_VERSION,
        "pro_league": pro_league.to_dict(),
        "div2_league": div2_league.to_dict(),
    }

    pro_results = pro_league.simulate_season(
        clubs_by_id=clubs,
        match_engine=engine,
        organizing_board=board,
        fan_ecosystem=fans,
        venue_adapter=venues,
        qa_hook=qa_hook,
        locale=locale,
    )
    div2_results = div2_league.simulate_season(
        clubs_by_id=clubs,
        match_engine=engine,
        organizing_board=board,
        fan_ecosystem=fans,
        venue_adapter=venues,
        qa_hook=qa_hook,
        locale=locale,
    )

    # Promote top club from Div 2, relegate bottom club from Pro League
    promoted, relegated = apply_promotion_relegation(pro_league, div2_league, clubs, spots=1)
    pro_archive = pro_league.archive_season(promoted_club_ids=promoted, relegated_club_ids=relegated)
    div2_archive = div2_league.archive_season(promoted_club_ids=promoted, relegated_club_ids=relegated)

    # Sample protest & adjudication
    if pro_results:
        sample_match = pro_results[0]
        protest = ResultProtest(
            protest_id="prot_001",
            match_id=sample_match.match_id,
            filing_club_id=sample_match.away_club_id,
            reason="Disputed caution timing in second half.",
            evidence_strength=62,
        )
        board.file_protest(protest)
        board.adjudicate_protest("prot_001")

    # Sample transfer market auction
    tm = TransferMarket()
    target_player = clubs["cobalt"].active_players()[0]
    tm.submit_bid(
        TransferBid(
            bid_id="bid_1",
            player_id=target_player.player_id,
            buying_club_id="solaris",
            selling_club_id="cobalt",
            fee=target_player.estimate_market_value() + Decimal("150000.00"),
            offered_salary=Decimal("125000.00"),
            contract_years=3,
        )
    )
    tm.submit_bid(
        TransferBid(
            bid_id="bid_2",
            player_id=target_player.player_id,
            buying_club_id="meridian",
            selling_club_id="cobalt",
            fee=target_player.estimate_market_value() + Decimal("50000.00"),
            offered_salary=Decimal("115000.00"),
            contract_years=3,
        )
    )
    winning_bid = tm.resolve_player_auction(target_player, clubs)

    # Delta JSON round-trip verification
    updated_state = {
        "schema_version": SCHEMA_VERSION,
        "pro_league": pro_league.to_dict(),
        "div2_league": div2_league.to_dict(),
    }
    delta = compute_delta(baseline_state, updated_state)
    reconstructed = apply_delta(baseline_state, delta)
    delta_ok = reconstructed == updated_state

    return {
        "schema_version": SCHEMA_VERSION,
        "pro_matches_played": len(pro_results),
        "div2_matches_played": len(div2_results),
        "pro_champion_id": pro_archive.champion_club_id,
        "pro_standings": [r.to_dict() for r in pro_league.get_standings_table()],
        "div2_standings": [r.to_dict() for r in div2_league.get_standings_table()],
        "promoted": promoted,
        "relegated": relegated,
        "archive_count": len(pro_league.archive) + len(div2_league.archive),
        "qa_events_recorded": len(qa_hook.recorded_events),
        "delta_roundtrip_ok": delta_ok,
        "winning_transfer": winning_bid.to_dict() if winning_bid else None,
        "solaris_budget_after": decimal_to_str(clubs["solaris"].budget),
        "protest_status": board.protests["prot_001"].status if "prot_001" in board.protests else "none",
    }


if __name__ == "__main__":
    summary = run_acceptance_season()
    print(f"Paradise Premier League Champion: {summary['pro_champion_id']}")
    print(f"Matches Played (Pro / Div2): {summary['pro_matches_played']} / {summary['div2_matches_played']}")
    print(f"Promoted: {summary['promoted']} | Relegated: {summary['relegated']}")
    print(f"Delta JSON Round-Trip Verified: {summary['delta_roundtrip_ok']}")
    print("\nFinal Pro League Standings:")
    for pos, row in enumerate(summary["pro_standings"], start=1):  # type: ignore[arg-type]
        print(
            f"  {pos}. {row['club_name']:<20} P:{row['played']:2d} W:{row['won']:2d} "
            f"D:{row['drawn']:2d} L:{row['lost']:2d} GD:{row['goal_difference']:+3d} PTS:{row['points']:2d}"
        )
