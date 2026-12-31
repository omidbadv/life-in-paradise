"""Comprehensive unit & integration tests for Package 04: health_insurance_wellbeing."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal

from health_insurance_wellbeing import (
    AccessContext,
    AccessRole,
    AccessibilityBroadcaster,
    AntiStigmaError,
    AuthorizationError,
    HealthDossier,
    HealthWellbeingWorld,
    SCHEMA_VERSION,
    language_direction,
    neutral_wellbeing_band,
    validate_non_stigmatizing_text,
)
from health_insurance_wellbeing.cli import (
    format_appointments_view,
    format_costs_view,
    format_insurance_view,
    format_status_view,
)
from health_insurance_wellbeing.demo import build_demo_world


class TestHealthInsuranceWellbeing(unittest.TestCase):
    def test_sighted_by_default(self) -> None:
        d = HealthDossier(character_id="sara")
        self.assertFalse(d.is_blind)
        world = HealthWellbeingWorld()
        w_dossier = world.register_character("mina")
        self.assertFalse(w_dossier.is_blind)

    def test_health_indicator_updates(self) -> None:
        d = HealthDossier(character_id="ali", age=28)
        initial = d.general_health_index
        # Strong routine with sports bonus
        high = d.update_daily_routine(
            sleep_quality=92.0,
            nutrition=90.0,
            physical_activity=88.0,
            environment_score=8.0,
            job_load_score=2.0,
            sports_bonus=9.0,
        )
        self.assertGreater(high, 75.0)
        self.assertGreater(d.sports_impact, 0.0)
        # Draining routine with poor sleep & heavy job load
        low = d.update_daily_routine(
            sleep_quality=25.0,
            nutrition=35.0,
            physical_activity=20.0,
            environment_score=-10.0,
            job_load_score=-14.0,
            sports_bonus=-2.0,
        )
        self.assertLess(low, high)
        self.assertLess(low, initial)
        self.assertGreater(d.rest_need, 30.0)

    def test_appointment_booking_and_recovery_cycle(self) -> None:
        world = HealthWellbeingWorld()
        dossier = world.register_character("reza", opening_bank_balance=Decimal("1000.00"))
        start_health = dossier.general_health_index

        evt = world.events.trigger_event(
            dossier=dossier,
            template_code="cloud_day_sluggishness",
            day=1,
            available_budget=Decimal("1000.00"),
            estimated_visit_cost=Decimal("120.00"),
        )
        self.assertEqual(evt.status, "active")
        self.assertLess(dossier.general_health_index, start_health)

        appt = world.events.book_appointment(
            character_id="reza",
            facility_id="clinic-central",
            service_type=evt.service_type,
            scheduled_day=1,
            related_event_id=evt.event_id,
        )
        visit = world.events.complete_appointment(appt.appointment_id, dossier=dossier, day=1)
        self.assertEqual(appt.status, "completed")
        self.assertTrue(evt.visit_completed)
        self.assertEqual(len(dossier.visit_history), 1)
        self.assertEqual(visit.related_event_id, evt.event_id)

        # Advance recovery days until resolved
        resolved = []
        for day in range(2, 6):
            resolved.extend(world.events.advance_recovery_day(dossier, current_day=day))
        self.assertEqual(evt.status, "resolved")
        self.assertEqual(len(resolved), 1)

    def test_confidentiality_and_unauthorized_access_blocked(self) -> None:
        world = HealthWellbeingWorld()
        world.register_character("nadia", authorized_guardians=["parent_1"])
        world.wellbeing.record_opt_in_visit("nadia", "ctr-central-wellbeing", "counseling_chat", day=1)

        # Owner can read both
        owner_ctx = AccessContext(actor_id="nadia", role=AccessRole.SELF)
        self.assertEqual(world.read_dossier_secure("nadia", owner_ctx)["character_id"], "nadia")
        self.assertEqual(len(world.read_wellbeing_secure("nadia", owner_ctx)["opt_in_visits"]), 1)

        # Unauthorized NPC blocked from both
        npc_ctx = AccessContext(actor_id="random_npc", role=AccessRole.NPC_PUBLIC)
        with self.assertRaises(AuthorizationError):
            world.read_dossier_secure("nadia", npc_ctx)
        with self.assertRaises(AuthorizationError):
            world.read_wellbeing_secure("nadia", npc_ctx)

        # Care team without explicit consent blocked from counseling
        care_no_consent = AccessContext(actor_id="staff_1", role=AccessRole.AUTHORIZED_CARE_TEAM, explicit_consent=False)
        with self.assertRaises(AuthorizationError):
            world.read_wellbeing_secure("nadia", care_no_consent)

        # Counselor with explicit consent allowed
        counselor_ok = AccessContext(actor_id="couns_1", role=AccessRole.AUTHORIZED_COUNSELOR, explicit_consent=True)
        self.assertEqual(world.read_wellbeing_secure("nadia", counselor_ok)["character_id"], "nadia")

        # Audit trail captured denials and approvals
        self.assertTrue(any(not e.allowed for e in world.guard.audit_log))
        self.assertTrue(any(e.allowed for e in world.guard.audit_log))

    def test_anti_stigmatization_guard_on_wellbeing_scores(self) -> None:
        for score in (5.0, 40.0, 65.0, 90.0):
            band = neutral_wellbeing_band(score)
            self.assertEqual(validate_non_stigmatizing_text(band.en), band.en)
            self.assertEqual(validate_non_stigmatizing_text(band.fa), band.fa)

        with self.assertRaises(AntiStigmaError):
            validate_non_stigmatizing_text("This character is unstable and broken")
        with self.assertRaises(AntiStigmaError):
            validate_non_stigmatizing_text("این شخصیت دیوانه است")

    def test_insurance_claim_deductible_cap_stacking_renewal_switch(self) -> None:
        world = HealthWellbeingWorld()
        world.register_character("kian", opening_bank_balance=Decimal("2000.00"))

        basic = world.insurance.enroll("kian", "plan-basic", start_day=1, duration_days=30)
        supp = world.insurance.enroll("kian", "plan-supp", start_day=1, duration_days=30)

        # Submit claim for 200.00 general_visit
        # Basic: deductible 30 -> eligible 170 * 0.70 = 119.00; remaining patient = 81.00
        # Supplemental: deductible 10 -> eligible 71 * 0.60 = 42.60; remaining patient = 38.40
        claim = world.insurance.submit_claim("kian", "general_visit", Decimal("200.00"), day=2)
        world.insurance.adjudicate_claim(claim.claim_id)

        self.assertEqual(claim.payout_breakdown[basic.contract_id], "119.00")
        self.assertEqual(claim.payout_breakdown[supp.contract_id], "42.60")
        self.assertEqual(claim.insurer_share, Decimal("161.60"))
        self.assertEqual(claim.patient_share, Decimal("38.40"))
        self.assertEqual(claim.insurer_share + claim.patient_share, Decimal("200.00"))

        # Test cap enforcement: submit huge inpatient claim exceeding basic cap
        big_claim = world.insurance.submit_claim(
            "kian", "inpatient", Decimal("5000.00"), day=3, contract_ids=[basic.contract_id]
        )
        world.insurance.adjudicate_claim(big_claim.claim_id)
        # Remaining basic cap was 1000.00 - 119.00 = 881.00
        self.assertEqual(big_claim.insurer_share, Decimal("881.00"))
        self.assertEqual(basic.payout_used, Decimal("1000.00"))

        # Renewal resets deductible_used and payout_used
        world.insurance.renew_contract(basic.contract_id, duration_days=30)
        self.assertEqual(basic.deductible_used, Decimal("0.00"))
        self.assertEqual(basic.payout_used, Decimal("0.00"))
        self.assertEqual(basic.end_day, 61)

        # Plan switching marks old switched and creates new active contract
        new_con = world.insurance.switch_plan(supp.contract_id, "plan-private", day=5, duration_days=30)
        self.assertEqual(supp.status, "switched")
        self.assertEqual(new_con.plan_id, "plan-private")
        self.assertEqual(new_con.status, "active")

    def test_payment_and_reimbursement_decimal_ledger(self) -> None:
        world = HealthWellbeingWorld()
        world.register_character("leila", district_id="central", opening_bank_balance=Decimal("500.00"))
        world.insurance.enroll("leila", "plan-private", start_day=1, duration_days=30)
        prem = world.insurance.plans["plan-private"].monthly_premium
        world.economy.pay_premium("leila", prem, day=1)
        self.assertEqual(world.economy.ledger.balance_of("leila"), Decimal("390.00"))

        res = world.run_care_and_claim_cycle("leila", "cloud_day_sluggishness", reimburse_after_approval=True)
        billed = Decimal(res["billed_amount"])
        claim = res["claim"]
        expected_balance = Decimal("390.00") - billed + claim.insurer_share
        self.assertEqual(world.economy.ledger.balance_of("leila"), expected_balance)
        self.assertEqual(claim.status, "reimbursed")

    def test_regional_health_equity_and_expansion(self) -> None:
        world = HealthWellbeingWorld()
        equity_before = world.economy.compute_health_equity_index()
        proposals = world.public_health.plan_underserved_expansion(world.economy)
        self.assertTrue(len(proposals) >= 1)
        self.assertEqual(proposals[0].district_id, "east_hills")

        world.public_health.apply_expansion(world.economy, "east_hills", new_facilities=2)
        equity_after = world.economy.compute_health_equity_index()
        self.assertGreater(equity_after, equity_before)

    def test_emergency_surge_and_recovery_plan(self) -> None:
        world = HealthWellbeingWorld()
        report = world.emergency.run_fictional_scenario("Harbor Festival Surge", incoming_load=30, primary_hospital_id="hosp-central")
        central = report["hospitals"]["hosp-central"]
        self.assertEqual(central["mode"], "surge")
        self.assertGreater(central["surge_capacity_added"], 0)
        self.assertTrue(len(report["recovery_plan"]) >= 3)

        world.emergency.execute_recovery_plan("hosp-central")
        recovered = world.emergency.hospitals["hosp-central"]
        self.assertEqual(recovered.surge_capacity_added, 0)
        self.assertEqual(recovered.mode, "normal")

    def test_delta_json_save_load_roundtrip(self) -> None:
        world = HealthWellbeingWorld()
        world.register_character("omid", opening_bank_balance=Decimal("1000.00"))
        world.insurance.enroll("omid", "plan-basic", start_day=1, duration_days=30)
        base_snapshot = world.to_dict()
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)

        # Mutate state
        world.day = 3
        world.run_care_and_claim_cycle("omid", "cloud_day_sluggishness", reimburse_after_approval=True)
        delta_env = world.export_delta(base_snapshot)
        delta_json = json.dumps(delta_env)
        base_json = json.dumps(base_snapshot)

        # Round-trip through JSON strings
        restored = HealthWellbeingWorld.from_delta(json.loads(base_json), json.loads(delta_json))
        self.assertEqual(restored.day, 3)
        self.assertEqual(restored.economy.ledger.balance_of("omid"), world.economy.ledger.balance_of("omid"))
        self.assertEqual(len(restored.dossiers["omid"].visit_history), 1)
        self.assertEqual(len(restored.insurance.claims), 1)

    def test_bilingual_fa_en_rtl_ltr_and_aria_live(self) -> None:
        self.assertEqual(language_direction("fa"), "rtl")
        self.assertEqual(language_direction("en"), "ltr")

        b = AccessibilityBroadcaster(default_lang="fa")
        ann = b.emit("test_event", en="Visit completed.", fa="مراجعه انجام شد.", politeness="assertive", day=1)

        html_fa = ann.render_aria_html("fa")
        html_en = ann.render_aria_html("en")
        self.assertIn('lang="fa"', html_fa)
        self.assertIn('dir="rtl"', html_fa)
        self.assertIn('aria-live="assertive"', html_fa)
        self.assertIn('lang="en"', html_en)
        self.assertIn('dir="ltr"', html_en)

        # CLI formatting check
        demo = build_demo_world()
        ctx = AccessContext(actor_id="aria", role=AccessRole.SELF)
        self.assertIn("dir" if False else "rtl", format_status_view(demo, "aria", ctx, lang="fa"))
        self.assertIn("ltr", format_status_view(demo, "aria", ctx, lang="en"))
        self.assertIn("aria", format_insurance_view(demo, "aria", ctx, lang="en"))
        self.assertIn("apt-", format_appointments_view(demo, "aria", ctx, lang="en"))
        self.assertIn("Bank Balance", format_costs_view(demo, "aria", ctx, lang="en"))


if __name__ == "__main__":
    unittest.main()
