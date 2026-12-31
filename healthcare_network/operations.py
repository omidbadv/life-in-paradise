"""Section G: Hospital Operations Management.

Covers shift scheduling, bed capacity management, queue processing, referrals,
inter-department coordination, overtime, leave, evaluation, staffing shortage
handling, surge/peak-load allocation, and daily/monthly operational reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .admissions import AdmissionStatus, AdmissionSystem
from .core import SCHEMA_VERSION, clamp, money, money_to_str
from .departments import HospitalDepartment
from .facilities import HealthcareFacility
from .resources import ResourceManager
from .staff import HealthcareStaffMember, ShiftType


@dataclass
class ReferralRecord:
    referral_id: str
    admission_id: str
    from_facility_id: str
    to_facility_id: str
    target_department_type: str
    reason_code: str
    turn: int = 0
    status: str = "sent"  # sent, accepted, completed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "referral_id": self.referral_id,
            "admission_id": self.admission_id,
            "from_facility_id": self.from_facility_id,
            "to_facility_id": self.to_facility_id,
            "target_department_type": self.target_department_type,
            "reason_code": self.reason_code,
            "turn": self.turn,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReferralRecord":
        return cls(
            referral_id=data["referral_id"],
            admission_id=data["admission_id"],
            from_facility_id=data["from_facility_id"],
            to_facility_id=data["to_facility_id"],
            target_department_type=data["target_department_type"],
            reason_code=data["reason_code"],
            turn=int(data.get("turn", 0)),
            status=data.get("status", "sent"),
        )


@dataclass
class CoordinationTask:
    task_id: str
    facility_id: str
    from_department_id: str
    to_department_id: str
    summary: str
    turn: int = 0
    status: str = "open"  # open, completed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "facility_id": self.facility_id,
            "from_department_id": self.from_department_id,
            "to_department_id": self.to_department_id,
            "summary": self.summary,
            "turn": self.turn,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CoordinationTask":
        return cls(
            task_id=data["task_id"],
            facility_id=data["facility_id"],
            from_department_id=data["from_department_id"],
            to_department_id=data["to_department_id"],
            summary=data["summary"],
            turn=int(data.get("turn", 0)),
            status=data.get("status", "open"),
        )


class OperationsManager:
    """Coordinates live operations across departments, staff, beds, and queues."""

    def __init__(self) -> None:
        self.referrals: List[ReferralRecord] = []
        self.coordination_tasks: List[CoordinationTask] = []
        self.surge_active: Dict[str, bool] = {}  # facility_id -> bool
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def assign_shift(
        self,
        staff: HealthcareStaffMember,
        department: HospitalDepartment,
        shift: ShiftType,
    ) -> None:
        staff.shift = shift
        staff.department_id = department.department_id
        if shift == ShiftType.OFF:
            department.remove_staff(staff.staff_id)
        else:
            department.assign_staff(staff.staff_id)

    def evaluate_staff(
        self,
        staff: HealthcareStaffMember,
        avg_patient_rating: float = 4.0,
    ) -> float:
        """Compute operational evaluation score (0..100) from rating, skill, and fatigue."""
        rating_component = (avg_patient_rating / 5.0) * 50.0
        skill_component = staff.skill_level * 0.35
        fatigue_penalty = staff.fatigue_level * 0.2
        score = round(clamp(rating_component + skill_component + 15.0 - fatigue_penalty), 2)
        staff.evaluation_score = score
        return score

    def detect_staffing_shortages(
        self,
        departments: Dict[str, HospitalDepartment],
        staff_map: Dict[str, HealthcareStaffMember],
        min_active_per_bed_dept: int = 2,
    ) -> List[Dict[str, Any]]:
        shortages: List[Dict[str, Any]] = []
        for dept in departments.values():
            active = [
                sid for sid in dept.active_staff_ids
                if sid in staff_map and not staff_map[sid].on_leave and staff_map[sid].shift != ShiftType.OFF
            ]
            required = min_active_per_bed_dept if dept.bed_capacity > 0 else 1
            if len(active) < required:
                shortages.append({
                    "department_id": dept.department_id,
                    "department_name": dept.name,
                    "active_staff": len(active),
                    "required_staff": required,
                    "deficit": required - len(active),
                })
        return shortages

    def create_referral(
        self,
        admissions: AdmissionSystem,
        admission_id: str,
        from_facility_id: str,
        to_facility_id: str,
        target_department_type: str,
        reason_code: str,
        turn: int = 0,
    ) -> ReferralRecord:
        dossier = admissions.dossiers[admission_id]
        dossier.status = AdmissionStatus.REFERRED
        old_q = admissions.queues.get(dossier.department_id, [])
        if admission_id in old_q:
            old_q.remove(admission_id)
        record = ReferralRecord(
            referral_id=self._next_id("REF"),
            admission_id=admission_id,
            from_facility_id=from_facility_id,
            to_facility_id=to_facility_id,
            target_department_type=target_department_type,
            reason_code=reason_code,
            turn=turn,
        )
        self.referrals.append(record)
        return record

    def coordinate_departments(
        self,
        facility_id: str,
        from_department_id: str,
        to_department_id: str,
        summary: str,
        turn: int = 0,
    ) -> CoordinationTask:
        task = CoordinationTask(
            task_id=self._next_id("CRD"),
            facility_id=facility_id,
            from_department_id=from_department_id,
            to_department_id=to_department_id,
            summary=summary,
            turn=turn,
        )
        self.coordination_tasks.append(task)
        return task

    def complete_coordination_task(self, task_id: str) -> CoordinationTask:
        for task in self.coordination_tasks:
            if task.task_id == task_id:
                task.status = "completed"
                return task
        raise KeyError(f"Unknown coordination task: {task_id}")

    def activate_surge_mode(
        self,
        facility: HealthcareFacility,
        departments: Dict[str, HospitalDepartment],
        extra_beds_per_ward: int = 4,
    ) -> Dict[str, Any]:
        """Activate peak-load surge capacity across bed-bearing departments."""
        self.surge_active[facility.facility_id] = True
        total_extra = 0
        for dept in departments.values():
            if dept.facility_id == facility.facility_id and dept.bed_capacity > 0:
                dept.activate_surge_beds(extra_beds_per_ward)
                total_extra += extra_beds_per_ward
        return {
            "facility_id": facility.facility_id,
            "surge_active": True,
            "extra_beds_added": total_extra,
        }

    def deactivate_surge_mode(
        self,
        facility: HealthcareFacility,
        departments: Dict[str, HospitalDepartment],
    ) -> Dict[str, Any]:
        self.surge_active[facility.facility_id] = False
        for dept in departments.values():
            if dept.facility_id == facility.facility_id:
                dept.reset_surge_beds()
        return {
            "facility_id": facility.facility_id,
            "surge_active": False,
        }

    def generate_operational_report(
        self,
        period: str,
        facility: HealthcareFacility,
        departments: Dict[str, HospitalDepartment],
        staff_map: Dict[str, HealthcareStaffMember],
        admissions: AdmissionSystem,
        resources: ResourceManager,
    ) -> Dict[str, Any]:
        """Build a daily or monthly operational summary report."""
        fac_depts = [d for d in departments.values() if d.facility_id == facility.facility_id]
        fac_staff = [s for s in staff_map.values() if s.facility_id == facility.facility_id]
        fac_dossiers = [d for d in admissions.dossiers.values() if d.facility_id == facility.facility_id]

        total_beds = sum(d.effective_bed_capacity for d in fac_depts)
        occupied_beds = sum(d.occupied_beds for d in fac_depts)
        waiting_count = sum(len(admissions.queues.get(d.department_id, [])) for d in fac_depts)
        total_billed = money(sum((d.total_cost for d in fac_dossiers), Decimal("0.00")))
        total_ins = money(sum((d.total_insurance_covered for d in fac_dossiers), Decimal("0.00")))
        total_overtime_hours = round(sum(s.overtime_hours for s in fac_staff), 2)
        total_overtime_pay = money(sum((s.calculate_overtime_pay() for s in fac_staff), Decimal("0.00")))
        ratings = [d.satisfaction_rating for d in fac_dossiers if d.satisfaction_rating is not None]
        avg_satisfaction = round(sum(ratings) / len(ratings), 2) if ratings else 0.0

        return {
            "schema_version": SCHEMA_VERSION,
            "period": period,
            "facility_id": facility.facility_id,
            "facility_name": facility.name,
            "facility_budget": money_to_str(facility.budget),
            "surge_active": self.surge_active.get(facility.facility_id, False),
            "total_beds": total_beds,
            "occupied_beds": occupied_beds,
            "occupancy_rate_pct": round((occupied_beds / total_beds) * 100.0, 2) if total_beds else 0.0,
            "waiting_patients": waiting_count,
            "total_visits": len(fac_dossiers),
            "discharged_visits": sum(1 for d in fac_dossiers if d.status == AdmissionStatus.DISCHARGED),
            "referral_count": sum(1 for r in self.referrals if r.from_facility_id == facility.facility_id),
            "staff_count": len(fac_staff),
            "staff_on_leave": sum(1 for s in fac_staff if s.on_leave),
            "total_overtime_hours": total_overtime_hours,
            "total_overtime_pay": money_to_str(total_overtime_pay),
            "staffing_shortages": len(self.detect_staffing_shortages({d.department_id: d for d in fac_depts}, staff_map)),
            "shortage_alerts": len(resources.get_shortage_alerts(facility.facility_id)),
            "maintenance_cost_total": money_to_str(resources.total_maintenance_cost(facility.facility_id)),
            "total_billed": money_to_str(total_billed),
            "total_insurance_covered": money_to_str(total_ins),
            "average_satisfaction": avg_satisfaction,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "surge_active": dict(self.surge_active),
            "referrals": [r.to_dict() for r in self.referrals],
            "coordination_tasks": [t.to_dict() for t in self.coordination_tasks],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OperationsManager":
        mgr = cls()
        mgr._seq = int(data.get("seq", 0))
        mgr.surge_active = {k: bool(v) for k, v in data.get("surge_active", {}).items()}
        mgr.referrals = [ReferralRecord.from_dict(r) for r in data.get("referrals", [])]
        mgr.coordination_tasks = [
            CoordinationTask.from_dict(t) for t in data.get("coordination_tasks", [])
        ]
        return mgr
