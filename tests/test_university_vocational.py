"""Comprehensive test suite for Package 02: university_vocational."""

from __future__ import annotations

from decimal import Decimal
import json
import unittest

from university_vocational import (
    REQUIRED_11_STAFF_ROLES,
    REQUIRED_15_VOCATIONAL_AREAS,
    REQUIRED_34_MAJORS,
    SCHEMA_VERSION,
    UNIVERSITY_TYPES,
    CharacterProfile,
    UniversityVocationalSystem,
    money,
    run_cli,
    run_end_to_end_demo,
)


class TestUniversityVocational(unittest.TestCase):
    def setUp(self) -> None:
        self.sys = UniversityVocationalSystem(lang="en")
        self.char = CharacterProfile.from_school_education(
            {
                "character_id": "u_test_1",
                "name": "Nima Rostami",
                "age": 18,
                "wallet": "20000.00",
                "has_diploma": True,
                "gpa": "3.75",
                "record_id": "PKG01-001",
                "skills": {"mathematics": 20},
            }
        )
        self.sys.register_character(self.char)

    def test_character_sighted_by_default(self) -> None:
        c = CharacterProfile("c_default", "Default User")
        self.assertFalse(c.is_blind)
        self.assertFalse(self.char.is_blind)

    def test_university_network_all_8_types(self) -> None:
        types_found = {u.university_type for u in self.sys.network.universities.values()}
        for expected in UNIVERSITY_TYPES:
            self.assertIn(expected, types_found)
        self.assertGreater(self.sys.network.total_budget(), Decimal("0.00"))
        pub = self.sys.network.get("uni_paradise_public")
        self.assertGreaterEqual(len(pub.campuses), 2)
        self.assertGreaterEqual(len(pub.partnerships), 1)
        self.assertTrue(pub.governance.president)

    def test_34_major_catalog_verification(self) -> None:
        expected_34 = {
            "psychology",
            "law",
            "educational_sciences",
            "social_sciences",
            "economics",
            "management",
            "accounting",
            "computer_science",
            "software_engineering",
            "electrical_engineering",
            "mechanical_engineering",
            "civil_engineering",
            "industrial_engineering",
            "aerospace_engineering",
            "medicine",
            "nursing",
            "pharmacy",
            "dentistry",
            "laboratory_sciences",
            "biology",
            "chemistry",
            "physics",
            "mathematics",
            "agriculture",
            "architecture",
            "music",
            "visual_arts",
            "cinema",
            "linguistics",
            "literature",
            "foreign_languages",
            "tourism",
            "sports_sciences",
            "environmental_science",
        }
        self.assertEqual(len(expected_34), 34)
        self.assertEqual(len(REQUIRED_34_MAJORS), 34)
        self.assertEqual(set(self.sys.majors.keys()), expected_34)
        for mid, major in self.sys.majors.items():
            self.assertGreaterEqual(len(major.courses), 4, msg=mid)
            self.assertIsInstance(major.tuition_per_semester, Decimal)
            self.assertGreater(major.admission_capacity, 0)
            self.assertTrue(major.output_skills)
            self.assertTrue(major.career_opportunities)

    def test_all_11_staff_roles(self) -> None:
        roles_found = {s.role for s in self.sys.faculty.staff.values()}
        self.assertEqual(roles_found, set(REQUIRED_11_STAFF_ROLES))
        self.assertEqual(len(REQUIRED_11_STAFF_ROLES), 11)
        duty = self.sys.faculty.get("stf_adv").perform_duty("review_study_plan")
        self.assertEqual(duty["status"], "completed")

    def test_registration_prerequisites_and_add_drop(self) -> None:
        dossier = self.sys.academics.apply_and_enroll(
            self.char, "uni_paradise_public", "software_engineering"
        )
        # Prerequisite enforcement: SWE201 requires SWE101
        with self.assertRaises(ValueError):
            self.sys.academics.register_course(dossier.student_id, "SWE201")

        # Register & drop SWE101
        enr = self.sys.academics.register_course(dossier.student_id, "SWE101")
        self.assertEqual(enr.status, "enrolled")
        self.sys.academics.drop_course(dossier.student_id, "SWE101")
        self.assertEqual(dossier.enrollments["SWE101"].status, "dropped")

    def test_tuition_payment_and_budget_accounting(self) -> None:
        uni = self.sys.network.get("uni_paradise_public")
        budget_before = uni.budget
        wallet_before = self.char.wallet
        dossier = self.sys.academics.apply_and_enroll(
            self.char, "uni_paradise_public", "software_engineering"
        )
        due = dossier.tuition_balance_due
        paid = self.sys.academics.pay_tuition(dossier.student_id, self.char)
        self.assertEqual(paid, due)
        self.assertEqual(dossier.tuition_balance_due, Decimal("0.00"))
        self.assertEqual(self.char.wallet, wallet_before - due)
        self.assertEqual(uni.budget, budget_before + due)
        self.assertIsInstance(uni.budget, Decimal)

    def test_weighted_gpa_probation_leave_transfer_thesis_and_graduation(self) -> None:
        dossier = self.sys.academics.apply_and_enroll(
            self.char, "uni_paradise_public", "software_engineering"
        )
        self.sys.academics.pay_tuition(dossier.student_id, self.char)

        # Register SWE101 and fail badly -> triggers academic probation
        self.sys.academics.register_course(dossier.student_id, "SWE101")
        self.sys.academics.complete_course(
            dossier.student_id,
            self.char,
            "SWE101",
            assignment_scores=[Decimal("40")],
            project_score=Decimal("40"),
            midterm_score=Decimal("35"),
            final_score=Decimal("35"),
        )
        self.assertEqual(dossier.status, "probation")

        # Leave & return
        self.sys.academics.request_academic_leave(dossier.student_id, semester=2)
        self.assertEqual(dossier.status, "on_leave")
        with self.assertRaises(ValueError):
            self.sys.academics.register_course(dossier.student_id, "SWE201")
        self.sys.academics.return_from_leave(dossier.student_id)

        # Transfer university (to tech institute offering software_engineering)
        old_uni = self.sys.network.get("uni_paradise_public")
        new_uni = self.sys.network.get("uni_tech_institute")
        old_before = old_uni.enrolled_count
        new_before = new_uni.enrolled_count
        self.sys.academics.transfer_university(dossier.student_id, "uni_tech_institute")
        self.assertEqual(old_uni.enrolled_count, old_before - 1)
        self.assertEqual(new_uni.enrolled_count, new_before + 1)

        # Re-enroll and pass all 4 core courses with high marks
        dossier.enrollments.pop("SWE101")
        for code in ("SWE101", "SWE201", "SWE301", "SWE401"):
            self.sys.academics.register_course(dossier.student_id, code)
            self.sys.academics.complete_course(
                dossier.student_id,
                self.char,
                code,
                assignment_scores=[Decimal("90"), Decimal("92")],
                project_score=Decimal("90"),
                midterm_score=Decimal("89"),
                final_score=Decimal("92"),
            )
        self.assertGreaterEqual(dossier.cumulative_gpa, Decimal("3.70"))
        self.assertEqual(dossier.status, "active")

        # Thesis & defense
        self.sys.academics.submit_thesis(dossier.student_id, "Distributed Systems", "stf_prof")
        approved = self.sys.academics.defend_thesis(dossier.student_id, Decimal("88.00"))
        self.assertTrue(approved)

        # Graduate & Diploma
        diploma = self.sys.academics.graduate(dossier.student_id, self.char)
        self.assertIn(diploma.diploma_id, self.char.degrees)
        self.assertEqual(dossier.status, "graduated")

    def test_campus_life_interactions(self) -> None:
        uni_before = self.sys.network.get("uni_paradise_public").budget
        room = self.sys.campus_life.assign_dorm_room(
            self.char, "DORM-A-101", "uni_paradise_public"
        )
        self.assertIn(self.char.character_id, room.occupants)
        self.assertEqual(
            self.sys.network.get("uni_paradise_public").budget,
            uni_before + room.monthly_rent,
        )
        self.sys.campus_life.buy_meal(self.char, "dining_hall_meal")
        self.sys.campus_life.borrow_book(self.char.character_id, "Clean Architecture")
        self.sys.campus_life.study_in_hall(self.char, 4, "algorithms")
        self.sys.campus_life.join_association(self.char.character_id, "assoc_ai")
        self.sys.campus_life.publish_article("AI Ethics", self.char.name)
        self.sys.campus_life.attend_event(self.char.character_id, "evt_orientation")
        self.sys.campus_life.join_study_group(self.char.character_id, "SWE-Group")
        self.sys.campus_life.add_friendship(self.char.character_id, "npc_01")
        earned = self.sys.campus_life.work_part_time(
            self.char, "Lab Assistant", 10, money("18.50")
        )
        self.assertEqual(earned, Decimal("185.00"))
        self.sys.campus_life.complete_internship(
            self.char, "Paradise Cloud", "Intern", "programming", 12
        )
        self.sys.campus_life.connect_professor(self.char.character_id, "stf_prof")
        self.sys.campus_life.register_alumnus(
            self.char.character_id, self.char.name, "software_engineering", "DIP-001"
        )
        self.assertEqual(len(self.sys.campus_life.alumni_network), 1)

    def test_vocational_all_15_areas_and_certificate(self) -> None:
        areas_found = {c.area for c in self.sys.vocational.courses.values()}
        self.assertEqual(areas_found, set(REQUIRED_15_VOCATIONAL_AREAS))
        self.assertEqual(len(REQUIRED_15_VOCATIONAL_AREAS), 15)

        center_before = self.sys.vocational.centers["voc_central"].budget
        enr = self.sys.vocational.enroll(self.char, "voc_prog", placement_score=85)
        self.assertEqual(enr.placement_level, "advanced")
        self.assertEqual(
            self.sys.vocational.centers["voc_central"].budget,
            center_before + self.sys.vocational.courses["voc_prog"].tuition,
        )
        self.sys.vocational.attend_class(enr.enrollment_id, 6)
        self.sys.vocational.complete_practical(enr.enrollment_id, 4)
        cert_id = self.sys.vocational.take_exam_and_certify(
            enr.enrollment_id, self.char, Decimal("91.00")
        )
        self.assertIsNotNone(cert_id)
        self.assertIn(cert_id, self.char.certificates)

    def test_language_placement_4_skills_and_certificate(self) -> None:
        lp = self.sys.languages.placement_test(
            self.char.character_id, "english", 55, 50, 60, 58
        )
        self.assertEqual(lp.level, "intermediate")
        self.sys.languages.attend_conversation_class(self.char, "english", gain=20)
        self.sys.languages.practice_reading_writing(self.char, "english", gain=20)
        self.sys.languages.join_speaking_club(self.char, "english")
        self.assertEqual(lp.level, "advanced")
        cert_id = self.sys.languages.issue_certificate(self.char, "english")
        self.assertTrue(cert_id.startswith("LANG-ENGLISH-ADVANCED-"))
        self.assertTrue(
            self.sys.languages.meets_requirement(self.char, "english", "intermediate")
        )
        self.assertTrue(
            self.sys.languages.meets_requirement(self.char, "english", "advanced")
        )

    def test_diploma_language_vocational_job_eligibility_and_salary(self) -> None:
        # Initially ineligible for Software Engineer job
        ok, reasons = self.sys.careers.check_eligibility(self.char, "job_swe_grad")
        self.assertFalse(ok)
        self.assertGreaterEqual(len(reasons), 2)

        # Complete degree + language + vocational
        demo = run_end_to_end_demo(lang="en")
        base = Decimal(demo["base_salary"])
        offered = Decimal(demo["offered_salary"])
        self.assertGreater(offered, base)
        self.assertTrue(demo["diploma_id"].startswith("DIP-"))
        self.assertIsNotNone(demo["vocational_certificate"])
        self.assertIsNotNone(demo["language_certificate"])
        self.assertFalse(demo["is_blind"])

    def test_delta_json_save_load_round_trip(self) -> None:
        base_state = self.sys.to_dict()
        self.assertEqual(base_state["schema_version"], SCHEMA_VERSION)

        # Mutate state
        dossier = self.sys.academics.apply_and_enroll(
            self.char, "uni_paradise_public", "computer_science"
        )
        self.sys.academics.pay_tuition(dossier.student_id, self.char)
        self.sys.languages.placement_test(
            self.char.character_id, "french", 60, 60, 60, 60
        )

        delta = self.sys.diff_from(base_state)
        self.assertTrue(delta)
        delta_json = json.dumps(delta, ensure_ascii=False)
        restored = UniversityVocationalSystem.load_with_delta(
            base_state, json.loads(delta_json)
        )
        self.assertEqual(restored.schema_version, 1)
        self.assertIn(dossier.student_id, restored.academics.dossiers)
        self.assertEqual(
            restored.academics.dossiers[dossier.student_id].tuition_balance_due,
            Decimal("0.00"),
        )
        self.assertEqual(
            restored.languages.profiles[self.char.character_id]["french"].level,
            "intermediate",
        )

        # Full JSON round-trip check
        raw = self.sys.to_json()
        reloaded = UniversityVocationalSystem.from_json(raw)
        self.assertEqual(reloaded.schema_version, 1)
        self.assertEqual(len(reloaded.majors), 34)

    def test_bilingual_rtl_ltr_and_aria_live_accessibility(self) -> None:
        self.assertEqual(self.sys.accessibility.direction, "ltr")
        self.sys.accessibility.announce("Hello", "سلام", aria_live="polite", audio_cue="info")
        self.sys.accessibility.set_language("fa")
        self.assertEqual(self.sys.accessibility.direction, "rtl")
        self.assertEqual(self.sys.accessibility.html_attributes()["dir"], "rtl")
        self.assertEqual(self.sys.accessibility.html_attributes()["lang"], "fa")
        self.sys.accessibility.announce("Alert!", "هشدار!", aria_live="assertive", audio_cue="alert")
        flushed = self.sys.accessibility.flush()
        self.assertTrue(all(item["dir"] == "rtl" for item in flushed))
        self.assertIn("assertive", {item["aria_live"] for item in flushed})
        self.assertIn("polite", {item["aria_live"] for item in flushed})
        self.assertIn("سلام", flushed[0]["text"])

    def test_cli_smoke_navigation(self) -> None:
        inputs = iter(["1", "2", "3", "6", "Q"])
        outputs: list[str] = []
        run_cli(
            system=self.sys,
            input_fn=lambda _: next(inputs),
            output_fn=lambda s: outputs.append(s),
        )
        joined = "\n".join(outputs)
        self.assertIn('dir="rtl"', joined)
        self.assertIn("Demo Complete", joined)


if __name__ == "__main__":
    unittest.main()
