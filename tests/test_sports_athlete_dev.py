"""Comprehensive unittest suite for ``sports_athlete_dev`` (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
import json
import unittest

from sports_athlete_dev import (
    AcademyType,
    AdapterRegistry,
    AthleteProfile,
    AthleticSkillSet,
    Coach,
    CoreSkillKey,
    HealthReadinessState,
    Language,
    LicenseTier,
    LifecycleStage,
    ORDERED_STAGES,
    PathwayStage,
    ProCareer,
    ProgressionPathway,
    RESTRICTION_THRESHOLD,
    SCHEMA_VERSION,
    TrainingCycleManager,
    apply_delta,
    build_default_academies,
    build_default_staff,
    compute_delta,
    format_aria_announcement,
    found_personal_academy,
    render_aria_html_span,
    text_direction,
)
from sports_athlete_dev.cli import SportsAthleteCLI
from sports_athlete_dev.demo import run_acceptance_demo


class TestSportsAthleteDev(unittest.TestCase):
    def test_athlete_profile_sighted_default_and_decimal_income(self) -> None:
        athlete = AthleteProfile(name="Nima", age=19, discipline="football")
        self.assertFalse(athlete.is_blind)
        self.assertEqual(athlete.total_income, Decimal("0.00"))
        athlete.record_income("1234.50", "stipend")
        athlete.record_income(Decimal("0.55"), "bonus")
        self.assertEqual(athlete.total_income, Decimal("1235.05"))
        athlete.join_club("Paradise FC")
        athlete.add_personal_record("5km Run", "16:20")
        self.assertEqual(athlete.club_history, ["Paradise FC"])
        self.assertEqual(len(athlete.personal_records), 1)

        snap = athlete.to_dict()
        self.assertEqual(snap["schema_version"], SCHEMA_VERSION)
        restored = AthleteProfile.from_dict(snap)
        self.assertEqual(restored.athlete_id, athlete.athlete_id)
        self.assertEqual(restored.total_income, Decimal("1235.05"))
        self.assertFalse(restored.is_blind)

    def test_all_10_core_skills_and_prerequisites(self) -> None:
        skills = AthleticSkillSet()
        self.assertEqual(len(skills.skills), 10)
        for key in CoreSkillKey:
            self.assertIn(key.value, skills.skills)

        # Discipline-specific requires motor_coordination >= 2 and focus >= 2
        skills.add_xp(CoreSkillKey.DISCIPLINE_SPECIFIC, 150.0, auto_upgrade=True)
        self.assertEqual(skills.get(CoreSkillKey.DISCIPLINE_SPECIFIC).level, 1)
        eligible, reasons = skills.can_upgrade(CoreSkillKey.DISCIPLINE_SPECIFIC)
        self.assertFalse(eligible)
        self.assertTrue(len(reasons) >= 1)

        # Satisfy prereqs and verify upgrade succeeds
        skills.add_xp(CoreSkillKey.BALANCE, 120.0)
        skills.add_xp(CoreSkillKey.MOTOR_COORDINATION, 120.0)
        skills.add_xp(CoreSkillKey.FOCUS, 120.0)
        res = skills.upgrade(CoreSkillKey.DISCIPLINE_SPECIFIC)
        self.assertTrue(res["upgraded"])
        self.assertEqual(skills.get(CoreSkillKey.DISCIPLINE_SPECIFIC).level, 2)
        self.assertGreater(skills.overall_performance_score(), 10.0)

        # Delta JSON round-trip on skills
        old_skills = AthleticSkillSet()
        delta = skills.diff_from(old_skills)
        rebuilt = AthleticSkillSet.apply_delta(old_skills, delta)
        self.assertEqual(
            rebuilt.get(CoreSkillKey.DISCIPLINE_SPECIFIC).level,
            skills.get(CoreSkillKey.DISCIPLINE_SPECIFIC).level,
        )

    def test_all_13_academy_types_and_decimal_revenue(self) -> None:
        academies = build_default_academies()
        self.assertEqual(len(academies), 13)
        expected_types = set(AcademyType)
        self.assertEqual(set(academies.keys()), expected_types)

        football = academies[AcademyType.FOOTBALL]
        fee = football.enroll_athlete("ath_100", age=18, months_prepaid=2)
        self.assertEqual(fee, Decimal("700.00"))
        self.assertEqual(football.total_revenue, Decimal("700.00"))
        extra = football.collect_tuition("ath_100", months=1)
        self.assertEqual(extra, Decimal("350.00"))
        self.assertEqual(football.total_revenue, Decimal("1050.00"))

        personal = found_personal_academy(
            founder_athlete_id="ath_100",
            name_en="Nima Academy",
            name_fa="آکادمی نیما",
        )
        self.assertEqual(personal.founder_athlete_id, "ath_100")

        restored = type(football).from_dict(football.to_dict())
        self.assertEqual(restored.total_revenue, Decimal("1050.00"))

    def test_full_training_lifecycle_and_adapters(self) -> None:
        adapters = AdapterRegistry()
        athlete = AthleteProfile(name="Kian", age=18, discipline="football")
        skills = AthleticSkillSet()
        health = HealthReadinessState(athlete_id=athlete.athlete_id)
        academy = build_default_academies()[AcademyType.FOOTBALL]
        coach = build_default_staff()[0]
        cycle = TrainingCycleManager(athlete_id=athlete.athlete_id)

        enroll_res = cycle.enroll(athlete, academy, months_prepaid=1, adapters=adapters)
        self.assertTrue(enroll_res["enrolled"])
        self.assertEqual(cycle.stage, LifecycleStage.ENROLLED)
        self.assertEqual(len(adapters.infrastructure.bookings), 1)

        cycle.run_placement_test(skills)
        self.assertEqual(cycle.stage, LifecycleStage.PLACEMENT_TESTED)
        cycle.perform_initial_assessment(athlete, skills)
        self.assertEqual(cycle.stage, LifecycleStage.ASSESSED)
        cycle.assign_coach(coach)
        self.assertEqual(cycle.stage, LifecycleStage.COACH_ASSIGNED)
        cycle.create_training_plan()
        self.assertEqual(cycle.stage, LifecycleStage.PLAN_CREATED)

        solo = cycle.run_solo_practice(athlete, skills, health, CoreSkillKey.ENDURANCE)
        self.assertTrue(solo["completed"])
        grp = cycle.run_group_practice(athlete, skills, health, coach=coach)
        self.assertTrue(grp["completed"])
        self.assertEqual(cycle.stage, LifecycleStage.IN_TRAINING)

        for key in CoreSkillKey:
            skills.add_xp(key, 200.0)
        exam = cycle.take_skill_exam(athlete, skills, pass_threshold=15.0)
        self.assertTrue(exam["passed"])
        self.assertEqual(cycle.stage, LifecycleStage.EXAM_PASSED)

        cycle.promote_level(athlete, skills)
        self.assertEqual(cycle.stage, LifecycleStage.PROMOTED)
        cert = cycle.issue_certificate(athlete)
        self.assertEqual(cert.athlete_id, athlete.athlete_id)
        self.assertEqual(cycle.stage, LifecycleStage.CERTIFIED)

        cycle.enter_competition(athlete, skills, "City Open", adapters=adapters)
        self.assertEqual(cycle.stage, LifecycleStage.COMPETITION_ENTERED)
        self.assertEqual(len(adapters.leagues_pro.registrations), 1)

        referral = cycle.refer_to_pro_club(athlete, skills, "Metro FC", adapters=adapters)
        self.assertEqual(cycle.stage, LifecycleStage.REFERRED_TO_PRO_CLUB)
        self.assertIn("referral_id", referral)
        self.assertEqual(len(adapters.leagues_pro.referrals), 1)

    def test_coaches_contracts_evaluation_promotion_and_collaboration(self) -> None:
        staff = build_default_staff()
        c1, c2 = staff[0], staff[1]
        self.assertFalse(c1.is_blind)
        contract = c1.hire("Paradise Academy", months_duration=12, salary=Decimal("4000.00"))
        self.assertTrue(contract.active)
        self.assertEqual(contract.monthly_salary, Decimal("4000.00"))

        c1.evaluate(4.5, "Great structure")
        c1.evaluate(4.9, "Excellent athlete feedback")
        self.assertEqual(c1.average_rating(), 4.7)

        before_mult = c1.training_effectiveness_multiplier()
        c1.collaborate_with(c2)
        self.assertIn(c2.coach_id, c1.collaborator_ids)
        self.assertIn(c1.coach_id, c2.collaborator_ids)
        self.assertGreater(c1.training_effectiveness_multiplier(), before_mult)

        promo = c1.promote(Decimal("10.00"))
        self.assertEqual(promo["new_salary"], Decimal("4400.00"))
        self.assertEqual(c1.license_tier, LicenseTier.PRO_LICENSE)

        restored = Coach.from_dict(c1.to_dict())
        self.assertEqual(restored.monthly_salary, Decimal("4400.00"))

    def test_pro_career_decimal_finances_and_coaching_transition(self) -> None:
        adapters = AdapterRegistry()
        athlete = AthleteProfile(name="Mina", age=22, discipline="tennis")
        career = ProCareer(athlete_id=athlete.athlete_id)

        career.sign_contract(athlete, "Royal Club", "10000.00", "2500.00", duration_months=24)
        career.pay_monthly_salary(athlete, months=3, include_bonus=True)
        self.assertEqual(career.salary_earned, Decimal("30000.00"))
        self.assertEqual(career.bonuses_earned, Decimal("2500.00"))

        career.record_competition_result(
            athlete, "Grand Cup", placement=1, prize_money="15000.00", adapters=adapters
        )
        career.sign_sponsorship(athlete, "AceGear", "8000.00")
        career.sign_ad_endorsement(athlete, "PeakDrink", "4500.00")
        self.assertEqual(career.total_career_earnings(), Decimal("60000.00"))
        self.assertEqual(athlete.total_income, Decimal("60000.00"))
        self.assertEqual(len(career.honors_awards), 1)
        self.assertEqual(len(adapters.leagues_pro.payouts), 1)

        career.transfer_club(athlete, "Global Stars", "14000.00", "4000.00", duration_months=18)
        self.assertEqual(len(career.past_contracts), 1)
        self.assertEqual(career.active_contract.club_name, "Global Stars")

        new_coach = career.transition_to_coaching(athlete, monthly_salary="5500.00")
        self.assertTrue(career.retired)
        self.assertIsNone(career.active_contract)
        self.assertEqual(career.transitioned_to_coach_id, new_coach.coach_id)

        restored = ProCareer.from_dict(career.to_dict())
        self.assertEqual(restored.total_career_earnings(), Decimal("60000.00"))

    def test_health_fatigue_guardrails_and_recovery(self) -> None:
        adapters = AdapterRegistry()
        athlete = AthleteProfile(name="Omid", age=20, discipline="athletics")
        skills = AthleticSkillSet()
        health = HealthReadinessState(athlete_id=athlete.athlete_id, fatigue=10.0)
        cycle = TrainingCycleManager(athlete_id=athlete.athlete_id)

        coverage = health.check_insurance_coverage(adapters)
        self.assertTrue(coverage["covered"])

        health.apply_training_load(RESTRICTION_THRESHOLD, "heavy_track_block", adapters=adapters)
        self.assertTrue(health.rest_needed)
        self.assertTrue(health.training_restricted)
        self.assertEqual(len(adapters.health_system.wellbeing_flags), 1)

        blocked = cycle.run_solo_practice(athlete, skills, health, CoreSkillKey.SPEED)
        self.assertFalse(blocked["completed"])
        self.assertEqual(blocked["reason"], "training_restricted_due_to_high_fatigue")

        visit = health.log_generic_clinic_visit("general_checkup", adapters=adapters)
        self.assertIn("visit_id", visit)
        self.assertEqual(len(health.clinic_visit_log), 1)

        health.apply_general_rest(rest_points=50.0)
        self.assertFalse(health.training_restricted)
        allowed = cycle.run_solo_practice(athlete, skills, health, CoreSkillKey.SPEED)
        self.assertTrue(allowed["completed"])

    def test_pathway_state_machine_full_sequence(self) -> None:
        pathway = ProgressionPathway(athlete_id="ath_path_1")
        self.assertEqual(pathway.current_stage, PathwayStage.BEGINNER)

        with self.assertRaises(ValueError):
            pathway.advance_to(PathwayStage.PRO_LEAGUE)

        for stage in ORDERED_STAGES[1:]:
            pathway.advance_to(stage)
        self.assertEqual(pathway.current_stage, PathwayStage.PERSONAL_ACADEMY_FOUNDED)
        self.assertEqual(pathway.progress_percent(), 100.0)
        self.assertIsNone(pathway.next_stage())

    def test_bilingual_fa_en_dir_aria_live_and_cli(self) -> None:
        self.assertEqual(text_direction(Language.FA), "rtl")
        self.assertEqual(text_direction(Language.EN), "ltr")

        meta_fa = format_aria_announcement("ارتقا ثبت شد", lang=Language.FA, politeness="assertive")
        self.assertEqual(meta_fa["dir"], "rtl")
        self.assertEqual(meta_fa["aria_live"], "assertive")
        span = render_aria_html_span("Ready", lang=Language.EN, politeness="polite")
        self.assertIn('dir="ltr"', span)
        self.assertIn('aria-live="polite"', span)

        outputs: list[str] = []
        cli = SportsAthleteCLI(lang=Language.EN, output_fn=outputs.append)
        self.assertTrue(cli.handle_choice("1"))
        self.assertTrue(cli.handle_choice("7"))
        self.assertEqual(cli.lang, Language.FA)
        self.assertTrue(cli.handle_choice("4"))
        self.assertFalse(cli.handle_choice("q"))
        joined = "\n".join(outputs)
        self.assertIn("dir=rtl", joined)
        self.assertIn("is_blind=False", joined)

    def test_acceptance_demo_and_delta_json_round_trip(self) -> None:
        result = run_acceptance_demo()
        self.assertTrue(result["round_trip_ok"])
        self.assertFalse(result["is_blind"])
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["final_pathway_stage"], "personal_academy_founded")
        self.assertEqual(result["pathway_progress_percent"], 100.0)
        self.assertEqual(
            Decimal(result["total_career_earnings"]),
            Decimal(result["athlete_total_income"]),
        )
        self.assertGreater(Decimal(result["personal_academy_revenue"]), Decimal("0.00"))
        self.assertGreater(result["delta_json_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
