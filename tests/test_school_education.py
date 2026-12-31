"""Comprehensive unit and integration tests for school_education (Sections A-H)."""

from __future__ import annotations

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from school_education import (
    SCHEMA_VERSION,
    AttendanceStatus,
    EducationSystem,
    EducationTrack,
    FacilityStatus,
    FaultPriority,
    FaultTicketStatus,
    GradeRecord,
    LeaveRequest,
    LeaveStatus,
    SchoolEducationCLI,
    SchoolType,
    StaffRole,
    Student,
    TranscriptEntry,
    create_sample_school,
    get_direction,
)


class TestSchoolEducationSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.system = create_sample_school()

    def test_01_enrollment_and_class_capacity_overflow(self) -> None:
        cls = self.system.curriculum.classes["cls_10a"]
        cls.capacity = 3  # Already has stu_01, stu_02, stu_03
        self.assertTrue(cls.is_full)

        extra = Student(
            id="stu_overflow",
            full_name="Overflow Student",
            age=16,
            grade_level=10,
            school_id="sch_paradise_01",
            track=EducationTrack.MATH_PHYSICS,
        )
        self.system.students.add_student(extra)
        with self.assertRaises(ValueError):
            self.system.enroll_student_in_class(extra.id, "sch_paradise_01", "cls_10a")
        self.assertNotIn(extra.id, cls.student_ids)

    def test_02_attendance_and_tardiness_tracking(self) -> None:
        summary = self.system.students.attendance_summary("stu_01")
        self.assertEqual(summary["present"], 1)
        self.assertEqual(summary["tardy"], 1)
        self.assertEqual(summary["total_minutes_late"], 10)

        self.system.students.record_attendance(
            "att_extra", "stu_01", "2026-12-22", AttendanceStatus.ABSENT
        )
        updated = self.system.students.attendance_summary("stu_01")
        self.assertEqual(updated["absent"], 1)

    def test_03_grades_prerequisites_decimal_gpa_and_report_card(self) -> None:
        # Check prerequisite validation for Calculus 11 (requires sub_math_10)
        ok_missing, missing = self.system.curriculum.check_prerequisites("sub_calc_11", set())
        self.assertFalse(ok_missing)
        self.assertEqual(missing, ["sub_math_10"])

        # Student stu_01 passed sub_math_10 in archived transcript
        passed_ids = self.system.students.students["stu_01"].passed_subject_ids()
        ok_passed, missing_after = self.system.curriculum.check_prerequisites("sub_calc_11", passed_ids)
        self.assertTrue(ok_passed)
        self.assertEqual(missing_after, [])
        self.assertFalse(self.system.curriculum.has_prerequisite_cycle())

        # Attempting to record Calculus grade without prerequisite must fail
        with self.assertRaises(ValueError):
            self.system.curriculum.record_grade(
                GradeRecord(
                    "grd_fail_prereq",
                    "stu_02",
                    "sch_paradise_01",
                    "cls_10a",
                    "sub_calc_11",
                    "2026-2027",
                    1,
                    Decimal("17.00"),
                    Decimal("20.00"),
                    Decimal("1.00"),
                    "stf_math",
                    "2027-01-15",
                ),
                passed_subject_ids=set(),
                enforce_prerequisites=True,
            )

        # Verify exact Decimal weighted GPA for stu_01:
        # sub_math_10 (4 cr): 0.30*18 + 0.70*19 = 18.70
        # sub_phys_10 (3 cr): 17.50
        # sub_it_10   (2 cr): 19.50
        # Weighted = (18.70*4 + 17.50*3 + 19.50*2) / 9 = (74.80 + 52.50 + 39.00) / 9 = 166.30 / 9 = 18.48
        card = self.system.curriculum.generate_report_card(
            "stu_01", "sch_paradise_01", "2026-2027", 1, 10, EducationTrack.MATH_PHYSICS
        )
        self.assertEqual(card.subject_scores["sub_math_10"], Decimal("18.70"))
        self.assertEqual(card.weighted_gpa_20, Decimal("18.48"))
        self.assertEqual(card.weighted_gpa_4, Decimal("3.70"))
        self.assertEqual(card.total_credits, Decimal("9.00"))
        self.assertTrue(card.passed)

    def test_04_student_transfer_preserves_transcript(self) -> None:
        student = self.system.students.students["stu_01"]
        before_count = len(student.transcript)
        self.assertGreater(before_count, 0)

        rec = self.system.transfer_student(
            student_id="stu_01",
            to_school_id="sch_horizon_02",
            to_class_id="cls_horizon_10",
            transfer_date="2027-01-22",
            reason="Relocation to District 2",
        )
        self.assertEqual(rec.from_school_id, "sch_paradise_01")
        self.assertEqual(rec.to_school_id, "sch_horizon_02")
        self.assertEqual(rec.transcript_count_preserved, before_count)
        self.assertEqual(len(student.transcript), before_count)
        self.assertNotIn("stu_01", self.system.schools.get("sch_paradise_01").student_ids)
        self.assertIn("stu_01", self.system.schools.get("sch_horizon_02").student_ids)

    def test_05_teacher_leave_promotion_and_transfer(self) -> None:
        teacher = self.system.staff.staff["stf_phys"]
        # Approve existing pending leave request lv_01
        decided = self.system.staff.decide_leave_request(
            "stf_phys", "lv_01", approved=True, approver_id="stf_principal"
        )
        self.assertEqual(decided.status, LeaveStatus.APPROVED)

        # Submit another leave request and reject it
        self.system.staff.submit_leave_request(
            LeaveRequest("lv_02", "stf_phys", "2027-02-01", "2027-02-02", "Personal")
        )
        rejected = self.system.staff.decide_leave_request(
            "stf_phys", "lv_02", approved=False, approver_id="stf_principal"
        )
        self.assertEqual(rejected.status, LeaveStatus.REJECTED)

        # Promote teacher with Decimal salary increase
        promo = self.system.staff.promote(
            promotion_id="prm_01",
            staff_id="stf_phys",
            new_title="Department Chair of Physics",
            new_salary=Decimal("3250.00"),
            effective_date="2027-02-01",
            approved_by_id="stf_principal",
        )
        self.assertEqual(promo.previous_salary, Decimal("2700.00"))
        self.assertEqual(teacher.salary, Decimal("3250.00"))

        # Inter-school staff transfer
        self.system.transfer_staff("stf_phys", "sch_horizon_02")
        self.assertEqual(teacher.school_id, "sch_horizon_02")
        self.assertNotIn("stf_phys", self.system.schools.get("sch_paradise_01").staff_ids)
        self.assertIn("stf_phys", self.system.schools.get("sch_horizon_02").staff_ids)

    def test_06_facilities_fault_ticket_lifecycle(self) -> None:
        ticket = self.system.facilities.open_fault_ticket(
            ticket_id="tkt_crit",
            facility_id="fac_workshop",
            equipment_name="Main Breaker",
            description="Power trip on workshop bench row B.",
            reported_by_id="stf_it",
            reported_date="2026-12-29",
            priority=FaultPriority.CRITICAL,
        )
        self.assertEqual(ticket.status, FaultTicketStatus.OPEN)
        self.assertEqual(
            self.system.facilities.facilities["fac_workshop"].status,
            FacilityStatus.OUT_OF_SERVICE,
        )

        self.system.facilities.start_repair("tkt_crit", "stf_custodian")
        self.assertEqual(ticket.status, FaultTicketStatus.IN_PROGRESS)
        self.assertEqual(
            self.system.facilities.facilities["fac_workshop"].status,
            FacilityStatus.UNDER_MAINTENANCE,
        )

        self.system.facilities.resolve_ticket(
            "tkt_crit", "Replaced breaker switch.", "2026-12-30", repair_cost=Decimal("145.50")
        )
        self.assertEqual(ticket.status, FaultTicketStatus.RESOLVED)
        self.assertEqual(ticket.repair_cost, Decimal("145.50"))
        self.assertEqual(
            self.system.facilities.facilities["fac_workshop"].status,
            FacilityStatus.OPERATIONAL,
        )

        self.system.facilities.close_ticket("tkt_crit")
        self.assertEqual(ticket.status, FaultTicketStatus.CLOSED)

    def test_07_academic_guidance_aptitude_track_switch_and_university(self) -> None:
        student = self.system.students.students["stu_01"]
        assessment = self.system.guidance.run_aptitude_assessment(
            assessment_id="apt_01",
            student=student,
            assessment_date="2026-12-29",
            survey_scores={"math": 95, "logic": 94, "physics": 90, "technology": 92, "practical": 85},
        )
        self.assertEqual(len(assessment.recommended_tracks), 3)
        self.assertIn(EducationTrack.MATH_PHYSICS, assessment.recommended_tracks)

        # Switch track to TECHNICAL_IT preserving transcript
        entries_before = len(student.transcript)
        switch_res = self.system.guidance.switch_track(student, EducationTrack.TECHNICAL_IT)
        self.assertTrue(switch_res.approved)
        self.assertEqual(student.track, EducationTrack.TECHNICAL_IT)
        self.assertEqual(switch_res.preserved_transcript_entries, entries_before)

        # Grade 10 student is not yet eligible for university
        elig_g10 = self.system.guidance.check_university_eligibility(student)
        self.assertFalse(elig_g10.eligible)

        # Advance to Grade 12 with high credits -> eligible
        student.grade_level = 12
        elig_g12 = self.system.guidance.check_university_eligibility(student)
        self.assertTrue(elig_g12.eligible)
        self.assertTrue(len(elig_g12.suggested_majors) > 0)

    def test_08_save_load_and_delta_json_roundtrip(self) -> None:
        base_snapshot = self.system.to_dict()
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)

        with tempfile.TemporaryDirectory() as tmpdir:
            full_path = Path(tmpdir) / "full.json"
            delta_path = Path(tmpdir) / "delta.json"
            self.system.save_snapshot(full_path)

            loaded_full = EducationSystem.load_snapshot(full_path)
            self.assertEqual(loaded_full.to_dict(), base_snapshot)

            # Mutate system state and persist only delta JSON
            self.system.students.students["stu_01"].educational_interests.append("quantum computing")
            self.system.facilities.resolve_ticket(
                "tkt_01", "Replaced lamp.", "2026-12-30", repair_cost=Decimal("65.00")
            )
            self.system.save_delta(base_snapshot, delta_path)

            restored = EducationSystem.load_with_delta(base_snapshot, delta_path)
            self.assertIn(
                "quantum computing",
                restored.students.students["stu_01"].educational_interests,
            )
            self.assertEqual(
                restored.facilities.fault_tickets["tkt_01"].repair_cost,
                Decimal("65.00"),
            )
            self.assertEqual(
                restored.facilities.fault_tickets["tkt_01"].status,
                FaultTicketStatus.RESOLVED,
            )

    def test_09_bilingual_rtl_ltr_aria_live_cli_and_sighted_default(self) -> None:
        # Sighted by default
        for st in self.system.students.students.values():
            self.assertFalse(st.is_blind)
        for sf in self.system.staff.staff.values():
            self.assertFalse(sf.is_blind)

        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")

        cli = SchoolEducationCLI(self.system, school_id="sch_paradise_01", student_id="stu_01", lang="en")
        menu_en = cli.render_menu()
        self.assertIn("dir=ltr", menu_en.text)
        self.assertIn("aria-live=polite", menu_en.text)

        info_en = cli.handle_command("1")
        self.assertIn("Paradise High School", info_en.text)
        sched_en = cli.handle_command("2")
        self.assertIn("Mathematics 10", sched_en.text)
        card_en = cli.handle_command("3")
        self.assertIn("18.48", card_en.text)

        # Toggle to Persian (RTL)
        switch_fa = cli.handle_command("l")
        self.assertEqual(switch_fa.lang, "fa")
        self.assertEqual(switch_fa.direction, "rtl")
        self.assertEqual(switch_fa.aria_live, "assertive")
        menu_fa = cli.render_menu()
        self.assertIn("dir=rtl", menu_fa.text)
        self.assertIn("برنامه هفتگی", menu_fa.text)

        ann = cli.handle_command("7")
        self.assertIn("aria-live=assertive", ann.text)

    def test_10_sample_school_interconnectivity_and_all_12_school_types(self) -> None:
        self.assertEqual(len(SchoolType), 12)
        school = self.system.schools.get("sch_paradise_01")
        self.assertIsNotNone(school.principal_id)
        self.assertIn(school.principal_id, self.system.staff.staff)
        self.assertEqual(self.system.staff.staff[school.principal_id].role, StaffRole.PRINCIPAL)
        self.assertEqual(len(school.facility_ids), 15)
        self.assertEqual(
            self.system.infrastructure.generate_scale_region_id("province", 500), "prov_500"
        )
        self.assertEqual(
            self.system.infrastructure.generate_scale_region_id("state", 500), "state_500"
        )
        stats = self.system.infrastructure.generate_student_statistics(
            self.system.schools.schools, self.system.students.students
        )
        self.assertEqual(stats["active_students"], 3)
        self.assertEqual(stats["total_schools"], 2)

        # Verify student transcript entries link to real subjects and schools
        for st in self.system.students.students.values():
            self.assertIn(st.school_id, self.system.schools.schools)
            self.assertIn(st.class_id, self.system.curriculum.classes)
            for entry in st.transcript:
                self.assertIn(entry.subject_id, self.system.curriculum.subjects)
                self.assertIn(entry.school_id, self.system.schools.schools)


if __name__ == "__main__":
    unittest.main()
