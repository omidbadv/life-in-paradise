"""Comprehensive tests for global_travel_immigration (Sections A–H)."""

from __future__ import annotations

import io
import json
import unittest
from decimal import Decimal

from global_travel_immigration import (
    CAREER_ROLES,
    CitizenProfile,
    GlobalTravelImmigrationSystem,
    SCHEMA_VERSION,
    make_aria_announcement,
    render_html_aria_snippet,
    t,
    text_direction,
)
from global_travel_immigration.cli import run_cli
from global_travel_immigration.demo import run_end_to_end_demo


class TestGlobalTravelImmigration(unittest.TestCase):
    def setUp(self) -> None:
        self.sim = GlobalTravelImmigrationSystem()
        self.player = CitizenProfile(
            citizen_id="cit_01",
            full_name="Test Citizen",
            origin_country_id="AUR",
            current_country_id="AUR",
            current_city_id="aur_sol",
            languages=["en", "fa"],
            funds=Decimal("40000.00"),
            currency="AUR",
        )
        self.sim.register_citizen(self.player)

    def test_sighted_by_default(self) -> None:
        self.assertFalse(self.player.is_blind)

    def test_section_a_travel_planning_booking_stamps_memories(self) -> None:
        matches = self.sim.travel.search_destinations("novapolis")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["city_id"], "ver_nov")

        lt = self.sim.travel.get_local_time("ver_nov")
        self.assertIn("VST", lt["timezone_name"])

        quotes = self.sim.travel.compare_transport_modes("aur_sol", "ver_nov")
        self.assertEqual(len(quotes), 4)
        self.assertIsInstance(Decimal(quotes[0]["cost"]), Decimal)

        ticket = self.sim.travel.book_ticket(self.player, "ver_nov", mode="air", departure_day=1, purpose="tourism")
        booking = self.sim.travel.book_accommodation(self.player, "ver_nov", nights=3, check_in_day=1)
        itinerary = self.sim.travel.save_itinerary(
            self.player, "ver_nov", "tourism", ["Museum", "Harbor"], ticket.ticket_id, booking.booking_id
        )
        res = self.sim.travel.execute_trip(self.player, ticket.ticket_id, day=1, create_memory=True)

        self.assertEqual(self.player.current_city_id, "ver_nov")
        self.assertEqual(res["exit_stamp"].direction, "exit")
        self.assertEqual(res["entry_stamp"].direction, "entry")
        self.assertIsNotNone(res["memory"])
        self.assertGreater(itinerary.tourism_score, Decimal("0.00"))
        self.assertGreater(self.sim.travel.tourism_revenue_by_city["ver_nov"], Decimal("0.00"))

    def test_section_b_permit_lifecycle(self) -> None:
        # Missing docs -> more_docs_requested -> resubmit -> approve -> extend
        app = self.sim.permits.submit_application(
            self.player, "VER", "work", ["fictional_pass", "guild_offer_letter"], current_day=1
        )
        self.assertEqual(app.status, "more_docs_requested")
        self.assertIn("skill_dossier", app.missing_documents)

        self.sim.permits.resubmit_documents(app.app_id, ["skill_dossier"])
        self.assertEqual(app.status, "submitted")

        self.sim.permits.review_application(app.app_id, current_day=10)
        self.assertEqual(app.status, "approved")
        old_expiry = app.valid_until_day

        self.sim.permits.extend_permit(app.app_id, self.player, extra_days=90)
        self.assertEqual(app.status, "extended")
        self.assertEqual(app.valid_until_day, old_expiry + 90)
        self.assertEqual(app.extensions_count, 1)

        # Reject path via invalid fictional document
        bad_citizen = CitizenProfile(
            citizen_id="cit_bad",
            full_name="Expired Pass",
            origin_country_id="AUR",
            current_country_id="AUR",
            current_city_id="aur_sol",
            funds=Decimal("5000.00"),
            fictional_passport_valid=False,
        )
        rej = self.sim.permits.submit_application(
            bad_citizen, "VER", "tourist", ["fictional_pass", "itinerary_sheet", "stay_booking"], current_day=1
        )
        self.assertEqual(rej.status, "rejected")
        self.assertGreaterEqual(len(self.sim.permits.archive), 1)

    def test_section_c_immigration_residency_lifecycle(self) -> None:
        dossier = self.sim.immigration.grant_residency(
            self.player, "VER", "ver_nov", "investment_residency", entry_day=5, investment_amount=Decimal("25000.00")
        )
        self.assertEqual(dossier.status, "active")
        self.assertEqual(dossier.investment_amount, Decimal("25000.00"))

        self.sim.immigration.register_address(dossier.dossier_id, "12 Civic Plaza", Decimal("1100.00"), day=6)
        self.assertEqual(dossier.registered_address, "12 Civic Plaza")

        self.sim.immigration.renew_residency(dossier.dossier_id, self.player, extra_days=365, day=200)
        self.assertEqual(dossier.status, "renewed")

        self.sim.immigration.switch_residency_type(dossier.dossier_id, "long_term_residency", day=210, citizen=self.player)
        self.assertEqual(dossier.residency_type, "long_term_residency")

        third = self.sim.immigration.onward_migrate(
            dossier.dossier_id, self.player, "NRD", "nrd_fjord", "work_migration", day=250
        )
        self.assertEqual(dossier.status, "onward_migrated")
        self.assertEqual(third.country_id, "NRD")
        self.assertEqual(self.player.current_country_id, "NRD")

        self.sim.immigration.return_to_origin(third.dossier_id, self.player, day=300)
        self.assertEqual(third.status, "returned_home")
        self.assertEqual(self.player.current_country_id, "AUR")

    def test_section_d_autonomous_npc_migration_market_impacts(self) -> None:
        self.sim.npc_migration.seed_default_cohorts()
        nov_before = self.sim.world.get_city("ver_nov")
        pop_before = nov_before.population
        hd_before = nov_before.housing_demand
        ls_before = nov_before.labor_supply

        step = self.sim.npc_migration.step_migration(day=10, allow_return=False)
        self.assertGreater(step["moved"], 0)
        self.assertGreater(nov_before.population, pop_before)
        self.assertGreater(nov_before.housing_demand, hd_before)
        self.assertGreater(nov_before.labor_supply, ls_before)

    def test_section_e_expat_life_and_adaptation(self) -> None:
        p = self.sim.expat_life.onboard_citizen(self.player, "ver_nov")
        start_score = p.cultural_adaptation_score
        self.sim.expat_life.complete_orientation(self.player.citizen_id)
        self.sim.expat_life.open_bank_account(self.player.citizen_id)
        self.sim.expat_life.activate_transit_pass(self.player)
        self.sim.expat_life.attend_language_training(self.player, "de")
        self.sim.expat_life.join_social_group(self.player.citizen_id, "Harbor Runners")
        self.sim.expat_life.join_cultural_association(self.player.citizen_id, "Global Arts Society")
        self.sim.expat_life.attend_community_event(self.player.citizen_id, "Autumn Fair", "Arman S.")
        self.assertGreater(p.cultural_adaptation_score, start_score)
        self.assertIn("Arman S.", p.relationships)

    def test_section_f_international_education(self) -> None:
        enr = self.sim.intl_education.admit_student(
            self.player, "ver_nov", "Novapolis University", "Master of Global Governance", Decimal("5000.00")
        )
        self.assertTrue(enr.exchange_agreement_used)
        self.sim.intl_education.award_scholarship(enr.enrollment_id, "Global Merit", Decimal("1500.00"), "merit")
        self.assertEqual(enr.net_tuition(), Decimal("3500.00"))
        self.sim.intl_education.onboard_and_assign_dorm(enr.enrollment_id)
        self.sim.intl_education.complete_language_prep(enr.enrollment_id)
        self.sim.intl_education.transfer_credits(enr.enrollment_id, 30)
        self.assertGreater(enr.credits_transferred, 0)
        self.sim.intl_education.graduate(enr.enrollment_id, self.player)
        self.sim.intl_education.choose_post_study_pathway(enr.enrollment_id, "post_study_job")
        self.assertEqual(enr.status, "post_study_job")

    def test_section_g_all_eleven_international_careers(self) -> None:
        self.assertEqual(len(CAREER_ROLES), 11)
        roles_fa = self.sim.careers.list_roles(locale="fa")
        self.assertEqual(len(roles_fa), 11)
        for role_key in CAREER_ROLES:
            assignment = self.sim.careers.hire_citizen(self.player, role_key, "ver_nov", start_day=1)
            self.assertIsInstance(assignment.annual_salary, Decimal)
            self.assertGreater(assignment.annual_salary, Decimal("0.00"))

    def test_section_h_end_to_end_demo(self) -> None:
        res = run_end_to_end_demo("en")
        self.assertEqual(res["permit"]["status"], "approved")
        self.assertEqual(res["dossier"]["status"], "active")
        self.assertIsNotNone(res["dossier"]["registered_address"])
        self.assertEqual(res["job"]["role_key"], "cross_border_project_manager")
        self.assertGreater(res["novapolis_after"]["population"], res["novapolis_before"]["population"])
        self.assertGreater(res["novapolis_after"]["housing_demand"], res["novapolis_before"]["housing_demand"])
        self.assertGreater(res["novapolis_after"]["labor_supply"], res["novapolis_before"]["labor_supply"])

    def test_delta_json_save_load_round_trip(self) -> None:
        base = self.sim.to_dict()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)

        self.sim.current_day = 42
        self.sim.travel.book_ticket(self.player, "ver_nov", mode="rail", departure_day=42)
        delta_env = self.sim.compute_delta_from(base)
        self.assertEqual(delta_env["schema_version"], 1)

        reloaded = GlobalTravelImmigrationSystem.from_delta(base, delta_env)
        self.assertEqual(reloaded.current_day, 42)
        self.assertEqual(len(reloaded.travel.tickets), 1)
        self.assertEqual(reloaded.travel.tickets[0].mode, "rail")

        full_json = reloaded.to_json()
        restored = GlobalTravelImmigrationSystem.from_json(full_json)
        self.assertEqual(restored.schema_version, SCHEMA_VERSION)
        self.assertEqual(restored.citizens["cit_01"].is_blind, False)
        self.assertEqual(json.loads(full_json)["schema_version"], 1)

    def test_bilingual_rtl_ltr_aria_live_and_cli(self) -> None:
        self.assertEqual(text_direction("fa"), "rtl")
        self.assertEqual(text_direction("en"), "ltr")

        ann_fa = make_aria_announcement(t("app_title", "fa"), locale="fa", politeness="assertive")
        self.assertEqual(ann_fa["dir"], "rtl")
        self.assertEqual(ann_fa["aria-live"], "assertive")
        snippet = render_html_aria_snippet(ann_fa)
        self.assertIn('dir="rtl"', snippet)
        self.assertIn('aria-live="assertive"', snippet)

        outputs = []
        inputs = iter(["1", "nov", "5", "0"])
        rc = run_cli(locale="en", input_fn=lambda _: next(inputs), printer=outputs.append)
        self.assertEqual(rc, 0)
        joined = "\n".join(outputs)
        self.assertIn("dir=ltr", joined)
        self.assertIn("dir=rtl", joined)


if __name__ == "__main__":
    unittest.main()
