"""Comprehensive unittest suite for Package 06: sports_integration."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from sports_integration import (
    ALL_FACILITY_TYPES,
    ACTIVITY_EFFECTS,
    AthleteProfile,
    AthleticsLeagueManager,
    CharacterState,
    CoachProfile,
    DeveloperDashboards,
    EcosystemBridge,
    EducationLaborAdapter,
    HealthEconomyAdapter,
    PublicRecreationManager,
    ResearchTechAdapter,
    RoleBasedNPCScheduler,
    RoleNPC,
    SCHEMA_VERSION,
    SportsClub,
    SportsInfrastructureManager,
    UnifiedAccessibilityManager,
    UnifiedPersistenceManager,
    money,
    run_acceptance_scenario,
    run_benchmark,
)
from sports_integration.cli import main as cli_main


class TestSportsInfrastructure(unittest.TestCase):
    def test_facilities_membership_equipment_and_maintenance(self) -> None:
        mgr = SportsInfrastructureManager()
        mgr.seed_default_city_facilities()
        self.assertEqual(mgr.summary()["facility_types_covered"], len(ALL_FACILITY_TYPES))

        fee = mgr.enroll_member("fac_gym", "u_1")
        self.assertEqual(fee, money("35.00"))
        self.assertEqual(mgr.revenue_collected, money("35.00"))

        new_qty = mgr.add_equipment("fac_gym", "treadmill", 3)
        self.assertEqual(new_qty, 15)

        ticket = mgr.create_maintenance_ticket("fac_pool", "Pump leak", "450.00", severity="high")
        self.assertEqual(mgr.facilities["fac_pool"].condition_score, 65)
        mgr.resolve_ticket(ticket.ticket_id, "410.50")
        self.assertEqual(mgr.facilities["fac_pool"].condition_score, 100)
        self.assertEqual(mgr.maintenance_spend, money("410.50"))
        self.assertEqual(mgr.summary()["open_maintenance_tickets"], 0)


class TestAthletesAndLeagues(unittest.TestCase):
    def test_league_ranking_contract_transfer_and_retirement(self) -> None:
        mgr = AthleticsLeagueManager()
        mgr.register_coach(CoachProfile("c1", "Ali", "soccer", certification_level=2))
        mgr.register_club(SportsClub("club_a", "Paradise FC", "soccer", money("50000.00"), coach_id="c1"))
        mgr.register_club(SportsClub("club_b", "Coastal FC", "soccer", money("60000.00")))

        ath = AthleteProfile("a1", "Reza", "soccer", club_id="club_a", is_player=True, skill_level=55)
        self.assertFalse(ath.is_blind)
        mgr.register_athlete(ath)

        mgr.set_training_plan("a1", "endurance", "varsity")
        self.assertGreater(ath.fitness, 75)

        contract = mgr.sign_contract("a1", "club_a", "2600.00", "1000.00", 12)
        self.assertEqual(contract.total_value(), money("32200.00"))
        self.assertEqual(ath.career_stage, "pro")

        paid = mgr.pay_monthly_salaries()
        self.assertEqual(paid, money("2600.00"))
        self.assertEqual(ath.total_income, money("3600.00"))

        mgr.transfer_athlete("a1", "club_b", "5000.00", "3000.00")
        self.assertEqual(ath.club_id, "club_b")
        self.assertEqual(mgr.transfer_fees_volume, money("5000.00"))

        mgr.record_match("city_league", "club_b", "club_a", 3, 1)
        rankings = mgr.get_rankings("city_league")
        self.assertEqual(rankings[0].club_id, "club_b")
        self.assertEqual(rankings[0].points, 3)

        mgr.retire_athlete("a1", transition_to_coach=True)
        self.assertTrue(ath.retired)
        self.assertIn("coach_a1", mgr.coaches)


class TestPublicRecreation(unittest.TestCase):
    def test_activity_logging_impacts_vitals(self) -> None:
        player = CharacterState("p1", "Mina", health=70, energy=80, stress=50)
        self.assertFalse(player.is_blind)
        rec = PublicRecreationManager()
        self.assertGreaterEqual(len(ACTIVITY_EFFECTS), 11)

        entry = rec.log_activity(player, "swimming", duration_minutes=45)
        self.assertGreater(player.health, 70)
        self.assertLess(player.energy, 80)
        self.assertLess(player.stress, 50)
        self.assertEqual(len(player.sports_activities), 1)
        self.assertEqual(entry.activity_type, "swimming")

        ev = rec.schedule_city_event("Spring Run", "دو بهاره", "running", participants=250)
        self.assertEqual(ev["participants"], 250)


class TestEcosystemBridges(unittest.TestCase):
    def test_protocol_conformance_and_three_bridges(self) -> None:
        bridge = EcosystemBridge()
        self.assertIsInstance(bridge.education, EducationLaborAdapter)
        self.assertIsInstance(bridge.health, HealthEconomyAdapter)
        self.assertIsInstance(bridge.research, ResearchTechAdapter)

        p = CharacterState("p2", "Sara", cash=money("1000.00"), insurance_active=True)

        # Education -> Labor
        bridge.education.enroll_university(p, "Data Science")
        bridge.education.assign_internship(p, "Civic AI", money("500.00"))
        bridge.education.graduate(p, "BSc Data Science", {"analytics": 70})
        offer = bridge.education.evaluate_job_offer(p, "Data Analyst", money("4000.00"), "BSc Data Science")
        self.assertTrue(offer["eligible"])
        self.assertGreater(Decimal(offer["offered_salary"]), Decimal("4000.00"))
        bridge.education.toggle_part_time_study(p, True)
        bridge.education.retrain_for_career(p, "robotics", 12)
        self.assertGreater(bridge.education.specialist_shortage_impact(100, 60), Decimal("1.00"))
        self.assertEqual(bridge.education.university_economic_growth(10), money("185000.00"))

        # Health -> Economy
        bridge.health.allocate_hospital_budget("h1", money("500000.00"))
        claim = bridge.health.process_insurance_claim(p, money("200.00"), Decimal("0.80"))
        self.assertEqual(claim["insurance_covered"], "160.00")
        self.assertEqual(claim["patient_paid"], "40.00")
        bridge.health.book_clinic_appointment(p.character_id, "cl1", "Checkup")
        bridge.health.assign_healthcare_staff("st1", "nurse", money("4200.00"))
        self.assertEqual(bridge.health.update_pharmacy_stock("bandage", 25), 325)
        self.assertEqual(bridge.health.supply_equipment("mri_part", 2, money("1500.00")), money("3000.00"))
        self.assertEqual(bridge.health.evaluate_capacity(10000, 30)["status"], "adequate")
        self.assertIn("recommended_action", bridge.health.link_health_to_needs(p))
        self.assertGreater(bridge.health.compute_facility_transit_access("h1", 4.0)["transit_eta_minutes"], 0)
        self.assertEqual(bridge.health.dispatch_ems("h1", "critical")["eta_minutes"], 6)
        rep = bridge.health.city_health_economy_report()
        self.assertEqual(rep["ems_dispatches"], 1)

        # Research -> Tech
        bridge.research.register_research_center("rc1", "u1", money("90000.00"))
        bridge.research.launch_project(p, "pr1", "Smart Mobility", money("15000.00"))
        bridge.research.publish_output("pr1", "Urban Transit Paper", "paradise_press")
        pat = bridge.research.file_patent(p, "pr1", "Routing Engine")
        cmp = bridge.research.launch_company(p, pat["patent_id"], "RouteLab", money("80000.00"), hires=4)
        bridge.research.link_library_resource("Routing", "university")
        bridge.research.announce_science_event("Innovation Fair", "city_tv")
        self.assertEqual(cmp["employees_hired"], 4)
        self.assertEqual(bridge.research.summary()["patents"], 1)


class TestNPCRolesAI(unittest.TestCase):
    def test_anti_contradiction_and_distant_cohort(self) -> None:
        sched = RoleBasedNPCScheduler()
        doc = RoleNPC("d1", "Dr. K", "doctor", energy=20)
        ath = RoleNPC("a1", "Nima", "athlete", energy=85)
        sched.register_npc(doc)
        sched.register_npc(ath)
        sched.register_distant_cohort("student", 2000)

        res = sched.tick_hour(10)
        self.assertEqual(doc.current_action, "rest")  # low-energy override
        self.assertEqual(ath.current_action, "team_training")
        self.assertEqual(res["distant_cohorts_updated"], 1)
        self.assertEqual(res["simulated_distant_population"], 2000)

        sched.record_group_interaction("d1", "a1", "recovery_advice")
        self.assertIn("Nima:recovery_advice", doc.last_group_interaction or "")


class TestAccessibilityManager(unittest.TestCase):
    def test_priority_antispam_rate_volume_backstack_and_rtl(self) -> None:
        a11y = UnifiedAccessibilityManager(lang="fa", image_free_mode=True, throttle_seconds=5.0)
        a11y.configure_speech(rate=1.25, volume=0.8)
        meta = a11y.screen_reader_metadata()
        self.assertTrue(meta["nvda_compatible"])
        self.assertFalse(meta["custom_tts_forced"])
        self.assertEqual(meta["dir"], "rtl")
        self.assertEqual(meta["speech_rate"], 1.25)
        self.assertEqual(meta["volume"], 0.8)

        first = a11y.announce("Updated", priority="normal", category="status", now=10.0)
        dup = a11y.announce("Updated", priority="normal", category="status", now=11.0)
        urgent = a11y.announce("Emergency!", priority="assertive", category="alert", now=11.0)
        self.assertIsNotNone(first)
        self.assertIsNone(dup)  # suppressed by anti-spam throttle
        self.assertIsNotNone(urgent)

        popped = a11y.pop_next_announcement()
        assert popped is not None
        self.assertEqual(popped["aria_live"], "assertive")
        self.assertEqual(popped["dir"], "rtl")

        a11y.navigate_to("sports")
        a11y.navigate_to("facilities")
        self.assertEqual(a11y.go_back(), "sports")
        page = a11y.paginate_items([f"i{n}" for n in range(12)], page=2, page_size=5)
        self.assertEqual(len(page["items"]), 5)
        self.assertIn("حالت متنی بدون تصویر", a11y.generate_audio_guide("ورزش", ["باشگاه", "استخر"]))


class TestPersistenceAndDashboards(unittest.TestCase):
    def test_v0_migration_delta_and_corruption_recovery(self) -> None:
        pm = UnifiedPersistenceManager(schema_version=SCHEMA_VERSION)
        legacy_v0 = {
            "schema_version": 0,
            "player": {"character_id": "leg_1", "name": "Legacy", "money": "250.5"},
            "degrees": ["BSc Physics"],
            "skills": {"math": 80},
            "insurance_contracts": [{"plan": "basic"}],
        }
        self.assertTrue(pm.is_backward_compatible(legacy_v0))
        migrated = pm.migrate_snapshot(legacy_v0)
        self.assertEqual(migrated["schema_version"], 1)
        self.assertFalse(migrated["character"]["is_blind"])
        self.assertEqual(migrated["character"]["cash"], "250.50")

        updated = pm.build_snapshot(character={**migrated["character"], "cash": "999.00"})
        delta = pm.compute_delta(migrated, updated)
        reapplied = pm.apply_delta(migrated, delta)
        self.assertEqual(reapplied["character"]["cash"], "999.00")

        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "save.json"
            pm.save_to_file(migrated, save_path)
            # Save a second time to create .bak, then corrupt primary file
            pm.save_to_file(updated, save_path)
            save_path.write_text("{corrupted json!!!", encoding="utf-8")
            recovered_data, recovered = pm.load_with_recovery(save_path)
            self.assertTrue(recovered)
            self.assertEqual(recovered_data["schema_version"], 1)

    def test_four_dashboards_export_json_and_markdown(self) -> None:
        res = run_acceptance_scenario()
        bridge = EcosystemBridge()
        fac = SportsInfrastructureManager()
        fac.seed_default_city_facilities()
        ath = AthleticsLeagueManager()
        rec = PublicRecreationManager()
        dash = DeveloperDashboards(bridge, fac, ath, rec, lang="fa")
        for name in ("education", "health", "science_tech", "sports"):
            parsed = json.loads(dash.export_json(name))
            self.assertEqual(parsed["aria_live"], "polite")
            self.assertEqual(parsed["dir"], "rtl")
            md = dash.export_markdown(name)
            self.assertIn('dir="rtl"', md)
        self.assertTrue(res["data_integrity_ok"])


class TestAcceptanceAndBenchmarks(unittest.TestCase):
    def test_end_to_end_acceptance_and_benchmarks(self) -> None:
        res = run_acceptance_scenario()
        self.assertTrue(res["data_integrity_ok"])
        self.assertFalse(res["recovered_from_backup"])
        self.assertGreater(res["save_size_bytes"], 500)

        bench = run_benchmark(ticks=240, active_npcs=40, distant_population=5000)
        self.assertLess(bench["cpu_time_ms"], 5000.0)
        self.assertLess(bench["ram_peak_kb"], 16384.0)
        self.assertGreater(bench["save_size_bytes"], 200)

    def test_cli_entry_points(self) -> None:
        self.assertEqual(cli_main(["--lang", "en", "--action", "menu"]), 0)
        self.assertEqual(cli_main(["--lang", "fa", "--action", "benchmark"]), 0)


if __name__ == "__main__":
    unittest.main()
