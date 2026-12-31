"""Comprehensive unittest suite for Package 04: sports_individual_outdoor."""

from __future__ import annotations

from decimal import Decimal
import json
import unittest

from sports_individual_outdoor import (
    BilingualText,
    CharacterProfile,
    LiveAnnouncement,
    SCHEMA_VERSION,
    SportsIndividualOutdoorSystem,
    fmt_money,
    money,
    text_dir,
)
from sports_individual_outdoor.cli import run_cli
from sports_individual_outdoor.demo import run_acceptance_demo


class TestSportsIndividualOutdoor(unittest.TestCase):
    def setUp(self) -> None:
        self.system = SportsIndividualOutdoorSystem()
        self.player = CharacterProfile(
            character_id="p_test",
            name="Test Athlete",
            wallet_balance=money("2000.00"),
            skills={
                "agility_racket": 75,
                "aquatic": 70,
                "outdoor_endurance": 72,
                "equestrian": 68,
                "racing": 80,
            },
            stamina=95,
            age=25,
        )
        self.system.register_character(self.player)

    def test_sighted_by_default(self) -> None:
        default_char = CharacterProfile("c_default", "Sighted Default")
        self.assertFalse(default_char.is_blind)
        self.assertFalse(self.player.is_blind)

    def test_bilingual_dir_and_aria_live(self) -> None:
        self.assertEqual(text_dir("en"), "ltr")
        self.assertEqual(text_dir("fa"), "rtl")
        ann = LiveAnnouncement(BilingualText("Weather alert", "هشدار جوی"), politeness="assertive")
        rendered_fa = ann.render("fa")
        rendered_en = ann.render("en")
        self.assertIn('dir="rtl"', rendered_fa)
        self.assertIn('aria-live="assertive"', rendered_fa)
        self.assertIn("هشدار جوی", rendered_fa)
        self.assertIn('dir="ltr"', rendered_en)
        self.assertIn("Weather alert", rendered_en)

    def test_all_16_individual_sports(self) -> None:
        expected = {
            "tennis", "badminton", "table_tennis", "competitive_chess",
            "athletics", "swimming", "gymnastics", "cycling",
            "skating", "sport_boxing", "sport_wrestling", "judo",
            "karate", "taekwondo", "target_shooting", "sport_climbing",
        }
        actual = {d.discipline_id for d in self.system.individual.list_disciplines()}
        self.assertEqual(len(actual), 16)
        self.assertEqual(actual, expected)
        for disc_id in expected:
            disc = self.system.individual.get_discipline(disc_id)
            self.assertTrue(disc.venue_id)
            self.assertTrue(disc.equipment)
            self.assertTrue(disc.skill_link)
            self.assertTrue(disc.scoring_method)
            self.assertIsInstance(disc.entry_fee, Decimal)
            res = self.system.individual.simulate_match(disc_id, "p_test", 70, 90)
            self.assertIn("score", res)

    def test_water_sports_and_rentals(self) -> None:
        self.assertGreaterEqual(len(self.system.water.activities), 12)
        cost = self.system.water.calculate_cost("kayaking", rent_equipment=True, coach_id="coach_darya", hours=2)
        self.assertIsInstance(cost, Decimal)
        self.assertEqual(cost, money("142.00"))
        session = self.system.water.run_session("surfing", "p_test", 65, rent_equipment=True, coach_id="coach_sara")
        self.assertEqual(session["region_id"], "emerald_coast")
        self.assertEqual(session["tourism_bundle_id"], "eco_coast_day")
        self.assertGreaterEqual(len(self.system.water.rental_log), 1)

    def test_mountain_nature_guides_and_seasonal_events(self) -> None:
        self.assertGreaterEqual(len(self.system.mountain.activities), 10)
        self.assertGreaterEqual(len(self.system.mountain.guides), 3)
        self.assertGreaterEqual(len(self.system.mountain.seasonal_events), 2)
        exp = self.system.mountain.run_expedition(
            "skiing", "p_test", season="winter", rent_equipment=True, guide_id="guide_tobi", group_size=2
        )
        self.assertTrue(exp["in_season"])
        self.assertEqual(exp["cost"], "214.00")

    def test_equestrian_horses_ownership_upkeep_and_tourism(self) -> None:
        upkeep = self.system.equestrian.calculate_daily_upkeep("horse_sahra")
        self.assertEqual(upkeep, money("40.00"))
        price = self.system.equestrian.purchase_horse("horse_clover", "p_test")
        self.assertEqual(price, money("3300.00"))
        self.assertEqual(self.system.equestrian.horses["horse_clover"].owner_id, "p_test")
        care = self.system.equestrian.book_care_service("horse_sahra", "grooming")
        self.assertEqual(care["cost"], "18.00")
        ride = self.system.equestrian.run_riding_session("horse_sahra", "p_test", "competition", instructor_id="inst_oliver")
        self.assertEqual(ride["tourism_bundle_id"], "valley_heritage_ride")

    def test_motorsports_teams_points_records_and_sponsorship(self) -> None:
        payout = self.system.motorsports.record_sponsor_payout("team_horizon", Decimal("0.25"))
        self.assertEqual(payout, money("3750.00"))
        maint = self.system.motorsports.perform_maintenance("team_horizon")
        self.assertEqual(maint, money("1200.00"))
        race = self.system.motorsports.run_race("spring_kart_open", "p_test", skill_level=88, tickets_sold=150, team_id="team_breeze_kart")
        self.assertEqual(race["position"], 1)
        self.assertEqual(self.system.motorsports.championship_points["p_test"], 25)
        self.assertEqual(race["ticket_revenue"], "3750.00")
        self.assertTrue(race["new_track_record"])

    def test_recreation_and_family_group_outings(self) -> None:
        cost = self.system.recreation.calculate_outing_cost("bowling", group_size=4, rent_equipment=True, family_discount=True)
        # (14 + 5) * 4 * 0.90 = 68.40
        self.assertEqual(cost, money("68.40"))
        outing = self.system.recreation.run_outing("paintball", "p_test", group_size=4, family_activity=True)
        self.assertFalse(outing["family_activity"])
        self.assertEqual(outing["fun_score"], 84)

    def test_weather_closures_capacity_and_bookings(self) -> None:
        alerts = self.system.env_ops.apply_weather_update("emerald_coast", "storm")
        self.assertTrue(alerts)
        self.assertEqual(alerts[0].politeness, "assertive")
        with self.assertRaises(RuntimeError):
            self.system.env_ops.create_booking("emerald_bay_center", "p_test", 1, 10, 25, 80, "storm")
        reopen = self.system.env_ops.apply_weather_update("emerald_coast", "clear")
        self.assertTrue(reopen)
        bk = self.system.env_ops.create_booking("emerald_bay_center", "p_test", 2, 10, 25, 80, "clear")
        self.assertEqual(bk.status, "confirmed")
        # Capacity overflow check
        allowed, cap_alert = self.system.env_ops.check_participation_allowed("emerald_bay_center", 10, 50, 25, 80, "clear")
        self.assertFalse(allowed)
        self.assertIsNotNone(cap_alert)
        assert cap_alert is not None
        self.assertEqual(cap_alert.politeness, "assertive")

    def test_acceptance_demo_and_delta_json_roundtrip(self) -> None:
        report = run_acceptance_demo(lang="fa")
        self.assertGreaterEqual(len(report["records"]), 6)
        self.assertGreaterEqual(len(report["tourism_bookings"]), 3)
        self.assertTrue(report["storm_alerts"])

        # Direct delta round-trip check
        baseline = self.system.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)
        self.system.run_full_lifecycle("p_test", "individual", "tennis", hour=10)
        self.system.run_full_lifecycle("p_test", "water", "kayaking", hour=11, coach_or_guide_id="coach_darya")
        delta_env = json.loads(json.dumps(self.system.save_delta_from(baseline)))
        reloaded = SportsIndividualOutdoorSystem.load_from_delta(baseline, delta_env)
        self.assertEqual(len(reloaded.lifecycle_records), 2)
        self.assertEqual(
            fmt_money(reloaded.characters["p_test"].wallet_balance),
            fmt_money(self.system.characters["p_test"].wallet_balance),
        )
        # Wrong schema version rejected
        bad = dict(baseline)
        bad["schema_version"] = 99
        with self.assertRaises(ValueError):
            SportsIndividualOutdoorSystem.from_dict(bad)

    def test_cli_smoke(self) -> None:
        self.assertEqual(run_cli(["--lang", "en", "list-individual"]), 0)
        self.assertEqual(run_cli(["--lang", "fa", "list-equestrian"]), 0)


if __name__ == "__main__":
    unittest.main()
