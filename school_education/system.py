"""Unified EducationSystem coordinating all modules A-H with delta JSON persistence."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from .accessibility import AnnouncementQueue
from .curriculum import CurriculumManager, ReportCard
from .facilities import FacilitiesManager
from .guidance import AcademicGuidanceEngine
from .infrastructure import NationalEducationInfrastructure
from .schools import SchoolRegistry
from .serialization import (
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    load_delta_json,
    load_json,
    save_delta_json,
    save_json,
)
from .staff import StaffManager
from .students import StudentManager, TransferRecord


class EducationSystem:
    """Central interconnected school education engine tying together Sections A-H."""

    def __init__(
        self,
        infrastructure: NationalEducationInfrastructure | None = None,
        schools: SchoolRegistry | None = None,
        facilities: FacilitiesManager | None = None,
        curriculum: CurriculumManager | None = None,
        students: StudentManager | None = None,
        staff: StaffManager | None = None,
        guidance: AcademicGuidanceEngine | None = None,
        announcements: AnnouncementQueue | None = None,
    ) -> None:
        self.infrastructure = infrastructure or NationalEducationInfrastructure()
        self.schools = schools or SchoolRegistry()
        self.facilities = facilities or FacilitiesManager()
        self.curriculum = curriculum or CurriculumManager()
        self.students = students or StudentManager()
        self.staff = staff or StaffManager()
        self.guidance = guidance or AcademicGuidanceEngine()
        self.announcements = announcements or AnnouncementQueue()

    def enroll_student_in_class(self, student_id: str, school_id: str, class_id: str) -> None:
        """Enroll student with enforced school and class capacity limits."""
        student = self.students.students[student_id]
        school = self.schools.get(school_id)
        school_class = self.curriculum.classes[class_id]
        if school_class.school_id != school_id:
            raise ValueError(f"Class {class_id} does not belong to school {school_id}")
        if school_class.is_full and student_id not in school_class.student_ids:
            raise ValueError(f"Class {class_id} is at full capacity ({school_class.capacity})")
        if school.is_full and student_id not in school.student_ids:
            raise ValueError(f"School {school_id} is at full capacity ({school.capacity})")

        school.enroll_student_id(student_id)
        school_class.enroll_student(student_id)
        student.school_id = school_id
        student.class_id = class_id
        student.track = school_class.track
        student.grade_level = school_class.grade_level

    def transfer_student(
        self,
        student_id: str,
        to_school_id: str,
        to_class_id: str,
        transfer_date: str,
        reason: str = "Family relocation",
    ) -> TransferRecord:
        """Transfer a student between schools while preserving full academic transcript."""
        student = self.students.students[student_id]
        old_school = self.schools.get(student.school_id)
        old_class_id = student.class_id
        new_school = self.schools.get(to_school_id)
        new_class = self.curriculum.classes[to_class_id]

        if new_class.school_id != to_school_id:
            raise ValueError(f"Target class {to_class_id} does not belong to school {to_school_id}")
        if new_class.is_full:
            raise ValueError(f"Target class {to_class_id} is at full capacity ({new_class.capacity})")
        if new_school.is_full:
            raise ValueError(f"Target school {to_school_id} is at full capacity ({new_school.capacity})")

        # Detach from old school & class
        old_school.remove_student_id(student_id)
        if old_class_id and old_class_id in self.curriculum.classes:
            self.curriculum.classes[old_class_id].remove_student(student_id)

        # Attach to new school & class
        new_school.enroll_student_id(student_id)
        new_class.enroll_student(student_id)
        student.school_id = to_school_id
        student.class_id = to_class_id

        record = TransferRecord(
            from_school_id=old_school.id,
            to_school_id=to_school_id,
            from_class_id=old_class_id,
            to_class_id=to_class_id,
            transfer_date=transfer_date,
            reason=reason,
            transcript_count_preserved=len(student.transcript),
        )
        student.transfer_history.append(record)
        self.announcements.push(
            announcement_id=f"ann_tr_{student_id}_{len(student.transfer_history)}",
            message_en=(
                f"Student {student.full_name} transferred from {old_school.name.en} to "
                f"{new_school.name.en} with {len(student.transcript)} transcript entries preserved."
            ),
            message_fa=(
                f"دانش‌آموز {student.full_name} از {old_school.name.fa} به "
                f"{new_school.name.fa} با حفظ {len(student.transcript)} سابقه تحصیلی منتقل شد."
            ),
            aria_live="polite",
            category="attendance",
            audio_cue="transfer",
            timestamp=transfer_date,
        )
        return record

    def transfer_staff(self, staff_id: str, to_school_id: str) -> None:
        """Transfer a staff member to another school, updating both school rosters."""
        member = self.staff.staff[staff_id]
        old_school = self.schools.get(member.school_id)
        new_school = self.schools.get(to_school_id)
        old_school.remove_staff_id(staff_id)
        new_school.add_staff_id(staff_id)
        member.school_id = to_school_id

    def generate_and_archive_report_card(
        self, student_id: str, academic_year: str, semester: int
    ) -> ReportCard:
        """Generate a weighted report card and commit subject entries to the student's transcript."""
        student = self.students.students[student_id]
        card = self.curriculum.generate_report_card(
            student_id=student.id,
            school_id=student.school_id,
            academic_year=academic_year,
            semester=semester,
            grade_level=student.grade_level,
            track=student.track,
        )
        from .students import TranscriptEntry

        for subject_id, score in card.subject_scores.items():
            subj = self.curriculum.subjects[subject_id]
            already_exists = any(
                e.academic_year == academic_year
                and e.semester == semester
                and e.subject_id == subject_id
                for e in student.transcript
            )
            if not already_exists:
                student.add_transcript_entry(
                    TranscriptEntry(
                        school_id=student.school_id,
                        academic_year=academic_year,
                        semester=semester,
                        grade_level=student.grade_level,
                        track=student.track,
                        subject_id=subject_id,
                        final_score=score,
                        credits=subj.credits,
                        passed=score >= Decimal("10.00"),
                    )
                )
        return card

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "infrastructure": self.infrastructure.to_dict(),
            "schools": self.schools.to_dict(),
            "facilities": self.facilities.to_dict(),
            "curriculum": self.curriculum.to_dict(),
            "students": self.students.to_dict(),
            "staff": self.staff.to_dict(),
            "guidance": self.guidance.to_dict(),
            "announcements": self.announcements.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EducationSystem":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {data.get('schema_version')!r} (expected {SCHEMA_VERSION})"
            )
        return cls(
            infrastructure=NationalEducationInfrastructure.from_dict(data["infrastructure"]),
            schools=SchoolRegistry.from_dict(data["schools"]),
            facilities=FacilitiesManager.from_dict(data["facilities"]),
            curriculum=CurriculumManager.from_dict(data["curriculum"]),
            students=StudentManager.from_dict(data["students"]),
            staff=StaffManager.from_dict(data["staff"]),
            guidance=AcademicGuidanceEngine.from_dict(data["guidance"]),
            announcements=AnnouncementQueue.from_dict(data["announcements"]),
        )

    def save_snapshot(self, path: str | Path) -> Path:
        return save_json(self.to_dict(), path)

    @classmethod
    def load_snapshot(cls, path: str | Path) -> "EducationSystem":
        return cls.from_dict(load_json(path))

    def diff_from(self, base_snapshot: dict[str, Any]) -> dict[str, Any]:
        return compute_delta(base_snapshot, self.to_dict())

    def save_delta(self, base_snapshot: dict[str, Any], path: str | Path) -> Path:
        return save_delta_json(base_snapshot, self.to_dict(), path)

    @classmethod
    def load_with_delta(cls, base_snapshot: dict[str, Any], delta_path: str | Path) -> "EducationSystem":
        merged = load_delta_json(base_snapshot, delta_path)
        return cls.from_dict(merged)

    @classmethod
    def from_delta(cls, base_snapshot: dict[str, Any], delta: dict[str, Any]) -> "EducationSystem":
        merged = apply_delta(base_snapshot, delta)
        merged["schema_version"] = SCHEMA_VERSION
        return cls.from_dict(merged)
