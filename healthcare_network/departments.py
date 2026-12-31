"""Section C: Hospital Structure and Departments (all 18 departments).

Strictly administrative, scheduling, bed-capacity, and service-simulation level.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from .core import CapacityExceededError, SCHEMA_VERSION


class DepartmentType(str, Enum):
    RECEPTION = "reception"
    INFORMATION_DESK = "information_desk"
    WAITING_AREA = "waiting_area"
    INPATIENT_WARD = "inpatient_ward"
    ICU = "icu"  # Management / capacity level only
    PEDIATRICS = "pediatrics"
    INTERNAL_MEDICINE = "internal_medicine"
    SURGERY = "surgery"  # Service-simulation level only
    EMERGENCY_DEPARTMENT = "emergency_department"
    LABORATORY = "laboratory"
    IMAGING = "imaging"
    PHARMACY = "pharmacy"
    MEDICAL_RECORDS = "medical_records"
    FINANCE = "finance"
    INSURANCE_MANAGEMENT = "insurance_management"
    STAFF_LOUNGE = "staff_lounge"
    EQUIPMENT_WAREHOUSE = "equipment_warehouse"
    GENERAL_SERVICES = "general_services"


BED_BEARING_DEPARTMENTS = {
    DepartmentType.INPATIENT_WARD,
    DepartmentType.ICU,
    DepartmentType.PEDIATRICS,
    DepartmentType.INTERNAL_MEDICINE,
    DepartmentType.SURGERY,
    DepartmentType.EMERGENCY_DEPARTMENT,
}


@dataclass
class HospitalDepartment:
    """Represents a single department inside a healthcare facility."""

    department_id: str
    facility_id: str
    department_type: DepartmentType
    name: str
    floor: int = 1
    wing: str = "A"
    bed_capacity: int = 0
    occupied_beds: int = 0
    surge_extra_beds: int = 0
    queue_capacity: int = 30
    active_staff_ids: List[str] = field(default_factory=list)
    equipment_ids: List[str] = field(default_factory=list)
    notes: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.department_type, str):
            self.department_type = DepartmentType(self.department_type)
        if self.occupied_beds > self.effective_bed_capacity:
            raise CapacityExceededError(
                f"Occupied beds ({self.occupied_beds}) exceed capacity ({self.effective_bed_capacity})."
            )

    @property
    def effective_bed_capacity(self) -> int:
        return self.bed_capacity + self.surge_extra_beds

    @property
    def available_beds(self) -> int:
        return max(0, self.effective_bed_capacity - self.occupied_beds)

    def occupy_bed(self) -> int:
        if self.available_beds <= 0:
            raise CapacityExceededError(
                f"No available beds in department {self.department_id} "
                f"({self.occupied_beds}/{self.effective_bed_capacity})."
            )
        self.occupied_beds += 1
        return self.available_beds

    def release_bed(self) -> int:
        if self.occupied_beds <= 0:
            return 0
        self.occupied_beds -= 1
        return self.available_beds

    def activate_surge_beds(self, extra_beds: int) -> int:
        if extra_beds < 0:
            raise ValueError("extra_beds must be non-negative.")
        self.surge_extra_beds += extra_beds
        return self.effective_bed_capacity

    def reset_surge_beds(self) -> int:
        if self.occupied_beds > self.bed_capacity:
            # Keep only the minimum surge beds needed for currently admitted patients
            self.surge_extra_beds = self.occupied_beds - self.bed_capacity
        else:
            self.surge_extra_beds = 0
        return self.effective_bed_capacity

    def assign_staff(self, staff_id: str) -> None:
        if staff_id not in self.active_staff_ids:
            self.active_staff_ids.append(staff_id)

    def remove_staff(self, staff_id: str) -> None:
        if staff_id in self.active_staff_ids:
            self.active_staff_ids.remove(staff_id)

    def occupancy_rate(self) -> float:
        cap = self.effective_bed_capacity
        if cap == 0:
            return 0.0
        return round((self.occupied_beds / cap) * 100.0, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "department_id": self.department_id,
            "facility_id": self.facility_id,
            "department_type": self.department_type.value,
            "name": self.name,
            "floor": self.floor,
            "wing": self.wing,
            "bed_capacity": self.bed_capacity,
            "occupied_beds": self.occupied_beds,
            "surge_extra_beds": self.surge_extra_beds,
            "queue_capacity": self.queue_capacity,
            "active_staff_ids": list(self.active_staff_ids),
            "equipment_ids": list(self.equipment_ids),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HospitalDepartment":
        return cls(
            department_id=data["department_id"],
            facility_id=data["facility_id"],
            department_type=DepartmentType(data["department_type"]),
            name=data["name"],
            floor=int(data.get("floor", 1)),
            wing=data.get("wing", "A"),
            bed_capacity=int(data.get("bed_capacity", 0)),
            occupied_beds=int(data.get("occupied_beds", 0)),
            surge_extra_beds=int(data.get("surge_extra_beds", 0)),
            queue_capacity=int(data.get("queue_capacity", 30)),
            active_staff_ids=list(data.get("active_staff_ids", [])),
            equipment_ids=list(data.get("equipment_ids", [])),
            notes=data.get("notes", ""),
        )


def build_standard_hospital_departments(facility_id: str) -> Dict[str, HospitalDepartment]:
    """Create all 18 standard hospital departments for a facility."""
    specs = [
        (DepartmentType.RECEPTION, "Reception", 1, "A", 0, 40, ""),
        (DepartmentType.INFORMATION_DESK, "Information Desk", 1, "A", 0, 20, ""),
        (DepartmentType.WAITING_AREA, "Waiting Area", 1, "A", 0, 60, ""),
        (DepartmentType.EMERGENCY_DEPARTMENT, "Emergency Department", 1, "B", 12, 35, "Admin/triage slot level only"),
        (DepartmentType.PHARMACY, "Pharmacy", 1, "C", 0, 30, "Dispensing logistics only"),
        (DepartmentType.LABORATORY, "Laboratory", 1, "C", 0, 25, "Order scheduling only"),
        (DepartmentType.IMAGING, "Imaging", 1, "D", 0, 20, "Slot scheduling only"),
        (DepartmentType.GENERAL_SERVICES, "General Services", 0, "A", 0, 10, ""),
        (DepartmentType.EQUIPMENT_WAREHOUSE, "Equipment Warehouse", 0, "B", 0, 10, ""),
        (DepartmentType.INPATIENT_WARD, "Inpatient Ward", 2, "A", 20, 15, ""),
        (DepartmentType.PEDIATRICS, "Pediatrics", 2, "B", 10, 20, ""),
        (DepartmentType.INTERNAL_MEDICINE, "Internal Medicine", 2, "C", 14, 25, ""),
        (DepartmentType.ICU, "ICU (Management)", 3, "A", 6, 10, "Management/non-educational level only"),
        (DepartmentType.SURGERY, "Surgery (Service Sim)", 3, "B", 6, 10, "Service-simulation level only"),
        (DepartmentType.MEDICAL_RECORDS, "Medical Records", 3, "C", 0, 15, ""),
        (DepartmentType.FINANCE, "Finance", 4, "A", 0, 15, ""),
        (DepartmentType.INSURANCE_MANAGEMENT, "Insurance Management", 4, "A", 0, 15, ""),
        (DepartmentType.STAFF_LOUNGE, "Staff Lounge", 4, "B", 0, 20, ""),
    ]
    departments: Dict[str, HospitalDepartment] = {}
    for dtype, name, floor, wing, beds, qcap, notes in specs:
        dept_id = f"{facility_id}_{dtype.value}"
        departments[dept_id] = HospitalDepartment(
            department_id=dept_id,
            facility_id=facility_id,
            department_type=dtype,
            name=name,
            floor=floor,
            wing=wing,
            bed_capacity=beds,
            queue_capacity=qcap,
            notes=notes,
        )
    return departments
