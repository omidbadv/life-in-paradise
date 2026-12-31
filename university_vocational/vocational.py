"""Section E: Technical & Vocational Education — 15 required training areas, centers, exams & certificates."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import (
    DECIMAL_ZERO,
    AccessibilityManager,
    CharacterProfile,
    I18nText,
    decimal_to_str,
    gpa_decimal,
    money,
)

REQUIRED_15_VOCATIONAL_AREAS = (
    "language_training",
    "programming",
    "accounting",
    "management",
    "music",
    "cooking",
    "repairs",
    "electrical_work",
    "mechanics",
    "design",
    "driving",
    "tourism",
    "it",
    "office_skills",
    "business_skills",
)


@dataclass
class VocationalCourse:
    course_id: str
    area: str
    title: I18nText
    tuition: Decimal
    duration_weeks: int
    skill_granted: str
    skill_points: int = 20
    pass_score: Decimal = field(default_factory=lambda: gpa_decimal("70.00"))

    def __post_init__(self) -> None:
        self.tuition = money(self.tuition)
        self.pass_score = gpa_decimal(self.pass_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "course_id": self.course_id,
            "area": self.area,
            "title": self.title.to_dict(),
            "tuition": decimal_to_str(self.tuition),
            "duration_weeks": self.duration_weeks,
            "skill_granted": self.skill_granted,
            "skill_points": self.skill_points,
            "pass_score": str(self.pass_score),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VocationalCourse":
        return cls(
            course_id=data["course_id"],
            area=data["area"],
            title=I18nText.from_dict(data["title"]),
            tuition=money(data["tuition"]),
            duration_weeks=int(data["duration_weeks"]),
            skill_granted=data["skill_granted"],
            skill_points=int(data.get("skill_points", 20)),
            pass_score=gpa_decimal(data.get("pass_score", "70.00")),
        )


@dataclass
class VocationalEnrollment:
    enrollment_id: str
    character_id: str
    course_id: str
    placement_level: Optional[str] = None
    tuition_paid: Decimal = field(default_factory=lambda: DECIMAL_ZERO)
    classes_attended: int = 0
    practical_exercises_done: int = 0
    exam_score: Optional[Decimal] = None
    certificate_id: Optional[str] = None
    status: str = "enrolled"  # enrolled, certified, failed

    def __post_init__(self) -> None:
        self.tuition_paid = money(self.tuition_paid)
        if self.exam_score is not None:
            self.exam_score = gpa_decimal(self.exam_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enrollment_id": self.enrollment_id,
            "character_id": self.character_id,
            "course_id": self.course_id,
            "placement_level": self.placement_level,
            "tuition_paid": decimal_to_str(self.tuition_paid),
            "classes_attended": self.classes_attended,
            "practical_exercises_done": self.practical_exercises_done,
            "exam_score": str(self.exam_score) if self.exam_score is not None else None,
            "certificate_id": self.certificate_id,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VocationalEnrollment":
        return cls(
            enrollment_id=data["enrollment_id"],
            character_id=data["character_id"],
            course_id=data["course_id"],
            placement_level=data.get("placement_level"),
            tuition_paid=money(data.get("tuition_paid", "0.00")),
            classes_attended=int(data.get("classes_attended", 0)),
            practical_exercises_done=int(data.get("practical_exercises_done", 0)),
            exam_score=(
                gpa_decimal(data["exam_score"])
                if data.get("exam_score") is not None
                else None
            ),
            certificate_id=data.get("certificate_id"),
            status=data.get("status", "enrolled"),
        )


@dataclass
class VocationalCenter:
    center_id: str
    name: I18nText
    budget: Decimal = field(default_factory=lambda: money("250000.00"))
    areas: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.budget = money(self.budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "budget": decimal_to_str(self.budget),
            "areas": list(self.areas),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VocationalCenter":
        return cls(
            center_id=data["center_id"],
            name=I18nText.from_dict(data["name"]),
            budget=money(data.get("budget", "250000.00")),
            areas=list(data.get("areas", [])),
        )


class VocationalManager:
    """Manages vocational training centers, 15 training areas, exams, and certificates."""

    def __init__(self, accessibility: AccessibilityManager) -> None:
        self.accessibility = accessibility
        self.centers: Dict[str, VocationalCenter] = {
            "voc_central": VocationalCenter(
                "voc_central",
                I18nText("Paradise Skills & Vocational Center", "مرکز مهارت و آموزش فنی‌وحرفه‌ای بهشت"),
                money("500000.00"),
                list(REQUIRED_15_VOCATIONAL_AREAS),
            )
        }
        self.courses: Dict[str, VocationalCourse] = self._build_default_courses()
        self.enrollments: Dict[str, VocationalEnrollment] = {}
        self.certificates: Dict[str, Dict[str, str]] = {}

    @staticmethod
    def _build_default_courses() -> Dict[str, VocationalCourse]:
        raw = [
            ("voc_lang", "language_training", "Practical Language Training", "آموزش کاربردی زبان", "320.00", 8, "communication", 15),
            ("voc_prog", "programming", "Applied Python & Web Programming", "برنامه‌نویسی کاربردی پایتون و وب", "580.00", 12, "programming", 25),
            ("voc_acc", "accounting", "Practical Accounting & Bookkeeping", "حسابداری عملی و دفترداری", "420.00", 10, "accounting", 20),
            ("voc_mgmt", "management", "Supervisory & Project Management", "مدیریت پروژه و سرپرستی", "460.00", 8, "management", 18),
            ("voc_music", "music", "Studio Music & Instrument Workshop", "کارگاه موسیقی و نوازندگی", "500.00", 10, "music", 20),
            ("voc_cook", "cooking", "Culinary Arts & Kitchen Safety", "آشپزی حرفه‌ای و ایمنی آشپزخانه", "440.00", 8, "cooking", 22),
            ("voc_repair", "repairs", "Appliance & Electronics Repairs", "تعمیرات لوازم خانگی و الکترونیک", "390.00", 8, "repairs", 20),
            ("voc_elec", "electrical_work", "Industrial & Building Electrical Work", "برق ساختمان و صنعتی", "480.00", 10, "electrical_work", 22),
            ("voc_mech", "mechanics", "Auto & Mechanical Maintenance", "مکانیک و نگهداری خودرو", "520.00", 12, "mechanics", 22),
            ("voc_design", "design", "Graphic & UI/UX Design", "طراحی گرافیک و رابط کاربری", "540.00", 10, "design", 22),
            ("voc_drive", "driving", "Professional Driving & Road Safety", "رانندگی حرفه‌ای و ایمنی جاده", "350.00", 6, "driving", 18),
            ("voc_tour", "tourism", "Tour Guiding & Hospitality Ops", "راهنمای تور و عملیات گردشگری", "370.00", 8, "tourism", 18),
            ("voc_it", "it", "IT Support & Network Administration", "پشتیبانی فناوری اطلاعات و شبکه", "560.00", 10, "it_support", 24),
            ("voc_office", "office_skills", "Office Productivity & Spreadsheets", "مهارت‌های اداری و اکسل", "280.00", 6, "office_skills", 16),
            ("voc_biz", "business_skills", "Entrepreneurship & Business Skills", "کارآفرینی و مهارت‌های کسب‌وکار", "450.00", 8, "business_skills", 20),
        ]
        return {
            cid: VocationalCourse(cid, area, I18nText(en, fa), money(fee), weeks, skill, pts)
            for cid, area, en, fa, fee, weeks, skill, pts in raw
        }

    def enroll(
        self,
        character: CharacterProfile,
        course_id: str,
        center_id: str = "voc_central",
        placement_score: int = 60,
    ) -> VocationalEnrollment:
        course = self.courses[course_id]
        center = self.centers[center_id]
        character.charge(course.tuition)
        center.budget = money(center.budget + course.tuition)

        level = (
            "advanced"
            if placement_score >= 80
            else "intermediate"
            if placement_score >= 50
            else "beginner"
        )
        enr_id = f"VOC-{character.character_id}-{course_id.upper()}"
        enr = VocationalEnrollment(
            enrollment_id=enr_id,
            character_id=character.character_id,
            course_id=course_id,
            placement_level=level,
            tuition_paid=course.tuition,
        )
        self.enrollments[enr_id] = enr
        self.accessibility.announce(
            f"Enrolled in {course.title.en} ({level}). Tuition paid: ${course.tuition}.",
            f"ثبت‌نام در دوره {course.title.fa} ({level}) انجام شد. شهریه: {course.tuition}.",
            aria_live="polite",
            audio_cue="confirm",
            category="vocational",
        )
        return enr

    def attend_class(self, enrollment_id: str, count: int = 1) -> None:
        self.enrollments[enrollment_id].classes_attended += count

    def complete_practical(self, enrollment_id: str, count: int = 1) -> None:
        self.enrollments[enrollment_id].practical_exercises_done += count

    def take_exam_and_certify(
        self, enrollment_id: str, character: CharacterProfile, score: Decimal
    ) -> Optional[str]:
        enr = self.enrollments[enrollment_id]
        course = self.courses[enr.course_id]
        enr.exam_score = gpa_decimal(score)
        if enr.exam_score >= course.pass_score:
            cert_id = f"CERT-{course.area.upper()}-{character.character_id}"
            enr.certificate_id = cert_id
            enr.status = "certified"
            self.certificates[cert_id] = {
                "certificate_id": cert_id,
                "character_id": character.character_id,
                "area": course.area,
                "skill": course.skill_granted,
                "score": str(enr.exam_score),
            }
            if cert_id not in character.certificates:
                character.certificates.append(cert_id)
            character.add_skill(course.skill_granted, course.skill_points)
            self.accessibility.announce(
                f"Vocational certificate {cert_id} issued for {course.title.en}.",
                f"گواهینامه فنی‌وحرفه‌ای {cert_id} برای دوره {course.title.fa} صادر شد.",
                aria_live="assertive",
                audio_cue="confirm",
                category="vocational",
            )
            return cert_id
        enr.status = "failed"
        self.accessibility.announce(
            f"Vocational exam not passed for {course.title.en} ({enr.exam_score}/{course.pass_score}).",
            f"آزمون فنی‌وحرفه‌ای {course.title.fa} قبول نشد ({enr.exam_score}/{course.pass_score}).",
            aria_live="polite",
            audio_cue="alert",
            category="vocational",
        )
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "centers": {k: v.to_dict() for k, v in self.centers.items()},
            "courses": {k: v.to_dict() for k, v in self.courses.items()},
            "enrollments": {k: v.to_dict() for k, v in self.enrollments.items()},
            "certificates": {k: dict(v) for k, v in self.certificates.items()},
        }

    @classmethod
    def from_dict(
        cls, data: Dict[str, Any], accessibility: AccessibilityManager
    ) -> "VocationalManager":
        mgr = cls(accessibility=accessibility)
        if "centers" in data:
            mgr.centers = {k: VocationalCenter.from_dict(v) for k, v in data["centers"].items()}
        if "courses" in data:
            mgr.courses = {k: VocationalCourse.from_dict(v) for k, v in data["courses"].items()}
        mgr.enrollments = {
            k: VocationalEnrollment.from_dict(v)
            for k, v in data.get("enrollments", {}).items()
        }
        mgr.certificates = {k: dict(v) for k, v in data.get("certificates", {}).items()}
        return mgr
