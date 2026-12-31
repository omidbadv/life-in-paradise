"""Comprehensive unittest suite for sports_leagues_pro (Sections A-H)."""

from __future__ import annotations

import contextlib
from decimal import Decimal
import io
import os
import tempfile
import unittest

from sports_leagues_pro import (
    COMPETITION_TYPES,
    CORE_SPORTS,
    DEFAULT_SPORT_REGISTRY,
    SCHEMA_VERSION,
    Club,
    Competition,
    DefaultStadiumVenueAdapter,
    FanEcosystem,
    IntegrationQAEventHook,
    MatchConditions,
    MatchEngine,
    OrganizingBoard,
    Player,
    PlayerContract,
    Referee,
    ResultProtest,
    SportDefinition,
    SportRegistry,
    StaffMember,
    TransferBid,
    TransferMarket,
    apply_delta,
    apply_promotion_relegation,
    cli,
    compute_delta,
    get_text_direction,
    load_json,
    make_aria_event,
    run_acceptance_season,
    save_json,
    to_decimal,
)


def _make_club(club_id: str, name: str, sport_id: str = "football", skill: int = 70, fitness: int = 90) -> Club:
    club = Club(
        club_id=club_id,
        name=name,
        name_fa=f"باشگاه {name}",
        sport_id=sport_id,
        host_city=f"{name} City",
        stadium_id=f"st_{club_id}",
        ceo=StaffMember(staff_id=f"ceo_{club_id}", name=f"CEO {name}", role="ceo", skill=skill),
        sporting_director=StaffMember(staff_id=f"sd_{club_id}", name=f"SD {name}", role="sporting_director", skill=skill),
        head_coach=StaffMember(staff_id=f"hc_{club_id}", name=f"Coach {name}", role="head_coach", skill=skill),
        assistant_coaches=[
            StaffMember(staff_id=f"ac_{club_id}", name=f"Asst {name}", role="assistant_coach", skill=skill - 3)
        ],
        technical_staff=[
            StaffMember(staff_id=f"ts_{club_id}", name=f"Tech {name}", role="technical_staff", skill=skill - 2)
        ],
        budget=Decimal("5000000.00"),
        reputation=float(skill),
    )
    for i in range(1, 13):
        club.add_player(
            Player(
                player_id=f"p_{club_id}_{i}",
                name=f"{name} Player {i}",
                sport_id=sport_id,
                position="MF",
                specialty="balanced",
                skill=skill,
                fitness=fitness,
                sports_age=24,
                potential=min(98, skill + 8),
            )
        )
    return club


class TestSectionASportsTypes(unittest.TestCase):
    def test_all_11_core_sports_registered(self) -> None:
        ids = {s.sport_id for s in DEFAULT_SPORT_REGISTRY.list_sports()}
        expected = {
            "football",
            "futsal",
            "basketball",
            "volleyball",
            "handball",
            "rugby",
            "baseball",
            "hockey",
            "cricket",
            "american_football",
            "water_polo",
        }
        self.assertTrue(expected.issubset(ids))
        self.assertEqual(len(CORE_SPORTS), 11)

    def test_scoring_bounds_reject_impossible_scores(self) -> None:
        af = DEFAULT_SPORT_REGISTRY.get("american_football")
        self.assertFalse(af.is_valid_score(1))
        self.assertTrue(af.is_valid_score(7))
        vb = DEFAULT_SPORT_REGISTRY.get("volleyball")
        self.assertFalse(vb.validate_match_score(2, 2))
        self.assertFalse(vb.is_valid_score(4))
        self.assertTrue(vb.validate_match_score(3, 1))

    def test_custom_sport_registry_extensibility(self) -> None:
        reg = SportRegistry(include_defaults=True)
        custom = SportDefinition(
            sport_id="skyball",
            name_en="Skyball",
            name_fa="اسکای‌بال",
            players_on_field=6,
            min_squad_size=10,
            periods=3,
            period_minutes=15,
            allows_draw=False,
            scoring_increments=(1, 2),
            min_score=0,
            max_score=20,
            typical_avg_score=6.0,
        )
        reg.register(custom)
        self.assertTrue(reg.has("skyball"))
        restored = SportRegistry.from_dict(reg.to_dict())
        self.assertEqual(restored.get("skyball").name_fa, "اسکای‌بال")


class TestSectionBClubsAndDecimal(unittest.TestCase):
    def test_club_structure_payroll_and_venue_adapter(self) -> None:
        club = _make_club("zephyr", "Zephyr FC", skill=78)
        self.assertFalse(club.ceo.is_blind)
        self.assertFalse(club.head_coach.is_blind)
        self.assertFalse(club.active_players()[0].is_blind)

        adapter = DefaultStadiumVenueAdapter()
        adapter.register_venue("st_zephyr", "Zephyr Dome", "Zephyr City", 42000)
        info = club.get_stadium_info(adapter)
        self.assertEqual(info["capacity"], 42000)

        start_budget = club.budget
        payroll = club.process_annual_payroll("2026-27")
        self.assertIsInstance(payroll, Decimal)
        self.assertEqual(club.budget, start_budget - payroll)
        self.assertEqual(club.total_expenses, payroll)

        restored = Club.from_dict(club.to_dict())
        self.assertEqual(restored.budget, club.budget)
        self.assertEqual(len(restored.active_players()), len(club.active_players()))


class TestSectionCLeaguesAndTiers(unittest.TestCase):
    def test_all_9_competition_types_supported(self) -> None:
        expected = {
            "pro_league",
            "second_division",
            "regional_league",
            "youth_league",
            "womens_league",
            "knockout_tournament",
            "domestic_cup",
            "super_cup",
            "international_championship",
        }
        self.assertEqual(set(COMPETITION_TYPES), expected)
        for ctype in COMPETITION_TYPES:
            comp = Competition(
                competition_id=f"comp_{ctype}",
                name=f"Paradise {ctype}",
                name_fa=f"رقابت {ctype}",
                sport_id="football",
                competition_type=ctype,
                season_id="2026-27",
            )
            self.assertEqual(comp.competition_type, ctype)

    def test_promotion_relegation_and_archive(self) -> None:
        c1, c2, c3, c4 = (
            _make_club("t1", "Alpha", skill=86),
            _make_club("t2", "Beta", skill=78),
            _make_club("t3", "Gamma", skill=62),
            _make_club("t4", "Delta", skill=72),
        )
        clubs = {c.club_id: c for c in (c1, c2, c3, c4)}
        upper = Competition("up", "Upper", "دسته برتر", "football", "pro_league", "2026-27", tier=1, relegation_spots=1)
        lower = Competition("low", "Lower", "دسته اول", "football", "second_division", "2026-27", tier=2, promotion_spots=1)
        upper.add_club(c1)
        upper.add_club(c3)
        lower.add_club(c2)
        lower.add_club(c4)
        upper.generate_round_robin_schedule(double_round=True, base_seed=100)
        lower.generate_round_robin_schedule(double_round=True, base_seed=200)
        upper.simulate_season(clubs)
        lower.simulate_season(clubs)

        promoted, relegated = apply_promotion_relegation(upper, lower, clubs, spots=1)
        self.assertEqual(len(promoted), 1)
        self.assertEqual(len(relegated), 1)
        self.assertIn(promoted[0], upper.participating_club_ids)
        self.assertIn(relegated[0], lower.participating_club_ids)

        snap = upper.archive_season(promoted_club_ids=promoted, relegated_club_ids=relegated)
        self.assertEqual(snap.matches_played, 2)
        restored = Competition.from_dict(upper.to_dict())
        self.assertEqual(len(restored.archive), 1)

    def test_knockout_cup_produces_single_champion(self) -> None:
        clubs = {f"k{i}": _make_club(f"k{i}", f"CupTeam {i}", skill=65 + i * 4) for i in range(4)}
        cup = Competition("cup1", "Paradise Cup", "جام پارادایس", "football", "domestic_cup", "2026-27")
        for c in clubs.values():
            cup.add_club(c)
        out = cup.simulate_knockout_tournament(clubs, base_seed=707)
        self.assertIn(out["champion_club_id"], clubs)
        self.assertEqual(len(out["matches"]), 3)


class TestSectionDMatchEngine(unittest.TestCase):
    def test_deterministic_seed_reproducibility(self) -> None:
        engine = MatchEngine()
        home = _make_club("h1", "Home Stars", skill=76)
        away = _make_club("a1", "Away Comets", skill=72)
        r1 = engine.simulate_match("m1", home, away, seed=4242, update_player_stats=False)
        r2 = engine.simulate_match("m1", home, away, seed=4242, update_player_stats=False)
        self.assertEqual(r1.home_score, r2.home_score)
        self.assertEqual(r1.away_score, r2.away_score)
        self.assertEqual(r1.stats, r2.stats)

    def test_zero_impossible_scores_across_all_11_sports(self) -> None:
        engine = MatchEngine()
        for sp in DEFAULT_SPORT_REGISTRY.list_sports():
            h = _make_club(f"h_{sp.sport_id}", "Home", sport_id=sp.sport_id, skill=78)
            a = _make_club(f"a_{sp.sport_id}", "Away", sport_id=sp.sport_id, skill=70)
            for seed in range(1, 21):
                res = engine.simulate_match(
                    f"m_{sp.sport_id}_{seed}",
                    h,
                    a,
                    seed=seed * 13,
                    conditions=MatchConditions(knockout_must_decide=not sp.allows_draw),
                    update_player_stats=False,
                )
                self.assertTrue(
                    sp.validate_match_score(res.home_score, res.away_score),
                    f"Invalid score {res.home_score}-{res.away_score} for {sp.sport_id}",
                )

    def test_stronger_fitter_team_statistically_outperforms_weaker(self) -> None:
        engine = MatchEngine()
        strong = _make_club("str", "Titans", skill=90, fitness=96)
        weak = _make_club("wk", "Minnows", skill=52, fitness=65)
        strong_wins = 0
        weak_wins = 0
        for seed in range(1, 81):
            res = engine.simulate_match(f"stat_{seed}", strong, weak, seed=seed, update_player_stats=False)
            if res.home_score > res.away_score:
                strong_wins += 1
            elif res.away_score > res.home_score:
                weak_wins += 1
        self.assertGreater(strong_wins, weak_wins * 3)


class TestSectionEPlayersAndTransfers(unittest.TestCase):
    def test_transfer_auction_bidding_war_and_decimal_settlement(self) -> None:
        seller = _make_club("sell", "Seller FC", skill=68)
        buyer_hi = _make_club("buy_hi", "High Bidder", skill=80)
        buyer_lo = _make_club("buy_lo", "Low Bidder", skill=75)
        clubs = {"sell": seller, "buy_hi": buyer_hi, "buy_lo": buyer_lo}

        target = seller.active_players()[0]
        floor = target.estimate_market_value()
        tm = TransferMarket()
        tm.submit_bid(
            TransferBid("b1", target.player_id, "buy_lo", "sell", floor + Decimal("20000.00"), Decimal("90000.00"), 3)
        )
        tm.submit_bid(
            TransferBid("b2", target.player_id, "buy_hi", "sell", floor + Decimal("100000.00"), Decimal("105000.00"), 4)
        )
        winner = tm.resolve_player_auction(target, clubs)
        self.assertIsNotNone(winner)
        self.assertEqual(winner.buying_club_id, "buy_hi")  # type: ignore[union-attr]
        self.assertIn(target.player_id, buyer_hi.players)
        self.assertNotIn(target.player_id, seller.players)
        self.assertEqual(target.current_club_id, "buy_hi")

    def test_growth_decline_contract_expiry_and_retirement(self) -> None:
        young = Player("y1", "Young Star", "football", "FW", "speed", skill=66, fitness=92, sports_age=20, potential=88)
        young.contract = PlayerContract("c1", Decimal("50000.00"), years_remaining=1)
        out_y = young.advance_season("2026-27")
        self.assertGreater(out_y["new_skill"], out_y["old_skill"])
        self.assertTrue(out_y["contract_expired"])

        vet = Player("v1", "Veteran", "football", "DF", "leader", skill=70, fitness=80, sports_age=35, retirement_age=36)
        out_v = vet.advance_season("2026-27")
        self.assertLess(out_v["new_skill"], out_v["old_skill"])
        self.assertTrue(out_v["retired"])
        self.assertTrue(vet.is_retired)


class TestSectionFOfficiating(unittest.TestCase):
    def test_referees_rulebooks_protests_and_reports(self) -> None:
        board = OrganizingBoard("Paradise Sporting Confederation")
        ref = Referee("r1", "Sasan Rad", "football", skill=84, experience_years=10)
        self.assertFalse(ref.is_blind)
        board.register_referee(ref)
        rb = board.get_rulebook("football")
        self.assertTrue(rb.title_fa)

        board.file_protest(ResultProtest("p_up", "m1", "c1", "Eligibility check", evidence_strength=85))
        board.file_protest(ResultProtest("p_dis", "m1", "c2", "Minor complaint", evidence_strength=35))
        self.assertEqual(board.adjudicate_protest("p_up", referee_skill=84).status, "upheld")
        self.assertEqual(board.adjudicate_protest("p_dis", referee_skill=84).status, "dismissed")

        restored = OrganizingBoard.from_dict(board.to_dict())
        self.assertIn("r1", restored.referees)
        self.assertEqual(restored.protests["p_up"].status, "upheld")


class TestSectionGFansAndEconomics(unittest.TestCase):
    def test_memberships_tickets_merch_travel_and_cheer_aria(self) -> None:
        home = _make_club("f_h", "Harbor Kings", skill=78)
        away = _make_club("f_a", "Valley Owls", skill=74)
        venues = DefaultStadiumVenueAdapter()
        venues.register_venue(home.stadium_id, "Harbor Arena", home.host_city, 30000)

        fans = FanEcosystem()
        fans.set_rivalry(home.club_id, away.club_id, 85.0)
        mem_rev = fans.register_members(home, 500, Decimal("40.00"))
        self.assertEqual(mem_rev, Decimal("20000.00"))

        econ = fans.simulate_matchday_economics(home, away, venues)
        self.assertGreater(econ["total_attendance"], 0)
        self.assertGreater(econ["away_fans_traveling"], 0)
        self.assertGreater(to_decimal(econ["ticket_revenue"]), Decimal("0.00"))
        self.assertGreater(to_decimal(econ["home_merch_revenue"]), Decimal("0.00"))

        cheer_fa = fans.describe_crowd_cheer(home, intensity="goal", locale="fa")
        self.assertEqual(cheer_fa["dir"], "rtl")
        self.assertEqual(cheer_fa["aria_live"], "assertive")


class TestSectionHAcceptanceDemoDeltaAndCLI(unittest.TestCase):
    def test_full_season_acceptance_demo(self) -> None:
        summary = run_acceptance_season(seed=2026, locale="fa")
        self.assertEqual(summary["schema_version"], SCHEMA_VERSION)
        self.assertEqual(summary["pro_matches_played"], 30)  # 6 teams double round-robin
        self.assertEqual(summary["div2_matches_played"], 12)  # 4 teams double round-robin
        self.assertTrue(summary["delta_roundtrip_ok"])
        self.assertEqual(len(summary["promoted"]), 1)
        self.assertEqual(len(summary["relegated"]), 1)
        self.assertGreaterEqual(summary["archive_count"], 2)
        self.assertGreater(summary["qa_events_recorded"], 0)

    def test_delta_json_diff_apply_and_file_io(self) -> None:
        base = {"schema_version": SCHEMA_VERSION, "a": 1, "b": {"x": "old", "drop_me": True}}
        updated = {"schema_version": SCHEMA_VERSION, "a": 2, "b": {"x": "new"}, "added": "ok"}
        delta = compute_delta(base, updated)
        self.assertEqual(delta["schema_version"], SCHEMA_VERSION)
        self.assertEqual(apply_delta(base, delta), updated)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "save.json")
            save_json(updated, path)
            loaded = load_json(path)
            self.assertEqual(loaded, updated)

        with self.assertRaises(ValueError):
            apply_delta(base, {"schema_version": 999, "delta": {}})

    def test_bilingual_rtl_ltr_and_cli(self) -> None:
        self.assertEqual(get_text_direction("fa"), "rtl")
        self.assertEqual(get_text_direction("en"), "ltr")
        ev = make_aria_event("Goal!", "گل!", locale="fa", politeness="assertive")
        self.assertEqual(ev["dir"], "rtl")
        self.assertEqual(ev["aria_live"], "assertive")

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(["--locale", "fa", "sports"])
        self.assertEqual(rc, 0)
        self.assertIn("dir=rtl", buf.getvalue())
        self.assertIn("فوتبال", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
