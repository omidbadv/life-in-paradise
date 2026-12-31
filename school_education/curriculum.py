"""Section D: Classes, Curriculum, Schedules, Textbooks, Exams, GPA & Report Cards."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal


class EducationTrack(str, Enum):
    GENERAL = "general"
    MATH_PHYSICS = "math_physics"
    EXPERIMENTAL_SCIENCES = "experimental_sciences"
    HUMANITIES = "humanities"
    TECHNICAL_IT = "technical_it"
    ARTS = "arts"
    VOCATIONAL = "vocational"


class AssignmentType(str, Enum):
    HOMEWORK = "homework"
    PROJECT = "project"
    QUIZ = "quiz"
    CLASS_TEST = "class_test"
    FINAL_EXAM = "final_exam"


@dataclass
class Subject:
    id: str
    code: str
    name: BilingualText
    grade_level: int
    track: EducationTrack
    credits: Decimal
    weekly_hours: int
    prerequisite_subject_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not (1 <= self.grade_level <= 12):
            raise ValueError(f"Grade level must be between 1 and 12, got {self.grade_level}")
        self.credits = to_decimal(self.credits, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name.to_dict(),
            "grade_level": self.grade_level,
            "track": self.track.value,
            "credits": decimal_to_str(self.credits),
            "weekly_hours": self.weekly_hours,
            "prerequisite_subject_ids": list(self.prerequisite_subject_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Subject":
        return cls(
            id=data["id"],
            code=data["code"],
            name=BilingualText.from_dict(data["name"]),
            grade_level=int(data["grade_level"]),
            track=EducationTrack(data["track"]),
            credits=to_decimal(data["credits"], "0.01"),
            weekly_hours=int(data["weekly_hours"]),
            prerequisite_subject_ids=list(data.get("prerequisite_subject_ids", [])),
        )


@dataclass
class Textbook:
    id: str
    title: BilingualText
    subject_id: str
    grade_level: int
    author: str
    publisher: str
    edition: str
    price: Decimal

    def __post_init__(self) -> None:
        self.price = to_decimal(self.price, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title.to_dict(),
            "subject_id": self.subject_id,
            "grade_level": self.grade_level,
            "author": self.author,
            "publisher": self.publisher,
            "edition": self.edition,
            "price": decimal_to_str(self.price),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Textbook":
        return cls(
            id=data["id"],
            title=BilingualText.from_dict(data["title"]),
            subject_id=data["subject_id"],
            grade_level=int(data["grade_level"]),
            author=data["author"],
            publisher=data["publisher"],
            edition=data["edition"],
            price=to_decimal(data["price"], "0.01"),
        )


@dataclass
class InstructionalResource:
    id: str
    title: BilingualText
    subject_id: str
    resource_type: str  # e.g., "lab_kit", "digital_slides", "video_archive", "worksheet"
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title.to_dict(),
            "subject_id": self.subject_id,
            "resource_type": self.resource_type,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InstructionalResource":
        return cls(
            id=data["id"],
            title=BilingualText.from_dict(data["title"]),
            subject_id=data["subject_id"],
            resource_type=data["resource_type"],
            description=data.get("description", ""),
        )


@dataclass
class BellPeriod:
    period_number: int
    start_time: str
    end_time: str
    label: BilingualText
    is_recess: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "period_number": self.period_number,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "label": self.label.to_dict(),
            "is_recess": self.is_recess,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BellPeriod":
        return cls(
            period_number=int(data["period_number"]),
            start_time=data["start_time"],
            end_time=data["end_time"],
            label=BilingualText.from_dict(data["label"]),
            is_recess=bool(data.get("is_recess", False)),
        )


@dataclass
class TimetableSlot:
    day_of_week: str  # e.g., "Saturday", "Sunday", "Monday", "Tuesday", "Wednesday"
    period_number: int
    subject_id: str
    teacher_id: str
    facility_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "day_of_week": self.day_of_week,
            "period_number": self.period_number,
            "subject_id": self.subject_id,
            "teacher_id": self.teacher_id,
            "facility_id": self.facility_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TimetableSlot":
        return cls(
            day_of_week=data["day_of_week"],
            period_number=int(data["period_number"]),
            subject_id=data["subject_id"],
            teacher_id=data["teacher_id"],
            facility_id=data["facility_id"],
        )


@dataclass
class SchoolClass:
    id: str
    school_id: str
    name: BilingualText
    grade_level: int
    track: EducationTrack
    capacity: int
    homeroom_teacher_id: str | None = None
    student_ids: list[str] = field(default_factory=list)
    subject_teacher_map: dict[str, str] = field(default_factory=dict)  # subject_id -> teacher_id
    timetable: list[TimetableSlot] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not (1 <= self.grade_level <= 12):
            raise ValueError(f"Grade level must be between 1 and 12, got {self.grade_level}")
        if self.capacity < 1:
            raise ValueError("Class capacity must be at least 1")

    @property
    def is_full(self) -> bool:
        return len(self.student_ids) >= self.capacity

    def enroll_student(self, student_id: str) -> None:
        if student_id in self.student_ids:
            return
        if self.is_full:
            raise ValueError(f"Class {self.id} is at full capacity ({self.capacity})")
        self.student_ids.append(student_id)

    def remove_student(self, student_id: str) -> None:
        if student_id in self.student_ids:
            self.student_ids.remove(student_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "name": self.name.to_dict(),
            "grade_level": self.grade_level,
            "track": self.track.value,
            "capacity": self.capacity,
            "homeroom_teacher_id": self.homeroom_teacher_id,
            "student_ids": list(self.student_ids),
            "subject_teacher_map": dict(self.subject_teacher_map),
            "timetable": [slot.to_dict() for slot in self.timetable],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SchoolClass":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            name=BilingualText.from_dict(data["name"]),
            grade_level=int(data["grade_level"]),
            track=EducationTrack(data["track"]),
            capacity=int(data["capacity"]),
            homeroom_teacher_id=data.get("homeroom_teacher_id"),
            student_ids=list(data.get("student_ids", [])),
            subject_teacher_map=dict(data.get("subject_teacher_map", {})),
            timetable=[TimetableSlot.from_dict(s) for s in data.get("timetable", [])],
        )


@dataclass
class Assignment:
    id: str
    class_id: str
    subject_id: str
    title: BilingualText
    assignment_type: AssignmentType
    max_score: Decimal
    weight: Decimal
    due_date: str
    assigned_by_staff_id: str

    def __post_init__(self) -> None:
        self.max_score = to_decimal(self.max_score, "0.01")
        self.weight = to_decimal(self.weight, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "class_id": self.class_id,
            "subject_id": self.subject_id,
            "title": self.title.to_dict(),
            "assignment_type": self.assignment_type.value,
            "max_score": decimal_to_str(self.max_score),
            "weight": decimal_to_str(self.weight),
            "due_date": self.due_date,
            "assigned_by_staff_id": self.assigned_by_staff_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Assignment":
        return cls(
            id=data["id"],
            class_id=data["class_id"],
            subject_id=data["subject_id"],
            title=BilingualText.from_dict(data["title"]),
            assignment_type=AssignmentType(data["assignment_type"]),
            max_score=to_decimal(data["max_score"], "0.01"),
            weight=to_decimal(data["weight"], "0.01"),
            due_date=data["due_date"],
            assigned_by_staff_id=data["assigned_by_staff_id"],
        )


@dataclass
class GradeRecord:
    id: str
    student_id: str
    school_id: str
    class_id: str
    subject_id: str
    academic_year: str
    semester: int
    score: Decimal
    max_score: Decimal
    weight: Decimal
    recorded_by_staff_id: str
    recorded_date: str
    assignment_id: str | None = None

    def __post_init__(self) -> None:
        self.score = to_decimal(self.score, "0.01")
        self.max_score = to_decimal(self.max_score, "0.01")
        self.weight = to_decimal(self.weight, "0.01")
        if self.max_score <= Decimal("0.00"):
            raise ValueError("max_score must be positive")
        if self.score < Decimal("0.00") or self.score > self.max_score:
            raise ValueError(f"score {self.score} out of valid range 0..{self.max_score}")

    @property
    def normalized_20(self) -> Decimal:
        """Convert raw score to standard 0-20 scale using Decimal."""
        return (self.score * Decimal("20") / self.max_score).quantize(Decimal("0.01"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "school_id": self.school_id,
            "class_id": self.class_id,
            "subject_id": self.subject_id,
            "academic_year": self.academic_year,
            "semester": self.semester,
            "assignment_id": self.assignment_id,
            "score": decimal_to_str(self.score),
            "max_score": decimal_to_str(self.max_score),
            "weight": decimal_to_str(self.weight),
            "recorded_by_staff_id": self.recorded_by_staff_id,
            "recorded_date": self.recorded_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GradeRecord":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            school_id=data["school_id"],
            class_id=data["class_id"],
            subject_id=data["subject_id"],
            academic_year=data["academic_year"],
            semester=int(data["semester"]),
            assignment_id=data.get("assignment_id"),
            score=to_decimal(data["score"], "0.01"),
            max_score=to_decimal(data["max_score"], "0.01"),
            weight=to_decimal(data.get("weight", "1.00"), "0.01"),
            recorded_by_staff_id=data["recorded_by_staff_id"],
            recorded_date=data["recorded_date"],
        )


@dataclass
class ReportCard:
    student_id: str
    school_id: str
    academic_year: str
    semester: int
    grade_level: int
    track: EducationTrack
    subject_scores: dict[str, Decimal]  # subject_id -> final 0-20 score
    weighted_gpa_20: Decimal
    weighted_gpa_4: Decimal
    total_credits: Decimal
    passed: bool

    def __post_init__(self) -> None:
        self.weighted_gpa_20 = to_decimal(self.weighted_gpa_20, "0.01")
        self.weighted_gpa_4 = to_decimal(self.weighted_gpa_4, "0.01")
        self.total_credits = to_decimal(self.total_credits, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "student_id": self.student_id,
            "school_id": self.school_id,
            "academic_year": self.academic_year,
            "semester": self.semester,
            "grade_level": self.grade_level,
            "track": self.track.value,
            "subject_scores": {k: decimal_to_str(v) for k, v in self.subject_scores.items()},
            "weighted_gpa_20": decimal_to_str(self.weighted_gpa_20),
            "weighted_gpa_4": decimal_to_str(self.weighted_gpa_4),
            "total_credits": decimal_to_str(self.total_credits),
            "passed": self.passed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportCard":
        return cls(
            student_id=data["student_id"],
            school_id=data["school_id"],
            academic_year=data["academic_year"],
            semester=int(data["semester"]),
            grade_level=int(data["grade_level"]),
            track=EducationTrack(data["track"]),
            subject_scores={k: to_decimal(v, "0.01") for k, v in data.get("subject_scores", {}).items()},
            weighted_gpa_20=to_decimal(data["weighted_gpa_20"], "0.01"),
            weighted_gpa_4=to_decimal(data["weighted_gpa_4"], "0.01"),
            total_credits=to_decimal(data["total_credits"], "0.01"),
            passed=bool(data["passed"]),
        )


class CurriculumManager:
    """Manages subjects, prerequisite validation, textbooks, classes, exams, GPA, and report cards."""

    def __init__(self) -> None:
        self.subjects: dict[str, Subject] = {}
        self.textbooks: dict[str, Textbook] = {}
        self.resources: dict[str, InstructionalResource] = {}
        self.bell_schedule: list[BellPeriod] = []
        self.classes: dict[str, SchoolClass] = {}
        self.assignments: dict[str, Assignment] = {}
        self.grades: dict[str, GradeRecord] = {}

    def add_subject(self, subject: Subject) -> Subject:
        self.subjects[subject.id] = subject
        return subject

    def add_textbook(self, textbook: Textbook) -> Textbook:
        self.textbooks[textbook.id] = textbook
        return textbook

    def add_resource(self, resource: InstructionalResource) -> InstructionalResource:
        self.resources[resource.id] = resource
        return resource

    def add_class(self, school_class: SchoolClass) -> SchoolClass:
        self.classes[school_class.id] = school_class
        return school_class

    def add_assignment(self, assignment: Assignment) -> Assignment:
        self.assignments[assignment.id] = assignment
        return assignment

    def check_prerequisites(self, subject_id: str, passed_subject_ids: set[str]) -> tuple[bool, list[str]]:
        """Validate whether a student has satisfied all prerequisites for a subject."""
        subject = self.subjects[subject_id]
        missing = [req for req in subject.prerequisite_subject_ids if req not in passed_subject_ids]
        return (len(missing) == 0, missing)

    def has_prerequisite_cycle(self) -> bool:
        """Detect cycles in the subject prerequisite graph via DFS."""
        state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done

        def visit(node: str) -> bool:
            s = state.get(node, 0)
            if s == 1:
                return True
            if s == 2:
                return False
            state[node] = 1
            subj = self.subjects.get(node)
            if subj:
                for prereq in subj.prerequisite_subject_ids:
                    if visit(prereq):
                        return True
            state[node] = 2
            return False

        return any(visit(sid) for sid in self.subjects)

    def record_grade(
        self,
        record: GradeRecord,
        passed_subject_ids: set[str] | None = None,
        enforce_prerequisites: bool = True,
    ) -> GradeRecord:
        if record.subject_id not in self.subjects:
            raise KeyError(f"Subject not found: {record.subject_id}")
        if enforce_prerequisites and passed_subject_ids is not None:
            ok, missing = self.check_prerequisites(record.subject_id, passed_subject_ids)
            if not ok:
                raise ValueError(
                    f"Missing prerequisites for subject {record.subject_id}: {', '.join(missing)}"
                )
        self.grades[record.id] = record
        return record

    def calculate_subject_scores(
        self, student_id: str, academic_year: str, semester: int
    ) -> dict[str, Decimal]:
        """Compute weighted average score (0-20 scale) per subject for a student."""
        grouped: dict[str, list[GradeRecord]] = {}
        for g in self.grades.values():
            if g.student_id == student_id and g.academic_year == academic_year and g.semester == semester:
                grouped.setdefault(g.subject_id, []).append(g)

        results: dict[str, Decimal] = {}
        for subject_id, records in grouped.items():
            total_weight = sum((r.weight for r in records), Decimal("0.00"))
            if total_weight <= Decimal("0.00"):
                continue
            weighted_sum = sum((r.normalized_20 * r.weight for r in records), Decimal("0.00"))
            results[subject_id] = (weighted_sum / total_weight).quantize(Decimal("0.01"))
        return results

    def calculate_weighted_gpa(
        self, subject_scores: dict[str, Decimal]
    ) -> tuple[Decimal, Decimal, Decimal]:
        """Return (gpa_20, gpa_4, total_credits) weighted by subject credits."""
        total_credits = Decimal("0.00")
        weighted_sum = Decimal("0.00")
        for subject_id, score in subject_scores.items():
            subj = self.subjects.get(subject_id)
            if not subj:
                continue
            total_credits += subj.credits
            weighted_sum += score * subj.credits
        if total_credits <= Decimal("0.00"):
            return (Decimal("0.00"), Decimal("0.00"), Decimal("0.00"))
        gpa_20 = (weighted_sum / total_credits).quantize(Decimal("0.01"))
        gpa_4 = (gpa_20 * Decimal("4") / Decimal("20")).quantize(Decimal("0.01"))
        return (gpa_20, gpa_4, total_credits.quantize(Decimal("0.01")))

    def generate_report_card(
        self,
        student_id: str,
        school_id: str,
        academic_year: str,
        semester: int,
        grade_level: int,
        track: EducationTrack,
    ) -> ReportCard:
        subject_scores = self.calculate_subject_scores(student_id, academic_year, semester)
        gpa_20, gpa_4, total_credits = self.calculate_weighted_gpa(subject_scores)
        passed = bool(subject_scores) and all(score >= Decimal("10.00") for score in subject_scores.values())
        return ReportCard(
            student_id=student_id,
            school_id=school_id,
            academic_year=academic_year,
            semester=semester,
            grade_level=grade_level,
            track=track,
            subject_scores=subject_scores,
            weighted_gpa_20=gpa_20,
            weighted_gpa_4=gpa_4,
            total_credits=total_credits,
            passed=passed,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "subjects": {k: v.to_dict() for k, v in self.subjects.items()},
            "textbooks": {k: v.to_dict() for k, v in self.textbooks.items()},
            "resources": {k: v.to_dict() for k, v in self.resources.items()},
            "bell_schedule": [b.to_dict() for b in self.bell_schedule],
            "classes": {k: v.to_dict() for k, v in self.classes.items()},
            "assignments": {k: v.to_dict() for k, v in self.assignments.items()},
            "grades": {k: v.to_dict() for k, v in self.grades.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CurriculumManager":
        mgr = cls()
        mgr.subjects = {k: Subject.from_dict(v) for k, v in data.get("subjects", {}).items()}
        mgr.textbooks = {k: Textbook.from_dict(v) for k, v in data.get("textbooks", {}).items()}
        mgr.resources = {
            k: InstructionalResource.from_dict(v) for k, v in data.get("resources", {}).items()
        }
        mgr.bell_schedule = [BellPeriod.from_dict(b) for b in data.get("bell_schedule", [])]
        mgr.classes = {k: SchoolClass.from_dict(v) for k, v in data.get("classes", {}).items()}
        mgr.assignments = {k: Assignment.from_dict(v) for k, v in data.get("assignments", {}).items()}
        mgr.grades = {k: GradeRecord.from_dict(v) for k, v in data.get("grades", {}).items()}
        return mgr
