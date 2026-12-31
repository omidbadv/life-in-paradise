"""Section E: Students & School Life.

Sighted by default (is_blind=False), independent NPC student profiles,
full transcript preservation across transfers, attendance & tardiness,
clubs, competitions, student elections, trips, events, counseling, and family logs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .curriculum import EducationTrack
from .i18n import BilingualText
from .serialization import decimal_to_str, to_decimal


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    EXCUSED = "excused"
    TARDY = "tardy"


@dataclass
class FamilyLink:
    guardian_name: str
    relationship: str  # e.g., "mother", "father", "guardian"
    contact_info: str
    is_primary: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "guardian_name": self.guardian_name,
            "relationship": self.relationship,
            "contact_info": self.contact_info,
            "is_primary": self.is_primary,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FamilyLink":
        return cls(
            guardian_name=data["guardian_name"],
            relationship=data["relationship"],
            contact_info=data["contact_info"],
            is_primary=bool(data.get("is_primary", True)),
        )


@dataclass
class TranscriptEntry:
    school_id: str
    academic_year: str
    semester: int
    grade_level: int
    track: EducationTrack
    subject_id: str
    final_score: Decimal
    credits: Decimal
    passed: bool

    def __post_init__(self) -> None:
        self.final_score = to_decimal(self.final_score, "0.01")
        self.credits = to_decimal(self.credits, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "school_id": self.school_id,
            "academic_year": self.academic_year,
            "semester": self.semester,
            "grade_level": self.grade_level,
            "track": self.track.value,
            "subject_id": self.subject_id,
            "final_score": decimal_to_str(self.final_score),
            "credits": decimal_to_str(self.credits),
            "passed": self.passed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TranscriptEntry":
        return cls(
            school_id=data["school_id"],
            academic_year=data["academic_year"],
            semester=int(data["semester"]),
            grade_level=int(data["grade_level"]),
            track=EducationTrack(data["track"]),
            subject_id=data["subject_id"],
            final_score=to_decimal(data["final_score"], "0.01"),
            credits=to_decimal(data["credits"], "0.01"),
            passed=bool(data["passed"]),
        )


@dataclass
class TransferRecord:
    from_school_id: str
    to_school_id: str
    from_class_id: str | None
    to_class_id: str | None
    transfer_date: str
    reason: str
    transcript_count_preserved: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_school_id": self.from_school_id,
            "to_school_id": self.to_school_id,
            "from_class_id": self.from_class_id,
            "to_class_id": self.to_class_id,
            "transfer_date": self.transfer_date,
            "reason": self.reason,
            "transcript_count_preserved": self.transcript_count_preserved,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TransferRecord":
        return cls(
            from_school_id=data["from_school_id"],
            to_school_id=data["to_school_id"],
            from_class_id=data.get("from_class_id"),
            to_class_id=data.get("to_class_id"),
            transfer_date=data["transfer_date"],
            reason=data["reason"],
            transcript_count_preserved=int(data.get("transcript_count_preserved", 0)),
        )


@dataclass
class Student:
    id: str
    full_name: str
    age: int
    grade_level: int
    school_id: str
    class_id: str | None = None
    track: EducationTrack = EducationTrack.GENERAL
    is_blind: bool = False  # Sighted by default per standing rule
    educational_interests: list[str] = field(default_factory=list)
    academic_aptitudes: dict[str, Decimal] = field(default_factory=dict)
    friend_ids: list[str] = field(default_factory=list)
    family_links: list[FamilyLink] = field(default_factory=list)
    transcript: list[TranscriptEntry] = field(default_factory=list)
    transfer_history: list[TransferRecord] = field(default_factory=list)
    club_ids: list[str] = field(default_factory=list)
    active: bool = True

    def __post_init__(self) -> None:
        self.academic_aptitudes = {
            k: to_decimal(v, "0.01") for k, v in self.academic_aptitudes.items()
        }

    def passed_subject_ids(self) -> set[str]:
        return {entry.subject_id for entry in self.transcript if entry.passed}

    def add_transcript_entry(self, entry: TranscriptEntry) -> None:
        self.transcript.append(entry)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "age": self.age,
            "grade_level": self.grade_level,
            "school_id": self.school_id,
            "class_id": self.class_id,
            "track": self.track.value,
            "is_blind": self.is_blind,
            "educational_interests": list(self.educational_interests),
            "academic_aptitudes": {k: decimal_to_str(v) for k, v in self.academic_aptitudes.items()},
            "friend_ids": list(self.friend_ids),
            "family_links": [f.to_dict() for f in self.family_links],
            "transcript": [t.to_dict() for t in self.transcript],
            "transfer_history": [tr.to_dict() for tr in self.transfer_history],
            "club_ids": list(self.club_ids),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Student":
        return cls(
            id=data["id"],
            full_name=data["full_name"],
            age=int(data["age"]),
            grade_level=int(data["grade_level"]),
            school_id=data["school_id"],
            class_id=data.get("class_id"),
            track=EducationTrack(data.get("track", EducationTrack.GENERAL.value)),
            is_blind=bool(data.get("is_blind", False)),
            educational_interests=list(data.get("educational_interests", [])),
            academic_aptitudes={
                k: to_decimal(v, "0.01") for k, v in data.get("academic_aptitudes", {}).items()
            },
            friend_ids=list(data.get("friend_ids", [])),
            family_links=[FamilyLink.from_dict(f) for f in data.get("family_links", [])],
            transcript=[TranscriptEntry.from_dict(t) for t in data.get("transcript", [])],
            transfer_history=[TransferRecord.from_dict(tr) for tr in data.get("transfer_history", [])],
            club_ids=list(data.get("club_ids", [])),
            active=bool(data.get("active", True)),
        )


@dataclass
class AttendanceRecord:
    id: str
    student_id: str
    school_id: str
    class_id: str
    date_str: str
    status: AttendanceStatus
    minutes_late: int = 0
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "school_id": self.school_id,
            "class_id": self.class_id,
            "date_str": self.date_str,
            "status": self.status.value,
            "minutes_late": self.minutes_late,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AttendanceRecord":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            school_id=data["school_id"],
            class_id=data["class_id"],
            date_str=data["date_str"],
            status=AttendanceStatus(data["status"]),
            minutes_late=int(data.get("minutes_late", 0)),
            note=data.get("note", ""),
        )


@dataclass
class ExtracurricularClub:
    id: str
    school_id: str
    name: BilingualText
    category: str
    advisor_staff_id: str
    member_student_ids: list[str] = field(default_factory=list)
    meeting_schedule: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "name": self.name.to_dict(),
            "category": self.category,
            "advisor_staff_id": self.advisor_staff_id,
            "member_student_ids": list(self.member_student_ids),
            "meeting_schedule": self.meeting_schedule,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExtracurricularClub":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            name=BilingualText.from_dict(data["name"]),
            category=data["category"],
            advisor_staff_id=data["advisor_staff_id"],
            member_student_ids=list(data.get("member_student_ids", [])),
            meeting_schedule=data.get("meeting_schedule", ""),
        )


@dataclass
class AcademicCompetition:
    id: str
    school_id: str
    name: BilingualText
    subject_id: str
    event_date: str
    participant_student_ids: list[str] = field(default_factory=list)
    winner_student_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "name": self.name.to_dict(),
            "subject_id": self.subject_id,
            "event_date": self.event_date,
            "participant_student_ids": list(self.participant_student_ids),
            "winner_student_ids": list(self.winner_student_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcademicCompetition":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            name=BilingualText.from_dict(data["name"]),
            subject_id=data["subject_id"],
            event_date=data["event_date"],
            participant_student_ids=list(data.get("participant_student_ids", [])),
            winner_student_ids=list(data.get("winner_student_ids", [])),
        )


@dataclass
class StudentElection:
    id: str
    school_id: str
    title: BilingualText
    academic_year: str
    candidate_student_ids: list[str] = field(default_factory=list)
    votes_by_student: dict[str, str] = field(default_factory=dict)  # voter_id -> candidate_id
    closed: bool = False

    def cast_vote(self, voter_student_id: str, candidate_student_id: str) -> None:
        if self.closed:
            raise ValueError(f"Election {self.id} is already closed")
        if candidate_student_id not in self.candidate_student_ids:
            raise ValueError(f"{candidate_student_id} is not a candidate in election {self.id}")
        self.votes_by_student[voter_student_id] = candidate_student_id

    def tally(self) -> dict[str, int]:
        counts = {cid: 0 for cid in self.candidate_student_ids}
        for chosen in self.votes_by_student.values():
            if chosen in counts:
                counts[chosen] += 1
        return counts

    def winner_id(self) -> str | None:
        counts = self.tally()
        if not counts or sum(counts.values()) == 0:
            return None
        return max(counts.items(), key=lambda item: item[1])[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "title": self.title.to_dict(),
            "academic_year": self.academic_year,
            "candidate_student_ids": list(self.candidate_student_ids),
            "votes_by_student": dict(self.votes_by_student),
            "closed": self.closed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StudentElection":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            title=BilingualText.from_dict(data["title"]),
            academic_year=data["academic_year"],
            candidate_student_ids=list(data.get("candidate_student_ids", [])),
            votes_by_student=dict(data.get("votes_by_student", {})),
            closed=bool(data.get("closed", False)),
        )


@dataclass
class SchoolEvent:
    id: str
    school_id: str
    title: BilingualText
    event_type: str  # "field_trip", "celebration", "group_activity", "ceremony"
    event_date: str
    organizer_staff_id: str
    location: str
    fee: Decimal = Decimal("0.00")
    participant_student_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.fee = to_decimal(self.fee, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "title": self.title.to_dict(),
            "event_type": self.event_type,
            "event_date": self.event_date,
            "organizer_staff_id": self.organizer_staff_id,
            "location": self.location,
            "fee": decimal_to_str(self.fee),
            "participant_student_ids": list(self.participant_student_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SchoolEvent":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            title=BilingualText.from_dict(data["title"]),
            event_type=data["event_type"],
            event_date=data["event_date"],
            organizer_staff_id=data["organizer_staff_id"],
            location=data["location"],
            fee=to_decimal(data.get("fee", "0.00"), "0.01"),
            participant_student_ids=list(data.get("participant_student_ids", [])),
        )


@dataclass
class CounselingRecord:
    id: str
    student_id: str
    counselor_id: str
    session_date: str
    topic: str
    summary: str
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "counselor_id": self.counselor_id,
            "session_date": self.session_date,
            "topic": self.topic,
            "summary": self.summary,
            "recommendations": list(self.recommendations),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CounselingRecord":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            counselor_id=data["counselor_id"],
            session_date=data["session_date"],
            topic=data["topic"],
            summary=data["summary"],
            recommendations=list(data.get("recommendations", [])),
        )


@dataclass
class CommunicationLogEntry:
    id: str
    student_id: str
    school_id: str
    log_date: str
    channel: str  # "phone", "in_person", "message", "letter"
    staff_id: str
    guardian_name: str
    summary: str
    follow_up_needed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "school_id": self.school_id,
            "log_date": self.log_date,
            "channel": self.channel,
            "staff_id": self.staff_id,
            "guardian_name": self.guardian_name,
            "summary": self.summary,
            "follow_up_needed": self.follow_up_needed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CommunicationLogEntry":
        return cls(
            id=data["id"],
            student_id=data["student_id"],
            school_id=data["school_id"],
            log_date=data["log_date"],
            channel=data["channel"],
            staff_id=data["staff_id"],
            guardian_name=data["guardian_name"],
            summary=data["summary"],
            follow_up_needed=bool(data.get("follow_up_needed", False)),
        )


class StudentManager:
    """Manages students, attendance, tardiness, clubs, competitions, elections, and transfers."""

    def __init__(self) -> None:
        self.students: dict[str, Student] = {}
        self.attendance: list[AttendanceRecord] = []
        self.clubs: dict[str, ExtracurricularClub] = {}
        self.competitions: dict[str, AcademicCompetition] = {}
        self.elections: dict[str, StudentElection] = {}
        self.events: dict[str, SchoolEvent] = {}
        self.counseling_records: list[CounselingRecord] = []
        self.communication_logs: list[CommunicationLogEntry] = []

    def add_student(self, student: Student) -> Student:
        self.students[student.id] = student
        return student

    def record_attendance(
        self,
        record_id: str,
        student_id: str,
        date_str: str,
        status: AttendanceStatus,
        minutes_late: int = 0,
        note: str = "",
    ) -> AttendanceRecord:
        student = self.students[student_id]
        if status == AttendanceStatus.TARDY and minutes_late <= 0:
            minutes_late = 1
        rec = AttendanceRecord(
            id=record_id,
            student_id=student_id,
            school_id=student.school_id,
            class_id=student.class_id or "",
            date_str=date_str,
            status=status,
            minutes_late=minutes_late,
            note=note,
        )
        self.attendance.append(rec)
        return rec

    def attendance_summary(self, student_id: str) -> dict[str, int]:
        counts = {
            "present": 0,
            "absent": 0,
            "excused": 0,
            "tardy": 0,
            "total_minutes_late": 0,
        }
        for rec in self.attendance:
            if rec.student_id == student_id:
                counts[rec.status.value] += 1
                counts["total_minutes_late"] += rec.minutes_late
        return counts

    def add_club_member(self, club_id: str, student_id: str) -> None:
        club = self.clubs[club_id]
        student = self.students[student_id]
        if student_id not in club.member_student_ids:
            club.member_student_ids.append(student_id)
        if club_id not in student.club_ids:
            student.club_ids.append(club_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "students": {k: v.to_dict() for k, v in self.students.items()},
            "attendance": [a.to_dict() for a in self.attendance],
            "clubs": {k: v.to_dict() for k, v in self.clubs.items()},
            "competitions": {k: v.to_dict() for k, v in self.competitions.items()},
            "elections": {k: v.to_dict() for k, v in self.elections.items()},
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "counseling_records": [c.to_dict() for c in self.counseling_records],
            "communication_logs": [c.to_dict() for c in self.communication_logs],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StudentManager":
        mgr = cls()
        mgr.students = {k: Student.from_dict(v) for k, v in data.get("students", {}).items()}
        mgr.attendance = [AttendanceRecord.from_dict(a) for a in data.get("attendance", [])]
        mgr.clubs = {k: ExtracurricularClub.from_dict(v) for k, v in data.get("clubs", {}).items()}
        mgr.competitions = {
            k: AcademicCompetition.from_dict(v) for k, v in data.get("competitions", {}).items()
        }
        mgr.elections = {k: StudentElection.from_dict(v) for k, v in data.get("elections", {}).items()}
        mgr.events = {k: SchoolEvent.from_dict(v) for k, v in data.get("events", {}).items()}
        mgr.counseling_records = [
            CounselingRecord.from_dict(c) for c in data.get("counseling_records", [])
        ]
        mgr.communication_logs = [
            CommunicationLogEntry.from_dict(c) for c in data.get("communication_logs", [])
        ]
        return mgr
