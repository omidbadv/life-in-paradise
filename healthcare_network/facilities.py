"""Section B: Healthcare Facility Types (all 19 types with independent state)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .core import InsufficientBudgetError, SCHEMA_VERSION, money, money_to_str


class FacilityType(str, Enum):
    GENERAL_HOSPITAL = "general_hospital"
    SPECIALTY_HOSPITAL = "specialty_hospital"
    PRIVATE_HOSPITAL = "private_hospital"
    PUBLIC_HOSPITAL = "public_hospital"
    TEACHING_HOSPITAL = "teaching_hospital"
    CHILDRENS_HOSPITAL = "childrens_hospital"
    ELDER_CARE_CENTER = "elder_care_center"
    GENERAL_CLINIC = "general_clinic"
    SPECIALTY_CLINIC = "specialty_clinic"
    CLINIC_24_HOUR = "clinic_24_hour"
    REHABILITATION_CENTER = "rehabilitation_center"
    PHYSIOTHERAPY_CENTER = "physiotherapy_center"
    MENTAL_HEALTH_CENTER = "mental_health_center"
    DENTAL_CLINIC = "dental_clinic"
    PHARMACY = "pharmacy"
    LABORATORY = "laboratory"
    IMAGING_CENTER = "imaging_center"
    SPORTS_MEDICINE_CENTER = "sports_medicine_center"
    FAMILY_CARE_CENTER = "family_care_center"


DEFAULT_FACILITY_SERVICES: Dict[FacilityType, List[str]] = {
    FacilityType.GENERAL_HOSPITAL: [
        "admin_registration", "outpatient_visit", "inpatient_bed", "emergency_triage_admin",
        "lab_order_admin", "imaging_slot", "pharmacy_dispense_admin", "billing_insurance",
    ],
    FacilityType.SPECIALTY_HOSPITAL: [
        "admin_registration", "specialty_visit", "inpatient_bed", "surgery_schedule_admin",
        "lab_order_admin", "imaging_slot", "billing_insurance",
    ],
    FacilityType.PRIVATE_HOSPITAL: [
        "admin_registration", "outpatient_visit", "inpatient_bed", "vip_room_admin",
        "surgery_schedule_admin", "billing_insurance",
    ],
    FacilityType.PUBLIC_HOSPITAL: [
        "admin_registration", "outpatient_visit", "inpatient_bed", "emergency_triage_admin",
        "public_subsidy_billing", "billing_insurance",
    ],
    FacilityType.TEACHING_HOSPITAL: [
        "admin_registration", "outpatient_visit", "inpatient_bed", "emergency_triage_admin",
        "training_rotation_admin", "billing_insurance",
    ],
    FacilityType.CHILDRENS_HOSPITAL: [
        "admin_registration", "pediatrics_visit", "inpatient_bed", "family_waiting_admin",
        "billing_insurance",
    ],
    FacilityType.ELDER_CARE_CENTER: [
        "admin_registration", "long_term_bed_admin", "mobility_support_admin", "billing_insurance",
    ],
    FacilityType.GENERAL_CLINIC: ["admin_registration", "outpatient_visit", "billing_insurance"],
    FacilityType.SPECIALTY_CLINIC: ["admin_registration", "specialty_visit", "billing_insurance"],
    FacilityType.CLINIC_24_HOUR: ["admin_registration", "outpatient_visit", "after_hours_intake"],
    FacilityType.REHABILITATION_CENTER: ["admin_registration", "rehab_session_slot", "billing_insurance"],
    FacilityType.PHYSIOTHERAPY_CENTER: ["admin_registration", "physio_session_slot", "billing_insurance"],
    FacilityType.MENTAL_HEALTH_CENTER: ["admin_registration", "counseling_session_slot", "billing_insurance"],
    FacilityType.DENTAL_CLINIC: ["admin_registration", "dental_chair_slot", "billing_insurance"],
    FacilityType.PHARMACY: ["prescription_intake_admin", "pharmacy_dispense_admin", "billing_insurance"],
    FacilityType.LABORATORY: ["sample_checkin_admin", "lab_order_admin", "report_release_admin"],
    FacilityType.IMAGING_CENTER: ["imaging_slot", "report_release_admin", "billing_insurance"],
    FacilityType.SPORTS_MEDICINE_CENTER: ["admin_registration", "sports_assessment_slot", "physio_session_slot"],
    FacilityType.FAMILY_CARE_CENTER: ["admin_registration", "family_visit_slot", "community_followup_admin"],
}

DEFAULT_OPERATING_HOURS: Dict[FacilityType, str] = {
    FacilityType.GENERAL_HOSPITAL: "24/7",
    FacilityType.SPECIALTY_HOSPITAL: "24/7",
    FacilityType.PRIVATE_HOSPITAL: "24/7",
    FacilityType.PUBLIC_HOSPITAL: "24/7",
    FacilityType.TEACHING_HOSPITAL: "24/7",
    FacilityType.CHILDRENS_HOSPITAL: "24/7",
    FacilityType.ELDER_CARE_CENTER: "24/7",
    FacilityType.CLINIC_24_HOUR: "24/7",
}


@dataclass
class HealthcareFacility:
    """Independent record for any of the 19 healthcare facility types."""

    facility_id: str
    name: str
    facility_type: FacilityType
    city: str
    district: str
    capacity: int
    budget: Decimal
    operating_hours: str = "08:00-20:00"
    service_types: List[str] = field(default_factory=list)
    staff_ids: List[str] = field(default_factory=list)
    equipment_ids: List[str] = field(default_factory=list)
    department_ids: List[str] = field(default_factory=list)
    quality_score: float = 80.0
    is_public: bool = False
    is_active: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.facility_type, str):
            self.facility_type = FacilityType(self.facility_type)
        self.budget = money(self.budget)
        if not self.service_types:
            self.service_types = list(DEFAULT_FACILITY_SERVICES[self.facility_type])
        if self.operating_hours == "08:00-20:00" and self.facility_type in DEFAULT_OPERATING_HOURS:
            self.operating_hours = DEFAULT_OPERATING_HOURS[self.facility_type]
        if self.facility_type == FacilityType.PUBLIC_HOSPITAL:
            self.is_public = True

    def add_funds(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Funds to add must be non-negative.")
        self.budget = money(self.budget + amt)
        return self.budget

    def deduct_funds(self, amount: Decimal, allow_deficit: bool = False) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Funds to deduct must be non-negative.")
        if not allow_deficit and self.budget < amt:
            raise InsufficientBudgetError(
                f"Facility {self.facility_id} budget {self.budget} is below required {amt}."
            )
        self.budget = money(self.budget - amt)
        return self.budget

    def attach_staff(self, staff_id: str) -> None:
        if staff_id not in self.staff_ids:
            self.staff_ids.append(staff_id)

    def detach_staff(self, staff_id: str) -> None:
        if staff_id in self.staff_ids:
            self.staff_ids.remove(staff_id)

    def attach_equipment(self, equipment_id: str) -> None:
        if equipment_id not in self.equipment_ids:
            self.equipment_ids.append(equipment_id)

    def attach_department(self, department_id: str) -> None:
        if department_id not in self.department_ids:
            self.department_ids.append(department_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "facility_id": self.facility_id,
            "name": self.name,
            "facility_type": self.facility_type.value,
            "city": self.city,
            "district": self.district,
            "capacity": self.capacity,
            "budget": money_to_str(self.budget),
            "operating_hours": self.operating_hours,
            "service_types": list(self.service_types),
            "staff_ids": list(self.staff_ids),
            "equipment_ids": list(self.equipment_ids),
            "department_ids": list(self.department_ids),
            "quality_score": self.quality_score,
            "is_public": self.is_public,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HealthcareFacility":
        return cls(
            facility_id=data["facility_id"],
            name=data["name"],
            facility_type=FacilityType(data["facility_type"]),
            city=data["city"],
            district=data["district"],
            capacity=int(data["capacity"]),
            budget=money(data["budget"]),
            operating_hours=data.get("operating_hours", "08:00-20:00"),
            service_types=list(data.get("service_types", [])),
            staff_ids=list(data.get("staff_ids", [])),
            equipment_ids=list(data.get("equipment_ids", [])),
            department_ids=list(data.get("department_ids", [])),
            quality_score=float(data.get("quality_score", 80.0)),
            is_public=bool(data.get("is_public", False)),
            is_active=bool(data.get("is_active", True)),
        )
