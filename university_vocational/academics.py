"""Section C: Student Lifecycle & Academics — admissions, courses, exams, GPA, thesis & diplomas."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .core import (
    DECIMAL_ZERO,
    AccessibilityManager,
    CharacterProfile,
    decimal_to_str,
    gpa_decimal,
    money,
)
from .majors import CourseDef, MajorDef
from .network import UniversityNetwork

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def score_to_grade_points(score_0_100: Decimal) -> Decimal:
    """Convert a 0-100 percentage score to a 4.00 GPA grade-point Decimal."""
    s = gpa_decimal(score_0_100)
    if s >= Decimal("90"):
        return Decimal("4.00")
    if s >= Decimal("85"):
        return Decimal("3.70")
    if s >= Decimal("80"):
        return Decimal("3.30")
    if s >= Decimal("75"):
        return Decimal("3.00")
    if s >= Decimal("70"):
        return Decimal("2.70")
    if s >= Decimal("65"):
        return Decimal("2.30")
    if s >= Decimal("60"):
        return Decimal("2.00")
    if s >= Decimal("50"):
        return Decimal("1.00")
    return Decimal("0.00")


@dataclass
class CourseEnrollment:
    course_code: str
    title_en: str
    title_fa: str
    units: int
    semester: int
    schedule_slot: str
    attendance_sessions: int = 0
    attended_sessions: int = 0
    assignment_scores: List[Decimal] = field(default_factory=list)
    project_score: Optional[Decimal] = None
    midterm_score: Optional[Decimal] = None
    final_score: Optional[Decimal] = None
    final_numeric_score: Optional[Decimal] = None
    grade_points: Optional[Decimal] = None
    status: str = "enrolled"  # enrolled, passed, failed, dropped

    def record_attendance(self, present: bool = True) -> None:
        self.attendance_sessions += 1
        if present:
            self.attended_sessions += 1

    @property
    def attendance_rate(self) -> Decimal:
        if self.attendance_sessions == 0:
            return Decimal("100.00")
        return gpa_decimal(
            (Decimal(self.attended_sessions) / Decimal(self.attendance_sessions))
            * Decimal("100")
        )

    def compute_final_grade(self) -> Tuple[Decimal, Decimal, bool]:
        """Compute weighted numeric score (0-100) and 4.00 GPA points.

        Weights: assignments 20%, project 15%, midterm 25%, final 40%.
        Missing components default to midterm/0 appropriately.
        """
        if self.assignment_scores:
            avg_assign = sum(self.assignment_scores, DECIMAL_ZERO) / Decimal(
                len(self.assignment_scores)
            )
        else:
            avg_assign = Decimal("0.00")
        project = self.project_score if self.project_score is not None else avg_assign
        midterm = self.midterm_score if self.midterm_score is not None else Decimal("0.00")
        final = self.final_score if self.final_score is not None else Decimal("0.00")

        numeric = gpa_decimal(
            avg_assign * Decimal("0.20")
            + project * Decimal("0.15")
            + midterm * Decimal("0.25")
            + final * Decimal("0.40")
        )
        points = score_to_grade_points(numeric)
        self.final_numeric_score = numeric
        self.grade_points = points
        passed = numeric >= Decimal("60.00")
        self.status = "passed" if passed else "failed"
        return numeric, points, passed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "course_code": self.course_code,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "units": self.units,
            "semester": self.semester,
            "schedule_slot": self.schedule_slot,
            "attendance_sessions": self.attendance_sessions,
            "attended_sessions": self.attended_sessions,
            "assignment_scores": [str(s) for s in self.assignment_scores],
            "project_score": str(self.project_score) if self.project_score is not None else None,
            "midterm_score": str(self.midterm_score) if self.midterm_score is not None else None,
            "final_score": str(self.final_score) if self.final_score is not None else None,
            "final_numeric_score": (
                str(self.final_numeric_score) if self.final_numeric_score is not None else None
            ),
            "grade_points": str(self.grade_points) if self.grade_points is not None else None,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CourseEnrollment":
        return cls(
            course_code=data["course_code"],
            title_en=data["title_en"],
            title_fa=data["title_fa"],
            units=int(data["units"]),
            semester=int(data["semester"]),
            schedule_slot=data["schedule_slot"],
            attendance_sessions=int(data.get("attendance_sessions", 0)),
            attended_sessions=int(data.get("attended_sessions", 0)),
            assignment_scores=[gpa_decimal(x) for x in data.get("assignment_scores", [])],
            project_score=(
                gpa_decimal(data["project_score"])
                if data.get("project_score") is not None
                else None
            ),
            midterm_score=(
                gpa_decimal(data["midterm_score"])
                if data.get("midterm_score") is not None
                else None
            ),
            final_score=(
                gpa_decimal(data["final_score"])
                if data.get("final_score") is not None
                else None
            ),
            final_numeric_score=(
                gpa_decimal(data["final_numeric_score"])
                if data.get("final_numeric_score") is not None
                else None
            ),
            grade_points=(
                gpa_decimal(data["grade_points"])
                if data.get("grade_points") is not None
                else None
            ),
            status=data.get("status", "enrolled"),
        )


@dataclass
class ThesisRecord:
    title: str
    advisor_id: str
    draft_progress: int = 0  # 0-100
    defense_score: Optional[Decimal] = None
    defended: bool = False
    approved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "advisor_id": self.advisor_id,
            "draft_progress": self.draft_progress,
            "defense_score": str(self.defense_score) if self.defense_score is not None else None,
            "defended": self.defended,
            "approved": self.approved,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ThesisRecord":
        return cls(
            title=data["title"],
            advisor_id=data["advisor_id"],
            draft_progress=int(data.get("draft_progress", 0)),
            defense_score=(
                gpa_decimal(data["defense_score"])
                if data.get("defense_score") is not None
                else None
            ),
            defended=bool(data.get("defended", False)),
            approved=bool(data.get("approved", False)),
        )


@dataclass
class Diploma:
    diploma_id: str
    character_id: str
    student_name: str
    university_id: str
    major_id: str
    degree_level: str
    final_gpa: Decimal
    honors: str
    skills_earned: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.final_gpa = gpa_decimal(self.final_gpa)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "diploma_id": self.diploma_id,
            "character_id": self.character_id,
            "student_name": self.student_name,
            "university_id": self.university_id,
            "major_id": self.major_id,
            "degree_level": self.degree_level,
            "final_gpa": str(self.final_gpa),
            "honors": self.honors,
            "skills_earned": list(self.skills_earned),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Diploma":
        return cls(
            diploma_id=data["diploma_id"],
            character_id=data["character_id"],
            student_name=data["student_name"],
            university_id=data["university_id"],
            major_id=data["major_id"],
            degree_level=data["degree_level"],
            final_gpa=gpa_decimal(data["final_gpa"]),
            honors=data["honors"],
            skills_earned=list(data.get("skills_earned", [])),
        )


@dataclass
class StudentDossier:
    student_id: str
    character_id: str
    university_id: str
    major_id: str
    degree_level: str = "bachelor"
    current_semester: int = 1
    status: str = "active"  # active, probation, on_leave, graduated, withdrawn
    add_drop_open: bool = True
    advisor_id: Optional[str] = None
    tuition_balance_due: Decimal = field(default_factory=lambda: DECIMAL_ZERO)
    tuition_paid_total: Decimal = field(default_factory=lambda: DECIMAL_ZERO)
    enrollments: Dict[str, CourseEnrollment] = field(default_factory=dict)
    transfer_history: List[str] = field(default_factory=list)
    major_change_history: List[str] = field(default_factory=list)
    leave_semesters: List[int] = field(default_factory=list)
    thesis: Optional[ThesisRecord] = None
    diploma_id: Optional[str] = None
    cumulative_gpa: Decimal = field(default_factory=lambda: DECIMAL_ZERO)

    def __post_init__(self) -> None:
        self.tuition_balance_due = money(self.tuition_balance_due)
        self.tuition_paid_total = money(self.tuition_paid_total)
        self.cumulative_gpa = gpa_decimal(self.cumulative_gpa)

    def passed_courses(self) -> List[str]:
        return [code for code, e in self.enrollments.items() if e.status == "passed"]

    def active_units(self) -> int:
        return sum(
            e.units
            for e in self.enrollments.values()
            if e.status == "enrolled" and e.semester == self.current_semester
        )

    def recalculate_gpa(self) -> Decimal:
        """Compute unit-weighted GPA as a 2-decimal-place Decimal."""
        total_points = Decimal("0.00")
        total_units = 0
        for e in self.enrollments.values():
            if e.status in ("passed", "failed") and e.grade_points is not None:
                total_points += e.grade_points * Decimal(e.units)
                total_units += e.units
        if total_units == 0:
            self.cumulative_gpa = Decimal("0.00")
        else:
            self.cumulative_gpa = gpa_decimal(total_points / Decimal(total_units))
        if self.status not in ("on_leave", "graduated", "withdrawn"):
            self.status = "probation" if (total_units > 0 and self.cumulative_gpa < Decimal("2.00")) else "active"
        return self.cumulative_gpa

    def weekly_schedule(self) -> Dict[str, List[str]]:
        schedule: Dict[str, List[str]] = {d: [] for d in WEEKDAYS}
        for e in self.enrollments.values():
            if e.status == "enrolled":
                day = e.schedule_slot.split(" ")[0]
                if day in schedule:
                    schedule[day].append(f"{e.course_code} ({e.schedule_slot})")
        return schedule

    def to_dict(self) -> Dict[str, Any]:
        return {
            "student_id": self.student_id,
            "character_id": self.character_id,
            "university_id": self.university_id,
            "major_id": self.major_id,
            "degree_level": self.degree_level,
            "current_semester": self.current_semester,
            "status": self.status,
            "add_drop_open": self.add_drop_open,
            "advisor_id": self.advisor_id,
            "tuition_balance_due": decimal_to_str(self.tuition_balance_due),
            "tuition_paid_total": decimal_to_str(self.tuition_paid_total),
            "enrollments": {k: v.to_dict() for k, v in self.enrollments.items()},
            "transfer_history": list(self.transfer_history),
            "major_change_history": list(self.major_change_history),
            "leave_semesters": list(self.leave_semesters),
            "thesis": self.thesis.to_dict() if self.thesis else None,
            "diploma_id": self.diploma_id,
            "cumulative_gpa": str(self.cumulative_gpa),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudentDossier":
        return cls(
            student_id=data["student_id"],
            character_id=data["character_id"],
            university_id=data["university_id"],
            major_id=data["major_id"],
            degree_level=data.get("degree_level", "bachelor"),
            current_semester=int(data.get("current_semester", 1)),
            status=data.get("status", "active"),
            add_drop_open=bool(data.get("add_drop_open", True)),
            advisor_id=data.get("advisor_id"),
            tuition_balance_due=money(data.get("tuition_balance_due", "0.00")),
            tuition_paid_total=money(data.get("tuition_paid_total", "0.00")),
            enrollments={
                k: CourseEnrollment.from_dict(v)
                for k, v in data.get("enrollments", {}).items()
            },
            transfer_history=list(data.get("transfer_history", [])),
            major_change_history=list(data.get("major_change_history", [])),
            leave_semesters=list(data.get("leave_semesters", [])),
            thesis=ThesisRecord.from_dict(data["thesis"]) if data.get("thesis") else None,
            diploma_id=data.get("diploma_id"),
            cumulative_gpa=gpa_decimal(data.get("cumulative_gpa", "0.00")),
        )


class AcademicManager:
    """Orchestrates admissions, course lifecycle, GPA, transfers, thesis, and diplomas."""

    def __init__(
        self,
        network: UniversityNetwork,
        majors: Dict[str, MajorDef],
        accessibility: AccessibilityManager,
        dossiers: Optional[Dict[str, StudentDossier]] = None,
        diplomas: Optional[Dict[str, Diploma]] = None,
    ) -> None:
        self.network = network
        self.majors = majors
        self.accessibility = accessibility
        self.dossiers: Dict[str, StudentDossier] = dossiers or {}
        self.diplomas: Dict[str, Diploma] = diplomas or {}

    def apply_and_enroll(
        self,
        character: CharacterProfile,
        university_id: str,
        major_id: str,
        degree_level: str = "bachelor",
    ) -> StudentDossier:
        if not character.high_school_diploma:
            raise ValueError("High school diploma (Package 01) required for admission")
        uni = self.network.get(university_id)
        if major_id not in self.majors:
            raise KeyError(f"Unknown major_id: {major_id}")
        major = self.majors[major_id]
        if not uni.offers_major(major_id):
            raise ValueError(f"University {university_id} does not offer major {major_id}")
        if character.high_school_gpa < uni.min_high_school_gpa:
            raise ValueError(
                f"GPA {character.high_school_gpa} below minimum {uni.min_high_school_gpa}"
            )
        if degree_level not in major.degree_levels:
            raise ValueError(
                f"Degree level {degree_level!r} not available for {major_id}"
            )

        uni.reserve_seat()
        student_id = f"STU-{character.character_id}-{major_id[:3].upper()}"
        tuition_due = money(uni.tuition_per_semester + (major.tuition_per_semester * Decimal("0.25")))
        dossier = StudentDossier(
            student_id=student_id,
            character_id=character.character_id,
            university_id=university_id,
            major_id=major_id,
            degree_level=degree_level,
            tuition_balance_due=tuition_due,
        )
        self.dossiers[student_id] = dossier
        self.accessibility.announce(
            f"Admitted {character.name} to {uni.name.en} in {major.name.en}. Tuition due: ${tuition_due}.",
            f"پذیرش {character.name} در {uni.name.fa}، رشته {major.name.fa} انجام شد. شهریه: {tuition_due}.",
            aria_live="assertive",
            audio_cue="confirm",
            category="admission",
        )
        return dossier

    def pay_tuition(
        self,
        student_id: str,
        character: CharacterProfile,
        amount: Optional[Decimal] = None,
    ) -> Decimal:
        dossier = self.get_dossier(student_id)
        uni = self.network.get(dossier.university_id)
        pay_amount = dossier.tuition_balance_due if amount is None else money(amount)
        if pay_amount <= DECIMAL_ZERO:
            raise ValueError("Payment amount must be positive")
        if pay_amount > dossier.tuition_balance_due:
            pay_amount = dossier.tuition_balance_due

        character.charge(pay_amount)
        uni.collect_tuition(pay_amount)
        dossier.tuition_balance_due = money(dossier.tuition_balance_due - pay_amount)
        dossier.tuition_paid_total = money(dossier.tuition_paid_total + pay_amount)

        self.accessibility.announce(
            f"Tuition paid: ${pay_amount}. Remaining due: ${dossier.tuition_balance_due}.",
            f"شهریه پرداخت شد: {pay_amount}. مانده بدهی: {dossier.tuition_balance_due}.",
            aria_live="polite",
            audio_cue="confirm",
            category="finance",
        )
        return pay_amount

    def get_dossier(self, student_id: str) -> StudentDossier:
        if student_id not in self.dossiers:
            raise KeyError(f"Unknown student_id: {student_id}")
        return self.dossiers[student_id]

    def register_course(
        self, student_id: str, course_code: str, max_units: int = 20
    ) -> CourseEnrollment:
        dossier = self.get_dossier(student_id)
        if dossier.status == "on_leave":
            raise ValueError("Cannot register courses while on academic leave")
        if dossier.status == "graduated":
            raise ValueError("Graduated student cannot register courses")
        major = self.majors[dossier.major_id]
        course: CourseDef = major.get_course(course_code)

        if course_code in dossier.enrollments and dossier.enrollments[course_code].status in ("enrolled", "passed"):
            raise ValueError(f"Already enrolled or passed: {course_code}")

        passed = set(dossier.passed_courses())
        missing = [p for p in course.prerequisites if p not in passed]
        if missing:
            raise ValueError(
                f"Missing prerequisites for {course_code}: {', '.join(missing)}"
            )

        effective_cap = 12 if dossier.status == "probation" else max_units
        if dossier.active_units() + course.units > effective_cap:
            raise ValueError(
                f"Unit limit exceeded ({dossier.active_units() + course.units} > {effective_cap})"
            )

        slot_day = WEEKDAYS[len(dossier.enrollments) % len(WEEKDAYS)]
        slot_hour = 9 + (len(dossier.enrollments) % 4) * 2
        enrollment = CourseEnrollment(
            course_code=course.course_code,
            title_en=course.title.en,
            title_fa=course.title.fa,
            units=course.units,
            semester=dossier.current_semester,
            schedule_slot=f"{slot_day} {slot_hour:02d}:00",
        )
        dossier.enrollments[course_code] = enrollment
        self.accessibility.announce(
            f"Registered {course.course_code} ({course.title.en}) at {enrollment.schedule_slot}.",
            f"درس {course.course_code} ({course.title.fa}) در زمان {enrollment.schedule_slot} ثبت شد.",
            aria_live="polite",
            audio_cue="confirm",
            category="registration",
        )
        return enrollment

    def drop_course(self, student_id: str, course_code: str) -> None:
        dossier = self.get_dossier(student_id)
        if not dossier.add_drop_open:
            raise ValueError("Add/drop period is closed")
        if course_code not in dossier.enrollments:
            raise KeyError(f"Not enrolled in {course_code}")
        enrollment = dossier.enrollments[course_code]
        if enrollment.status != "enrolled":
            raise ValueError(f"Cannot drop course with status {enrollment.status}")
        enrollment.status = "dropped"
        self.accessibility.announce(
            f"Dropped course {course_code} during add/drop period.",
            f"درس {course_code} در بازه حذف و اضافه حذف شد.",
            aria_live="polite",
            audio_cue="info",
            category="add_drop",
        )

    def complete_course(
        self,
        student_id: str,
        character: CharacterProfile,
        course_code: str,
        assignment_scores: List[Decimal],
        project_score: Decimal,
        midterm_score: Decimal,
        final_score: Decimal,
        attended_sessions: int = 14,
        total_sessions: int = 16,
    ) -> Tuple[Decimal, Decimal, bool]:
        dossier = self.get_dossier(student_id)
        enrollment = dossier.enrollments[course_code]
        enrollment.attendance_sessions = total_sessions
        enrollment.attended_sessions = attended_sessions
        enrollment.assignment_scores = [gpa_decimal(s) for s in assignment_scores]
        enrollment.project_score = gpa_decimal(project_score)
        enrollment.midterm_score = gpa_decimal(midterm_score)
        enrollment.final_score = gpa_decimal(final_score)

        numeric, points, passed = enrollment.compute_final_grade()
        dossier.recalculate_gpa()

        if passed:
            course = self.majors[dossier.major_id].get_course(course_code)
            for skill, pts in course.skills_granted.items():
                character.add_skill(skill, pts)
        self.accessibility.announce(
            f"Course {course_code} graded: {numeric}/100 ({points} GPA). Status: {enrollment.status}. Cumulative GPA: {dossier.cumulative_gpa}.",
            f"نمره درس {course_code}: {numeric} از ۱۰۰ (معدل درس {points}). وضعیت: {enrollment.status}. معدل کل: {dossier.cumulative_gpa}.",
            aria_live="polite",
            audio_cue="confirm" if passed else "alert",
            category="grades",
        )
        return numeric, points, passed

    def request_academic_leave(self, student_id: str, semester: int) -> None:
        dossier = self.get_dossier(student_id)
        dossier.status = "on_leave"
        if semester not in dossier.leave_semesters:
            dossier.leave_semesters.append(semester)
        self.accessibility.announce(
            f"Academic leave approved for semester {semester}.",
            f"مرخصی تحصیلی برای ترم {semester} تأیید شد.",
            aria_live="polite",
            audio_cue="info",
            category="academics",
        )

    def return_from_leave(self, student_id: str) -> None:
        dossier = self.get_dossier(student_id)
        dossier.status = "active"
        dossier.recalculate_gpa()

    def transfer_university(self, student_id: str, target_university_id: str) -> None:
        dossier = self.get_dossier(student_id)
        old_uni = self.network.get(dossier.university_id)
        new_uni = self.network.get(target_university_id)
        if not new_uni.offers_major(dossier.major_id):
            raise ValueError(
                f"Target university {target_university_id} does not offer {dossier.major_id}"
            )
        new_uni.reserve_seat()
        old_uni.release_seat()
        dossier.transfer_history.append(f"{dossier.university_id}->{target_university_id}")
        dossier.university_id = target_university_id
        self.accessibility.announce(
            f"Transferred to {new_uni.name.en}.",
            f"انتقالی به {new_uni.name.fa} انجام شد.",
            aria_live="assertive",
            audio_cue="confirm",
            category="transfer",
        )

    def change_major(self, student_id: str, new_major_id: str) -> None:
        dossier = self.get_dossier(student_id)
        uni = self.network.get(dossier.university_id)
        if new_major_id not in self.majors or not uni.offers_major(new_major_id):
            raise ValueError(f"Major {new_major_id} is not offered at {uni.university_id}")
        dossier.major_change_history.append(f"{dossier.major_id}->{new_major_id}")
        dossier.major_id = new_major_id
        self.accessibility.announce(
            f"Major changed to {self.majors[new_major_id].name.en}.",
            f"تغییر رشته به {self.majors[new_major_id].name.fa} انجام شد.",
            aria_live="polite",
            audio_cue="confirm",
            category="major_change",
        )

    def assign_advisor(self, student_id: str, advisor_id: str) -> None:
        dossier = self.get_dossier(student_id)
        dossier.advisor_id = advisor_id

    def submit_thesis(self, student_id: str, title: str, advisor_id: str, progress: int = 100) -> ThesisRecord:
        dossier = self.get_dossier(student_id)
        dossier.thesis = ThesisRecord(
            title=title,
            advisor_id=advisor_id,
            draft_progress=max(0, min(100, int(progress))),
        )
        return dossier.thesis

    def defend_thesis(self, student_id: str, defense_score: Decimal) -> bool:
        dossier = self.get_dossier(student_id)
        if not dossier.thesis:
            raise ValueError("No thesis submitted")
        score = gpa_decimal(defense_score)
        dossier.thesis.defense_score = score
        dossier.thesis.defended = True
        dossier.thesis.approved = score >= Decimal("70.00")
        self.accessibility.announce(
            f"Thesis defense completed: {score}/100 ({'approved' if dossier.thesis.approved else 'revision required'}).",
            f"دفاع از پایان‌نامه انجام شد: {score} از ۱۰۰ ({'تأیید شد' if dossier.thesis.approved else 'نیازمند اصلاح'}).",
            aria_live="assertive",
            audio_cue="confirm" if dossier.thesis.approved else "alert",
            category="thesis",
        )
        return dossier.thesis.approved

    def graduate(self, student_id: str, character: CharacterProfile) -> Diploma:
        dossier = self.get_dossier(student_id)
        major = self.majors[dossier.major_id]
        required_codes = {c.course_code for c in major.courses if c.is_core}
        passed_codes = set(dossier.passed_courses())
        missing = required_codes - passed_codes
        if missing:
            raise ValueError(f"Missing required courses for graduation: {sorted(missing)}")
        if dossier.tuition_balance_due > DECIMAL_ZERO:
            raise ValueError(f"Outstanding tuition due: {dossier.tuition_balance_due}")
        if dossier.thesis and not dossier.thesis.approved:
            raise ValueError("Thesis defense must be approved before graduation")

        gpa = dossier.recalculate_gpa()
        if gpa < Decimal("2.00"):
            raise ValueError(f"Minimum GPA 2.00 required to graduate (current: {gpa})")

        honors = (
            "summa_cum_laude"
            if gpa >= Decimal("3.80")
            else "magna_cum_laude"
            if gpa >= Decimal("3.50")
            else "good_standing"
        )
        diploma_id = f"DIP-{dossier.university_id[-4:].upper()}-{dossier.major_id[:3].upper()}-{character.character_id}"
        diploma = Diploma(
            diploma_id=diploma_id,
            character_id=character.character_id,
            student_name=character.name,
            university_id=dossier.university_id,
            major_id=dossier.major_id,
            degree_level=dossier.degree_level,
            final_gpa=gpa,
            honors=honors,
            skills_earned=list(major.output_skills),
        )
        self.diplomas[diploma_id] = diploma
        dossier.diploma_id = diploma_id
        dossier.status = "graduated"
        if diploma_id not in character.degrees:
            character.degrees.append(diploma_id)
        for skill in major.output_skills:
            character.add_skill(skill, 10)

        self.accessibility.announce(
            f"Graduated! Diploma {diploma_id} issued for {major.name.en} with GPA {gpa} ({honors}).",
            f"فارغ‌التحصیلی! مدرک {diploma_id} برای رشته {major.name.fa} با معدل {gpa} صادر شد.",
            aria_live="assertive",
            audio_cue="confirm",
            category="graduation",
        )
        return diploma

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dossiers": {k: v.to_dict() for k, v in self.dossiers.items()},
            "diplomas": {k: v.to_dict() for k, v in self.diplomas.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        network: UniversityNetwork,
        majors: Dict[str, MajorDef],
        accessibility: AccessibilityManager,
    ) -> "AcademicManager":
        return cls(
            network=network,
            majors=majors,
            accessibility=accessibility,
            dossiers={
                k: StudentDossier.from_dict(v)
                for k, v in data.get("dossiers", {}).items()
            },
            diplomas={
                k: Diploma.from_dict(v)
                for k, v in data.get("diplomas", {}).items()
            },
        )
