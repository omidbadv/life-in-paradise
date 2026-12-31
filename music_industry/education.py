"""Section B: Music Education — classes, daily practice, exams, certificates, Decimal tuition."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .models import LocalizedText, MusicCharacter, d_load, d_str, q_money


@dataclass(frozen=True)
class MusicClassDef:
    """Curriculum definition for a music school class."""

    class_id: str
    title: LocalizedText
    primary_skill: str
    secondary_skill: str
    tuition: Decimal
    required_sessions: int
    exam_pass_score: int
    skill_gain_per_session: int
    certificate_id: str


CLASS_CATALOG: Dict[str, MusicClassDef] = {
    "instrument_class": MusicClassDef(
        class_id="instrument_class",
        title=LocalizedText("Instrument Class", "کلاس ساز"),
        primary_skill="instrument_performance",
        secondary_skill="rhythm",
        tuition=Decimal("220.00"),
        required_sessions=4,
        exam_pass_score=20,
        skill_gain_per_session=6,
        certificate_id="cert_instrument_foundation",
    ),
    "vocal_class": MusicClassDef(
        class_id="vocal_class",
        title=LocalizedText("Vocal Class", "کلاس آواز"),
        primary_skill="vocal_performance",
        secondary_skill="stage_presence",
        tuition=Decimal("210.00"),
        required_sessions=4,
        exam_pass_score=20,
        skill_gain_per_session=6,
        certificate_id="cert_vocal_foundation",
    ),
    "composition_class": MusicClassDef(
        class_id="composition_class",
        title=LocalizedText("Composition Class", "کلاس آهنگسازی"),
        primary_skill="composition",
        secondary_skill="music_theory",
        tuition=Decimal("260.00"),
        required_sessions=4,
        exam_pass_score=20,
        skill_gain_per_session=6,
        certificate_id="cert_composition",
    ),
    "arrangement_class": MusicClassDef(
        class_id="arrangement_class",
        title=LocalizedText("Arrangement Class", "کلاس تنظیم"),
        primary_skill="arrangement",
        secondary_skill="composition",
        tuition=Decimal("250.00"),
        required_sessions=4,
        exam_pass_score=20,
        skill_gain_per_session=6,
        certificate_id="cert_arrangement",
    ),
    "electronic_music_class": MusicClassDef(
        class_id="electronic_music_class",
        title=LocalizedText("Electronic Music Class", "کلاس موسیقی الکترونیک"),
        primary_skill="electronic_music",
        secondary_skill="music_production",
        tuition=Decimal("280.00"),
        required_sessions=4,
        exam_pass_score=20,
        skill_gain_per_session=6,
        certificate_id="cert_electronic_music",
    ),
    "music_theory": MusicClassDef(
        class_id="music_theory",
        title=LocalizedText("Music Theory", "تئوری موسیقی"),
        primary_skill="music_theory",
        secondary_skill="composition",
        tuition=Decimal("180.00"),
        required_sessions=3,
        exam_pass_score=18,
        skill_gain_per_session=7,
        certificate_id="cert_music_theory",
    ),
    "rhythm_training": MusicClassDef(
        class_id="rhythm_training",
        title=LocalizedText("Rhythm Training", "آموزش ریتم"),
        primary_skill="rhythm",
        secondary_skill="instrument_performance",
        tuition=Decimal("160.00"),
        required_sessions=3,
        exam_pass_score=18,
        skill_gain_per_session=7,
        certificate_id="cert_rhythm_training",
    ),
    "ensemble_class": MusicClassDef(
        class_id="ensemble_class",
        title=LocalizedText("Ensemble Class", "کلاس گروه‌نوازی"),
        primary_skill="ensemble",
        secondary_skill="conducting",
        tuition=Decimal("240.00"),
        required_sessions=3,
        exam_pass_score=18,
        skill_gain_per_session=7,
        certificate_id="cert_ensemble",
    ),
}


@dataclass
class Enrollment:
    """Tracks one student's enrollment and progress in a class."""

    enrollment_id: str
    character_id: str
    class_id: str
    tuition_paid: Decimal
    sessions_completed: int = 0
    exam_score: Optional[int] = None
    passed: bool = False
    certificate_issued: bool = False

    def __post_init__(self) -> None:
        self.tuition_paid = q_money(self.tuition_paid)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enrollment_id": self.enrollment_id,
            "character_id": self.character_id,
            "class_id": self.class_id,
            "tuition_paid": d_str(self.tuition_paid),
            "sessions_completed": self.sessions_completed,
            "exam_score": self.exam_score,
            "passed": self.passed,
            "certificate_issued": self.certificate_issued,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Enrollment":
        return cls(
            enrollment_id=str(data["enrollment_id"]),
            character_id=str(data["character_id"]),
            class_id=str(data["class_id"]),
            tuition_paid=d_load(data.get("tuition_paid", "0.00")),
            sessions_completed=int(data.get("sessions_completed", 0)),
            exam_score=data.get("exam_score"),
            passed=bool(data.get("passed", False)),
            certificate_issued=bool(data.get("certificate_issued", False)),
        )


@dataclass
class Certificate:
    """Official music school completion certificate."""

    certificate_id: str
    character_id: str
    class_id: str
    title: LocalizedText
    exam_score: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "certificate_id": self.certificate_id,
            "character_id": self.character_id,
            "class_id": self.class_id,
            "title": self.title.to_dict(),
            "exam_score": self.exam_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Certificate":
        return cls(
            certificate_id=str(data["certificate_id"]),
            character_id=str(data["character_id"]),
            class_id=str(data["class_id"]),
            title=LocalizedText.from_dict(data["title"]),
            exam_score=int(data["exam_score"]),
        )


@dataclass
class MusicSchool:
    """Music school managing enrollments, practice, exams, certificates, and revenue."""

    school_id: str = "paradise_conservatory"
    name: LocalizedText = field(
        default_factory=lambda: LocalizedText(
            "Paradise Conservatory of Music", "هنرستان موسیقی بهشت"
        )
    )
    enrollments: Dict[str, Enrollment] = field(default_factory=dict)
    certificates: Dict[str, Certificate] = field(default_factory=dict)
    total_tuition_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    daily_practice_logs: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.total_tuition_revenue = q_money(self.total_tuition_revenue)

    def enroll(self, character: MusicCharacter, class_id: str) -> Enrollment:
        if class_id not in CLASS_CATALOG:
            raise KeyError(f"Unknown class_id: {class_id}")
        cdef = CLASS_CATALOG[class_id]
        character.debit(cdef.tuition)
        self.total_tuition_revenue = q_money(self.total_tuition_revenue + cdef.tuition)
        enrollment_id = f"enr_{character.character_id}_{class_id}_{len(self.enrollments) + 1}"
        enrollment = Enrollment(
            enrollment_id=enrollment_id,
            character_id=character.character_id,
            class_id=class_id,
            tuition_paid=cdef.tuition,
        )
        self.enrollments[enrollment_id] = enrollment
        return enrollment

    def attend_session(self, character: MusicCharacter, enrollment_id: str) -> Tuple[int, int]:
        """Attend a class session and progress student skills."""
        enrollment = self.enrollments[enrollment_id]
        cdef = CLASS_CATALOG[enrollment.class_id]
        enrollment.sessions_completed += 1
        primary = character.train_skill(cdef.primary_skill, cdef.skill_gain_per_session)
        secondary = character.train_skill(
            cdef.secondary_skill, max(2, cdef.skill_gain_per_session // 2)
        )
        return primary, secondary

    def daily_practice(
        self,
        character: MusicCharacter,
        skill_name: str,
        hours: Decimal = Decimal("1.0"),
    ) -> int:
        """Perform daily music practice and record progression."""
        hrs = max(Decimal("0.25"), Decimal(str(hours)))
        gain = max(1, int((hrs * Decimal("4")).to_integral_value()))
        new_level = character.train_skill(skill_name, gain)
        self.daily_practice_logs.append(
            {
                "character_id": character.character_id,
                "skill_name": skill_name,
                "hours": d_str(hrs),
                "gain": gain,
                "new_level": new_level,
            }
        )
        return new_level

    def take_exam(
        self, character: MusicCharacter, enrollment_id: str
    ) -> Tuple[bool, int, Optional[Certificate]]:
        """Run skill exam and issue completion certificate on pass."""
        enrollment = self.enrollments[enrollment_id]
        cdef = CLASS_CATALOG[enrollment.class_id]
        if enrollment.sessions_completed < cdef.required_sessions:
            raise ValueError(
                f"Complete at least {cdef.required_sessions} sessions before exam "
                f"(currently {enrollment.sessions_completed})."
            )
        skill_score = character.get_skill(cdef.primary_skill)
        theory_bonus = character.get_skill("music_theory") // 5
        score = min(100, skill_score + theory_bonus)
        enrollment.exam_score = score
        if score >= cdef.exam_pass_score:
            enrollment.passed = True
            cert = Certificate(
                certificate_id=f"{cdef.certificate_id}_{character.character_id}",
                character_id=character.character_id,
                class_id=cdef.class_id,
                title=LocalizedText(
                    f"Certificate: {cdef.title.en}",
                    f"گواهی‌نامه: {cdef.title.fa}",
                ),
                exam_score=score,
            )
            enrollment.certificate_issued = True
            self.certificates[cert.certificate_id] = cert
            if cert.certificate_id not in character.certificates:
                character.certificates.append(cert.certificate_id)
            character.reputation = min(100, character.reputation + 5)
            return True, score, cert
        return False, score, None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "school_id": self.school_id,
            "name": self.name.to_dict(),
            "enrollments": {k: v.to_dict() for k, v in self.enrollments.items()},
            "certificates": {k: v.to_dict() for k, v in self.certificates.items()},
            "total_tuition_revenue": d_str(self.total_tuition_revenue),
            "daily_practice_logs": list(self.daily_practice_logs),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MusicSchool":
        return cls(
            school_id=str(data.get("school_id", "paradise_conservatory")),
            name=LocalizedText.from_dict(
                data.get(
                    "name",
                    {"en": "Paradise Conservatory of Music", "fa": "هنرستان موسیقی بهشت"},
                )
            ),
            enrollments={
                k: Enrollment.from_dict(v) for k, v in data.get("enrollments", {}).items()
            },
            certificates={
                k: Certificate.from_dict(v) for k, v in data.get("certificates", {}).items()
            },
            total_tuition_revenue=d_load(data.get("total_tuition_revenue", "0.00")),
            daily_practice_logs=list(data.get("daily_practice_logs", [])),
        )
