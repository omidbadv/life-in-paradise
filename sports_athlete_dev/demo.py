"""Section I: End-to-End Acceptance Demo (``demo.py``).

Demonstrates a beginner athlete (``is_blind=False``) progressing from academy enrollment
through skills training, exams, local competition, pro club contract, ``Decimal`` finances,
retirement/coaching transition, founding a personal academy, and ``schema_version = 1``
delta JSON round-trip persistence.
"""

from __future__ import annotations

from decimal import Decimal
import json
from typing import Any

from .academies import AcademyType, build_default_academies, found_personal_academy
from .adapters import AdapterRegistry
from .athlete_profile import AthleteProfile
from .coaches import LicenseTier, build_default_staff
from .health_readiness import HealthReadinessState
from .models import D, SCHEMA_VERSION, apply_delta, compute_delta
from .pathway import PathwayStage, ProgressionPathway
from .pro_career import ProCareer
from .skills import AthleticSkillSet, CoreSkillKey
from .training_cycle import TrainingCycleManager


def run_acceptance_demo() -> dict[str, Any]:
    """Run the full interconnected athlete development acceptance demo."""
    adapters = AdapterRegistry()
    academies = build_default_academies()
    staff = build_default_staff()
    head_coach = staff[0]
    conditioning_coach = staff[2]

    # 1. Create beginner athlete (sighted by default: is_blind=False)
    athlete = AthleteProfile(
        name="Arman Naderi",
        age=17,
        discipline="football",
        athlete_id="ath_demo_001",
    )
    assert athlete.is_blind is False
    skills = AthleticSkillSet()
    health = HealthReadinessState(athlete_id=athlete.athlete_id)
    pathway = ProgressionPathway(athlete_id=athlete.athlete_id)
    cycle = TrainingCycleManager(athlete_id=athlete.athlete_id)
    career = ProCareer(athlete_id=athlete.athlete_id)

    # Save initial snapshot for delta JSON verification
    initial_bundle = {
        "schema_version": SCHEMA_VERSION,
        "athlete": athlete.to_dict(),
        "skills": skills.to_dict(),
        "health": health.to_dict(),
        "pathway": pathway.to_dict(),
        "training_cycle": cycle.to_dict(),
        "pro_career": career.to_dict(),
    }

    # 2. Academy enrollment + placement + assessment + coach assignment + plan
    football_academy = academies[AcademyType.FOOTBALL]
    enroll_info = cycle.enroll(athlete, football_academy, months_prepaid=3, adapters=adapters)
    pathway.advance_to(PathwayStage.ACADEMY_ENROLLED, "Enrolled at Paradise Football Academy")
    pathway.advance_to(PathwayStage.DISCIPLINE_SELECTED, "Selected football discipline")

    head_coach.hire(football_academy.name_en, months_duration=12, salary=D("4500.00"))
    head_coach.collaborate_with(conditioning_coach)
    cycle.run_placement_test(skills)
    cycle.perform_initial_assessment(athlete, skills)
    cycle.assign_coach(head_coach)
    health.set_coach_supervision(True)
    cycle.create_training_plan(
        focus_skills=[
            CoreSkillKey.BALANCE.value,
            CoreSkillKey.ENDURANCE.value,
            CoreSkillKey.FOCUS.value,
            CoreSkillKey.MOTOR_COORDINATION.value,
        ]
    )
    pathway.advance_to(PathwayStage.REGULAR_TRAINING, "Started structured weekly training")

    # 3. Training sessions with fatigue/recovery guardrails
    for _ in range(4):
        cycle.run_solo_practice(athlete, skills, health, CoreSkillKey.BALANCE, intensity="moderate")
        cycle.run_group_practice(
            athlete,
            skills,
            health,
            coach=head_coach,
            skill_keys=[CoreSkillKey.ENDURANCE.value, CoreSkillKey.FOCUS.value],
            intensity="moderate",
        )
        if health.rest_needed:
            health.apply_general_rest(rest_points=45.0, note="Scheduled general recovery day")

    # Progress motor coordination and discipline skill so prerequisites unlock cleanly
    skills.add_xp(CoreSkillKey.MOTOR_COORDINATION, 220.0)
    skills.add_xp(CoreSkillKey.DISCIPLINE_SPECIFIC, 240.0)
    skills.add_xp(CoreSkillKey.STRENGTH, 180.0)
    skills.add_xp(CoreSkillKey.SPEED, 160.0)
    skills.add_xp(CoreSkillKey.FLEXIBILITY, 150.0)
    health.log_generic_clinic_visit("routine_pre_season_checkup", adapters=adapters)

    # 4. Skill exam, promotion, certificate, local competition
    exam = cycle.take_skill_exam(athlete, skills, pass_threshold=18.0)
    assert exam["passed"] is True
    new_level = cycle.promote_level(athlete, skills)
    certificate = cycle.issue_certificate(athlete)
    cycle.enter_competition(athlete, skills, "Paradise Youth Cup", adapters=adapters)
    pathway.advance_to(PathwayStage.LOCAL_COMPETITION, "Competed in Paradise Youth Cup")
    athlete.add_personal_record("100m Sprint", "11.24s")

    # 5. Club referral, signing, pro league, Decimal earnings
    referral = cycle.refer_to_pro_club(athlete, skills, "Paradise United FC", adapters=adapters)
    pathway.advance_to(PathwayStage.CLUB_SCOUTING, f"Club referral: {referral['status']}")

    contract = career.sign_contract(
        athlete,
        club_name="Paradise United FC",
        monthly_base_salary=D("12500.00"),
        performance_bonus=D("3500.00"),
        duration_months=24,
    )
    pathway.advance_to(PathwayStage.CONTRACT_SIGNED, "Signed first pro contract")
    pathway.advance_to(PathwayStage.PRO_LEAGUE, "Debuted in Paradise Pro League")

    career.pay_monthly_salary(athlete, months=6, include_bonus=True)
    career.record_competition_result(
        athlete, "Paradise Pro League Season 1", placement=1, prize_money=D("25000.00"), adapters=adapters
    )
    career.sign_sponsorship(athlete, "AeroStep Sportswear", D("18000.00"))
    career.sign_ad_endorsement(athlete, "Sunrise Hydration", D("9500.00"))
    pathway.advance_to(PathwayStage.FAME, "Won league title and national media spotlight")

    # Transfer / international offer
    career.transfer_club(
        athlete,
        new_club_name="Caspian Athletic International",
        monthly_base_salary=D("22000.00"),
        performance_bonus=D("6000.00"),
        duration_months=36,
    )
    career.pay_monthly_salary(athlete, months=3, include_bonus=False)
    pathway.advance_to(PathwayStage.INTERNATIONAL_OFFER, "Accepted international club transfer")

    # 6. Post-retirement coaching role + founding personal academy
    new_coach = career.transition_to_coaching(
        athlete, license_tier=LicenseTier.PRO_LICENSE, monthly_salary=D("7500.00")
    )
    pathway.advance_to(PathwayStage.COACHING_ROLE, "Transitioned to licensed coach")

    personal_academy = found_personal_academy(
        founder_athlete_id=athlete.athlete_id,
        name_en="Arman Naderi Elite Football Academy",
        name_fa="آکادمی فوتبال نخبه آرمان نادری",
        academy_type=AcademyType.PROFESSIONAL_ACADEMY,
        monthly_tuition=D("550.00"),
        max_capacity=25,
    )
    personal_academy.enroll_athlete("ath_youth_001", age=18, months_prepaid=2)
    pathway.advance_to(PathwayStage.PERSONAL_ACADEMY_FOUNDED, "Founded personal academy")

    # 7. Full delta JSON round-trip check
    final_bundle = {
        "schema_version": SCHEMA_VERSION,
        "athlete": athlete.to_dict(),
        "skills": skills.to_dict(),
        "health": health.to_dict(),
        "pathway": pathway.to_dict(),
        "training_cycle": cycle.to_dict(),
        "pro_career": career.to_dict(),
    }
    delta = compute_delta(initial_bundle, final_bundle)
    reconstructed = apply_delta(initial_bundle, delta)
    round_trip_athlete = AthleteProfile.from_dict(reconstructed["athlete"])
    assert round_trip_athlete.total_income == athlete.total_income
    assert round_trip_athlete.is_blind is False

    # Coach evaluation & promotion snapshot
    head_coach.evaluate(4.8, "Strong tactical guidance during academy cycle.")
    head_coach_promo = head_coach.promote(D("10.00"))

    return {
        "athlete_id": athlete.athlete_id,
        "athlete_name": athlete.name,
        "is_blind": athlete.is_blind,
        "final_skill_level": new_level,
        "overall_skill_score": skills.overall_performance_score(),
        "academy_tuition_paid": str(enroll_info["tuition_charged"]),
        "certificate_id": certificate.certificate_id,
        "contract_id": contract.contract_id,
        "total_career_earnings": str(career.total_career_earnings()),
        "athlete_total_income": str(athlete.total_income),
        "honors_count": len(career.honors_awards),
        "final_pathway_stage": pathway.current_stage.value,
        "pathway_progress_percent": pathway.progress_percent(),
        "coach_role_id": new_coach.coach_id,
        "head_coach_promoted_tier": head_coach_promo["new_tier"],
        "personal_academy_id": personal_academy.academy_id,
        "personal_academy_revenue": str(personal_academy.total_revenue),
        "clinic_visits_logged": len(health.clinic_visit_log),
        "schema_version": reconstructed["schema_version"],
        "delta_keys": sorted(delta.keys()),
        "round_trip_ok": True,
        "delta_json_bytes": len(json.dumps(delta)),
    }


def main() -> None:
    summary = run_acceptance_demo()
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
