"""Data models and enums for Paradise nationwide education_system (1,000 regions)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 1


class EducationLevel(str, Enum):
    """Academic levels from Grade 1 elementary through PhD."""

    ELEMENTARY = "elementary"
    MIDDLE_SCHOOL = "middle_school"
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"
    PHD = "phd"


LEVEL_ORDER: List[EducationLevel] = [
    EducationLevel.ELEMENTARY,
    EducationLevel.MIDDLE_SCHOOL,
    EducationLevel.HIGH_SCHOOL,
    EducationLevel.ASSOCIATE,
    EducationLevel.BACHELOR,
    EducationLevel.MASTER,
    EducationLevel.PHD,
]

LEVEL_LABELS: Dict[EducationLevel, Dict[str, str]] = {
    EducationLevel.ELEMENTARY: {"fa": "ابتدایی", "en": "Elementary School"},
    EducationLevel.MIDDLE_SCHOOL: {"fa": "متوسطه اول", "en": "Middle School"},
    EducationLevel.HIGH_SCHOOL: {"fa": "متوسطه دوم", "en": "High School"},
    EducationLevel.ASSOCIATE: {"fa": "کاردانی", "en": "Associate Degree"},
    EducationLevel.BACHELOR: {"fa": "کارشناسی", "en": "Bachelor's Degree"},
    EducationLevel.MASTER: {"fa": "کارشناسی ارشد", "en": "Master's Degree"},
    EducationLevel.PHD: {"fa": "دکتری تخصصی (PhD)", "en": "Doctor of Philosophy (PhD)"},
}


class HighSchoolTrack(str, Enum):
    """High school academic tracks (grades 10–12)."""

    MATH_PHYSICS = "math_physics"
    EXPERIMENTAL_SCIENCES = "experimental_sciences"
    HUMANITIES = "humanities"
    VOCATIONAL_TECHNICAL = "vocational_technical"


class Major(str, Enum):
    """Higher-education majors."""

    GENERAL = "general"
    COMPUTER_SCIENCE = "computer_science"
    MEDICINE = "medicine"
    CIVIL_ENGINEERING = "civil_engineering"
    ELECTRICAL_ENGINEERING = "electrical_engineering"
    LAW = "law"
    LITERATURE = "literature"
    ECONOMICS = "economics"
    INDUSTRIAL_TECH = "industrial_tech"


class InstitutionType(str, Enum):
    """Types of educational institutions."""

    ELEMENTARY_SCHOOL = "elementary_school"
    MIDDLE_SCHOOL = "middle_school"
    HIGH_SCHOOL = "high_school"
    TECHNICAL_COLLEGE = "technical_college"
    UNIVERSITY = "university"


class AcademicStanding(str, Enum):
    """Academic standing derived from cumulative GPA."""

    HONORS = "honors"
    GOOD = "good"
    PROBATION = "probation"
    SUSPENDED = "suspended"


class PhDMilestone(str, Enum):
    """Required stages for PhD completion."""

    COURSEWORK = "coursework"
    COMPREHENSIVE_EXAM = "comprehensive_exam"
    RESEARCH = "research"
    PUBLICATIONS = "publications"
    DISSERTATION_DEFENSE = "dissertation_defense"


@dataclass(frozen=True)
class CourseSpec:
    """Definition of an academic course."""

    code: str
    title_fa: str
    title_en: str
    level: EducationLevel
    credits: int = 3
    difficulty: float = 0.5
    energy_cost: float = 12.0
    stress_impact: float = 8.0
    major: Optional[Major] = None
    track: Optional[HighSchoolTrack] = None
    grade_number: Optional[int] = None
    required: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "level": self.level.value,
            "credits": self.credits,
            "difficulty": self.difficulty,
            "energy_cost": self.energy_cost,
            "stress_impact": self.stress_impact,
            "major": self.major.value if self.major else None,
            "track": self.track.value if self.track else None,
            "grade_number": self.grade_number,
            "required": self.required,
        }


@dataclass
class Institution:
    """Educational institution placed in one of Paradise's 500 provinces or 500 states."""

    institution_id: str
    name_fa: str
    name_en: str
    institution_type: InstitutionType
    province_id: str  # region_id: province_001..province_500 or state_001..state_500
    province_name_fa: str
    province_name_en: str
    city_id: str
    city_name_fa: str
    city_name_en: str
    climate_zone: str
    latitude: float
    longitude: float
    levels: List[EducationLevel]
    capacity: int
    enrolled_count: int
    tuition_per_term: int
    scholarship_max_rate: float
    accessibility_rating: int  # 0–100 (screen-reader, ramp, braille, transit)
    tracks: List[HighSchoolTrack] = field(default_factory=list)
    majors: List[Major] = field(default_factory=list)
    region_kind: str = "province"  # "province" or "state"
    urban_tier: str = "urban"
    is_closed: bool = False
    closure_reason_fa: str = ""
    closure_reason_en: str = ""

    @property
    def region_id(self) -> str:
        return self.province_id

    @property
    def has_seat(self) -> bool:
        return self.enrolled_count < self.capacity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "institution_id": self.institution_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "institution_type": self.institution_type.value,
            "province_id": self.province_id,
            "province_name_fa": self.province_name_fa,
            "province_name_en": self.province_name_en,
            "city_id": self.city_id,
            "city_name_fa": self.city_name_fa,
            "city_name_en": self.city_name_en,
            "climate_zone": self.climate_zone,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "levels": [lvl.value for lvl in self.levels],
            "capacity": self.capacity,
            "enrolled_count": self.enrolled_count,
            "tuition_per_term": self.tuition_per_term,
            "scholarship_max_rate": self.scholarship_max_rate,
            "accessibility_rating": self.accessibility_rating,
            "tracks": [t.value for t in self.tracks],
            "majors": [m.value for m in self.majors],
            "region_kind": self.region_kind,
            "urban_tier": self.urban_tier,
            "is_closed": self.is_closed,
            "closure_reason_fa": self.closure_reason_fa,
            "closure_reason_en": self.closure_reason_en,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Institution":
        pid = str(data["province_id"])
        r_kind = str(data.get("region_kind", "state" if pid.startswith("state_") else "province"))
        return cls(
            institution_id=str(data["institution_id"]),
            name_fa=str(data["name_fa"]),
            name_en=str(data["name_en"]),
            institution_type=InstitutionType(data["institution_type"]),
            province_id=pid,
            province_name_fa=str(data["province_name_fa"]),
            province_name_en=str(data["province_name_en"]),
            city_id=str(data["city_id"]),
            city_name_fa=str(data["city_name_fa"]),
            city_name_en=str(data["city_name_en"]),
            climate_zone=str(data["climate_zone"]),
            latitude=float(data["latitude"]),
            longitude=float(data["longitude"]),
            levels=[EducationLevel(v) for v in data["levels"]],
            capacity=int(data["capacity"]),
            enrolled_count=int(data["enrolled_count"]),
            tuition_per_term=int(data["tuition_per_term"]),
            scholarship_max_rate=float(data["scholarship_max_rate"]),
            accessibility_rating=int(data["accessibility_rating"]),
            tracks=[HighSchoolTrack(v) for v in data.get("tracks", [])],
            majors=[Major(v) for v in data.get("majors", [])],
            region_kind=r_kind,
            urban_tier=str(data.get("urban_tier", "urban")),
            is_closed=bool(data.get("is_closed", False)),
            closure_reason_fa=str(data.get("closure_reason_fa", "")),
            closure_reason_en=str(data.get("closure_reason_en", "")),
        )


@dataclass
class CourseRecord:
    """Completed or in-progress course record for a student."""

    code: str
    title_fa: str
    title_en: str
    credits: int
    term_number: int
    level: EducationLevel
    attendance_rate: float = 1.0  # 0.0–1.0
    study_hours: float = 0.0
    grade_point: Optional[float] = None  # 0.0–4.0 scale
    score_percent: Optional[float] = None  # 0.0–100.0
    passed: Optional[bool] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "credits": self.credits,
            "term_number": self.term_number,
            "level": self.level.value,
            "attendance_rate": round(self.attendance_rate, 4),
            "study_hours": round(self.study_hours, 2),
            "grade_point": None if self.grade_point is None else round(self.grade_point, 2),
            "score_percent": None if self.score_percent is None else round(self.score_percent, 2),
            "passed": self.passed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CourseRecord":
        return cls(
            code=str(data["code"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            credits=int(data["credits"]),
            term_number=int(data["term_number"]),
            level=EducationLevel(data["level"]),
            attendance_rate=float(data.get("attendance_rate", 1.0)),
            study_hours=float(data.get("study_hours", 0.0)),
            grade_point=data.get("grade_point"),
            score_percent=data.get("score_percent"),
            passed=data.get("passed"),
        )


@dataclass
class DegreeRecord:
    """Awarded diploma or degree unlocking career prerequisites."""

    degree_id: str
    level: EducationLevel
    institution_id: str
    institution_name_fa: str
    institution_name_en: str
    final_gpa: float
    standing: AcademicStanding
    awarded_year: int
    track: Optional[HighSchoolTrack] = None
    major: Optional[Major] = None
    thesis_title: Optional[str] = None
    publications: int = 0
    unlocked_careers: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "degree_id": self.degree_id,
            "level": self.level.value,
            "institution_id": self.institution_id,
            "institution_name_fa": self.institution_name_fa,
            "institution_name_en": self.institution_name_en,
            "final_gpa": round(self.final_gpa, 2),
            "standing": self.standing.value,
            "awarded_year": self.awarded_year,
            "track": self.track.value if self.track else None,
            "major": self.major.value if self.major else None,
            "thesis_title": self.thesis_title,
            "publications": self.publications,
            "unlocked_careers": list(self.unlocked_careers),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DegreeRecord":
        return cls(
            degree_id=str(data["degree_id"]),
            level=EducationLevel(data["level"]),
            institution_id=str(data["institution_id"]),
            institution_name_fa=str(data["institution_name_fa"]),
            institution_name_en=str(data["institution_name_en"]),
            final_gpa=float(data["final_gpa"]),
            standing=AcademicStanding(data["standing"]),
            awarded_year=int(data["awarded_year"]),
            track=HighSchoolTrack(data["track"]) if data.get("track") else None,
            major=Major(data["major"]) if data.get("major") else None,
            thesis_title=data.get("thesis_title"),
            publications=int(data.get("publications", 0)),
            unlocked_careers=list(data.get("unlocked_careers", [])),
        )


@dataclass
class StudentRecord:
    """Persistent academic profile for a Paradise citizen/character."""

    student_id: str
    full_name: str
    energy: float = 100.0
    stress: float = 10.0
    current_institution_id: Optional[str] = None
    current_level: Optional[EducationLevel] = None
    current_grade: int = 0  # 1–12 for K-12
    current_term: int = 1
    current_track: Optional[HighSchoolTrack] = None
    current_major: Optional[Major] = None
    scholarship_rate: float = 0.0
    tuition_due: int = 0
    credits_completed_in_level: int = 0
    terms_completed_in_level: int = 0
    attendance_days_present: int = 0
    attendance_days_total: int = 0
    standing: AcademicStanding = AcademicStanding.GOOD
    active_courses: List[CourseRecord] = field(default_factory=list)
    completed_courses: List[CourseRecord] = field(default_factory=list)
    degrees: List[DegreeRecord] = field(default_factory=list)
    master_thesis_title: Optional[str] = None
    master_thesis_defended: bool = False
    phd_milestones: Dict[str, bool] = field(default_factory=dict)
    phd_publications: List[str] = field(default_factory=list)
    phd_dissertation_title: Optional[str] = None

    @property
    def overall_gpa(self) -> float:
        graded = [c for c in self.completed_courses if c.grade_point is not None and c.credits > 0]
        if not graded:
            return 0.0
        total_pts = sum(float(c.grade_point) * c.credits for c in graded)
        total_credits = sum(c.credits for c in graded)
        return round(total_pts / total_credits, 2) if total_credits else 0.0

    @property
    def level_gpa(self) -> float:
        if self.current_level is None:
            return self.overall_gpa
        graded = [
            c
            for c in self.completed_courses
            if c.level == self.current_level and c.grade_point is not None and c.credits > 0
        ]
        if not graded:
            return 0.0
        total_pts = sum(float(c.grade_point) * c.credits for c in graded)
        total_credits = sum(c.credits for c in graded)
        return round(total_pts / total_credits, 2) if total_credits else 0.0

    @property
    def attendance_rate(self) -> float:
        if self.attendance_days_total <= 0:
            return 1.0
        return round(self.attendance_days_present / self.attendance_days_total, 4)

    def has_degree(self, level: EducationLevel, major: Optional[Major] = None) -> bool:
        for deg in self.degrees:
            if deg.level == level:
                if major is None or deg.major == major:
                    return True
        return False

    def unlocked_careers(self) -> List[str]:
        careers: List[str] = []
        for deg in self.degrees:
            for c in deg.unlocked_careers:
                if c not in careers:
                    careers.append(c)
        return careers

    def to_dict(self) -> Dict[str, Any]:
        return {
            "student_id": self.student_id,
            "full_name": self.full_name,
            "energy": round(self.energy, 2),
            "stress": round(self.stress, 2),
            "current_institution_id": self.current_institution_id,
            "current_level": self.current_level.value if self.current_level else None,
            "current_grade": self.current_grade,
            "current_term": self.current_term,
            "current_track": self.current_track.value if self.current_track else None,
            "current_major": self.current_major.value if self.current_major else None,
            "scholarship_rate": round(self.scholarship_rate, 4),
            "tuition_due": self.tuition_due,
            "credits_completed_in_level": self.credits_completed_in_level,
            "terms_completed_in_level": self.terms_completed_in_level,
            "attendance_days_present": self.attendance_days_present,
            "attendance_days_total": self.attendance_days_total,
            "standing": self.standing.value,
            "active_courses": [c.to_dict() for c in self.active_courses],
            "completed_courses": [c.to_dict() for c in self.completed_courses],
            "degrees": [d.to_dict() for d in self.degrees],
            "master_thesis_title": self.master_thesis_title,
            "master_thesis_defended": self.master_thesis_defended,
            "phd_milestones": dict(self.phd_milestones),
            "phd_publications": list(self.phd_publications),
            "phd_dissertation_title": self.phd_dissertation_title,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudentRecord":
        return cls(
            student_id=str(data["student_id"]),
            full_name=str(data["full_name"]),
            energy=float(data.get("energy", 100.0)),
            stress=float(data.get("stress", 10.0)),
            current_institution_id=data.get("current_institution_id"),
            current_level=EducationLevel(data["current_level"]) if data.get("current_level") else None,
            current_grade=int(data.get("current_grade", 0)),
            current_term=int(data.get("current_term", 1)),
            current_track=HighSchoolTrack(data["current_track"]) if data.get("current_track") else None,
            current_major=Major(data["current_major"]) if data.get("current_major") else None,
            scholarship_rate=float(data.get("scholarship_rate", 0.0)),
            tuition_due=int(data.get("tuition_due", 0)),
            credits_completed_in_level=int(data.get("credits_completed_in_level", 0)),
            terms_completed_in_level=int(data.get("terms_completed_in_level", 0)),
            attendance_days_present=int(data.get("attendance_days_present", 0)),
            attendance_days_total=int(data.get("attendance_days_total", 0)),
            standing=AcademicStanding(data.get("standing", AcademicStanding.GOOD.value)),
            active_courses=[CourseRecord.from_dict(c) for c in data.get("active_courses", [])],
            completed_courses=[CourseRecord.from_dict(c) for c in data.get("completed_courses", [])],
            degrees=[DegreeRecord.from_dict(d) for d in data.get("degrees", [])],
            master_thesis_title=data.get("master_thesis_title"),
            master_thesis_defended=bool(data.get("master_thesis_defended", False)),
            phd_milestones=dict(data.get("phd_milestones", {})),
            phd_publications=list(data.get("phd_publications", [])),
            phd_dissertation_title=data.get("phd_dissertation_title"),
        )
