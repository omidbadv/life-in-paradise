"""Section D: Training Lifecycle (``training_cycle.py``).

Covers: enrollment, placement test, initial assessment, coach assignment, training plan,
solo practice, group practice, skill exam, progress logging, level promotion,
certificate issuance, competition entry, and referral to a pro club.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from .academies import SportsAcademy
from .adapters import AdapterRegistry
from .athlete_profile import AthleteProfile
from .coaches import Coach
from .health_readiness import HealthReadinessState
from .models import (
    apply_delta,
    compute_delta,
    new_id,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)
from .skills import AthleticSkillSet, CoreSkillKey


class LifecycleStage(str, Enum):
    NOT_ENROLLED = "not_enrolled"
    ENROLLED = "enrolled"
    PLACEMENT_TESTED = "placement_tested"
    ASSESSED = "assessed"
    COACH_ASSIGNED = "coach_assigned"
    PLAN_CREATED = "plan_created"
    IN_TRAINING = "in_training"
    EXAM_PASSED = "exam_passed"
    PROMOTED = "promoted"
    CERTIFIED = "certified"
    COMPETITION_ENTERED = "competition_entered"
    REFERRED_TO_PRO_CLUB = "referred_to_pro_club"


@dataclass
class TrainingPlan:
    plan_id: str
    focus_skills: list[str]
    weekly_solo_sessions: int
    weekly_group_sessions: int
    created_on: str = field(default_factory=today_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "focus_skills": list(self.focus_skills),
            "weekly_solo_sessions": self.weekly_solo_sessions,
            "weekly_group_sessions": self.weekly_group_sessions,
            "created_on": self.created_on,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TrainingPlan":
        return cls(
            plan_id=str(data["plan_id"]),
            focus_skills=list(data.get("focus_skills", [])),
            weekly_solo_sessions=int(data.get("weekly_solo_sessions", 3)),
            weekly_group_sessions=int(data.get("weekly_group_sessions", 2)),
            created_on=str(data.get("created_on", today_iso())),
        )


@dataclass
class ProgressLogEntry:
    entry_id: str
    date: str
    activity_type: str
    summary: str
    xp_awarded: float
    fatigue_delta: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "date": self.date,
            "activity_type": self.activity_type,
            "summary": self.summary,
            "xp_awarded": round(self.xp_awarded, 2),
            "fatigue_delta": round(self.fatigue_delta, 2),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProgressLogEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            date=str(data["date"]),
            activity_type=str(data["activity_type"]),
            summary=str(data["summary"]),
            xp_awarded=float(data.get("xp_awarded", 0.0)),
            fatigue_delta=float(data.get("fatigue_delta", 0.0)),
        )


@dataclass
class Certificate:
    certificate_id: str
    athlete_id: str
    academy_id: str
    level_awarded: int
    issued_on: str = field(default_factory=today_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "certificate_id": self.certificate_id,
            "athlete_id": self.athlete_id,
            "academy_id": self.academy_id,
            "level_awarded": self.level_awarded,
            "issued_on": self.issued_on,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Certificate":
        return cls(
            certificate_id=str(data["certificate_id"]),
            athlete_id=str(data["athlete_id"]),
            academy_id=str(data["academy_id"]),
            level_awarded=int(data["level_awarded"]),
            issued_on=str(data.get("issued_on", today_iso())),
        )


@dataclass
class TrainingCycleManager:
    """Orchestrates the full academy training lifecycle for an athlete."""

    athlete_id: str
    academy_id: str = ""
    stage: LifecycleStage = LifecycleStage.NOT_ENROLLED
    assigned_coach_id: str | None = None
    placement_score: float | None = None
    initial_assessment: dict[str, Any] = field(default_factory=dict)
    training_plan: TrainingPlan | None = None
    progress_log: list[ProgressLogEntry] = field(default_factory=list)
    certificates: list[Certificate] = field(default_factory=list)
    competitions_entered: list[str] = field(default_factory=list)
    pro_club_referrals: list[dict[str, Any]] = field(default_factory=list)

    def enroll(
        self,
        athlete: AthleteProfile,
        academy: SportsAcademy,
        months_prepaid: int = 1,
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        fee = academy.enroll_athlete(athlete.athlete_id, athlete.age, months_prepaid=months_prepaid)
        self.academy_id = academy.academy_id
        self.stage = LifecycleStage.ENROLLED
        athlete.add_career_event(
            category="academy",
            description=f"Enrolled in {academy.name_en} (tuition {fee})",
            description_fa=f"ثبت‌نام در {academy.name_fa} (شهریه {fee})",
        )
        booking = None
        if adapters is not None:
            booking = adapters.infrastructure.book_facility(
                facility_id=academy.facility_id,
                session_date=today_iso(),
                purpose="academy_enrollment_orientation",
            )
        self._log("enrollment", f"Enrolled in {academy.name_en}", xp=0.0, fatigue=0.0)
        return {"enrolled": True, "tuition_charged": fee, "facility_booking": booking}

    def run_placement_test(self, skills: AthleticSkillSet) -> float:
        score = skills.overall_performance_score()
        self.placement_score = score
        self.stage = LifecycleStage.PLACEMENT_TESTED
        self._log("placement_test", f"Placement test score: {score:.2f}", xp=25.0, fatigue=8.0)
        return score

    def perform_initial_assessment(
        self, athlete: AthleteProfile, skills: AthleticSkillSet
    ) -> dict[str, Any]:
        weakest = sorted(skills.skills.values(), key=lambda s: (s.level, s.xp))[:3]
        strongest = sorted(skills.skills.values(), key=lambda s: (s.level, s.xp), reverse=True)[:3]
        self.initial_assessment = {
            "date": today_iso(),
            "overall_score": skills.overall_performance_score(),
            "strengths": [s.key for s in strongest],
            "focus_areas": [s.key for s in weakest],
            "recommended_tier": "intermediate" if skills.average_level() >= 3 else "foundation",
        }
        athlete.strengths = list(self.initial_assessment["strengths"])
        athlete.weaknesses = list(self.initial_assessment["focus_areas"])
        self.stage = LifecycleStage.ASSESSED
        self._log("assessment", "Completed initial assessment", xp=15.0, fatigue=2.0)
        return self.initial_assessment

    def assign_coach(self, coach: Coach) -> dict[str, Any]:
        self.assigned_coach_id = coach.coach_id
        self.stage = LifecycleStage.COACH_ASSIGNED
        self._log("coach_assignment", f"Assigned coach {coach.name} ({coach.license_tier.value})", 0.0, 0.0)
        return {"assigned_coach_id": coach.coach_id, "coach_name": coach.name}

    def create_training_plan(
        self,
        focus_skills: list[str] | None = None,
        weekly_solo_sessions: int = 3,
        weekly_group_sessions: int = 2,
    ) -> TrainingPlan:
        chosen = focus_skills or self.initial_assessment.get("focus_areas") or [
            CoreSkillKey.ENDURANCE.value,
            CoreSkillKey.STRENGTH.value,
            CoreSkillKey.DISCIPLINE_SPECIFIC.value,
        ]
        self.training_plan = TrainingPlan(
            plan_id=new_id("plan"),
            focus_skills=list(chosen),
            weekly_solo_sessions=weekly_solo_sessions,
            weekly_group_sessions=weekly_group_sessions,
        )
        self.stage = LifecycleStage.PLAN_CREATED
        self._log("training_plan", f"Plan created targeting {', '.join(chosen)}", 0.0, 0.0)
        return self.training_plan

    def run_solo_practice(
        self,
        athlete: AthleteProfile,
        skills: AthleticSkillSet,
        health: HealthReadinessState,
        skill_key: str | CoreSkillKey | None = None,
        intensity: str = "moderate",
    ) -> dict[str, Any]:
        if health.training_restricted:
            return {
                "completed": False,
                "reason": "training_restricted_due_to_high_fatigue",
            }
        target = skill_key or (
            self.training_plan.focus_skills[0]
            if self.training_plan and self.training_plan.focus_skills
            else CoreSkillKey.ENDURANCE.value
        )
        base_xp = {"light": 35.0, "moderate": 60.0, "intense": 95.0}.get(intensity, 60.0)
        fatigue_gain = {"light": 8.0, "moderate": 15.0, "intense": 24.0}.get(intensity, 15.0)
        res = skills.add_xp(target, base_xp)
        athlete.update_fitness(2.0 if intensity != "light" else 1.0)
        health.apply_training_load(fatigue_gain, activity=f"solo_practice:{target}")
        self.stage = LifecycleStage.IN_TRAINING
        self._log("solo_practice", f"Solo {intensity} practice on {target}", base_xp, fatigue_gain)
        return {"completed": True, "skill_result": res, "fatigue": health.fatigue}

    def run_group_practice(
        self,
        athlete: AthleteProfile,
        skills: AthleticSkillSet,
        health: HealthReadinessState,
        coach: Coach | None = None,
        skill_keys: list[str] | None = None,
        intensity: str = "moderate",
    ) -> dict[str, Any]:
        if health.training_restricted:
            return {
                "completed": False,
                "reason": "training_restricted_due_to_high_fatigue",
            }
        targets = skill_keys or (
            self.training_plan.focus_skills[:2]
            if self.training_plan and self.training_plan.focus_skills
            else [CoreSkillKey.DISCIPLINE_SPECIFIC.value, CoreSkillKey.MOTOR_COORDINATION.value]
        )
        coach_bonus = coach.training_effectiveness_multiplier() if coach else 1.0
        base_xp = ({"light": 40.0, "moderate": 65.0, "intense": 95.0}.get(intensity, 65.0)) * coach_bonus
        fatigue_gain = {"light": 9.0, "moderate": 16.0, "intense": 25.0}.get(intensity, 16.0)
        results = [skills.add_xp(k, base_xp) for k in targets]
        if coach is not None:
            coach.log_session(athlete.athlete_id, f"group_practice:{','.join(targets)}")
        athlete.update_fitness(2.5)
        health.apply_training_load(fatigue_gain, activity=f"group_practice:{','.join(targets)}")
        self.stage = LifecycleStage.IN_TRAINING
        self._log(
            "group_practice",
            f"Group {intensity} practice on {', '.join(targets)} (x{coach_bonus:.2f})",
            base_xp * len(targets),
            fatigue_gain,
        )
        return {"completed": True, "skill_results": results, "fatigue": health.fatigue}

    def take_skill_exam(
        self,
        athlete: AthleteProfile,
        skills: AthleticSkillSet,
        pass_threshold: float = 20.0,
    ) -> dict[str, Any]:
        score = skills.overall_performance_score()
        passed = score >= pass_threshold
        if passed:
            self.stage = LifecycleStage.EXAM_PASSED
            athlete.update_reputation(2.0)
        self._log("skill_exam", f"Exam score {score:.2f} (pass={passed})", 30.0 if passed else 10.0, 6.0)
        return {"passed": passed, "score": score, "threshold": pass_threshold}

    def promote_level(self, athlete: AthleteProfile, skills: AthleticSkillSet) -> int:
        new_level = max(athlete.skill_level + 1, int(skills.average_level()))
        athlete.skill_level = new_level
        self.stage = LifecycleStage.PROMOTED
        athlete.add_career_event(
            category="promotion",
            description=f"Promoted to athlete level {new_level}",
            description_fa=f"ارتقا به سطح ورزشی {new_level}",
        )
        self._log("promotion", f"Promoted to level {new_level}", 0.0, 0.0)
        return new_level

    def issue_certificate(self, athlete: AthleteProfile) -> Certificate:
        cert = Certificate(
            certificate_id=new_id("cert"),
            athlete_id=athlete.athlete_id,
            academy_id=self.academy_id,
            level_awarded=athlete.skill_level,
        )
        self.certificates.append(cert)
        self.stage = LifecycleStage.CERTIFIED
        athlete.add_career_event(
            category="certificate",
            description=f"Issued certificate {cert.certificate_id} (level {cert.level_awarded})",
            description_fa=f"صدور گواهینامه {cert.certificate_id} (سطح {cert.level_awarded})",
        )
        self._log("certificate", f"Certificate issued: {cert.certificate_id}", 0.0, 0.0)
        return cert

    def enter_competition(
        self,
        athlete: AthleteProfile,
        skills: AthleticSkillSet,
        competition_id: str,
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        self.competitions_entered.append(competition_id)
        athlete.competition_experience += 1
        skills.add_xp(CoreSkillKey.COMPETITIVE_EXPERIENCE, 80.0)
        skills.add_xp(CoreSkillKey.MATCH_READINESS, 40.0)
        self.stage = LifecycleStage.COMPETITION_ENTERED
        reg = None
        if adapters is not None:
            reg = adapters.leagues_pro.register_athlete_for_competition(
                athlete.athlete_id, competition_id, athlete.discipline
            )
        self._log("competition_entry", f"Entered competition {competition_id}", 120.0, 12.0)
        return {"entered": True, "competition_id": competition_id, "league_registration": reg}

    def refer_to_pro_club(
        self,
        athlete: AthleteProfile,
        skills: AthleticSkillSet,
        club_name: str,
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        readiness = skills.overall_performance_score()
        if adapters is not None:
            referral = adapters.leagues_pro.submit_club_referral(
                athlete.athlete_id, club_name, readiness
            )
        else:
            referral = {
                "referral_id": new_id("ref"),
                "athlete_id": athlete.athlete_id,
                "club_name": club_name,
                "readiness_score": readiness,
                "status": "invited_to_trial" if readiness >= 60.0 else "watchlisted",
            }
        self.pro_club_referrals.append(referral)
        self.stage = LifecycleStage.REFERRED_TO_PRO_CLUB
        athlete.add_career_event(
            category="referral",
            description=f"Referred to pro club {club_name} ({referral['status']})",
            description_fa=f"معرفی به باشگاه حرفه‌ای {club_name} ({referral['status']})",
        )
        self._log("club_referral", f"Referred to {club_name}: {referral['status']}", 0.0, 0.0)
        return referral

    def _log(self, activity_type: str, summary: str, xp: float, fatigue: float) -> None:
        self.progress_log.append(
            ProgressLogEntry(
                entry_id=new_id("log"),
                date=today_iso(),
                activity_type=activity_type,
                summary=summary,
                xp_awarded=xp,
                fatigue_delta=fatigue,
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "athlete_id": self.athlete_id,
                "academy_id": self.academy_id,
                "stage": self.stage.value,
                "assigned_coach_id": self.assigned_coach_id,
                "placement_score": self.placement_score,
                "initial_assessment": dict(self.initial_assessment),
                "training_plan": self.training_plan.to_dict() if self.training_plan else None,
                "progress_log": [p.to_dict() for p in self.progress_log],
                "certificates": [c.to_dict() for c in self.certificates],
                "competitions_entered": list(self.competitions_entered),
                "pro_club_referrals": list(self.pro_club_referrals),
            },
            entity_type="training_cycle",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "TrainingCycleManager":
        data = unwrap_envelope(envelope, expected_type="training_cycle")
        plan_data = data.get("training_plan")
        return cls(
            athlete_id=str(data["athlete_id"]),
            academy_id=str(data.get("academy_id", "")),
            stage=LifecycleStage(data.get("stage", LifecycleStage.NOT_ENROLLED.value)),
            assigned_coach_id=data.get("assigned_coach_id"),
            placement_score=data.get("placement_score"),
            initial_assessment=dict(data.get("initial_assessment", {})),
            training_plan=TrainingPlan.from_dict(plan_data) if plan_data else None,
            progress_log=[ProgressLogEntry.from_dict(p) for p in data.get("progress_log", [])],
            certificates=[Certificate.from_dict(c) for c in data.get("certificates", [])],
            competitions_entered=list(data.get("competitions_entered", [])),
            pro_club_referrals=list(data.get("pro_club_referrals", [])),
        )

    def diff_from(self, previous: "TrainingCycleManager") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(
        cls, base: "TrainingCycleManager", delta: Mapping[str, Any]
    ) -> "TrainingCycleManager":
        return cls.from_dict(apply_delta(base.to_dict(), delta))
