"""Comprehensive unit tests for Package 03: healthcare_network (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
import unittest

from healthcare_network import (
    AdmissionStatus,
    CapacityExceededError,
    CareerManager,
    CharacterAccessibilityProfile,
    DEFAULT_IS_BLIND,
    DepartmentType,
    EquipmentItem,
    EquipmentStatus,
    FacilityType,
    HealthcareFacility,
    HealthcareStaffMember,
    HealthcareWorld,
    InsufficientBudgetError,
    InsufficientStockError,
    InsurancePolicy,
    MinistryOfHealth,
    PatientProfile,
    QualityStandard,
    ResourceCategory,
    SCHEMA_VERSION,
    ShiftType,
    StaffRole,
    Supplier,
    SupplyContract,
    TicketStatus,
    announce_admission_status,
    announce_department_location,
    announce_service_cost,
    announce_turn_queue,
    build_sample_hospital,
    build_standard_hospital_departments,
    dumps_state,
    get_direction,
    loads_state,
    money,
)
from healthcare_network.cli import handle_command


class TestHealthcareNetwork(unittest.TestCase):
    def test_sighted_by_default_and_schema_version(self) -> None:
        self.assertEqual(SCHEMA_VERSION, 1)
        self.assertFalse(DEFAULT_IS_BLIND)
        profile = CharacterAccessibilityProfile(character_id="CHAR_01")
        self.assertFalse(profile.is_blind)
        patient = PatientProfile(patient_id="P_DEF", full_name="Default Sighted")
        self.assertFalse(patient.is_blind)
        staff = HealthcareStaffMember(
            staff_id="S_DEF",
            full_name="Staff Default",
            role=StaffRole.NURSE,
            facility_id="FAC_1",
            department_id="DEP_1",
        )
        self.assertFalse(staff.is_blind)

    def test_all_19_facility_types_and_national_infrastructure(self) -> None:
        self.assertEqual(len(FacilityType), 19)
        moh = MinistryOfHealth(national_budget=Decimal("10000000.00"))
        moh.add_quality_standard(
            QualityStandard(standard_id="Q1", title="Core Standard", min_score=70.0, max_wait_minutes=30, min_staff_per_bed=0.2)
        )
        prov = moh.add_province("North Province", budget_grant=Decimal("1000000.00"))
        prov.register_city("Test City", population=50000, urban_org_name="Test Urban Health Org")

        for idx, ftype in enumerate(FacilityType, start=1):
            fac = HealthcareFacility(
                facility_id=f"FAC_{idx:02d}",
                name=f"Facility {ftype.value}",
                facility_type=ftype,
                city="Test City",
                district=f"D{idx}",
                capacity=10,
                budget=Decimal("50000.00"),
            )
            moh.register_facility(fac, "North Province")

        self.assertEqual(len(moh.facilities), 19)
        self.assertEqual(moh.regional_capacity("North Province"), 190)
        # Benchmark: 50,000 / 1000 * 4 = 200; 190 / 200 = 95.0
        self.assertEqual(moh.healthcare_access_index("Test City"), 95.0)
        report = moh.inspect_facility("FAC_01", inspector_id="INSP_A", staff_count=3, avg_wait_minutes=20, turn=1)
        self.assertTrue(report.passed)
        stats = moh.public_health_statistical_report()
        self.assertEqual(stats["total_facilities"], 19)
        self.assertEqual(stats["schema_version"], 1)

    def test_all_18_departments_and_bed_capacity_enforcement(self) -> None:
        depts = build_standard_hospital_departments("FAC_TEST")
        self.assertEqual(len(depts), 18)
        self.assertEqual(len(DepartmentType), 18)

        icu = depts["FAC_TEST_icu"]
        icu.bed_capacity = 2
        icu.occupied_beds = 0
        self.assertEqual(icu.occupy_bed(), 1)
        self.assertEqual(icu.occupy_bed(), 0)
        with self.assertRaises(CapacityExceededError):
            icu.occupy_bed()
        self.assertEqual(icu.release_bed(), 1)

    def test_all_15_staff_roles_shift_fatigue_overtime_leave(self) -> None:
        self.assertEqual(len(StaffRole), 15)
        staff = HealthcareStaffMember(
            staff_id="STF_T1",
            full_name="Test Nurse",
            role=StaffRole.NURSE,
            facility_id="FAC_T",
            department_id="DEP_T",
            monthly_salary=Decimal("3200.00"),
            shift=ShiftType.NIGHT,
            standard_hours_per_day=8.0,
        )
        # 10 hours => 2 hours overtime
        fatigue = staff.record_work(10.0, tasks=2)
        self.assertEqual(staff.overtime_hours, 2.0)
        self.assertGreater(fatigue, 0.0)
        # Hourly = 3200 / 160 = 20.00; overtime pay = 20 * 2 * 1.5 = 60.00
        self.assertEqual(staff.calculate_overtime_pay(), Decimal("60.00"))

        staff.grant_leave(2)
        self.assertTrue(staff.on_leave)
        self.assertFalse(staff.is_available_for_service)
        self.assertFalse(staff.advance_leave_day())
        self.assertTrue(staff.advance_leave_day())
        self.assertFalse(staff.on_leave)

    def test_queue_ordering_appointment_admission_billing_insurance_discharge(self) -> None:
        world = build_sample_hospital(locale="en")
        adm = world.admissions
        reception = world.departments["FAC_MAIN_reception"]
        inpatient = world.departments["FAC_MAIN_inpatient_ward"]

        # Queue is priority-ordered: PAT_002 (p=1), PAT_001 (p=2), PAT_003 (p=3)
        first = adm.pop_next_from_queue(reception.department_id)
        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual(first.patient_id, "PAT_002")

        # Book appointment
        appt = adm.book_appointment("PAT_003", "FAC_MAIN", inpatient.department_id, scheduled_turn=5)
        self.assertEqual(appt.status, "booked")

        # Log service & verify exact Decimal insurance split (PAT_002 has 80% coverage)
        logged = adm.log_service(first.admission_id, "ADMIN_VISIT", "Admin visit fee", Decimal("200.00"), turn=2)
        self.assertEqual(logged.insurance_covered, Decimal("160.00"))
        self.assertEqual(logged.patient_share, Decimal("40.00"))

        # Admit inpatient & verify bed decremented, then discharge & verify bed released
        beds_before = inpatient.available_beds
        adm.admit_inpatient(first.admission_id, inpatient, turn=2)
        self.assertEqual(inpatient.available_beds, beds_before - 1)
        summary = adm.discharge(first.admission_id, inpatient, turn=4, followup_turn=10)
        self.assertEqual(inpatient.available_beds, beds_before)
        self.assertEqual(summary["patient_share"], "40.00")
        self.assertEqual(summary["followup_turn"], 10)
        adm.submit_satisfaction_survey(first.admission_id, rating=5, comment="Well organized")
        self.assertEqual(adm.dossiers[first.admission_id].satisfaction_rating, 5)

    def test_consumables_durable_repair_budget_deduction_and_shortage_alerts(self) -> None:
        world = build_sample_hospital(locale="en")
        fac = world.ministry.facilities["FAC_MAIN"]
        start_budget = fac.budget

        # Consume 3 units from EQ_01 (qty 12 -> 9, reorder_level 10 => triggers shortage alert)
        res = world.resources.consume_item("EQ_01", 3)
        self.assertEqual(res["remaining_quantity"], 9)
        self.assertTrue(res["low_stock"])
        alerts = world.resources.get_shortage_alerts("FAC_MAIN")
        self.assertEqual(len(alerts), 1)

        # Cannot consume more than available stock
        with self.assertRaises(InsufficientStockError):
            world.resources.consume_item("EQ_01", 100)

        # Purchase request with contract 10% discount: 10.00 * 0.90 = 9.00 * 10 = 90.00
        po = world.resources.create_purchase_request("FAC_MAIN", "EQ_01", "SUP_01", 10)
        self.assertEqual(po.total_cost, Decimal("90.00"))
        world.resources.fulfill_purchase_request(po.request_id, fac)
        self.assertEqual(fac.budget, money(start_budget - Decimal("90.00")))
        self.assertEqual(world.resources.items["EQ_01"].quantity, 19)

        # Durable equipment repair ticket & budget deduction
        ticket = world.resources.open_maintenance_ticket("EQ_02", "Calibration check", Decimal("450.00"))
        self.assertEqual(world.resources.items["EQ_02"].status, EquipmentStatus.UNDER_MAINTENANCE)
        world.resources.resolve_maintenance_ticket(ticket.ticket_id, fac, actual_cost=Decimal("500.00"))
        self.assertEqual(ticket.status, TicketStatus.RESOLVED)
        self.assertEqual(world.resources.items["EQ_02"].status, EquipmentStatus.OPERATIONAL)
        self.assertEqual(fac.budget, money(start_budget - Decimal("590.00")))
        self.assertEqual(world.resources.total_maintenance_cost("FAC_MAIN"), Decimal("500.00"))

    def test_referral_and_surge_management(self) -> None:
        world = build_sample_hospital(locale="en")
        fac = world.ministry.facilities["FAC_MAIN"]
        ward = world.departments["FAC_MAIN_inpatient_ward"]
        base_beds = ward.effective_bed_capacity

        surge = world.operations.activate_surge_mode(fac, world.departments, extra_beds_per_ward=5)
        self.assertTrue(surge["surge_active"])
        self.assertEqual(ward.effective_bed_capacity, base_beds + 5)

        first_aid = next(iter(world.admissions.dossiers.keys()))
        ref = world.operations.create_referral(
            world.admissions,
            admission_id=first_aid,
            from_facility_id="FAC_MAIN",
            to_facility_id="FAC_CLINIC",
            target_department_type="specialty_clinic",
            reason_code="ADMIN_SLOT_OVERFLOW",
            turn=2,
        )
        self.assertEqual(world.admissions.dossiers[first_aid].status, AdmissionStatus.REFERRED)
        self.assertEqual(ref.to_facility_id, "FAC_CLINIC")

        world.operations.deactivate_surge_mode(fac, world.departments)
        self.assertEqual(ward.effective_bed_capacity, base_beds)

    def test_hiring_and_facility_founding(self) -> None:
        world = build_sample_hospital(locale="en")
        fac = world.ministry.facilities["FAC_MAIN"]
        dept = world.departments["FAC_MAIN_internal_medicine"]
        careers = CareerManager()

        opening = careers.post_job_opening(
            facility_id=fac.facility_id,
            department_id=dept.department_id,
            role=StaffRole.GENERAL_PRACTITIONER,
            offered_salary=Decimal("6000.00"),
            min_skill=50.0,
        )
        # Missing degree fails
        fail_res = careers.hire_candidate(
            opening.opening_id, "STF_BAD", "No Degree", [], 70.0, fac, dept
        )
        self.assertFalse(fail_res["hired"])

        # Compatible university_vocational degree succeeds
        ok_res = careers.hire_candidate(
            opening.opening_id, "STF_NEW", "Dr. Homa Parsa", ["md_general_medicine"], 75.0, fac, dept, experience_years=4
        )
        self.assertTrue(ok_res["hired"])
        new_staff = ok_res["staff"]
        careers.promote_staff(new_staff, StaffRole.SPECIALIST, salary_raise_pct=Decimal("0.20"))
        self.assertEqual(new_staff.monthly_salary, Decimal("7200.00"))

        # Facility founding
        with self.assertRaises(InsufficientBudgetError):
            careers.found_facility(
                founder_balance=Decimal("1000.00"),
                facility_id="FAC_FAIL",
                name="Too Expensive",
                facility_type=FacilityType.DENTAL_CLINIC,
                city="Paradise City",
                district="West",
                province_name="Central Province",
                capacity=4,
                startup_cost=Decimal("20000.00"),
                initial_operating_budget=Decimal("10000.00"),
                ministry=world.ministry,
            )

        founded = careers.found_facility(
            founder_balance=Decimal("100000.00"),
            facility_id="FAC_DENTAL_01",
            name="Paradise Smile Dental Clinic",
            facility_type=FacilityType.DENTAL_CLINIC,
            city="Paradise City",
            district="West",
            province_name="Central Province",
            capacity=6,
            startup_cost=Decimal("40000.00"),
            initial_operating_budget=Decimal("25000.00"),
            ministry=world.ministry,
        )
        self.assertEqual(founded["founder_remaining_balance"], Decimal("35000.00"))
        self.assertIn("FAC_DENTAL_01", world.ministry.facilities)

    def test_delta_json_save_load_round_trip(self) -> None:
        world = build_sample_hospital(locale="fa")
        base_snapshot = world.to_dict()

        # Mutate state across turn, billing, and resources
        world.process_next_reception_visit()
        world.step_turn()
        delta = world.diff_from(base_snapshot)
        self.assertEqual(delta["schema_version"], SCHEMA_VERSION)

        # Serialize & deserialize through JSON string
        restored = HealthcareWorld.load_from_delta(
            loads_state(dumps_state(base_snapshot)),
            loads_state(dumps_state(delta)),
        )
        self.assertEqual(restored.turn, world.turn)
        self.assertEqual(restored.locale, "fa")
        self.assertEqual(
            restored.ministry.facilities["FAC_MAIN"].budget,
            world.ministry.facilities["FAC_MAIN"].budget,
        )
        self.assertEqual(
            restored.resources.items["EQ_01"].quantity,
            world.resources.items["EQ_01"].quantity,
        )
        self.assertEqual(restored.to_dict(), world.to_dict())

    def test_bilingual_fa_en_aria_live_accessibility(self) -> None:
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")

        en_q = announce_turn_queue(turn=2, position=1, department_type="reception", waiting_count=3, locale="en")
        self.assertEqual(en_q.direction, "ltr")
        self.assertEqual(en_q.aria_live, "polite")
        self.assertIn('dir="ltr"', en_q.format_cli_line())

        fa_loc = announce_department_location(turn=2, facility_name="بیمارستان مرکزی", department_type="pharmacy", floor=1, wing="C", locale="fa")
        self.assertEqual(fa_loc.direction, "rtl")
        self.assertIn('dir="rtl"', fa_loc.format_cli_line())
        self.assertIn("داروخانه", fa_loc.text)

        urgent_adm = announce_admission_status(turn=2, admission_id="ADM_0001", patient_id="PAT_001", status="admitted_inpatient", locale="en", urgent=True)
        self.assertEqual(urgent_adm.aria_live, "assertive")

        cost_ann = announce_service_cost(turn=2, total_cost=Decimal("100.00"), insurance_covered=Decimal("75.00"), patient_share=Decimal("25.00"), locale="fa")
        self.assertEqual(cost_ann.direction, "rtl")
        self.assertIn("75.00", cost_ann.text)

    def test_sample_hospital_interconnectivity_and_cli(self) -> None:
        world = build_sample_hospital(locale="en")
        start_budget = world.ministry.facilities["FAC_MAIN"].budget
        start_stock = world.resources.items["EQ_01"].quantity

        # Process 1 patient via CLI command 'a'
        lines = handle_command(world, "a")
        self.assertTrue(any('aria-live="polite"' in ln for ln in lines))
        self.assertEqual(world.resources.items["EQ_01"].quantity, start_stock - 1)
        self.assertEqual(world.ministry.facilities["FAC_MAIN"].budget, money(start_budget + Decimal("120.00")))

        # Toggle language to Persian via CLI command 'l'
        lang_lines = handle_command(world, "l")
        self.assertEqual(world.locale, "fa")
        self.assertTrue(any('dir="rtl"' in ln for ln in lang_lines))

        # Status & help in Persian
        status_lines = handle_command(world, "s")
        self.assertTrue(any('lang="fa"' in ln for ln in status_lines))


if __name__ == "__main__":
    unittest.main()
