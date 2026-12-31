"""Section E: Healthcare Staff roles, shifts, fatigue, overtime, and leave."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .core import DEFAULT_IS_BLIND, SCHEMA_VERSION, clamp, money, money_to_str


class StaffRole(str, Enum):
    GENERAL_PRACTITIONER = "general_practitioner"
    SPECIALIST = "specialist"
    NURSE = "nurse"
    NURSING_ASSISTANT = "nursing_assistant"
    PHARMACIST = "pharmacist"
    LAB_STAFF = "lab_staff"
    IMAGING_STAFF = "imaging_staff"
    PHYSIOTHERAPIST = "physiotherapist"
    PSYCHOLOGIST = "psychologist"
    COUNSELOR = "counselor"
    RECEPTIONIST = "receptionist"
    RECORDS_CLERK = "records_clerk"
    HOSPITAL_MANAGER = "hospital_manager"
    ADMINISTRATIVE_STAFF = "administrative_staff"
    SERVICE_CUSTODIAL_STAFF = "service_custodial_staff"


class ShiftType(str, Enum):
    MORNING = "morning"
    EVENING = "evening"
    NIGHT = "night"
    OFF = "off"


@dataclass
class HealthcareStaffMember:
    """Represents a single healthcare staff member with operational metrics."""

    staff_id: str
    full_name: str
    role: StaffRole
    facility_id: str
    department_id: str
    specialization: str = "general"
    skill_level: float = 50.0  # 0..100
    experience_years: int = 0
    monthly_salary: Decimal = Decimal("3000.00")
    shift: ShiftType = ShiftType.MORNING
    standard_hours_per_day: float = 8.0
    hours_worked_today: float = 0.0
    overtime_hours: float = 0.0
    service_capacity: int = 10  # patients/tasks per shift
    tasks_handled_today: int = 0
    fatigue_level: float = 0.0  # 0..100
    on_leave: bool = False
    leave_days_remaining: int = 0
    evaluation_score: float = 75.0
    is_blind: bool = DEFAULT_IS_BLIND
    work_history: List[Dict[str, Any]] = field(default_factory=list)
    completed_trainings: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = StaffRole(self.role)
        if isinstance(self.shift, str):
            self.shift = ShiftType(self.shift)
        self.monthly_salary = money(self.monthly_salary)
        self.skill_level = clamp(self.skill_level)
        self.fatigue_level = clamp(self.fatigue_level)
        self.evaluation_score = clamp(self.evaluation_score)

    @property
    def is_available_for_service(self) -> bool:
        return (
            not self.on_leave
            and self.shift != ShiftType.OFF
            and self.tasks_handled_today < self.service_capacity
            and self.fatigue_level < 95.0
        )

    def record_work(self, hours: float, tasks: int = 1) -> float:
        """Record working hours, compute overtime automatically, and increase fatigue."""
        if hours < 0 or tasks < 0:
            raise ValueError("hours and tasks must be non-negative.")
        self.hours_worked_today += hours
        if self.hours_worked_today > self.standard_hours_per_day:
            new_overtime = self.hours_worked_today - self.standard_hours_per_day
            self.overtime_hours = round(max(self.overtime_hours, new_overtime), 2)
        self.tasks_handled_today += tasks
        # Fatigue rises faster during overtime and night shifts
        multiplier = 1.35 if self.shift == ShiftType.NIGHT else 1.0
        if self.hours_worked_today > self.standard_hours_per_day:
            multiplier *= 1.4
        self.fatigue_level = clamp(self.fatigue_level + (hours * 5.0 * multiplier) + (tasks * 1.5))
        return self.fatigue_level

    def rest(self, hours: float = 8.0) -> float:
        """Recover fatigue and reset daily work counters after a rest period."""
        if hours < 0:
            raise ValueError("rest hours must be non-negative.")
        self.fatigue_level = clamp(self.fatigue_level - (hours * 7.5))
        self.hours_worked_today = 0.0
        self.tasks_handled_today = 0
        return self.fatigue_level

    def grant_leave(self, days: int) -> None:
        if days <= 0:
            raise ValueError("Leave days must be positive.")
        self.on_leave = True
        self.leave_days_remaining += days
        self.shift = ShiftType.OFF

    def advance_leave_day(self) -> bool:
        """Decrement leave days by 1. Returns True if staff returns to duty."""
        if not self.on_leave:
            return False
        self.leave_days_remaining = max(0, self.leave_days_remaining - 1)
        self.fatigue_level = clamp(self.fatigue_level - 25.0)
        if self.leave_days_remaining == 0:
            self.on_leave = False
            self.shift = ShiftType.MORNING
            return True
        return False

    def calculate_overtime_pay(self, overtime_multiplier: Decimal = Decimal("1.50")) -> Decimal:
        hourly_rate = self.monthly_salary / Decimal("160.00")
        return money(hourly_rate * Decimal(str(self.overtime_hours)) * overtime_multiplier)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "staff_id": self.staff_id,
            "full_name": self.full_name,
            "role": self.role.value,
            "facility_id": self.facility_id,
            "department_id": self.department_id,
            "specialization": self.specialization,
            "skill_level": self.skill_level,
            "experience_years": self.experience_years,
            "monthly_salary": money_to_str(self.monthly_salary),
            "shift": self.shift.value,
            "standard_hours_per_day": self.standard_hours_per_day,
            "hours_worked_today": self.hours_worked_today,
            "overtime_hours": self.overtime_hours,
            "service_capacity": self.service_capacity,
            "tasks_handled_today": self.tasks_handled_today,
            "fatigue_level": self.fatigue_level,
            "on_leave": self.on_leave,
            "leave_days_remaining": self.leave_days_remaining,
            "evaluation_score": self.evaluation_score,
            "is_blind": self.is_blind,
            "work_history": list(self.work_history),
            "completed_trainings": list(self.completed_trainings),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HealthcareStaffMember":
        return cls(
            staff_id=data["staff_id"],
            full_name=data["full_name"],
            role=StaffRole(data["role"]),
            facility_id=data["facility_id"],
            department_id=data["department_id"],
            specialization=data.get("specialization", "general"),
            skill_level=float(data.get("skill_level", 50.0)),
            experience_years=int(data.get("experience_years", 0)),
            monthly_salary=money(data.get("monthly_salary", "3000.00")),
            shift=ShiftType(data.get("shift", "morning")),
            standard_hours_per_day=float(data.get("standard_hours_per_day", 8.0)),
            hours_worked_today=float(data.get("hours_worked_today", 0.0)),
            overtime_hours=float(data.get("overtime_hours", 0.0)),
            service_capacity=int(data.get("service_capacity", 10)),
            tasks_handled_today=int(data.get("tasks_handled_today", 0)),
            fatigue_level=float(data.get("fatigue_level", 0.0)),
            on_leave=bool(data.get("on_leave", False)),
            leave_days_remaining=int(data.get("leave_days_remaining", 0)),
            evaluation_score=float(data.get("evaluation_score", 75.0)),
            is_blind=bool(data.get("is_blind", DEFAULT_IS_BLIND)),
            work_history=list(data.get("work_history", [])),
            completed_trainings=list(data.get("completed_trainings", [])),
        )
