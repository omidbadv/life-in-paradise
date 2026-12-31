"""Section F: Teachers, Principal, Vice Principal, Admin & Service Staff."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .serialization import decimal_to_str, to_decimal


class StaffRole(str, Enum):
    PRINCIPAL = "principal"
    VICE_PRINCIPAL = "vice_principal"
    TEACHER = "teacher"
    COUNSELOR = "counselor"
    LIBRARIAN = "librarian"
    LAB_TECHNICIAN = "lab_technician"
    ADMIN_STAFF = "admin_staff"
    CUSTODIAL_STAFF = "custodial_staff"


class LeaveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class LeaveRequest:
    id: str
    staff_id: str
    start_date: str
    end_date: str
    reason: str
    status: LeaveStatus = LeaveStatus.PENDING
    approved_by_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "staff_id": self.staff_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "reason": self.reason,
            "status": self.status.value,
            "approved_by_id": self.approved_by_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LeaveRequest":
        return cls(
            id=data["id"],
            staff_id=data["staff_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            reason=data["reason"],
            status=LeaveStatus(data.get("status", LeaveStatus.PENDING.value)),
            approved_by_id=data.get("approved_by_id"),
        )


@dataclass
class InServiceCourse:
    id: str
    title: str
    hours: int
    completed_date: str
    provider: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "hours": self.hours,
            "completed_date": self.completed_date,
            "provider": self.provider,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InServiceCourse":
        return cls(
            id=data["id"],
            title=data["title"],
            hours=int(data["hours"]),
            completed_date=data["completed_date"],
            provider=data["provider"],
        )


@dataclass
class PerformanceEvaluation:
    id: str
    staff_id: str
    evaluator_id: str
    eval_date: str
    score: Decimal
    strengths: str
    areas_for_improvement: str

    def __post_init__(self) -> None:
        self.score = to_decimal(self.score, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "staff_id": self.staff_id,
            "evaluator_id": self.evaluator_id,
            "eval_date": self.eval_date,
            "score": decimal_to_str(self.score),
            "strengths": self.strengths,
            "areas_for_improvement": self.areas_for_improvement,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PerformanceEvaluation":
        return cls(
            id=data["id"],
            staff_id=data["staff_id"],
            evaluator_id=data["evaluator_id"],
            eval_date=data["eval_date"],
            score=to_decimal(data["score"], "0.01"),
            strengths=data["strengths"],
            areas_for_improvement=data["areas_for_improvement"],
        )


@dataclass
class PromotionRecord:
    id: str
    staff_id: str
    from_title: str
    to_title: str
    effective_date: str
    previous_salary: Decimal
    new_salary: Decimal
    approved_by_id: str

    def __post_init__(self) -> None:
        self.previous_salary = to_decimal(self.previous_salary, "0.01")
        self.new_salary = to_decimal(self.new_salary, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "staff_id": self.staff_id,
            "from_title": self.from_title,
            "to_title": self.to_title,
            "effective_date": self.effective_date,
            "previous_salary": decimal_to_str(self.previous_salary),
            "new_salary": decimal_to_str(self.new_salary),
            "approved_by_id": self.approved_by_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PromotionRecord":
        return cls(
            id=data["id"],
            staff_id=data["staff_id"],
            from_title=data["from_title"],
            to_title=data["to_title"],
            effective_date=data["effective_date"],
            previous_salary=to_decimal(data["previous_salary"], "0.01"),
            new_salary=to_decimal(data["new_salary"], "0.01"),
            approved_by_id=data["approved_by_id"],
        )


@dataclass
class TeachersCouncilMeeting:
    id: str
    school_id: str
    meeting_date: str
    agenda: str
    attendee_staff_ids: list[str] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "school_id": self.school_id,
            "meeting_date": self.meeting_date,
            "agenda": self.agenda,
            "attendee_staff_ids": list(self.attendee_staff_ids),
            "decisions": list(self.decisions),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TeachersCouncilMeeting":
        return cls(
            id=data["id"],
            school_id=data["school_id"],
            meeting_date=data["meeting_date"],
            agenda=data["agenda"],
            attendee_staff_ids=list(data.get("attendee_staff_ids", [])),
            decisions=list(data.get("decisions", [])),
        )


@dataclass
class StaffRelationship:
    staff_id: str
    other_staff_id: str
    relationship_type: str  # "mentor", "colleague", "department_head", "collaborator"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "other_staff_id": self.other_staff_id,
            "relationship_type": self.relationship_type,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StaffRelationship":
        return cls(
            staff_id=data["staff_id"],
            other_staff_id=data["other_staff_id"],
            relationship_type=data["relationship_type"],
            notes=data.get("notes", ""),
        )


@dataclass
class TeacherStudentInteraction:
    id: str
    staff_id: str
    student_id: str
    interaction_date: str
    interaction_type: str  # "tutoring", "praise", "feedback", "discipline", "project_review"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "staff_id": self.staff_id,
            "student_id": self.student_id,
            "interaction_date": self.interaction_date,
            "interaction_type": self.interaction_type,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TeacherStudentInteraction":
        return cls(
            id=data["id"],
            staff_id=data["staff_id"],
            student_id=data["student_id"],
            interaction_date=data["interaction_date"],
            interaction_type=data["interaction_type"],
            notes=data.get("notes", ""),
        )


@dataclass
class StaffMember:
    id: str
    full_name: str
    role: StaffRole
    title: str
    school_id: str
    education_degree: str
    years_experience: int
    salary: Decimal
    working_hours_per_week: int = 24
    shift: str = "morning"  # "morning", "afternoon", "full_day", "evening"
    is_blind: bool = False  # Sighted by default per standing rule
    subject_specializations: list[str] = field(default_factory=list)
    weekly_schedule: dict[str, list[str]] = field(default_factory=dict)
    leave_requests: list[LeaveRequest] = field(default_factory=list)
    training_courses: list[InServiceCourse] = field(default_factory=list)
    evaluations: list[PerformanceEvaluation] = field(default_factory=list)
    promotions: list[PromotionRecord] = field(default_factory=list)
    active: bool = True

    def __post_init__(self) -> None:
        self.salary = to_decimal(self.salary, "0.01")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "role": self.role.value,
            "title": self.title,
            "school_id": self.school_id,
            "education_degree": self.education_degree,
            "years_experience": self.years_experience,
            "salary": decimal_to_str(self.salary),
            "working_hours_per_week": self.working_hours_per_week,
            "shift": self.shift,
            "is_blind": self.is_blind,
            "subject_specializations": list(self.subject_specializations),
            "weekly_schedule": {k: list(v) for k, v in self.weekly_schedule.items()},
            "leave_requests": [lr.to_dict() for lr in self.leave_requests],
            "training_courses": [c.to_dict() for c in self.training_courses],
            "evaluations": [e.to_dict() for e in self.evaluations],
            "promotions": [p.to_dict() for p in self.promotions],
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StaffMember":
        return cls(
            id=data["id"],
            full_name=data["full_name"],
            role=StaffRole(data["role"]),
            title=data["title"],
            school_id=data["school_id"],
            education_degree=data["education_degree"],
            years_experience=int(data["years_experience"]),
            salary=to_decimal(data["salary"], "0.01"),
            working_hours_per_week=int(data.get("working_hours_per_week", 24)),
            shift=data.get("shift", "morning"),
            is_blind=bool(data.get("is_blind", False)),
            subject_specializations=list(data.get("subject_specializations", [])),
            weekly_schedule={k: list(v) for k, v in data.get("weekly_schedule", {}).items()},
            leave_requests=[LeaveRequest.from_dict(lr) for lr in data.get("leave_requests", [])],
            training_courses=[InServiceCourse.from_dict(c) for c in data.get("training_courses", [])],
            evaluations=[PerformanceEvaluation.from_dict(e) for e in data.get("evaluations", [])],
            promotions=[PromotionRecord.from_dict(p) for p in data.get("promotions", [])],
            active=bool(data.get("active", True)),
        )


class StaffManager:
    """Manages hiring, leave, training, evaluations, promotions, meetings, and transfers."""

    def __init__(self) -> None:
        self.staff: dict[str, StaffMember] = {}
        self.council_meetings: list[TeachersCouncilMeeting] = []
        self.relationships: list[StaffRelationship] = []
        self.student_interactions: list[TeacherStudentInteraction] = []

    def hire(self, member: StaffMember) -> StaffMember:
        self.staff[member.id] = member
        return member

    def submit_leave_request(self, request: LeaveRequest) -> LeaveRequest:
        member = self.staff[request.staff_id]
        member.leave_requests.append(request)
        return request

    def decide_leave_request(
        self, staff_id: str, request_id: str, approved: bool, approver_id: str
    ) -> LeaveRequest:
        member = self.staff[staff_id]
        for req in member.leave_requests:
            if req.id == request_id:
                req.status = LeaveStatus.APPROVED if approved else LeaveStatus.REJECTED
                req.approved_by_id = approver_id
                return req
        raise KeyError(f"Leave request {request_id} not found for staff {staff_id}")

    def add_training_course(self, staff_id: str, course: InServiceCourse) -> InServiceCourse:
        self.staff[staff_id].training_courses.append(course)
        return course

    def record_evaluation(self, evaluation: PerformanceEvaluation) -> PerformanceEvaluation:
        self.staff[evaluation.staff_id].evaluations.append(evaluation)
        return evaluation

    def promote(
        self,
        promotion_id: str,
        staff_id: str,
        new_title: str,
        new_salary: Decimal | str | int | float,
        effective_date: str,
        approved_by_id: str,
        new_role: StaffRole | None = None,
    ) -> PromotionRecord:
        member = self.staff[staff_id]
        dec_new_salary = to_decimal(new_salary, "0.01")
        if dec_new_salary < member.salary:
            raise ValueError("Promotion salary cannot be lower than current salary")
        rec = PromotionRecord(
            id=promotion_id,
            staff_id=staff_id,
            from_title=member.title,
            to_title=new_title,
            effective_date=effective_date,
            previous_salary=member.salary,
            new_salary=dec_new_salary,
            approved_by_id=approved_by_id,
        )
        member.title = new_title
        member.salary = dec_new_salary
        if new_role is not None:
            member.role = new_role
        member.promotions.append(rec)
        return rec

    def total_payroll(self, school_id: str | None = None) -> Decimal:
        total = Decimal("0.00")
        for member in self.staff.values():
            if not member.active:
                continue
            if school_id is None or member.school_id == school_id:
                total += member.salary
        return total.quantize(Decimal("0.01"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
            "council_meetings": [m.to_dict() for m in self.council_meetings],
            "relationships": [r.to_dict() for r in self.relationships],
            "student_interactions": [i.to_dict() for i in self.student_interactions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StaffManager":
        mgr = cls()
        mgr.staff = {k: StaffMember.from_dict(v) for k, v in data.get("staff", {}).items()}
        mgr.council_meetings = [
            TeachersCouncilMeeting.from_dict(m) for m in data.get("council_meetings", [])
        ]
        mgr.relationships = [StaffRelationship.from_dict(r) for r in data.get("relationships", [])]
        mgr.student_interactions = [
            TeacherStudentInteraction.from_dict(i) for i in data.get("student_interactions", [])
        ]
        return mgr
