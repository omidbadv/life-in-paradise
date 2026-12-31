"""Comprehensive unit tests for game_dev_digital_entertainment (Sections A-H)."""

from __future__ import annotations

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from game_dev_digital_entertainment import (
    CAREER_ROLES,
    GAME_CATEGORIES,
    PRODUCTION_STAGES,
    SCHEMA_VERSION,
    SPECIALIST_TEAMS,
    BranchOffice,
    BrandContract,
    Character,
    ClubMember,
    CreatorProfile,
    CulturalVenueLink,
    D,
    DigitalGameStore,
    Employee,
    EsportsLeague,
    EsportsTeam,
    FilmTheatreMediaLink,
    GameProject,
    GameStudio,
    GamingAward,
    GamingClub,
    GamingEvent,
    IndustryAdapterHub,
    MusicComposerLink,
    ProPlayer,
    SponsorDeal,
    StoreGameListing,
    StreamingPlatform,
    apply_delta,
    compute_delta,
    d_to_str,
    get_role,
    list_roles,
    load_delta_state,
    make_announcement,
    promote_employee,
    run_sample_studio_demo,
    save_delta_state,
    save_json,
    text_direction,
    wrap_snapshot,
)
from game_dev_digital_entertainment.cli import run_cli


class TestGameDevDigitalEntertainment(unittest.TestCase):
    def test_sighted_by_default(self) -> None:
        ch = Character(character_id="c1", name="Test Character")
        emp = Employee(character_id="e1", name="Dev One", role_id="game_programmer", team="programming")
        member = ClubMember(character_id="m1", name="Club One")
        pro = ProPlayer(character_id="p1", name="Pro One", handle="Nova")
        creator = CreatorProfile(character_id="cr1", name="Creator One", handle="@One")
        for obj in (ch, emp, member, pro, creator):
            self.assertFalse(obj.is_blind)

    def test_bilingual_rtl_ltr_aria_live(self) -> None:
        en = make_announcement("Saved", "ذخیره شد", lang="en", politeness="polite")
        fa = make_announcement("Saved", "ذخیره شد", lang="fa", politeness="assertive")
        self.assertEqual(text_direction("en"), "ltr")
        self.assertEqual(text_direction("fa"), "rtl")
        self.assertEqual(en.direction, "ltr")
        self.assertEqual(en.politeness, "polite")
        self.assertIn('aria-live="polite"', en.to_markup())
        self.assertIn('dir="ltr"', en.to_markup())
        self.assertEqual(fa.direction, "rtl")
        self.assertEqual(fa.politeness, "assertive")
        self.assertIn('aria-live="assertive"', fa.to_markup())
        self.assertIn('dir="rtl"', fa.to_markup())

    def test_studio_teams_payroll_and_branches(self) -> None:
        self.assertEqual(len(SPECIALIST_TEAMS), 6)
        studio = GameStudio(
            studio_id="s1",
            company_name="Cedar Forge Studio",
            director_name="Aria K.",
            initial_capital=D("100000.00"),
        )
        studio.open_branch(
            BranchOffice(branch_id="b2", name="North Lab", city="Tabriz", monthly_rent=D("1500.00")),
            setup_cost=D("5000.00"),
        )
        emp = Employee(
            character_id="e1",
            name="Mina S.",
            role_id="game_programmer",
            team="programming",
            monthly_salary=D("5800.00"),
            branch_id="b2",
        )
        studio.hire(emp)
        self.assertEqual(studio.monthly_payroll(), D("5800.00"))
        self.assertEqual(studio.monthly_rent(), D("6500.00"))
        spent = studio.run_monthly_payroll("Y1-M1")
        self.assertEqual(spent, D("12300.00"))
        self.assertEqual(studio.capital, D("82700.00"))
        self.assertEqual(len(studio.branches), 2)

    def test_all_13_careers_and_promotion(self) -> None:
        roles = list_roles()
        self.assertEqual(len(roles), 13)
        self.assertEqual(len(CAREER_ROLES), 13)
        composer = get_role("game_composer")
        emp = Employee(
            character_id="e_comp",
            name="Sina M.",
            role_id=composer.role_id,
            team=composer.team,
            monthly_salary=composer.salary_for_level(1),
            skill=50,
            level=1,
        )
        base_sal = emp.monthly_salary
        promo = promote_employee(emp, skill_boost=10)
        self.assertTrue(promo["promoted"])
        self.assertEqual(emp.level, 2)
        self.assertEqual(emp.skill, 60)
        self.assertGreater(emp.monthly_salary, base_sal)

    def test_full_17_stage_production_cycle(self) -> None:
        self.assertEqual(len(PRODUCTION_STAGES), 17)
        proj = GameProject(
            project_id="p1",
            title="Lanterns of Dawn",
            studio_id="s1",
            genre="adventure",
            planned_budget=D("50000.00"),
        )
        for idx, sid in enumerate(PRODUCTION_STAGES):
            proj.advance_next_stage(
                cost=D("1000.00"),
                notes=f"Stage {idx + 1}: {sid}",
                bugs_found=2 if sid == "qa_testing" else 0,
                bugs_fixed=2 if sid == "bug_fixing" else 0,
            )
        self.assertTrue(proj.is_released())
        self.assertTrue(proj.is_complete_lifecycle())
        self.assertEqual(proj.total_spent(), D("17000.00"))
        self.assertEqual(proj.remaining_budget(), D("33000.00"))
        self.assertEqual(proj.version, "1.2.0-dlc")
        self.assertEqual(proj.open_bugs, 0)
        self.assertEqual(proj.fixed_bugs, 2)

    def test_store_discounts_purchases_subscriptions_reviews_revenue(self) -> None:
        store = DigitalGameStore(store_name="BazaarPlay Digital", subscription_monthly_price=D("10.00"))
        store.list_game(
            StoreGameListing(
                game_id="g1",
                title="Clockwork Orchard",
                publisher="Arc Pub",
                developer="Cedar Forge",
                genre="management",
                base_price=D("40.00"),
                store_fee_rate=D("0.20"),
                in_subscription_pass=True,
                dlc_price=D("10.00"),
            )
        )
        discounted = store.set_discount("g1", D("25.00"))
        self.assertEqual(discounted, D("30.00"))
        sale = store.purchase_copies("g1", quantity=10)
        self.assertEqual(sale["gross"], D("300.00"))
        self.assertEqual(sale["platform_fee"], D("60.00"))
        self.assertEqual(sale["studio_share"], D("240.00"))
        sub = store.add_subscriber("NPC_A", months=2)
        self.assertEqual(sub["gross"], D("20.00"))
        self.assertEqual(sub["per_game_payout"], D("12.00"))
        store.add_review("g1", "NPC_A", 5, "Great management loop!")
        store.add_review("g1", "NPC_B", 3, "Fun, needs a tiny balance patch.")
        self.assertEqual(store.listings["g1"].average_rating(), D("4.00"))
        self.assertEqual(store.listings["g1"].studio_revenue, D("252.00"))

    def test_7_categories_and_gaming_club_rankings(self) -> None:
        self.assertEqual(len(GAME_CATEGORIES), 7)
        club = GamingClub(club_id="c1", name="Lantern Club", city="Shiraz")
        club.add_member(ClubMember(character_id="a", name="Ali", favorite_category="puzzle"))
        club.add_member(ClubMember(character_id="b", name="Neda", favorite_category="digital_board_games"))
        club.record_friendly_match("m1", "puzzle", "a", "b", "b", "3-2")
        club.host_event(
            GamingEvent(
                event_id="e1",
                name="Club Cup",
                category="sports",
                event_type="competition",
                participants=["a", "b"],
                winner_id="b",
                award_title="Silver Cup",
            )
        )
        club.grant_award(GamingAward(award_id="aw1", title="Fair Play", category="puzzle", recipient_name="Ali"))
        rankings = club.rankings()
        self.assertEqual(rankings[0]["character_id"], "b")
        self.assertEqual(rankings[0]["points"], 8)
        self.assertEqual(len(club.awards), 2)

    def test_esports_league_contracts_sponsors_prizes(self) -> None:
        league = EsportsLeague(
            league_id="l1",
            name="Caspian League",
            game_title="Dune Circuit Zero",
            arena_name="Caspian Dome",
            media_outlet="FramePulse",
            prize_pool=D("50000.00"),
        )
        t1 = EsportsTeam(
            team_id="t1",
            name="Cobalt Falcons",
            coach_name="Coach A",
            manager_name="Mgr A",
            players=[ProPlayer(character_id="p1", name="P1", handle="H1", contract_monthly=D("3000.00"), contract_months=6)],
        )
        t1.add_sponsor(SponsorDeal(sponsor_name="Roasters", amount=D("10000.00")))
        t2 = EsportsTeam(team_id="t2", name="Amber Wolves", coach_name="Coach B", manager_name="Mgr B")
        league.register_team(t1)
        league.register_team(t2)
        league.play_match("em1", "2026-Spring", "t1", "t2", "t1", "3-0", prize_award=D("20000.00"))
        self.assertEqual(t1.players[0].total_contract_value(), D("18000.00"))
        self.assertEqual(t1.total_team_revenue(), D("30000.00"))
        self.assertEqual(league.standings()[0]["team_id"], "t1")

    def test_online_creator_platform_followers_ad_sub_brand_revenue(self) -> None:
        platform = StreamingPlatform(platform_id="pl1", name="StreamLoom Live")
        creator = CreatorProfile(
            character_id="cr1",
            name="Hamed",
            handle="@HamedPlays",
            audio_channel_name="Hamed Audio",
            followers=1000,
            paid_subscribers=50,
            sub_price_monthly=D("5.00"),
        )
        platform.register_creator(creator)
        platform.broadcast(
            creator_id="cr1",
            session_id="s1",
            title="Live Run",
            stream_type="live_stream",
            game_title="Echoes of the Cedar Spire",
            peak_viewers=2000,
            duration_minutes=120,
            new_followers=250,
            new_paid_subs=20,
            media_outlet_link="FramePulse",
        )
        platform.sign_brand_contract("cr1", BrandContract(brand_name="Meridian Fibre", campaign_title="Launch", payout=D("500.00")))
        self.assertEqual(creator.followers, 1250)
        self.assertEqual(creator.paid_subscribers, 70)
        self.assertGreater(creator.ad_revenue_total, D("0.00"))
        self.assertEqual(creator.sub_revenue_total, D("70.00"))
        self.assertEqual(creator.total_brand_revenue(), D("500.00"))
        self.assertEqual(creator.audience_analytics()["total_sessions"], 1)

    def test_adapters_hub(self) -> None:
        hub = IndustryAdapterHub()
        hub.link_venue(CulturalVenueLink("v1", "Dome", "Center", 1000, D("5000.00")))
        hub.link_composer(MusicComposerLink("c1", "Sina", "Score", D("4000.00")))
        hub.link_media(FilmTheatreMediaLink("m1", "Trailer", "trailer", "Outlet", D("1000.00")))
        restored = IndustryAdapterHub.from_dict(hub.to_dict())
        self.assertEqual(restored.total_cultural_grants(), D("5000.00"))
        self.assertEqual(restored.total_music_commissions(), D("4000.00"))
        self.assertEqual(restored.total_media_licenses(), D("1000.00"))

    def test_end_to_end_demo_and_delta_json_roundtrip(self) -> None:
        demo_a = run_sample_studio_demo("en")
        self.assertEqual(demo_a["schema_version"], SCHEMA_VERSION)
        self.assertTrue(Decimal(demo_a["pnl"]["net_profit"]) > Decimal("0.00"))

        # Mutate studio state to verify delta diff/apply & disk round-trip
        studio = GameStudio.from_dict(demo_a["studio"])
        before = studio.to_dict()
        studio.record_revenue("bonus", D("1234.56"), "Festival bonus", "Y1-M11")
        after = studio.to_dict()

        delta = compute_delta(before, after)
        reconstructed = apply_delta(before, delta)
        self.assertEqual(reconstructed["capital"], after["capital"])
        self.assertEqual(reconstructed, after)

        with tempfile.TemporaryDirectory() as tmp:
            snap_path = Path(tmp) / "snapshot.json"
            delta_path = Path(tmp) / "delta.json"
            save_json(wrap_snapshot(before), snap_path)
            save_delta_state(before, after, delta_path)
            loaded = load_delta_state(before, delta_path)
            self.assertEqual(loaded["capital"], d_to_str(studio.capital))
            self.assertEqual(loaded, after)

    def test_cli_keyboard_flow(self) -> None:
        inputs = iter(["2", "5", "4", "0"])
        outputs: list[str] = []
        code = run_cli(lang="en", input_fn=lambda _: next(inputs), printer=outputs.append)
        self.assertEqual(code, 0)
        joined = "\n".join(outputs)
        self.assertIn("dir=ltr", joined)
        self.assertIn("dir=rtl", joined)
        self.assertIn("aria-live=", joined)


if __name__ == "__main__":
    unittest.main()
