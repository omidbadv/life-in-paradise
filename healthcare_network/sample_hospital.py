"""Section I: Interconnected Sample Hospital & Live Simulation World."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .admissions import AdmissionSystem, InsurancePolicy, PatientProfile
from .careers import CareerManager
from .core import SCHEMA_VERSION, apply_delta, compute_delta, money
from .departments import DepartmentType, HospitalDepartment, build_standard_hospital_departments
from .facilities import FacilityType, HealthcareFacility
from .i18n import (
    ScreenReaderAnnouncement,
    announce_admission_status,
    announce_alert,
    announce_department_location,
    announce_service_cost,
    announce_turn_queue,
)
from .infrastructure import MinistryOfHealth, QualityStandard
from .operations import OperationsManager
from .resources import EquipmentItem, ResourceCategory, ResourceManager, Supplier, SupplyContract
from .staff import HealthcareStaffMember, ShiftType, StaffRole


@dataclass
class HealthcareWorld:
    """Unified simulation state tying together Sections A through H."""

    turn: int = 1
    locale: str = "en"
    ministry: MinistryOfHealth = field(default_factory=MinistryOfHealth)
    departments: Dict[str, HospitalDepartment] = field(default_factory=dict)
    staff: Dict[str, HealthcareStaffMember] = field(default_factory=dict)
    admissions: AdmissionSystem = field(default_factory=AdmissionSystem)
    resources: ResourceManager = field(default_factory=ResourceManager)
    operations: OperationsManager = field(default_factory=OperationsManager)
    careers: CareerManager = field(default_factory=CareerManager)
    announcements: List[ScreenReaderAnnouncement] = field(default_factory=list)

    def emit(self, announcement: ScreenReaderAnnouncement) -> ScreenReaderAnnouncement:
        self.announcements.append(announcement)
        return announcement

    def step_turn(self, primary_facility_id: str = "FAC_MAIN") -> List[ScreenReaderAnnouncement]:
        """Advance the simulation by one turn, triggering interconnected updates."""
        self.turn += 1
        emitted: List[ScreenReaderAnnouncement] = []
        facility = self.ministry.facilities.get(primary_facility_id)

        # Recover rest for off-shift / on-leave staff and log gentle work for active staff
        for member in self.staff.values():
            if member.on_leave:
                member.advance_leave_day()
            elif member.shift == ShiftType.OFF:
                member.rest(4.0)
            else:
                member.record_work(1.0, tasks=0)

        # Check low-stock alerts and emit assertive aria-live announcements
        alerts = self.resources.get_shortage_alerts(primary_facility_id if facility else None)
        for alert in alerts:
            emitted.append(
                self.emit(
                    announce_alert(
                        turn=self.turn,
                        key="shortage_alert",
                        locale=self.locale,
                        category="shortage",
                        item_name=alert["item_name"],
                        quantity=alert["quantity"],
                        reorder_level=alert["reorder_level"],
                    )
                )
            )
        return emitted

    def process_next_reception_visit(
        self,
        facility_id: str = "FAC_MAIN",
        department_type: DepartmentType = DepartmentType.RECEPTION,
        service_code: str = "ADMIN_CHECKIN_VISIT",
        service_description: str = "Standard administrative intake & visit slot",
        service_cost: Decimal = Decimal("120.00"),
    ) -> Optional[Dict[str, Any]]:
        """Process the next waiting patient end-to-end across queue, staff, resources, and billing."""
        dept_id = f"{facility_id}_{department_type.value}"
        dept = self.departments.get(dept_id)
        if dept is None:
            return None
        available_staff = next(
            (
                s for s in self.staff.values()
                if s.facility_id == facility_id and s.is_available_for_service
            ),
            None,
        )
        staff_id = available_staff.staff_id if available_staff else None
        dossier = self.admissions.pop_next_from_queue(dept_id, assigned_staff_id=staff_id)
        if dossier is None:
            return None

        if available_staff is not None:
            available_staff.record_work(0.5, tasks=1)

        # Consume 1 unit of a facility consumable if available
        consumable_used = None
        for item in self.resources.items.values():
            if (
                item.facility_id == facility_id
                and item.category == ResourceCategory.CONSUMABLE
                and item.quantity > 0
            ):
                self.resources.consume_item(item.item_id, 1)
                consumable_used = item.item_id
                break

        logged = self.admissions.log_service(
            admission_id=dossier.admission_id,
            service_code=service_code,
            description=service_description,
            cost=money(service_cost),
            turn=self.turn,
        )
        facility = self.ministry.facilities[facility_id]
        # Credit patient share + insured reimbursement into facility budget
        facility.add_funds(logged.cost)

        loc_ann = self.emit(
            announce_department_location(
                turn=self.turn,
                facility_name=facility.name,
                department_type=department_type.value,
                floor=dept.floor,
                wing=dept.wing,
                locale=self.locale,
            )
        )
        adm_ann = self.emit(
            announce_admission_status(
                turn=self.turn,
                admission_id=dossier.admission_id,
                patient_id=dossier.patient_id,
                status=dossier.status.value,
                locale=self.locale,
            )
        )
        cost_ann = self.emit(
            announce_service_cost(
                turn=self.turn,
                total_cost=logged.cost,
                insurance_covered=logged.insurance_covered,
                patient_share=logged.patient_share,
                locale=self.locale,
            )
        )
        return {
            "admission_id": dossier.admission_id,
            "patient_id": dossier.patient_id,
            "assigned_staff_id": staff_id,
            "consumable_used": consumable_used,
            "service": logged.to_dict(),
            "announcements": [loc_ann.to_dict(), adm_ann.to_dict(), cost_ann.to_dict()],
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "turn": self.turn,
            "locale": self.locale,
            "ministry": self.ministry.to_dict(),
            "departments": {k: v.to_dict() for k, v in self.departments.items()},
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
            "admissions": self.admissions.to_dict(),
            "resources": self.resources.to_dict(),
            "operations": self.operations.to_dict(),
            "careers": self.careers.to_dict(),
            "announcements": [a.to_dict() for a in self.announcements],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HealthcareWorld":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {data.get('schema_version')} (expected {SCHEMA_VERSION})"
            )
        return cls(
            turn=int(data.get("turn", 1)),
            locale=data.get("locale", "en"),
            ministry=MinistryOfHealth.from_dict(data["ministry"]),
            departments={
                k: HospitalDepartment.from_dict(v) for k, v in data.get("departments", {}).items()
            },
            staff={
                k: HealthcareStaffMember.from_dict(v) for k, v in data.get("staff", {}).items()
            },
            admissions=AdmissionSystem.from_dict(data["admissions"]),
            resources=ResourceManager.from_dict(data["resources"]),
            operations=OperationsManager.from_dict(data["operations"]),
            careers=CareerManager.from_dict(data["careers"]),
            announcements=[
                ScreenReaderAnnouncement.from_dict(a) for a in data.get("announcements", [])
            ],
        )

    def diff_from(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def load_from_delta(cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]) -> "HealthcareWorld":
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)


def build_sample_hospital(locale: str = "en") -> HealthcareWorld:
    """Build a complete, interconnected sample hospital world."""
    world = HealthcareWorld(turn=1, locale=locale)

    # Section A: National Health Infrastructure
    world.ministry = MinistryOfHealth(national_budget=Decimal("2500000.00"))
    world.ministry.add_quality_standard(
        QualityStandard(
            standard_id="STD_CORE",
            title="National Hospital Administrative Quality Standard",
            min_score=70.0,
            max_wait_minutes=40,
            min_staff_per_bed=0.10,
        )
    )
    province = world.ministry.add_province("Central Province", budget_grant=Decimal("500000.00"))
    province.register_city("Paradise City", population=120000, urban_org_name="Paradise Urban Health Org")

    # Section B: Facilities (main general hospital + partner referral clinic)
    main_hospital = HealthcareFacility(
        facility_id="FAC_MAIN",
        name="Paradise Central Hospital",
        facility_type=FacilityType.GENERAL_HOSPITAL,
        city="Paradise City",
        district="Central",
        capacity=68,
        budget=Decimal("250000.00"),
    )
    partner_clinic = HealthcareFacility(
        facility_id="FAC_CLINIC",
        name="Paradise Specialty Clinic",
        facility_type=FacilityType.SPECIALTY_CLINIC,
        city="Paradise City",
        district="North",
        capacity=12,
        budget=Decimal("80000.00"),
    )
    world.ministry.register_facility(main_hospital, "Central Province")
    world.ministry.register_facility(partner_clinic, "Central Province")

    # Section C: All 18 departments in the main hospital
    main_depts = build_standard_hospital_departments(main_hospital.facility_id)
    for dept in main_depts.values():
        world.departments[dept.department_id] = dept
        main_hospital.attach_department(dept.department_id)

    # Section E: Representative staff across core departments (sighted by default: is_blind=False)
    staff_specs = [
        ("STF_01", "Dr. Sara Rahimi", StaffRole.GENERAL_PRACTITIONER, DepartmentType.INTERNAL_MEDICINE, Decimal("6500.00"), ShiftType.MORNING),
        ("STF_02", "Dr. Reza Karimi", StaffRole.SPECIALIST, DepartmentType.EMERGENCY_DEPARTMENT, Decimal("8200.00"), ShiftType.MORNING),
        ("STF_03", "Neda Hosseini", StaffRole.NURSE, DepartmentType.INPATIENT_WARD, Decimal("3800.00"), ShiftType.MORNING),
        ("STF_04", "Amir Mohammadi", StaffRole.RECEPTIONIST, DepartmentType.RECEPTION, Decimal("2200.00"), ShiftType.MORNING),
        ("STF_05", "Mina Jalali", StaffRole.PHARMACIST, DepartmentType.PHARMACY, Decimal("4900.00"), ShiftType.MORNING),
        ("STF_06", "Omid Tavakoli", StaffRole.LAB_STAFF, DepartmentType.LABORATORY, Decimal("3400.00"), ShiftType.MORNING),
        ("STF_07", "Laleh Moradi", StaffRole.IMAGING_STAFF, DepartmentType.IMAGING, Decimal("3600.00"), ShiftType.EVENING),
        ("STF_08", "Babak Naderi", StaffRole.RECORDS_CLERK, DepartmentType.MEDICAL_RECORDS, Decimal("2400.00"), ShiftType.MORNING),
        ("STF_09", "Parisa Azizi", StaffRole.HOSPITAL_MANAGER, DepartmentType.FINANCE, Decimal("7500.00"), ShiftType.MORNING),
        ("STF_10", "Kaveh Sharifi", StaffRole.SERVICE_CUSTODIAL_STAFF, DepartmentType.GENERAL_SERVICES, Decimal("1900.00"), ShiftType.MORNING),
    ]
    for sid, name, role, dtype, salary, shift in staff_specs:
        dept_id = f"{main_hospital.facility_id}_{dtype.value}"
        member = HealthcareStaffMember(
            staff_id=sid,
            full_name=name,
            role=role,
            facility_id=main_hospital.facility_id,
            department_id=dept_id,
            monthly_salary=salary,
            shift=shift,
            skill_level=72.0,
            experience_years=5,
        )
        world.staff[sid] = member
        main_hospital.attach_staff(sid)
        world.departments[dept_id].assign_staff(sid)

    # Section F: Supplier, Contract, Consumable & Durable Equipment
    supplier = Supplier(supplier_id="SUP_01", name="Paradise Logistics Supply", categories=["consumable", "durable"], lead_time_days=2)
    world.resources.add_supplier(supplier)
    world.resources.add_contract(
        SupplyContract(
            contract_id="CNT_01",
            facility_id=main_hospital.facility_id,
            supplier_id=supplier.supplier_id,
            item_code="KIT_ADMIN_INTAKE",
            unit_price=Decimal("10.00"),
            agreed_max_quantity=500,
            discount_rate=Decimal("0.10"),
        )
    )
    intake_kits = EquipmentItem(
        item_id="EQ_01",
        facility_id=main_hospital.facility_id,
        department_id=f"{main_hospital.facility_id}_{DepartmentType.EQUIPMENT_WAREHOUSE.value}",
        item_code="KIT_ADMIN_INTAKE",
        name="Intake Documentation & Hygiene Pack",
        category=ResourceCategory.CONSUMABLE,
        quantity=12,
        reorder_level=10,
        unit_cost=Decimal("10.00"),
        utilization_capacity=200,
    )
    imaging_unit = EquipmentItem(
        item_id="EQ_02",
        facility_id=main_hospital.facility_id,
        department_id=f"{main_hospital.facility_id}_{DepartmentType.IMAGING.value}",
        item_code="UNIT_IMAGING_SLOT_01",
        name="Imaging Scheduling Workstation",
        category=ResourceCategory.DURABLE,
        quantity=2,
        reorder_level=1,
        unit_cost=Decimal("15000.00"),
        utilization_capacity=50,
    )
    world.resources.add_item(intake_kits, main_hospital)
    world.resources.add_item(imaging_unit, main_hospital)

    # Section D: Sample patients, insurance, appointments, and waiting queue
    p1 = PatientProfile(
        patient_id="PAT_001",
        full_name="Ali Rezai",
        age_group="adult",
        insurance=InsurancePolicy(policy_id="INS_01", provider_name="Paradise Basic Health", coverage_rate=Decimal("0.75"), annual_cap=Decimal("5000.00")),
    )
    p2 = PatientProfile(
        patient_id="PAT_002",
        full_name="Maryam Farhadi",
        age_group="senior",
        insurance=InsurancePolicy(policy_id="INS_02", provider_name="Paradise Senior Plan", coverage_rate=Decimal("0.80"), annual_cap=Decimal("8000.00")),
    )
    p3 = PatientProfile(
        patient_id="PAT_003",
        full_name="Sina Ahmadi",
        age_group="child",
        insurance=InsurancePolicy(policy_id="INS_03", provider_name="Paradise Family Plan", coverage_rate=Decimal("0.70"), annual_cap=Decimal("6000.00")),
    )
    for p in (p1, p2, p3):
        world.admissions.register_patient(p)

    reception_dept = world.departments[f"{main_hospital.facility_id}_{DepartmentType.RECEPTION.value}"]
    inpatient_dept = world.departments[f"{main_hospital.facility_id}_{DepartmentType.INPATIENT_WARD.value}"]

    d1 = world.admissions.register_visit(p1.patient_id, main_hospital.facility_id, reception_dept, priority=2, turn=1)
    world.admissions.register_visit(p2.patient_id, main_hospital.facility_id, reception_dept, priority=1, turn=1)
    world.admissions.register_visit(p3.patient_id, main_hospital.facility_id, reception_dept, priority=3, turn=1)

    world.admissions.book_appointment(p1.patient_id, main_hospital.facility_id, inpatient_dept.department_id, scheduled_turn=3, assigned_staff_id="STF_01")

    # Emit initial NVDA-ready queue announcement
    pos = world.admissions.get_queue_position(d1.admission_id)
    waiting = len(world.admissions.queues.get(reception_dept.department_id, []))
    world.emit(
        announce_turn_queue(
            turn=world.turn,
            position=pos,
            department_type=DepartmentType.RECEPTION.value,
            waiting_count=waiting,
            locale=world.locale,
        )
    )
    return world
