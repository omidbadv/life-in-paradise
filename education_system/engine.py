"""Core simulation engine for Paradise nationwide education_system (1,000 regions)."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .catalog import build_default_catalog
from .curriculum import (
    LEVEL_PREREQUISITES,
    MIN_ADMISSION_GPA,
    MIN_TERMS_REQUIRED,
    compute_unlocked_careers,
    get_courses_for_term,
)
from .i18n import Announcement, make_announcement
from .models import (
    LEVEL_LABELS,
    SCHEMA_VERSION,
    AcademicStanding,
    CourseRecord,
    DegreeRecord,
    EducationLevel,
    HighSchoolTrack,
    Institution,
    Major,
    PhDMilestone,
    StudentRecord,
)


def score_to_gpa(score_percent: float) -> float:
    """Convert 0–100 percentage score to a 4.0 GPA scale."""
    s = max(0.0, min(100.0, score_percent))
    if s >= 90:
        return 4.0
    if s >= 85:
        return 3.7
    if s >= 80:
        return 3.3
    if s >= 75:
        return 3.0
    if s >= 70:
        return 2.7
    if s >= 65:
        return 2.3
    if s >= 60:
        return 2.0
    if s >= 55:
        return 1.7
    if s >= 50:
        return 1.0
    return 0.0


class EducationSystem:
    """Nationwide education simulation covering all 500 provinces and 500 states."""

    def __init__(
        self,
        *,
        seed: int = 42,
        current_year: int = 2026,
        institutions: Optional[List[Institution]] = None,
    ) -> None:
        self.schema_version = SCHEMA_VERSION
        self.seed = seed
        self._rng = random.Random(seed)
        self.current_year = current_year
        inst_list = institutions if institutions is not None else build_default_catalog(seed=seed)
        self.institutions: Dict[str, Institution] = {i.institution_id: i for i in inst_list}
        self._by_region: Dict[str, List[Institution]] = {}
        self._by_kind: Dict[str, List[Institution]] = {"province": [], "state": []}
        self._by_climate: Dict[str, List[Institution]] = {}
        self._rebuild_indexes()
        self.students: Dict[str, StudentRecord] = {}
        self.announcements: List[Announcement] = []
        self._degree_counter = 0

    def _rebuild_indexes(self) -> None:
        self._by_region.clear()
        self._by_kind = {"province": [], "state": []}
        self._by_climate.clear()
        for inst in self.institutions.values():
            self._by_region.setdefault(inst.province_id, []).append(inst)
            self._by_kind.setdefault(inst.region_kind, []).append(inst)
            self._by_climate.setdefault(inst.climate_zone, []).append(inst)

    # --- Announcements & Accessibility ---
    def _emit(
        self,
        event_key: str,
        text_fa: str,
        text_en: str,
        *,
        aria_live: str = "polite",
        sound_key: str = "edu_notify",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Announcement:
        ann = make_announcement(
            event_key,
            text_fa,
            text_en,
            aria_live="assertive" if aria_live == "assertive" else "polite",
            sound_key=sound_key,
            metadata=metadata,
        )
        self.announcements.append(ann)
        return ann

    def pop_announcements(self, lang: str = "fa") -> List[Dict[str, Any]]:
        """Drain queued screen-reader aria-live announcements."""
        payloads = [a.to_aria_payload(lang) for a in self.announcements]
        self.announcements.clear()
        return payloads

    # --- Fast O(1)-indexed Catalog & Discovery ---
    def list_institutions(
        self,
        *,
        province_id: Optional[str] = None,
        region_id: Optional[str] = None,
        region_kind: Optional[str] = None,
        city_id: Optional[str] = None,
        climate_zone: Optional[str] = None,
        level: Optional[EducationLevel] = None,
        min_accessibility: int = 0,
    ) -> List[Institution]:
        """Filter institutions across all 500 provinces and 500 states."""
        target_region = region_id or province_id
        if target_region is not None:
            pool = self._by_region.get(target_region, [])
        elif climate_zone is not None:
            pool = self._by_climate.get(climate_zone, [])
        elif region_kind is not None:
            pool = self._by_kind.get(region_kind, [])
        else:
            pool = list(self.institutions.values())

        results: List[Institution] = []
        for inst in pool:
            if target_region and inst.province_id != target_region:
                continue
            if region_kind and inst.region_kind != region_kind:
                continue
            if city_id and inst.city_id != city_id:
                continue
            if climate_zone and inst.climate_zone != climate_zone:
                continue
            if level and level not in inst.levels:
                continue
            if inst.accessibility_rating < min_accessibility:
                continue
            results.append(inst)
        return sorted(results, key=lambda i: i.institution_id)

    def get_national_summary(self) -> Dict[str, Any]:
        """Return fast nationwide rollup across all 500 provinces and 500 states."""
        provinces = {i.province_id for i in self._by_kind.get("province", [])}
        states = {i.province_id for i in self._by_kind.get("state", [])}
        total_capacity = 0
        total_enrolled = 0
        closed_count = 0
        for inst in self.institutions.values():
            total_capacity += inst.capacity
            total_enrolled += inst.enrolled_count
            if inst.is_closed:
                closed_count += 1
        return {
            "total_provinces": len(provinces),
            "total_states": len(states),
            "total_regions": len(provinces) + len(states),
            "total_institutions": len(self.institutions),
            "total_capacity": total_capacity,
            "total_enrolled": total_enrolled,
            "closed_institutions": closed_count,
            "registered_students": len(self.students),
        }

    # --- Weather Closure Hooks (weather_time/ compatible) ---
    def apply_weather_alert(
        self,
        alert_type: str,
        *,
        province_id: Optional[str] = None,
        region_id: Optional[str] = None,
        region_kind: Optional[str] = None,
        climate_zone: Optional[str] = None,
        severity: str = "severe",
    ) -> List[Institution]:
        """Close matching schools during snow/blizzard/storm alerts and emit assertive announcements."""
        alert = alert_type.lower()
        should_close = alert in {"snow", "blizzard", "storm", "flood", "extreme_heat", "sandstorm"} and severity in {
            "severe",
            "extreme",
            "warning",
        }
        if not should_close:
            return []

        pool = self.list_institutions(
            region_id=region_id or province_id,
            region_kind=region_kind,
            climate_zone=climate_zone,
        )
        for inst in pool:
            inst.is_closed = True
            inst.closure_reason_fa = f"تعطیلی به دلیل هشدار جوی ({alert_type})"
            inst.closure_reason_en = f"Closed due to weather alert ({alert_type})"

        if pool:
            self._emit(
                "edu_weather_closure",
                f"هشدار: {len(pool)} مرکز آموزشی به دلیل شرایط جوی ({alert_type}) تعطیل شد.",
                f"Alert: {len(pool)} educational institutions closed due to weather ({alert_type}).",
                aria_live="assertive",
                sound_key="edu_alert_closure",
                metadata={
                    "alert_type": alert_type,
                    "count": len(pool),
                    "region_id": region_id or province_id,
                    "climate_zone": climate_zone,
                },
            )
        return pool

    def clear_weather_closures(
        self,
        *,
        province_id: Optional[str] = None,
        region_id: Optional[str] = None,
        region_kind: Optional[str] = None,
        climate_zone: Optional[str] = None,
    ) -> int:
        """Reopen closed institutions after severe weather passes."""
        pool = self.list_institutions(
            region_id=region_id or province_id,
            region_kind=region_kind,
            climate_zone=climate_zone,
        )
        reopened = 0
        for inst in pool:
            if inst.is_closed:
                inst.is_closed = False
                inst.closure_reason_fa = ""
                inst.closure_reason_en = ""
                reopened += 1
        if reopened:
            self._emit(
                "edu_weather_reopen",
                f"{reopened} مرکز آموزشی پس از بهبود شرایط جوی بازگشایی شد.",
                f"{reopened} educational institutions reopened after weather cleared.",
                aria_live="polite",
                sound_key="edu_bell",
                metadata={"count": reopened},
            )
        return reopened

    # --- Student Registration & Character Creator Hook ---
    def register_student(
        self,
        student_id: str,
        full_name: str,
        *,
        energy: float = 100.0,
        stress: float = 10.0,
    ) -> StudentRecord:
        student = StudentRecord(
            student_id=student_id,
            full_name=full_name,
            energy=max(0.0, min(100.0, energy)),
            stress=max(0.0, min(100.0, stress)),
        )
        self.students[student_id] = student
        self._emit(
            "edu_student_registered",
            f"پرونده تحصیلی {full_name} با موفقیت ثبت شد.",
            f"Academic profile for {full_name} has been registered.",
            aria_live="polite",
            sound_key="edu_notify",
            metadata={"student_id": student_id},
        )
        return student

    def check_prerequisites(self, student_id: str, level: EducationLevel) -> Tuple[bool, str, str]:
        student = self.students[student_id]
        allowed_priors = LEVEL_PREREQUISITES[level]
        if allowed_priors:
            if not any(student.has_degree(prior) for prior in allowed_priors):
                req_en = " or ".join(LEVEL_LABELS[p]["en"] for p in allowed_priors)
                req_fa = " یا ".join(LEVEL_LABELS[p]["fa"] for p in allowed_priors)
                return (
                    False,
                    f"پیش‌نیاز مدرک {req_fa} احراز نشده است.",
                    f"Missing prerequisite degree: {req_en}.",
                )
            min_gpa = MIN_ADMISSION_GPA[level]
            if student.overall_gpa < min_gpa:
                return (
                    False,
                    f"معدل کل ({student.overall_gpa:.2f}) کمتر از حداقل مورد نیاز ({min_gpa:.2f}) است.",
                    f"Cumulative GPA ({student.overall_gpa:.2f}) is below minimum ({min_gpa:.2f}).",
                )
        return True, "شرایط پذیرش احراز شده است.", "Admission prerequisites met."

    def enroll(
        self,
        student_id: str,
        institution_id: str,
        level: EducationLevel,
        *,
        track: Optional[HighSchoolTrack] = None,
        major: Optional[Major] = None,
    ) -> StudentRecord:
        student = self.students[student_id]
        inst = self.institutions[institution_id]

        if level not in inst.levels:
            raise ValueError(f"Institution {institution_id} does not offer {level.value}")
        if not inst.has_seat:
            raise ValueError(f"Institution {institution_id} is at full capacity")

        ok, msg_fa, msg_en = self.check_prerequisites(student_id, level)
        if not ok:
            self._emit("edu_enroll_rejected", msg_fa, msg_en, aria_live="assertive", sound_key="edu_error")
            raise ValueError(msg_en)

        if level == EducationLevel.HIGH_SCHOOL:
            chosen_track = track or HighSchoolTrack.MATH_PHYSICS
            if inst.tracks and chosen_track not in inst.tracks:
                raise ValueError(f"Track {chosen_track.value} not offered at {institution_id}")
            student.current_track = chosen_track
            student.current_grade = 10
        elif level == EducationLevel.ELEMENTARY:
            student.current_grade = 1
            student.current_track = None
        elif level == EducationLevel.MIDDLE_SCHOOL:
            student.current_grade = 7
            student.current_track = None
        else:
            student.current_grade = 0
            student.current_track = None

        chosen_major = major
        if level in (EducationLevel.ASSOCIATE, EducationLevel.BACHELOR, EducationLevel.MASTER, EducationLevel.PHD):
            chosen_major = major or (inst.majors[0] if inst.majors else Major.COMPUTER_SCIENCE)
            if inst.majors and chosen_major not in inst.majors:
                raise ValueError(f"Major {chosen_major.value} not offered at {institution_id}")
        student.current_major = chosen_major

        scholarship = 0.0
        if inst.scholarship_max_rate > 0 and student.overall_gpa >= 3.2:
            merit_factor = min(1.0, (student.overall_gpa - 3.0) / 1.0)
            scholarship = round(inst.scholarship_max_rate * merit_factor, 2)

        student.current_institution_id = inst.institution_id
        student.current_level = level
        student.current_term = 1
        student.terms_completed_in_level = 0
        student.credits_completed_in_level = 0
        student.scholarship_rate = scholarship
        student.tuition_due = int(round(inst.tuition_per_term * (1.0 - scholarship)))
        student.standing = AcademicStanding.GOOD
        student.master_thesis_defended = False
        student.master_thesis_title = None
        if level == EducationLevel.PHD:
            student.phd_milestones = {m.value: False for m in PhDMilestone}
            student.phd_publications = []
            student.phd_dissertation_title = None

        inst.enrolled_count += 1
        self._register_term_courses(student)

        lbl_fa = LEVEL_LABELS[level]["fa"]
        lbl_en = LEVEL_LABELS[level]["en"]
        self._emit(
            "edu_enrolled",
            f"{student.full_name} در مقطع {lbl_fa} در «{inst.name_fa}» ثبت‌نام شد. بورسیه: {int(scholarship * 100)}٪.",
            f"{student.full_name} enrolled in {lbl_en} at {inst.name_en}. Scholarship: {int(scholarship * 100)}%.",
            aria_live="polite",
            sound_key="edu_enroll_success",
            metadata={"student_id": student_id, "institution_id": institution_id, "level": level.value},
        )
        return student

    def _register_term_courses(self, student: StudentRecord) -> List[CourseRecord]:
        if student.current_level is None:
            return []
        specs = get_courses_for_term(
            student.current_level,
            grade=max(1, student.current_grade),
            track=student.current_track,
            major=student.current_major,
        )
        records = [
            CourseRecord(
                code=s.code,
                title_fa=s.title_fa,
                title_en=s.title_en,
                credits=s.credits,
                term_number=student.current_term,
                level=student.current_level,
            )
            for s in specs
        ]
        student.active_courses = records
        return records

    # --- Attendance, Study & Energy/Stress Hooks ---
    def record_attendance(self, student_id: str, *, present: bool = True) -> bool:
        student = self.students[student_id]
        if not student.current_institution_id:
            return False
        inst = self.institutions[student.current_institution_id]
        if inst.is_closed:
            self._emit(
                "edu_attendance_snow_day",
                f"به دلیل تعطیلی جوی «{inst.name_fa}»، غیبت ثبت نشد.",
                f"No absence recorded because {inst.name_en} is closed due to weather.",
                aria_live="polite",
                sound_key="edu_notify",
            )
            return False

        student.attendance_days_total += 1
        if present:
            student.attendance_days_present += 1
        rate = student.attendance_rate
        for course in student.active_courses:
            course.attendance_rate = rate
        return present

    def study(self, student_id: str, hours: float = 2.0) -> StudentRecord:
        student = self.students[student_id]
        hrs = max(0.5, float(hours))
        student.energy = max(0.0, student.energy - hrs * 4.0)
        student.stress = min(100.0, student.stress + hrs * 2.5)
        if student.active_courses:
            per_course = hrs / len(student.active_courses)
            for course in student.active_courses:
                course.study_hours += per_course
        self._emit(
            "edu_studied",
            f"{student.full_name} به مدت {hrs:.1f} ساعت مطالعه کرد. انرژی: {student.energy:.0f}، استرس: {student.stress:.0f}.",
            f"{student.full_name} studied for {hrs:.1f} hours. Energy: {student.energy:.0f}, Stress: {student.stress:.0f}.",
            aria_live="polite",
            sound_key="edu_page_turn",
        )
        return student

    def rest(self, student_id: str, *, energy_gain: float = 30.0, stress_relief: float = 20.0) -> StudentRecord:
        student = self.students[student_id]
        student.energy = min(100.0, student.energy + energy_gain)
        student.stress = max(0.0, student.stress - stress_relief)
        return student

    # --- Exams, Grading, Standing & Term Progression ---
    def complete_term(
        self,
        student_id: str,
        *,
        study_bonus: float = 0.0,
        forced_score: Optional[float] = None,
    ) -> Dict[str, Any]:
        student = self.students[student_id]
        if student.current_level is None or not student.active_courses:
            raise ValueError("Student is not actively enrolled in a term")

        energy_factor = (student.energy - 50.0) * 0.15
        stress_penalty = max(0.0, student.stress - 55.0) * 0.12
        term_points = 0.0
        term_credits = 0
        passed_all = True

        for course in student.active_courses:
            if forced_score is not None:
                score = float(forced_score)
            else:
                base = 72.0 + min(18.0, course.study_hours * 2.2) + study_bonus + energy_factor - stress_penalty
                base += (course.attendance_rate - 0.85) * 20.0
                score = max(0.0, min(100.0, base + self._rng.uniform(-4.0, 4.0)))
            gp = score_to_gpa(score)
            course.score_percent = round(score, 2)
            course.grade_point = gp
            course.passed = gp >= 1.0
            if not course.passed:
                passed_all = False
            else:
                student.credits_completed_in_level += course.credits
            term_points += gp * course.credits
            term_credits += course.credits
            student.completed_courses.append(course)

        term_gpa = round(term_points / term_credits, 2) if term_credits else 0.0
        student.active_courses = []
        student.terms_completed_in_level += 1
        student.current_term += 1

        if student.current_level in (EducationLevel.ELEMENTARY, EducationLevel.MIDDLE_SCHOOL, EducationLevel.HIGH_SCHOOL):
            if passed_all:
                student.current_grade += 1

        cum_gpa = student.overall_gpa
        if cum_gpa >= 3.5:
            student.standing = AcademicStanding.HONORS
        elif cum_gpa >= 2.0:
            student.standing = AcademicStanding.GOOD
        elif cum_gpa >= 1.5:
            student.standing = AcademicStanding.PROBATION
        else:
            student.standing = AcademicStanding.SUSPENDED

        if student.current_level == EducationLevel.PHD and student.terms_completed_in_level >= 2:
            student.phd_milestones[PhDMilestone.COURSEWORK.value] = True

        if student.terms_completed_in_level < MIN_TERMS_REQUIRED[student.current_level]:
            self._register_term_courses(student)

        sound_key = "edu_honors" if student.standing == AcademicStanding.HONORS else "edu_term_complete"
        self._emit(
            "edu_term_completed",
            f"پایان ترم برای {student.full_name}. معدل ترم: {term_gpa:.2f}، معدل کل: {cum_gpa:.2f}، وضعیت: {student.standing.value}.",
            f"Term completed for {student.full_name}. Term GPA: {term_gpa:.2f}, Cumulative GPA: {cum_gpa:.2f}, Standing: {student.standing.value}.",
            aria_live="assertive" if student.standing in (AcademicStanding.PROBATION, AcademicStanding.SUSPENDED) else "polite",
            sound_key=sound_key,
            metadata={"term_gpa": term_gpa, "cumulative_gpa": cum_gpa, "standing": student.standing.value},
        )
        return {
            "term_gpa": term_gpa,
            "cumulative_gpa": cum_gpa,
            "standing": student.standing.value,
            "passed_all": passed_all,
            "terms_completed_in_level": student.terms_completed_in_level,
        }

    # --- Graduate / PhD Milestones ---
    def defend_master_thesis(self, student_id: str, thesis_title: str) -> bool:
        student = self.students[student_id]
        if student.current_level != EducationLevel.MASTER:
            raise ValueError("Student is not enrolled in a Master's program")
        student.master_thesis_title = thesis_title
        student.master_thesis_defended = True
        self._emit(
            "edu_master_thesis_defended",
            f"پایان‌نامه کارشناسی ارشد «{thesis_title}» با موفقیت دفاع شد.",
            f"Master's thesis '{thesis_title}' successfully defended.",
            aria_live="polite",
            sound_key="edu_graduation",
        )
        return True

    def pass_phd_comprehensive_exam(self, student_id: str) -> bool:
        student = self.students[student_id]
        if student.current_level != EducationLevel.PHD:
            raise ValueError("Student is not enrolled in a PhD program")
        student.phd_milestones[PhDMilestone.COMPREHENSIVE_EXAM.value] = True
        self._emit(
            "edu_phd_comp_exam",
            f"{student.full_name} آزمون جامع دکتری را با موفقیت گذراند.",
            f"{student.full_name} passed the PhD comprehensive exam.",
            aria_live="polite",
            sound_key="edu_honors",
        )
        return True

    def record_phd_research(self, student_id: str, milestone_note: str = "Core experiments completed") -> bool:
        student = self.students[student_id]
        if student.current_level != EducationLevel.PHD:
            raise ValueError("Student is not enrolled in a PhD program")
        student.phd_milestones[PhDMilestone.RESEARCH.value] = True
        self._emit(
            "edu_phd_research",
            f"مرحله پژوهش دکتری ثبت شد: {milestone_note}.",
            f"PhD research milestone recorded: {milestone_note}.",
            aria_live="polite",
            sound_key="edu_notify",
        )
        return True

    def publish_phd_paper(self, student_id: str, paper_title: str) -> int:
        student = self.students[student_id]
        if student.current_level != EducationLevel.PHD:
            raise ValueError("Student is not enrolled in a PhD program")
        student.phd_publications.append(paper_title)
        student.phd_milestones[PhDMilestone.PUBLICATIONS.value] = True
        self._emit(
            "edu_phd_publication",
            f"مقاله علمی «{paper_title}» منتشر شد.",
            f"Peer-reviewed paper '{paper_title}' published.",
            aria_live="polite",
            sound_key="edu_honors",
        )
        return len(student.phd_publications)

    def defend_phd_dissertation(self, student_id: str, dissertation_title: str) -> bool:
        student = self.students[student_id]
        if student.current_level != EducationLevel.PHD:
            raise ValueError("Student is not enrolled in a PhD program")
        required = [
            PhDMilestone.COURSEWORK.value,
            PhDMilestone.COMPREHENSIVE_EXAM.value,
            PhDMilestone.RESEARCH.value,
            PhDMilestone.PUBLICATIONS.value,
        ]
        missing = [k for k in required if not student.phd_milestones.get(k, False)]
        if missing:
            raise ValueError(f"Missing PhD milestones before defense: {', '.join(missing)}")
        student.phd_dissertation_title = dissertation_title
        student.phd_milestones[PhDMilestone.DISSERTATION_DEFENSE.value] = True
        self._emit(
            "edu_phd_defense",
            f"رساله دکتری «{dissertation_title}» با موفقیت دفاع شد!",
            f"PhD dissertation '{dissertation_title}' successfully defended!",
            aria_live="assertive",
            sound_key="edu_graduation",
        )
        return True

    # --- Graduation & Career Unlocking ---
    def graduate(self, student_id: str) -> DegreeRecord:
        student = self.students[student_id]
        if student.current_level is None or student.current_institution_id is None:
            raise ValueError("Student is not currently enrolled")

        level = student.current_level
        required_terms = MIN_TERMS_REQUIRED[level]
        if student.terms_completed_in_level < required_terms:
            raise ValueError(
                f"Requires {required_terms} completed terms for {level.value}, has {student.terms_completed_in_level}"
            )
        if level == EducationLevel.MASTER and not student.master_thesis_defended:
            raise ValueError("Master's thesis must be defended before graduation")
        if level == EducationLevel.PHD:
            if not all(student.phd_milestones.get(m.value, False) for m in PhDMilestone):
                raise ValueError("All PhD milestones including dissertation defense must be completed")

        inst = self.institutions[student.current_institution_id]
        self._degree_counter += 1
        unlocked = compute_unlocked_careers(level, track=student.current_track, major=student.current_major)
        thesis_title = student.phd_dissertation_title if level == EducationLevel.PHD else student.master_thesis_title
        degree = DegreeRecord(
            degree_id=f"DEG-{self._degree_counter:04d}",
            level=level,
            institution_id=inst.institution_id,
            institution_name_fa=inst.name_fa,
            institution_name_en=inst.name_en,
            final_gpa=student.level_gpa or student.overall_gpa,
            standing=student.standing,
            awarded_year=self.current_year,
            track=student.current_track,
            major=student.current_major,
            thesis_title=thesis_title,
            publications=len(student.phd_publications) if level == EducationLevel.PHD else 0,
            unlocked_careers=unlocked,
        )
        student.degrees.append(degree)
        inst.enrolled_count = max(0, inst.enrolled_count - 1)
        student.current_institution_id = None
        student.current_level = None
        student.active_courses = []
        student.tuition_due = 0

        lbl_fa = LEVEL_LABELS[level]["fa"]
        lbl_en = LEVEL_LABELS[level]["en"]
        self._emit(
            "edu_graduated",
            f"تبریک! {student.full_name} مدرک {lbl_fa} را با معدل {degree.final_gpa:.2f} دریافت کرد.",
            f"Congratulations! {student.full_name} earned {lbl_en} with GPA {degree.final_gpa:.2f}.",
            aria_live="assertive",
            sound_key="edu_graduation",
            metadata={"degree_id": degree.degree_id, "level": level.value, "unlocked_careers": unlocked},
        )
        return degree

    def can_apply_for_career(self, student_id: str, career_id: str) -> bool:
        return career_id in self.students[student_id].unlocked_careers()

    # --- Fast Compact Serialization (schema_version = 1) ---
    def to_dict(self) -> Dict[str, Any]:
        # Save only modified institution state on top of deterministic seed for tiny, fast JSON
        baseline = build_default_catalog(seed=self.seed)
        base_map = {i.institution_id: i for i in baseline}
        inst_overrides: Dict[str, Dict[str, Any]] = {}
        for iid, inst in self.institutions.items():
            b = base_map.get(iid)
            if (
                b is None
                or inst.enrolled_count != b.enrolled_count
                or inst.is_closed != b.is_closed
                or inst.closure_reason_fa != b.closure_reason_fa
                or inst.closure_reason_en != b.closure_reason_en
            ):
                inst_overrides[iid] = {
                    "enrolled_count": inst.enrolled_count,
                    "is_closed": inst.is_closed,
                    "closure_reason_fa": inst.closure_reason_fa,
                    "closure_reason_en": inst.closure_reason_en,
                }
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "rng_state": list(self._rng.getstate()[1]),
            "current_year": self.current_year,
            "degree_counter": self._degree_counter,
            "institution_overrides": inst_overrides,
            "students": [s.to_dict() for s in self.students.values()],
            "announcements": [a.to_dict() for a in self.announcements],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EducationSystem":
        if int(data.get("schema_version", 0)) != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {data.get('schema_version')}")
        seed = int(data.get("seed", 42))
        sys = cls(seed=seed, current_year=int(data.get("current_year", 2026)))
        for iid, ov in data.get("institution_overrides", {}).items():
            if iid in sys.institutions:
                inst = sys.institutions[iid]
                inst.enrolled_count = int(ov.get("enrolled_count", inst.enrolled_count))
                inst.is_closed = bool(ov.get("is_closed", inst.is_closed))
                inst.closure_reason_fa = str(ov.get("closure_reason_fa", inst.closure_reason_fa))
                inst.closure_reason_en = str(ov.get("closure_reason_en", inst.closure_reason_en))
        sys._degree_counter = int(data.get("degree_counter", 0))
        sys.students = {s["student_id"]: StudentRecord.from_dict(s) for s in data.get("students", [])}
        sys.announcements = [Announcement.from_dict(a) for a in data.get("announcements", [])]
        if "rng_state" in data:
            sys._rng.setstate((3, tuple(data["rng_state"]), None))
        return sys

    def save_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: str | Path) -> "EducationSystem":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
