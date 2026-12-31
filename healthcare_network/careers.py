"""Section H: Healthcare Careers, Hiring, Promotions, Training, and Facility Founding.

Compatible with `university_vocational/` degree codes without hard imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import InsufficientBudgetError, InvalidTransitionError, SCHEMA_VERSION, clamp, money, money_to_str
from .departments import HospitalDepartment
from .facilities import FacilityType, HealthcareFacility
from .infrastructure import MinistryOfHealth
from .staff import HealthcareStaffMember, ShiftType, StaffRole


# Compatible degree requirements aligned with university_vocational/ naming conventions
ROLE_REQUIRED_DEGREES: Dict[StaffRole, List[str]] = {
    StaffRole.GENERAL_PRACTITIONER: ["md_general_medicine"],
    StaffRole.SPECIALIST: ["md_general_medicine", "residency_specialty"],
    StaffRole.NURSE: ["bsc_nursing"],
    StaffRole.NURSING_ASSISTANT: ["vocational_patient_care_cert"],
    StaffRole.PHARMACIST: ["pharmd_pharmacy"],
    StaffRole.LAB_STAFF: ["bsc_laboratory_science"],
    StaffRole.IMAGING_STAFF: ["bsc_radiology_imaging"],
    StaffRole.PHYSIOTHERAPIST: ["bsc_physiotherapy"],
    StaffRole.PSYCHOLOGIST: ["msc_psychology"],
    StaffRole.COUNSELOR: ["bsc_counseling"],
    StaffRole.RECEPTIONIST: ["diploma_hospital_reception"],
    StaffRole.RECORDS_CLERK: ["associate_health_records"],
    StaffRole.HOSPITAL_MANAGER: ["mba_healthcare_management", "msc_health_admin"],
    StaffRole.ADMINISTRATIVE_STAFF: ["bsc_public_admin"],
    StaffRole.SERVICE_CUSTODIAL_STAFF: ["vocational_facility_services"],
}


@dataclass
class JobOpening:
    opening_id: str
    facility_id: str
    department_id: str
    role: StaffRole
    required_degrees: List[str]
    min_skill: float
    offered_salary: Decimal
    shift: ShiftType = ShiftType.MORNING
    is_open: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = StaffRole(self.role)
        if isinstance(self.shift, str):
            self.shift = ShiftType(self.shift)
        self.offered_salary = money(self.offered_salary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "opening_id": self.opening_id,
            "facility_id": self.facility_id,
            "department_id": self.department_id,
            "role": self.role.value,
            "required_degrees": list(self.required_degrees),
            "min_skill": self.min_skill,
            "offered_salary": money_to_str(self.offered_salary),
            "shift": self.shift.value,
            "is_open": self.is_open,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobOpening":
        return cls(
            opening_id=data["opening_id"],
            facility_id=data["facility_id"],
            department_id=data["department_id"],
            role=StaffRole(data["role"]),
            required_degrees=list(data.get("required_degrees", [])),
            min_skill=float(data.get("min_skill", 40.0)),
            offered_salary=money(data.get("offered_salary", "3000.00")),
            shift=ShiftType(data.get("shift", "morning")),
            is_open=bool(data.get("is_open", True)),
        )


@dataclass
class EmploymentContract:
    contract_id: str
    staff_id: str
    facility_id: str
    role: StaffRole
    monthly_salary: Decimal
    term_months: int = 12
    active: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = StaffRole(self.role)
        self.monthly_salary = money(self.monthly_salary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "staff_id": self.staff_id,
            "facility_id": self.facility_id,
            "role": self.role.value,
            "monthly_salary": money_to_str(self.monthly_salary),
            "term_months": self.term_months,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EmploymentContract":
        return cls(
            contract_id=data["contract_id"],
            staff_id=data["staff_id"],
            facility_id=data["facility_id"],
            role=StaffRole(data["role"]),
            monthly_salary=money(data["monthly_salary"]),
            term_months=int(data.get("term_months", 12)),
            active=bool(data.get("active", True)),
        )


class CareerManager:
    """Handles hiring, interviews, contracts, promotions, training, transfers, and founding."""

    def __init__(self) -> None:
        self.openings: Dict[str, JobOpening] = {}
        self.contracts: Dict[str, EmploymentContract] = {}
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def post_job_opening(
        self,
        facility_id: str,
        department_id: str,
        role: StaffRole,
        offered_salary: Decimal,
        min_skill: float = 40.0,
        shift: ShiftType = ShiftType.MORNING,
        required_degrees: Optional[List[str]] = None,
    ) -> JobOpening:
        degrees = required_degrees if required_degrees is not None else list(ROLE_REQUIRED_DEGREES.get(role, []))
        opening = JobOpening(
            opening_id=self._next_id("JOB"),
            facility_id=facility_id,
            department_id=department_id,
            role=role,
            required_degrees=degrees,
            min_skill=min_skill,
            offered_salary=money(offered_salary),
            shift=shift,
        )
        self.openings[opening.opening_id] = opening
        return opening

    def simulate_interview(
        self,
        opening_id: str,
        candidate_degrees: List[str],
        candidate_skill: float,
        experience_years: int = 0,
    ) -> Dict[str, Any]:
        opening = self.openings[opening_id]
        has_degree = any(deg in candidate_degrees for deg in opening.required_degrees) if opening.required_degrees else True
        interview_score = round(
            clamp(
                (candidate_skill * 0.65)
                + (min(experience_years, 15) * 2.0)
                + (15.0 if has_degree else -20.0)
            ),
            2,
        )
        passed = has_degree and candidate_skill >= opening.min_skill and interview_score >= 55.0
        return {
            "opening_id": opening_id,
            "has_required_degree": has_degree,
            "interview_score": interview_score,
            "passed": passed,
        }

    def hire_candidate(
        self,
        opening_id: str,
        staff_id: str,
        full_name: str,
        candidate_degrees: List[str],
        candidate_skill: float,
        facility: HealthcareFacility,
        department: HospitalDepartment,
        experience_years: int = 0,
        term_months: int = 12,
        specialization: str = "general",
    ) -> Dict[str, Any]:
        opening = self.openings[opening_id]
        if not opening.is_open:
            raise InvalidTransitionError(f"Job opening {opening_id} is closed.")
        result = self.simulate_interview(opening_id, candidate_degrees, candidate_skill, experience_years)
        if not result["passed"]:
            return {"hired": False, "interview": result}

        member = HealthcareStaffMember(
            staff_id=staff_id,
            full_name=full_name,
            role=opening.role,
            facility_id=facility.facility_id,
            department_id=department.department_id,
            specialization=specialization,
            skill_level=candidate_skill,
            experience_years=experience_years,
            monthly_salary=opening.offered_salary,
            shift=opening.shift,
            work_history=[{
                "event": "hired",
                "facility_id": facility.facility_id,
                "department_id": department.department_id,
                "role": opening.role.value,
            }],
        )
        contract = EmploymentContract(
            contract_id=self._next_id("CTR"),
            staff_id=staff_id,
            facility_id=facility.facility_id,
            role=opening.role,
            monthly_salary=opening.offered_salary,
            term_months=term_months,
        )
        self.contracts[contract.contract_id] = contract
        facility.attach_staff(staff_id)
        department.assign_staff(staff_id)
        opening.is_open = False
        return {"hired": True, "staff": member, "contract": contract, "interview": result}

    def promote_staff(
        self,
        staff: HealthcareStaffMember,
        new_role: StaffRole,
        salary_raise_pct: Decimal = Decimal("0.15"),
    ) -> HealthcareStaffMember:
        new_salary = money(staff.monthly_salary * (Decimal("1.00") + salary_raise_pct))
        staff.role = new_role
        staff.monthly_salary = new_salary
        staff.work_history.append({
            "event": "promoted",
            "new_role": new_role.value,
            "new_salary": money_to_str(new_salary),
        })
        return staff

    def complete_in_service_training(
        self,
        staff: HealthcareStaffMember,
        course_name: str,
        skill_gain: float = 8.0,
        facility: Optional[HealthcareFacility] = None,
        training_cost: Decimal = Decimal("0.00"),
    ) -> HealthcareStaffMember:
        cost = money(training_cost)
        if facility is not None and cost > Decimal("0.00"):
            facility.deduct_funds(cost)
        staff.skill_level = clamp(staff.skill_level + skill_gain)
        staff.completed_trainings.append(course_name)
        staff.work_history.append({
            "event": "training",
            "course": course_name,
            "skill_gain": skill_gain,
        })
        return staff

    def transfer_staff(
        self,
        staff: HealthcareStaffMember,
        from_facility: HealthcareFacility,
        from_department: HospitalDepartment,
        to_facility: HealthcareFacility,
        to_department: HospitalDepartment,
    ) -> HealthcareStaffMember:
        from_facility.detach_staff(staff.staff_id)
        from_department.remove_staff(staff.staff_id)
        to_facility.attach_staff(staff.staff_id)
        to_department.assign_staff(staff.staff_id)
        staff.facility_id = to_facility.facility_id
        staff.department_id = to_department.department_id
        staff.work_history.append({
            "event": "transfer",
            "from_facility": from_facility.facility_id,
            "to_facility": to_facility.facility_id,
            "to_department": to_department.department_id,
        })
        return staff

    def found_facility(
        self,
        founder_balance: Decimal,
        facility_id: str,
        name: str,
        facility_type: FacilityType,
        city: str,
        district: str,
        province_name: str,
        capacity: int,
        startup_cost: Decimal,
        initial_operating_budget: Decimal,
        ministry: Optional[MinistryOfHealth] = None,
    ) -> Dict[str, Any]:
        """Found a new healthcare facility in the game economy."""
        balance = money(founder_balance)
        startup = money(startup_cost)
        operating = money(initial_operating_budget)
        total_required = money(startup + operating)
        if balance < total_required:
            raise InsufficientBudgetError(
                f"Founder balance {balance} is below required total {total_required} "
                f"(startup {startup} + operating {operating})."
            )
        remaining_balance = money(balance - total_required)
        facility = HealthcareFacility(
            facility_id=facility_id,
            name=name,
            facility_type=facility_type,
            city=city,
            district=district,
            capacity=capacity,
            budget=operating,
        )
        if ministry is not None:
            ministry.register_facility(facility, province_name)
        return {
            "facility": facility,
            "founder_remaining_balance": remaining_balance,
            "startup_cost": startup,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "openings": {k: v.to_dict() for k, v in self.openings.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CareerManager":
        mgr = cls()
        mgr._seq = int(data.get("seq", 0))
        mgr.openings = {k: JobOpening.from_dict(v) for k, v in data.get("openings", {}).items()}
        mgr.contracts = {k: EmploymentContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        return mgr
