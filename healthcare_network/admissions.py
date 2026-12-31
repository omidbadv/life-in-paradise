"""Section D: Patient Admission, Visit Registration, Queue, Billing, and Insurance.

Purely administrative, scheduling, and billing simulation — no medical diagnosis,
clinical dosing, or treatment advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from .core import (
    CapacityExceededError,
    DEFAULT_IS_BLIND,
    InvalidTransitionError,
    SCHEMA_VERSION,
    money,
    money_to_str,
)
from .departments import HospitalDepartment


class AdmissionStatus(str, Enum):
    REGISTERED = "registered"
    WAITING = "waiting"
    IN_SERVICE = "in_service"
    ADMITTED_INPATIENT = "admitted_inpatient"
    DISCHARGED = "discharged"
    REFERRED = "referred"
    CANCELLED = "cancelled"


@dataclass
class InsurancePolicy:
    policy_id: str
    provider_name: str
    coverage_rate: Decimal = Decimal("0.70")  # 0.00 to 1.00
    annual_cap: Decimal = Decimal("10000.00")
    used_amount: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.coverage_rate = Decimal(str(self.coverage_rate))
        self.annual_cap = money(self.annual_cap)
        self.used_amount = money(self.used_amount)

    def calculate_coverage(self, service_cost: Decimal) -> Tuple[Decimal, Decimal]:
        """Return (insurance_covered, patient_share) using Decimal precision."""
        cost = money(service_cost)
        remaining_cap = max(Decimal("0.00"), money(self.annual_cap - self.used_amount))
        raw_cover = money(cost * self.coverage_rate)
        covered = min(raw_cover, remaining_cap, cost)
        patient_share = money(cost - covered)
        self.used_amount = money(self.used_amount + covered)
        return covered, patient_share

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "provider_name": self.provider_name,
            "coverage_rate": str(self.coverage_rate),
            "annual_cap": money_to_str(self.annual_cap),
            "used_amount": money_to_str(self.used_amount),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InsurancePolicy":
        return cls(
            policy_id=data["policy_id"],
            provider_name=data["provider_name"],
            coverage_rate=Decimal(str(data.get("coverage_rate", "0.70"))),
            annual_cap=money(data.get("annual_cap", "10000.00")),
            used_amount=money(data.get("used_amount", "0.00")),
        )


@dataclass
class PatientProfile:
    patient_id: str
    full_name: str
    age_group: str = "adult"  # child, adult, senior
    insurance: Optional[InsurancePolicy] = None
    is_blind: bool = DEFAULT_IS_BLIND
    visit_history_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "full_name": self.full_name,
            "age_group": self.age_group,
            "insurance": self.insurance.to_dict() if self.insurance else None,
            "is_blind": self.is_blind,
            "visit_history_ids": list(self.visit_history_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PatientProfile":
        ins_raw = data.get("insurance")
        return cls(
            patient_id=data["patient_id"],
            full_name=data["full_name"],
            age_group=data.get("age_group", "adult"),
            insurance=InsurancePolicy.from_dict(ins_raw) if ins_raw else None,
            is_blind=bool(data.get("is_blind", DEFAULT_IS_BLIND)),
            visit_history_ids=list(data.get("visit_history_ids", [])),
        )


@dataclass
class Appointment:
    appointment_id: str
    patient_id: str
    facility_id: str
    department_id: str
    scheduled_turn: int
    assigned_staff_id: Optional[str] = None
    status: str = "booked"  # booked, checked_in, completed, cancelled

    def to_dict(self) -> Dict[str, Any]:
        return {
            "appointment_id": self.appointment_id,
            "patient_id": self.patient_id,
            "facility_id": self.facility_id,
            "department_id": self.department_id,
            "scheduled_turn": self.scheduled_turn,
            "assigned_staff_id": self.assigned_staff_id,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Appointment":
        return cls(
            appointment_id=data["appointment_id"],
            patient_id=data["patient_id"],
            facility_id=data["facility_id"],
            department_id=data["department_id"],
            scheduled_turn=int(data["scheduled_turn"]),
            assigned_staff_id=data.get("assigned_staff_id"),
            status=data.get("status", "booked"),
        )


@dataclass
class LoggedServiceItem:
    service_code: str
    description: str
    cost: Decimal
    insurance_covered: Decimal = Decimal("0.00")
    patient_share: Decimal = Decimal("0.00")
    turn: int = 0

    def __post_init__(self) -> None:
        self.cost = money(self.cost)
        self.insurance_covered = money(self.insurance_covered)
        self.patient_share = money(self.patient_share)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_code": self.service_code,
            "description": self.description,
            "cost": money_to_str(self.cost),
            "insurance_covered": money_to_str(self.insurance_covered),
            "patient_share": money_to_str(self.patient_share),
            "turn": self.turn,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LoggedServiceItem":
        return cls(
            service_code=data["service_code"],
            description=data["description"],
            cost=money(data["cost"]),
            insurance_covered=money(data.get("insurance_covered", "0.00")),
            patient_share=money(data.get("patient_share", "0.00")),
            turn=int(data.get("turn", 0)),
        )


@dataclass
class VisitDossier:
    """Fictional administrative visit record / dossier for a patient."""

    admission_id: str
    patient_id: str
    facility_id: str
    department_id: str
    priority: int = 3  # 1 = highest urgency slot, 5 = routine
    status: AdmissionStatus = AdmissionStatus.REGISTERED
    assigned_staff_id: Optional[str] = None
    bed_occupied: bool = False
    registered_turn: int = 0
    admitted_turn: Optional[int] = None
    discharged_turn: Optional[int] = None
    followup_turn: Optional[int] = None
    services: List[LoggedServiceItem] = field(default_factory=list)
    satisfaction_rating: Optional[int] = None  # 1..5
    satisfaction_comment: str = ""
    routing_history: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.status, str):
            self.status = AdmissionStatus(self.status)
        if not self.routing_history:
            self.routing_history = [self.department_id]

    @property
    def total_cost(self) -> Decimal:
        return money(sum((s.cost for s in self.services), Decimal("0.00")))

    @property
    def total_insurance_covered(self) -> Decimal:
        return money(sum((s.insurance_covered for s in self.services), Decimal("0.00")))

    @property
    def total_patient_share(self) -> Decimal:
        return money(sum((s.patient_share for s in self.services), Decimal("0.00")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "admission_id": self.admission_id,
            "patient_id": self.patient_id,
            "facility_id": self.facility_id,
            "department_id": self.department_id,
            "priority": self.priority,
            "status": self.status.value,
            "assigned_staff_id": self.assigned_staff_id,
            "bed_occupied": self.bed_occupied,
            "registered_turn": self.registered_turn,
            "admitted_turn": self.admitted_turn,
            "discharged_turn": self.discharged_turn,
            "followup_turn": self.followup_turn,
            "services": [s.to_dict() for s in self.services],
            "satisfaction_rating": self.satisfaction_rating,
            "satisfaction_comment": self.satisfaction_comment,
            "routing_history": list(self.routing_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VisitDossier":
        return cls(
            admission_id=data["admission_id"],
            patient_id=data["patient_id"],
            facility_id=data["facility_id"],
            department_id=data["department_id"],
            priority=int(data.get("priority", 3)),
            status=AdmissionStatus(data.get("status", "registered")),
            assigned_staff_id=data.get("assigned_staff_id"),
            bed_occupied=bool(data.get("bed_occupied", False)),
            registered_turn=int(data.get("registered_turn", 0)),
            admitted_turn=data.get("admitted_turn"),
            discharged_turn=data.get("discharged_turn"),
            followup_turn=data.get("followup_turn"),
            services=[LoggedServiceItem.from_dict(s) for s in data.get("services", [])],
            satisfaction_rating=data.get("satisfaction_rating"),
            satisfaction_comment=data.get("satisfaction_comment", ""),
            routing_history=list(data.get("routing_history", [])),
        )


class AdmissionSystem:
    """Manages registrations, appointments, waiting queues, billing, and discharges."""

    def __init__(self) -> None:
        self.patients: Dict[str, PatientProfile] = {}
        self.appointments: Dict[str, Appointment] = {}
        self.dossiers: Dict[str, VisitDossier] = {}
        self.queues: Dict[str, List[str]] = {}  # department_id -> ordered list of admission_ids
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def register_patient(self, patient: PatientProfile) -> PatientProfile:
        self.patients[patient.patient_id] = patient
        return patient

    def book_appointment(
        self,
        patient_id: str,
        facility_id: str,
        department_id: str,
        scheduled_turn: int,
        assigned_staff_id: Optional[str] = None,
    ) -> Appointment:
        if patient_id not in self.patients:
            raise KeyError(f"Unknown patient_id: {patient_id}")
        appt = Appointment(
            appointment_id=self._next_id("APT"),
            patient_id=patient_id,
            facility_id=facility_id,
            department_id=department_id,
            scheduled_turn=scheduled_turn,
            assigned_staff_id=assigned_staff_id,
        )
        self.appointments[appt.appointment_id] = appt
        return appt

    def register_visit(
        self,
        patient_id: str,
        facility_id: str,
        department: HospitalDepartment,
        priority: int = 3,
        turn: int = 0,
        assigned_staff_id: Optional[str] = None,
    ) -> VisitDossier:
        if patient_id not in self.patients:
            raise KeyError(f"Unknown patient_id: {patient_id}")
        dept_queue = self.queues.setdefault(department.department_id, [])
        if len(dept_queue) >= department.queue_capacity:
            raise CapacityExceededError(
                f"Queue capacity ({department.queue_capacity}) reached for {department.department_id}."
            )
        dossier = VisitDossier(
            admission_id=self._next_id("ADM"),
            patient_id=patient_id,
            facility_id=facility_id,
            department_id=department.department_id,
            priority=max(1, min(5, priority)),
            status=AdmissionStatus.WAITING,
            assigned_staff_id=assigned_staff_id,
            registered_turn=turn,
        )
        self.dossiers[dossier.admission_id] = dossier
        self.patients[patient_id].visit_history_ids.append(dossier.admission_id)
        dept_queue.append(dossier.admission_id)
        self._sort_queue(department.department_id)
        return dossier

    def _sort_queue(self, department_id: str) -> None:
        """Order waiting queue by urgency priority (ascending) then registration turn."""
        q = self.queues.get(department_id, [])
        q.sort(
            key=lambda aid: (
                self.dossiers[aid].priority,
                self.dossiers[aid].registered_turn,
                aid,
            )
        )

    def get_queue_position(self, admission_id: str) -> int:
        dossier = self.dossiers[admission_id]
        q = self.queues.get(dossier.department_id, [])
        if admission_id not in q:
            return -1
        return q.index(admission_id) + 1

    def pop_next_from_queue(
        self,
        department_id: str,
        assigned_staff_id: Optional[str] = None,
    ) -> Optional[VisitDossier]:
        q = self.queues.get(department_id, [])
        if not q:
            return None
        aid = q.pop(0)
        dossier = self.dossiers[aid]
        dossier.status = AdmissionStatus.IN_SERVICE
        if assigned_staff_id:
            dossier.assigned_staff_id = assigned_staff_id
        return dossier

    def route_to_department(
        self,
        admission_id: str,
        target_department: HospitalDepartment,
        assigned_staff_id: Optional[str] = None,
    ) -> VisitDossier:
        dossier = self.dossiers[admission_id]
        old_q = self.queues.get(dossier.department_id, [])
        if admission_id in old_q:
            old_q.remove(admission_id)
        target_q = self.queues.setdefault(target_department.department_id, [])
        if len(target_q) >= target_department.queue_capacity:
            raise CapacityExceededError(
                f"Target department queue {target_department.department_id} is full."
            )
        dossier.department_id = target_department.department_id
        dossier.routing_history.append(target_department.department_id)
        dossier.status = AdmissionStatus.WAITING
        if assigned_staff_id:
            dossier.assigned_staff_id = assigned_staff_id
        target_q.append(admission_id)
        self._sort_queue(target_department.department_id)
        return dossier

    def log_service(
        self,
        admission_id: str,
        service_code: str,
        description: str,
        cost: Decimal,
        turn: int = 0,
    ) -> LoggedServiceItem:
        """Log an administrative service item and apply insurance coverage."""
        dossier = self.dossiers[admission_id]
        patient = self.patients[dossier.patient_id]
        amt = money(cost)
        if patient.insurance is not None:
            covered, share = patient.insurance.calculate_coverage(amt)
        else:
            covered, share = Decimal("0.00"), amt
        item = LoggedServiceItem(
            service_code=service_code,
            description=description,
            cost=amt,
            insurance_covered=covered,
            patient_share=share,
            turn=turn,
        )
        dossier.services.append(item)
        return item

    def admit_inpatient(
        self,
        admission_id: str,
        department: HospitalDepartment,
        turn: int = 0,
    ) -> VisitDossier:
        dossier = self.dossiers[admission_id]
        if dossier.bed_occupied:
            return dossier
        department.occupy_bed()
        old_q = self.queues.get(dossier.department_id, [])
        if admission_id in old_q:
            old_q.remove(admission_id)
        dossier.department_id = department.department_id
        dossier.bed_occupied = True
        dossier.status = AdmissionStatus.ADMITTED_INPATIENT
        dossier.admitted_turn = turn
        return dossier

    def discharge(
        self,
        admission_id: str,
        department: HospitalDepartment,
        turn: int = 0,
        followup_turn: Optional[int] = None,
    ) -> Dict[str, Any]:
        dossier = self.dossiers[admission_id]
        if dossier.status == AdmissionStatus.DISCHARGED:
            raise InvalidTransitionError(f"Admission {admission_id} is already discharged.")
        if dossier.bed_occupied:
            department.release_bed()
            dossier.bed_occupied = False
        q = self.queues.get(dossier.department_id, [])
        if admission_id in q:
            q.remove(admission_id)
        dossier.status = AdmissionStatus.DISCHARGED
        dossier.discharged_turn = turn
        if followup_turn is not None:
            dossier.followup_turn = followup_turn
        return {
            "admission_id": admission_id,
            "patient_id": dossier.patient_id,
            "total_cost": money_to_str(dossier.total_cost),
            "insurance_covered": money_to_str(dossier.total_insurance_covered),
            "patient_share": money_to_str(dossier.total_patient_share),
            "followup_turn": dossier.followup_turn,
        }

    def submit_satisfaction_survey(
        self,
        admission_id: str,
        rating: int,
        comment: str = "",
    ) -> VisitDossier:
        if not 1 <= rating <= 5:
            raise ValueError("Satisfaction rating must be between 1 and 5.")
        dossier = self.dossiers[admission_id]
        dossier.satisfaction_rating = rating
        dossier.satisfaction_comment = comment
        return dossier

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "patients": {k: v.to_dict() for k, v in self.patients.items()},
            "appointments": {k: v.to_dict() for k, v in self.appointments.items()},
            "dossiers": {k: v.to_dict() for k, v in self.dossiers.items()},
            "queues": {k: list(v) for k, v in self.queues.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AdmissionSystem":
        sys = cls()
        sys._seq = int(data.get("seq", 0))
        sys.patients = {k: PatientProfile.from_dict(v) for k, v in data.get("patients", {}).items()}
        sys.appointments = {
            k: Appointment.from_dict(v) for k, v in data.get("appointments", {}).items()
        }
        sys.dossiers = {k: VisitDossier.from_dict(v) for k, v in data.get("dossiers", {}).items()}
        sys.queues = {k: list(v) for k, v in data.get("queues", {}).items()}
        return sys
