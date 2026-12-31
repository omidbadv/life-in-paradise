"""Section H: Academic Staff & Roles — all 11 required university staff roles."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

REQUIRED_11_STAFF_ROLES = (
    "professor",
    "lecturer",
    "researcher",
    "dean",
    "university_president",
    "academic_advisor",
    "admissions_officer",
    "education_specialist",
    "librarian",
    "lab_manager",
    "student_affairs_specialist",
)


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: str
    university_id: str
    department: str
    office_hours: str = "Tue/Thu 10:00-12:00"
    is_blind: bool = False
    actions_completed: int = 0

    def __post_init__(self) -> None:
        if self.role not in REQUIRED_11_STAFF_ROLES:
            raise ValueError(f"Unsupported staff role: {self.role}")

    def perform_duty(self, action_name: str) -> Dict[str, str]:
        self.actions_completed += 1
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role,
            "action": action_name,
            "status": "completed",
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role,
            "university_id": self.university_id,
            "department": self.department,
            "office_hours": self.office_hours,
            "is_blind": self.is_blind,
            "actions_completed": self.actions_completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffMember":
        return cls(
            staff_id=data["staff_id"],
            name=data["name"],
            role=data["role"],
            university_id=data["university_id"],
            department=data["department"],
            office_hours=data.get("office_hours", "Tue/Thu 10:00-12:00"),
            is_blind=bool(data.get("is_blind", False)),
            actions_completed=int(data.get("actions_completed", 0)),
        )


class FacultyManager:
    """Registry of academic & administrative staff covering all 11 required roles."""

    def __init__(self, staff: Optional[Dict[str, StaffMember]] = None) -> None:
        self.staff: Dict[str, StaffMember] = staff or self._build_default_staff()

    @staticmethod
    def _build_default_staff() -> Dict[str, StaffMember]:
        entries = [
            ("stf_prof", "Dr. Amir Hosseini", "professor", "uni_paradise_public", "Engineering"),
            ("stf_lect", "Nadia Kazemi", "lecturer", "uni_paradise_public", "Computer Science"),
            ("stf_res", "Dr. Omid Rezaei", "researcher", "uni_tech_institute", "AI Lab"),
            ("stf_dean", "Dr. Maryam Nouri", "dean", "uni_paradise_public", "Social Sciences"),
            ("stf_pres", "Dr. Farhad Moradi", "university_president", "uni_paradise_public", "Governance"),
            ("stf_adv", "Dr. Sara Karimi", "academic_advisor", "uni_paradise_public", "Advising Office"),
            ("stf_adm", "Hamed Shafiei", "admissions_officer", "uni_paradise_public", "Admissions"),
            ("stf_edu", "Parisa Abbasi", "education_specialist", "uni_paradise_public", "Registrar"),
            ("stf_lib", "Reza Mohammadi", "librarian", "uni_paradise_public", "Central Library"),
            ("stf_lab", "Kaveh Darvish", "lab_manager", "uni_polytech_ind", "Robotics Lab"),
            ("stf_stu", "Leila Jafari", "student_affairs_specialist", "uni_paradise_public", "Student Affairs"),
        ]
        return {
            sid: StaffMember(sid, name, role, uni, dept)
            for sid, name, role, uni, dept in entries
        }

    def list_by_role(self, role: str) -> List[StaffMember]:
        return [s for s in self.staff.values() if s.role == role]

    def list_by_university(self, university_id: str) -> List[StaffMember]:
        return [s for s in self.staff.values() if s.university_id == university_id]

    def get(self, staff_id: str) -> StaffMember:
        return self.staff[staff_id]

    def to_dict(self) -> Dict[str, Any]:
        return {"staff": {k: v.to_dict() for k, v in self.staff.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FacultyManager":
        staff = {
            k: StaffMember.from_dict(v) for k, v in data.get("staff", {}).items()
        }
        return cls(staff=staff)
