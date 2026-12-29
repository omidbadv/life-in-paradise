"""Pytest- and unittest-compatible tests for education_system (1,000 regions)."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from education_system import (
    MIN_TERMS_REQUIRED,
    REGION_COUNT_PROVINCES,
    REGION_COUNT_STATES,
    SCHEMA_VERSION,
    TOTAL_REGIONS,
    AcademicStanding,
    EducationLevel,
    EducationSystem,
    HighSchoolTrack,
    Major,
)


class TestEducationSystem(unittest.TestCase):
    def setUp(self) -> None:
        t0 = time.perf_counter()
        self.edu = EducationSystem(seed=123, current_year=2026)
        self.init_elapsed = time.perf_counter() - t0

    def test_catalog_covers_500_provinces_and_500_states_fast(self) -> None:
        self.assertLess(self.init_elapsed, 2.0, f"Init too slow: {self.init_elapsed:.3f}s")
        summary = self.edu.get_national_summary()
        self.assertEqual(summary["total_provinces"], REGION_COUNT_PROVINCES)
        self.assertEqual(summary["total_states"], REGION_COUNT_STATES)
        self.assertEqual(summary["total_regions"], TOTAL_REGIONS)
        self.assertEqual(summary["total_institutions"], 5000)

        for level in EducationLevel:
            matches = self.edu.list_institutions(level=level)
            self.assertEqual(len(matches), TOTAL_REGIONS, f"Expected {TOTAL_REGIONS} institutions for {level}")

        # Verify province_500 and state_500 both exist with full coverage
        p500 = self.edu.list_institutions(region_id="province_500")
        s500 = self.edu.list_institutions(region_id="state_500")
        self.assertEqual(len(p500), 5)
        self.assertEqual(len(s500), 5)

    def test_prerequisites_block_skipping_levels(self) -> None:
        self.edu.register_student("s1", "Omid")
        with self.assertRaises(ValueError):
            self.edu.enroll("s1", "uni_province_001", EducationLevel.BACHELOR, major=Major.COMPUTER_SCIENCE)
        alerts = self.edu.pop_announcements("en")
        self.assertTrue(any(a["aria-live"] == "assertive" and a["event_key"] == "edu_enroll_rejected" for a in alerts))

    def test_full_progression_elementary_to_phd_across_province_and_state(self) -> None:
        student = self.edu.register_student("s_phd", "Sara", energy=95.0, stress=10.0)

        def finish_level(level: EducationLevel, inst_id: str, **kwargs) -> None:
            self.edu.enroll("s_phd", inst_id, level, **kwargs)
            for _ in range(MIN_TERMS_REQUIRED[level]):
                self.edu.record_attendance("s_phd", present=True)
                self.edu.study("s_phd", hours=2.0)
                self.edu.rest("s_phd")
                self.edu.complete_term("s_phd", forced_score=92.0)
            if level == EducationLevel.MASTER:
                self.edu.defend_master_thesis("s_phd", "Accessible Urban Simulation Models")
            if level == EducationLevel.PHD:
                self.edu.pass_phd_comprehensive_exam("s_phd")
                self.edu.record_phd_research("s_phd", "1,000-region empirical evaluation")
                self.edu.publish_phd_paper("s_phd", "Bilingual Screen-Reader Interfaces in Simulators")
                self.edu.defend_phd_dissertation("s_phd", "Nationwide Accessible Digital Twin Architecture")
            deg = self.edu.graduate("s_phd")
            self.assertEqual(deg.level, level)
            self.assertEqual(deg.standing, AcademicStanding.HONORS)

        finish_level(EducationLevel.ELEMENTARY, "elm_province_001")
        finish_level(EducationLevel.MIDDLE_SCHOOL, "mid_province_150")
        finish_level(
            EducationLevel.HIGH_SCHOOL,
            "hs_state_042",
            track=HighSchoolTrack.MATH_PHYSICS,
        )
        finish_level(EducationLevel.ASSOCIATE, "tech_state_250", major=Major.COMPUTER_SCIENCE)
        finish_level(EducationLevel.BACHELOR, "uni_province_333", major=Major.COMPUTER_SCIENCE)
        finish_level(EducationLevel.MASTER, "uni_state_400", major=Major.COMPUTER_SCIENCE)
        finish_level(EducationLevel.PHD, "uni_state_500", major=Major.COMPUTER_SCIENCE)

        self.assertEqual(len(student.degrees), 7)
        self.assertTrue(self.edu.can_apply_for_career("s_phd", "software_engineer"))
        self.assertTrue(self.edu.can_apply_for_career("s_phd", "professor"))
        self.assertGreaterEqual(student.overall_gpa, 3.9)

    def test_weather_closure_in_specific_province_and_state(self) -> None:
        self.edu.register_student("s_snow", "Reza")
        self.edu.enroll("s_snow", "elm_state_003", EducationLevel.ELEMENTARY)
        self.edu.pop_announcements("fa")

        affected_state = self.edu.apply_weather_alert("blizzard", region_id="state_003", severity="severe")
        self.assertEqual(len(affected_state), 5)
        recorded = self.edu.record_attendance("s_snow", present=False)
        self.assertFalse(recorded)
        self.assertEqual(self.edu.students["s_snow"].attendance_days_total, 0)

        fa_msgs = self.edu.pop_announcements("fa")
        self.assertTrue(any(m["aria-live"] == "assertive" and "تعطیل" in m["message"] for m in fa_msgs))
        self.assertTrue(any(m["sound_key"] == "edu_alert_closure" for m in fa_msgs))

        reopened = self.edu.clear_weather_closures(region_id="state_003")
        self.assertEqual(reopened, 5)

        affected_prov = self.edu.apply_weather_alert("storm", region_id="province_200", severity="severe")
        self.assertEqual(len(affected_prov), 5)

    def test_compact_json_save_load_round_trip(self) -> None:
        self.edu.register_student("s_save", "Nima")
        self.edu.enroll("s_save", "elm_state_101", EducationLevel.ELEMENTARY)
        self.edu.study("s_save", hours=3.0)
        self.edu.complete_term("s_save", forced_score=88.0)
        self.edu.apply_weather_alert("snow", region_id="province_003", severity="severe")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edu_save.json"
            self.edu.save_json(path)
            loaded = EducationSystem.load_json(path)
            self.assertEqual(loaded.schema_version, SCHEMA_VERSION)
            self.assertEqual(loaded.seed, self.edu.seed)
            self.assertEqual(loaded.get_national_summary()["total_regions"], TOTAL_REGIONS)
            self.assertEqual(
                loaded.students["s_save"].overall_gpa,
                self.edu.students["s_save"].overall_gpa,
            )
            self.assertTrue(loaded.institutions["elm_province_003"].is_closed)
            self.assertFalse(loaded.institutions["elm_province_001"].is_closed)


if __name__ == "__main__":
    unittest.main()
