"""Section G: Academic Guidance, Aptitude Assessment, Track Switching & University Pathways."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .curriculum import EducationTrack
from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal
from .students import Student


@dataclass
class TrackProfile:
    track: EducationTrack
    name: BilingualText
    description: BilingualText
    min_grade_level: int
    min_gpa_20: Decimal
    pathway_type: str  # "theoretical", "conservatory", "vocational", "general"
    required_aptitude_domains: list[str] = field(default_factory=list)
    university_majors: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.min_gpa_20 = to_decimal(self.min_gpa_20, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "track": self.track.value,
            "name": self.name.to_dict(),
            "description": self.description.to_dict(),
            "min_grade_level": self.min_grade_level,
            "min_gpa_20": decimal_to_str(self.min_gpa_20),
            "pathway_type": self.pathway_type,
            "required_aptitude_domains": list(self.required_aptitude_domains),
            "university_majors": list(self.university_majors),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrackProfile":
        return cls(
            track=EducationTrack(data["track"]),
            name=BilingualText.from_dict(data["name"]),
            description=BilingualText.from_dict(data["description"]),
            min_grade_level=int(data["min_grade_level"]),
            min_gpa_20=to_decimal(data["min_gpa_20"], "0.01"),
            pathway_type=data["pathway_type"],
            required_aptitude_domains=list(data.get("required_aptitude_domains", [])),
            university_majors=list(data.get("university_majors", [])),
        )


@dataclass
class AptitudeAssessmentResult:
    id: str
    student_id: str
    assessment_date: str
    domain_scores: dict[str, Decimal]  # 0..100 per domain
    recommended_tracks: list[EducationTrack]

    def __post_init__(self) -> None:
        self.domain_scores = {k: to_decimal(v, "0.01") for k, v in self.domain_scores.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "assessment_date": self.assessment_date,
            "domain_scores": {k: decimal_to_str(v) for k, v in self.domain_scores.items()},
            "recommended_tracks": [t.value for t in self.recommended_tracks],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AptitudeAssessmentResult":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            assessment_date=data["assessment_date"],
            domain_scores={k: to_decimal(v, "0.01") for k, v in data.get("domain_scores", {}).items()},
            recommended_tracks=[EducationTrack(t) for t in data.get("recommended_tracks", [])],
        )


@dataclass
class GuidanceSession:
    id: str
    student_id: str
    counselor_id: str
    session_date: str
    current_track: EducationTrack
    recommended_track: EducationTrack
    notes: str
    action_plan: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "counselor_id": self.counselor_id,
            "session_date": self.session_date,
            "current_track": self.current_track.value,
            "recommended_track": self.recommended_track.value,
            "notes": self.notes,
            "action_plan": list(self.action_plan),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GuidanceSession":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            counselor_id=data["counselor_id"],
            session_date=data["session_date"],
            current_track=EducationTrack(data["current_track"]),
            recommended_track=EducationTrack(data["recommended_track"]),
            notes=data["notes"],
            action_plan=list(data.get("action_plan", [])),
        )


@dataclass
class TrackSwitchResult:
    student_id: str
    old_track: EducationTrack
    new_track: EducationTrack
    approved: bool
    reason: str
    preserved_transcript_entries: int
    transferred_credits: Decimal


@dataclass
class UniversityEligibilityResult:
    student_id: str
    eligible: bool
    target_track: EducationTrack
    student_gpa_20: Decimal
    required_min_gpa_20: Decimal
    completed_credits: Decimal
    required_min_credits: Decimal
    suggested_majors: list[str]
    blockers: list[str]


def default_track_profiles() -> dict[EducationTrack, TrackProfile]:
    """Return realistic catalog of high school, conservatory, and vocational tracks."""
    profiles = [
        TrackProfile(
            track=EducationTrack.MATH_PHYSICS,
            name=BilingualText(en="Mathematics & Physics", fa="ریاضی و فیزیک"),
            description=BilingualText(
                en="Theoretical track focused on calculus, mechanics, engineering, and computing.",
                fa="رشته نظری متمرکز بر حسابان، مکانیک، مهندسی و علوم رایانه.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("15.00"),
            pathway_type="theoretical",
            required_aptitude_domains=["math", "logic", "physics"],
            university_majors=["Computer Science", "Mechanical Engineering", "Physics", "Mathematics"],
        ),
        TrackProfile(
            track=EducationTrack.EXPERIMENTAL_SCIENCES,
            name=BilingualText(en="Experimental Sciences", fa="علوم تجربی"),
            description=BilingualText(
                en="Theoretical track covering biology, chemistry, geology, and health sciences.",
                fa="رشته نظری شامل زیست‌شناسی، شیمی، زمین‌شناسی و علوم سلامت.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("15.00"),
            pathway_type="theoretical",
            required_aptitude_domains=["biology", "chemistry", "analysis"],
            university_majors=["Medicine", "Pharmacy", "Biotechnology", "Environmental Science"],
        ),
        TrackProfile(
            track=EducationTrack.HUMANITIES,
            name=BilingualText(en="Humanities & Literature", fa="ادبیات و علوم انسانی"),
            description=BilingualText(
                en="Theoretical track emphasizing literature, history, law, economics, and philosophy.",
                fa="رشته نظری با تأکید بر ادبیات، تاریخ، حقوق، اقتصاد و فلسفه.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("13.00"),
            pathway_type="theoretical",
            required_aptitude_domains=["verbal", "history", "writing"],
            university_majors=["Law", "Economics", "Psychology", "Literature", "Sociology"],
        ),
        TrackProfile(
            track=EducationTrack.TECHNICAL_IT,
            name=BilingualText(en="Technical Conservatory - IT", fa="هنرستان فنی - فناوری اطلاعات"),
            description=BilingualText(
                en="Hands-on conservatory (honarestan) pathway in networking, software, and electronics.",
                fa="مسیر عملی هنرستان در حوزه شبکه، نرم‌افزار و الکترونیک.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("12.00"),
            pathway_type="conservatory",
            required_aptitude_domains=["practical", "logic", "technology"],
            university_majors=["Software Technology", "Network Engineering", "Cybersecurity"],
        ),
        TrackProfile(
            track=EducationTrack.ARTS,
            name=BilingualText(en="Arts Conservatory", fa="هنرستان هنر"),
            description=BilingualText(
                en="Creative conservatory pathway in visual design, cinema, music, and graphic arts.",
                fa="مسیر خلاقانه هنرستان در طراحی بصری، سینما، موسیقی و گرافیک.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("12.00"),
            pathway_type="conservatory",
            required_aptitude_domains=["creativity", "visual", "design"],
            university_majors=["Graphic Design", "Architecture", "Film Studies", "Industrial Design"],
        ),
        TrackProfile(
            track=EducationTrack.VOCATIONAL,
            name=BilingualText(en="Vocational Skills", fa="کاردانش و مهارت‌آموزی"),
            description=BilingualText(
                en="Career-ready training in trades, maintenance, hospitality, and applied skills.",
                fa="آموزش مهارتی و آماده‌سازی شغلی در حرفه‌ها، تعمیرات و خدمات کاربردی.",
            ),
            min_grade_level=10,
            min_gpa_20=Decimal("10.00"),
            pathway_type="vocational",
            required_aptitude_domains=["practical", "craft"],
            university_majors=["Applied Technology", "Operations Management"],
        ),
    ]
    return {p.track: p for p in profiles}


class AcademicGuidanceEngine:
    """Fictional aptitude testing, counseling sessions, track switching, and university eligibility."""

    def __init__(self, track_profiles: dict[EducationTrack, TrackProfile] | None = None) -> None:
        self.track_profiles: dict[EducationTrack, TrackProfile] = (
            track_profiles if track_profiles is not None else default_track_profiles()
        )
        self.assessments: list[AptitudeAssessmentResult] = []
        self.sessions: list[GuidanceSession] = []

    def run_aptitude_assessment(
        self,
        assessment_id: str,
        student: Student,
        assessment_date: str,
        survey_scores: dict[str, Decimal | int | float | str],
    ) -> AptitudeAssessmentResult:
        """Combine survey responses and existing student aptitudes to recommend tracks."""
        domain_scores: dict[str, Decimal] = {}
        for domain, value in survey_scores.items():
            dec_val = to_decimal(value, "0.01")
            prior = student.academic_aptitudes.get(domain)
            if prior is not None:
                domain_scores[domain] = ((dec_val + prior) / Decimal("2")).quantize(Decimal("0.01"))
            else:
                domain_scores[domain] = dec_val
            # Update student's live aptitude profile
            student.academic_aptitudes[domain] = domain_scores[domain]

        ranked: list[tuple[Decimal, EducationTrack]] = []
        for track, profile in self.track_profiles.items():
            if not profile.required_aptitude_domains:
                continue
            vals = [domain_scores.get(d, Decimal("50.00")) for d in profile.required_aptitude_domains]
            avg = (sum(vals, Decimal("0.00")) / Decimal(len(vals))).quantize(Decimal("0.01"))
            ranked.append((avg, track))
        ranked.sort(key=lambda item: item[0], reverse=True)
        recommended = [track for _, track in ranked[:3]]

        result = AptitudeAssessmentResult(
            id=assessment_id,
            student_id=student.id,
            assessment_date=assessment_date,
            domain_scores=domain_scores,
            recommended_tracks=recommended,
        )
        self.assessments.append(result)
        return result

    def record_session(self, session: GuidanceSession) -> GuidanceSession:
        self.sessions.append(session)
        return session

    def calculate_student_transcript_gpa(self, student: Student) -> tuple[Decimal, Decimal]:
        """Compute weighted GPA (0-20) and total passed credits from student transcript."""
        total_credits = Decimal("0.00")
        weighted_sum = Decimal("0.00")
        passed_credits = Decimal("0.00")
        for entry in student.transcript:
            total_credits += entry.credits
            weighted_sum += entry.final_score * entry.credits
            if entry.passed:
                passed_credits += entry.credits
        if total_credits <= Decimal("0.00"):
            return (Decimal("0.00"), Decimal("0.00"))
        gpa = (weighted_sum / total_credits).quantize(Decimal("0.01"))
        return (gpa, passed_credits.quantize(Decimal("0.01")))

    def evaluate_transition_options(self, student: Student) -> dict[str, list[EducationTrack]]:
        """List eligible theoretical high school vs conservatory/vocational tracks."""
        gpa, _ = self.calculate_student_transcript_gpa(student)
        high_school: list[EducationTrack] = []
        conservatory: list[EducationTrack] = []
        for track, profile in self.track_profiles.items():
            if student.grade_level >= 9 and gpa >= profile.min_gpa_20:
                if profile.pathway_type == "theoretical":
                    high_school.append(track)
                else:
                    conservatory.append(track)
        return {"theoretical_high_school": high_school, "conservatory_or_vocational": conservatory}

    def switch_track(
        self,
        student: Student,
        new_track: EducationTrack,
        override_gpa_check: bool = False,
    ) -> TrackSwitchResult:
        """Switch a student's educational track while preserving full transferable transcript."""
        old_track = student.track
        gpa, passed_credits = self.calculate_student_transcript_gpa(student)
        profile = self.track_profiles.get(new_track)
        if profile is None:
            return TrackSwitchResult(
                student_id=student.id,
                old_track=old_track,
                new_track=new_track,
                approved=False,
                reason=f"Unknown track: {new_track.value}",
                preserved_transcript_entries=len(student.transcript),
                transferred_credits=passed_credits,
            )
        if student.grade_level < profile.min_grade_level:
            return TrackSwitchResult(
                student_id=student.id,
                old_track=old_track,
                new_track=new_track,
                approved=False,
                reason=(
                    f"Grade {student.grade_level} is below minimum grade {profile.min_grade_level} "
                    f"for {new_track.value}"
                ),
                preserved_transcript_entries=len(student.transcript),
                transferred_credits=passed_credits,
            )
        if not override_gpa_check and student.transcript and gpa < profile.min_gpa_20:
            return TrackSwitchResult(
                student_id=student.id,
                old_track=old_track,
                new_track=new_track,
                approved=False,
                reason=f"GPA {gpa} is below minimum {profile.min_gpa_20} for {new_track.value}",
                preserved_transcript_entries=len(student.transcript),
                transferred_credits=passed_credits,
            )
        student.track = new_track
        return TrackSwitchResult(
            student_id=student.id,
            old_track=old_track,
            new_track=new_track,
            approved=True,
            reason="Track switched successfully; full transcript preserved.",
            preserved_transcript_entries=len(student.transcript),
            transferred_credits=passed_credits,
        )

    def check_university_eligibility(
        self,
        student: Student,
        required_min_gpa_20: Decimal | str | int | float = Decimal("14.00"),
        required_min_credits: Decimal | str | int | float = Decimal("6.00"),
    ) -> UniversityEligibilityResult:
        min_gpa = to_decimal(required_min_gpa_20, "0.01")
        min_credits = to_decimal(required_min_credits, "0.01")
        gpa, passed_credits = self.calculate_student_transcript_gpa(student)
        blockers: list[str] = []
        if student.grade_level < 12:
            blockers.append(f"Student must complete grade 12 (currently grade {student.grade_level}).")
        if gpa < min_gpa:
            blockers.append(f"Weighted GPA {gpa} is below university threshold {min_gpa}.")
        if passed_credits < min_credits:
            blockers.append(f"Completed credits {passed_credits} below required {min_credits}.")
        profile = self.track_profiles.get(student.track)
        suggested_majors = list(profile.university_majors) if profile else ["General Studies"]
        return UniversityEligibilityResult(
            student_id=student.id,
            eligible=len(blockers) == 0,
            target_track=student.track,
            student_gpa_20=gpa,
            required_min_gpa_20=min_gpa,
            completed_credits=passed_credits,
            required_min_credits=min_credits,
            suggested_majors=suggested_majors,
            blockers=blockers,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "track_profiles": {k.value: v.to_dict() for k, v in self.track_profiles.items()},
            "assessments": [a.to_dict() for a in self.assessments],
            "sessions": [s.to_dict() for s in self.sessions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcademicGuidanceEngine":
        profiles = {
            EducationTrack(k): TrackProfile.from_dict(v)
            for k, v in data.get("track_profiles", {}).items()
        }
        eng = cls(track_profiles=profiles or default_track_profiles())
        eng.assessments = [
            AptitudeAssessmentResult.from_dict(a) for a in data.get("assessments", [])
        ]
        eng.sessions = [GuidanceSession.from_dict(s) for s in data.get("sessions", [])]
        return eng
