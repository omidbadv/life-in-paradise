"""Comprehensive unit test suite for Package 06 (sports_media_integration).

Covers all 16 required test areas plus Sections A through K verification:
  1. Club creation
  2. Membership
  3. Training
  4. Skill growth
  5. Contract (Decimal)
  6. League initialization & standings
  7. Match results recording
  8. Full season simulation
  9. Transfer & character memories
 10. Ticket sales & capacity enforcement
 11. Sponsorship deals (Decimal)
 12. International / major event lifecycle (all 13 types)
 13. Autonomous NPC activity (player-absent)
 14. Save/load, v0->v1 migration & idempotent match deduplication
 15. Screen-reader bilingual CLI (fa/en, rtl/ltr, aria-live)
 16. High-population perf_counter & tracemalloc benchmark
"""

from __future__ import annotations

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from sports_media_integration import (
    AccessibleSportsCLI,
    AntiMisinformationError,
    AthleteState,
    AutonomousSportsAI,
    ClubMembership,
    DynamicSportsNewsEngine,
    EventCapacityError,
    EventManager,
    MajorEventType,
    MatchRecord,
    NewsType,
    SCHEMA_VERSION,
    SportsMediaNetwork,
    SponsorDeal,
    WorldEcosystemBridge,
    build_default_adapters,
    deserialize_world,
    extract_live_metrics,
    list_event_types,
    load_world_json,
    money,
    run_final_acceptance_scenario,
    run_population_benchmark,
    save_world_json,
    seed_all_13_major_events,
    seed_integrated_world,
    serialize_world,
)


class TestSportsMediaIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.adapters = build_default_adapters()
        self.world = seed_integrated_world(self.adapters)
        self.ai = AutonomousSportsAI(seed=101)
        self.media = SportsMediaNetwork()
        self.news = DynamicSportsNewsEngine()
        self.event_mgr = EventManager()

    # 1. Club creation + 01-05 adapter check
    def test_01_club_creation_and_adapters(self) -> None:
        self.assertEqual(
            self.adapters.package_names(),
            [
                "sports_infrastructure",
                "sports_leagues_pro",
                "sports_athlete_dev",
                "sports_individual_outdoor",
                "sports_business_economy",
            ],
        )
        new_club = self.ai.npc_found_club(
            self.world, "Emerald Crest FC", "Veridian Bay", "football", "STD-001"
        )
        self.assertIn(new_club.club_id, self.world.clubs)
        self.assertTrue(new_club.npc_founded)
        self.assertIn(f"EVT-CLB-{new_club.club_id}", self.world.event_ledger)

    # 2. Membership
    def test_02_membership(self) -> None:
        ath = AthleteState("PLY-T1", "Sina Azad", "football", 21, Decimal("60.00"), is_player=True)
        self.assertFalse(ath.is_blind)  # Sighted by default
        self.world.athletes[ath.athlete_id] = ath
        mem = ClubMembership("MEM-T1", ath.athlete_id, "CLB-001", "academy", Decimal("95.50"))
        self.world.memberships[mem.membership_id] = mem
        club = self.world.clubs["CLB-001"]
        club.membership_revenue = money(club.membership_revenue + mem.monthly_fee)
        self.assertEqual(club.membership_revenue, Decimal("95.50"))
        self.assertTrue(self.world.memberships["MEM-T1"].active)

    # 3. Training & 4. Skill growth
    def test_03_04_training_and_skill_growth(self) -> None:
        ath = self.world.athletes["ATH-001"]
        before = ath.skill
        for _ in range(5):
            self.adapters.athlete_dev.train_athlete(self.world, ath.athlete_id, Decimal("1.00"))
        self.assertEqual(ath.training_sessions, 5)
        self.assertGreater(ath.skill, before)

    # 5. Contract (Decimal)
    def test_05_contract_decimal(self) -> None:
        club = self.world.clubs["CLB-001"]
        start_cash = club.cash_balance
        ctr = self.ai.negotiate_contract(
            self.world,
            "ATH-001",
            "CLB-001",
            salary=Decimal("33333.33"),
            term_months=24,
            signing_bonus=Decimal("4444.44"),
        )
        self.assertIsInstance(ctr.salary, Decimal)
        self.assertEqual(ctr.salary, Decimal("33333.33"))
        self.assertEqual(club.cash_balance, money(start_cash - Decimal("4444.44")))
        self.assertEqual(club.payroll_expense, Decimal("33333.33"))

    # 6. League & 7. Match results
    def test_06_07_league_and_match_results(self) -> None:
        m = MatchRecord(
            match_id="MCH-T-001",
            league_id="LG-FTB-01",
            event_id="EVT-MCH-T-001",
            sport="football",
            home_team_id="TM-001",
            away_team_id="TM-002",
            home_score=2,
            away_score=1,
            stadium_id="STD-001",
            date="2026-06-05",
            attendance=30000,
            ticket_revenue=Decimal("900000.00"),
        )
        self.adapters.leagues_pro.record_match(self.world, m)
        st = self.world.leagues["LG-FTB-01"].standings
        self.assertEqual(st["TM-001"].points, 3)
        self.assertEqual(st["TM-001"].won, 1)
        self.assertEqual(st["TM-002"].lost, 1)
        self.assertEqual(self.world.clubs["CLB-001"].ticket_revenue, Decimal("900000.00"))

    # 8. Full season simulation
    def test_08_full_season(self) -> None:
        league = self.world.leagues["LG-FTB-01"]
        teams = league.team_ids
        idx = 1
        for i in range(len(teams)):
            for j in range(i + 1, len(teams)):
                for leg in (0, 1):
                    home, away = (teams[i], teams[j]) if leg == 0 else (teams[j], teams[i])
                    m = MatchRecord(
                        match_id=f"MCH-SNS-{idx:03d}",
                        league_id=league.league_id,
                        event_id=f"EVT-MCH-SNS-{idx:03d}",
                        sport="football",
                        home_team_id=home,
                        away_team_id=away,
                        home_score=(idx % 4),
                        away_score=((idx + 1) % 3),
                        stadium_id="STD-001",
                        date=f"2026-07-{min(28, idx):02d}",
                        attendance=22000,
                        ticket_revenue=Decimal("550000.00"),
                    )
                    self.adapters.leagues_pro.record_match(self.world, m)
                    idx += 1
        for tid in teams:
            self.assertEqual(league.standings[tid].played, (len(teams) - 1) * 2)

    # 9. Transfer & character memories
    def test_09_transfer(self) -> None:
        ath = self.world.athletes["ATH-001"]
        old_club = ath.club_id
        target_club = "CLB-002" if old_club != "CLB-002" else "CLB-001"
        self.ai.transfer_athlete(self.world, ath.athlete_id, target_club)
        self.assertEqual(ath.club_id, target_club)
        self.assertTrue(len(ath.memories) >= 1)

    # 10. Ticket sales & capacity guard
    def test_10_ticket_sales_and_capacity(self) -> None:
        seed_all_13_major_events(self.world)
        rev = self.event_mgr.sell_tickets(self.world, "MEV-06", 1000)
        self.assertEqual(rev, Decimal("12000.00"))
        with self.assertRaises(EventCapacityError):
            self.event_mgr.sell_tickets(self.world, "MEV-06", 20000)

    # 11. Sponsorship (Decimal)
    def test_11_sponsorship(self) -> None:
        deal = SponsorDeal("SPN-T1", "BIZ-002", "CLB-001", Decimal("175000.55"), "2026-06-01", 12)
        self.adapters.business_economy.register_sponsor_deal(self.world, deal)
        self.assertEqual(self.world.clubs["CLB-001"].sponsorship_revenue, Decimal("175000.55"))
        self.assertEqual(self.world.sports_investment_total, Decimal("175000.55"))

    # 12. International / major events (all 13 types) & medal table
    def test_12_major_events_all_13_types(self) -> None:
        events = seed_all_13_major_events(self.world)
        self.assertEqual(len(events), 13)
        self.assertEqual(len(list_event_types()), 13)
        self.assertEqual({e.event_type for e in events}, set(MajorEventType))

        self.event_mgr.register_participant(self.world, "MEV-02", "ATH-001")
        self.event_mgr.assign_officials(self.world, "MEV-02", ["OFF-1"])
        self.event_mgr.assign_staff(self.world, "MEV-02", ["STF-1"])
        self.event_mgr.sell_tickets(self.world, "MEV-02", 15000)
        self.event_mgr.record_result(
            self.world, "MEV-02", "100m", "ATH-001", "Darius Halstead", "Veridian Bay", 1, "9.92s", "gold"
        )
        rep = self.event_mgr.generate_economic_report(
            self.world, "MEV-02", sponsorship_revenue=Decimal("300000.00"), broadcast_revenue=Decimal("400000.00")
        )
        self.assertIsInstance(rep.net_profit, Decimal)
        arch = self.event_mgr.archive_event(self.world, "MEV-02")
        self.assertTrue(arch.event_id in self.world.event_archive)
        self.assertEqual(self.event_mgr.get_sorted_medal_table(self.world, "MEV-02")[0]["gold"], 1)

    # Dynamic News Engine (all 12 types + anti-misinformation guard)
    def test_news_engine_all_12_types_and_guard(self) -> None:
        for i, ntype in enumerate(NewsType, start=1):
            eid = f"EVT-ALL-{i:02d}"
            payload = {"home_score": 2, "away_score": 0} if ntype == NewsType.MATCH_EVENT else {}
            self.world.record_event(eid, ntype, f"Verified event for {ntype.value}", payload=payload)
            item = self.news.publish_auto_for_event(self.world, eid)
            self.assertIsNotNone(item)
            self.assertTrue(item.verified)

        # Reject fabricated/unrecorded event_id
        with self.assertRaises(AntiMisinformationError):
            self.news.publish_from_event(
                self.world,
                "EVT-FAKE-999",
                "Fake Headline",
                "تیتر جعلی",
                "Fake body",
                "متن جعلی",
            )

        # Reject wrong/fabricated match score
        with self.assertRaises(AntiMisinformationError):
            self.news.publish_from_event(
                self.world,
                "EVT-ALL-08",  # MATCH_EVENT with 2-0
                "Wrong Score Headline",
                "نتیجه غلط",
                "Body",
                "متن",
                expected_news_type=NewsType.MATCH_EVENT,
                claimed_score=(9, 9),
            )

        # Reject duplicate headline
        self.world.record_event("EVT-DUP-01", NewsType.PRODUCT_LAUNCH, "New ball")
        self.news.publish_from_event(
            self.world, "EVT-DUP-01", "Unique Gear Drop", "رونمایی جدید", "Body", "متن"
        )
        self.world.record_event("EVT-DUP-02", NewsType.PRODUCT_LAUNCH, "Another ball")
        with self.assertRaises(AntiMisinformationError):
            self.news.publish_from_event(
                self.world, "EVT-DUP-02", "Unique Gear Drop", "رونمایی تکراری", "Body", "متن"
            )

    # 13. Autonomous NPC activity (player-absent)
    def test_13_npc_activity_player_absent(self) -> None:
        stats = self.ai.run_daily_cycle(self.world, self.adapters, player_present=False)
        self.assertGreater(stats["athletes_trained"], 0)
        self.assertGreater(stats["coaches_scheduled"], 0)
        self.assertEqual(stats["matches_played"], 1)

    # 14. Save/load, v0->v1 migration & idempotent match deduplication
    def test_14_persistence_migration_and_deduplication(self) -> None:
        m = MatchRecord(
            "MCH-DEDUP-1", "LG-FTB-01", "EVT-MCH-DEDUP-1", "football",
            "TM-001", "TM-002", 1, 0, "STD-001", "2026-06-02", 25000, Decimal("625000.00")
        )
        self.adapters.leagues_pro.record_match(self.world, m)
        raw = serialize_world(self.world)
        self.assertEqual(raw["schema_version"], SCHEMA_VERSION)
        # Inject duplicate match by ID and duplicate by fingerprint
        raw["matches"].append(dict(raw["matches"][0]))
        dup_fp = dict(raw["matches"][0])
        dup_fp["match_id"] = "MCH-DIFFERENT-ID-SAME-FP"
        raw["matches"].append(dup_fp)

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "world.json"
            save_world_json(self.world, p)
            loaded = load_world_json(p)
            self.assertEqual(len(loaded.matches), 1)
            self.assertEqual(loaded.clubs["CLB-001"].ticket_revenue, Decimal("625000.00"))

        restored_dedup = deserialize_world(raw)
        self.assertEqual(len(restored_dedup.matches), 1)

        # v0 -> v1 migration check
        v0_payload = {
            "schema_version": 0,
            "athletes": {
                "ATH-LEGACY": {
                    "athlete_id": "ATH-LEGACY",
                    "name": "Legacy Runner",
                    "sport": "athletics",
                    "age": 24,
                    "skill": "70.00",
                }
            },
        }
        migrated = deserialize_world(v0_payload)
        self.assertEqual(migrated.schema_version, 1)
        self.assertFalse(migrated.athletes["ATH-LEGACY"].is_blind)

    # 15. Bilingual screen-reader CLI
    def test_15_bilingual_accessible_cli(self) -> None:
        cli = AccessibleSportsCLI(lang="en")
        menu_en = cli.format_menu()
        self.assertEqual(menu_en.direction, "ltr")
        self.assertEqual(menu_en.aria_live, "polite")
        cli.dispatch("L", self.world, self.media)
        menu_fa = cli.format_menu()
        self.assertEqual(menu_fa.lang, "fa")
        self.assertEqual(menu_fa.direction, "rtl")
        self.assertIn("جدول لیگ", menu_fa.text)
        err = cli.dispatch("Z", self.world, self.media)
        self.assertEqual(err.aria_live, "assertive")

    # 16. High-population benchmark
    def test_16_benchmark(self) -> None:
        res = run_population_benchmark(extra_athletes=100, simulation_days=5)
        self.assertGreaterEqual(res["athletes_total"], 124)
        self.assertGreater(res["peak_memory_kb"], 0.0)
        self.assertGreaterEqual(res["total_ms"], 0.0)

    # Ecosystem Bridge (12 links) & Acceptance Scenario
    def test_ecosystem_bridge_and_acceptance_scenario(self) -> None:
        acc = run_final_acceptance_scenario()
        self.assertFalse(bool(acc.summary["player_is_blind"]))
        self.assertTrue(bool(acc.summary["all_news_verified"]))
        self.assertGreater(Decimal(str(acc.summary["player_final_skill"])), Decimal(str(acc.summary["player_initial_skill"])))
        self.assertGreater(len(acc.media.shows), 0)

        snap = WorldEcosystemBridge().build_snapshot(acc.world)
        self.assertEqual(snap.link_count(), 12)
        metrics = extract_live_metrics(acc.world)
        self.assertEqual(metrics["events"], 13)
        self.assertGreater(Decimal(str(metrics["total_sports_industry_revenue"])), Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()
