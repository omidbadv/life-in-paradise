"""Comprehensive unittest suite for ecology_protection_policy (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
import json
import os
import sys
import unittest

# Support running both from repo root and from inside ecology_protection_policy/
_PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_PKG_DIR)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ecology_protection_policy import (  # noqa: E402
    SCHEMA_VERSION,
    CharacterProfile,
    EcologyAdapterHub,
    EcologyProtectionPolicyState,
    EnvironmentalJobId,
    InstitutionType,
    LawDomain,
    NPCRanger,
    PollutionSource,
    ProtectedAreaType,
    ProtectedSpeciesRecord,
    ResourceCategory,
    RestorationType,
    get_aria_live,
    get_dir,
    money,
    run_acceptance_demo,
    t,
    wrap_accessible_line,
)
from ecology_protection_policy.cli import handle_choice, main as cli_main, render_menu  # noqa: E402


class TestEcologyProtectionPolicy(unittest.TestCase):
    def setUp(self) -> None:
        self.state = EcologyProtectionPolicyState()

    # Section A: Institutions & Decimal budgets
    def test_institutions_and_decimal_budgets(self) -> None:
        reg = self.state.institutions
        types = {inst.institution_type for inst in reg.institutions.values()}
        self.assertEqual(len(types), 5)
        self.assertIn(InstitutionType.PROTECTION_AGENCY, types)
        self.assertIn(InstitutionType.PROVINCIAL_DEPARTMENT, types)
        self.assertIn(InstitutionType.WILDLIFE_CENTER, types)
        self.assertIn(InstitutionType.NATURAL_RESOURCES_ORG, types)
        self.assertIn(InstitutionType.MONITORING_CENTER, types)

        epa = reg.get("epa_national")
        self.assertIsNotNone(epa)
        assert epa is not None
        self.assertIsInstance(epa.conservation_budget, Decimal)
        before = epa.remaining_budget()
        epa.allocate_funds(Decimal("12500.50"))
        self.assertEqual(epa.remaining_budget(), before - Decimal("12500.50"))
        epa.add_revenue(Decimal("2500.50"))
        self.assertEqual(epa.remaining_budget(), before - Decimal("10000.00"))
        with self.assertRaises(ValueError):
            epa.allocate_funds(Decimal("99999999.00"))

        rep = reg.generate_regional_report(
            region="north_valley",
            tick=1,
            compliance_score=Decimal("82.00"),
            conservation_score=Decimal("76.00"),
            monitoring_coverage_pct=Decimal("88.00"),
        )
        self.assertEqual(rep.overall_score(), Decimal("82.00"))

    # Section B: All 6 Protected Area Types
    def test_six_protected_area_types_and_capacity(self) -> None:
        areas = list(self.state.protected_areas.areas.values())
        types = {a.area_type for a in areas}
        expected = set(ProtectedAreaType)
        self.assertEqual(len(expected), 6)
        self.assertEqual(types, expected)

        sanctuary = self.state.protected_areas.get("pa_wildlife_sanctuary")
        assert sanctuary is not None
        self.assertTrue(sanctuary.admit_visitors(100))
        self.assertFalse(sanctuary.admit_visitors(50))  # cap is 120
        sanctuary.release_visitors(40)
        self.assertEqual(sanctuary.current_visitors, 60)
        sanctuary.assign_ranger(NPCRanger("rng_99", "Ali", "west_gate", Decimal("90.00")))
        sanctuary.add_species(
            ProtectedSpeciesRecord("sp_eagle", "Mountain Eagle", "عقاب کوهستان", 15, 30, "vulnerable")
        )
        sanctuary.link_restoration_project("rest_habitat")
        self.assertIn("rest_habitat", sanctuary.linked_restoration_ids)

    # Section C: All 6 Resource Categories & Quota Enforcement
    def test_six_natural_resources_and_quota(self) -> None:
        reserves = list(self.state.resources.reserves.values())
        cats = {r.category for r in reserves}
        expected = set(ResourceCategory)
        self.assertEqual(len(expected), 6)
        self.assertEqual(cats, expected)

        forest = self.state.resources.get("res_forest")
        assert forest is not None
        ok = forest.extract(1, "sawmill_01", Decimal("200.00"), "permitted harvest")
        self.assertTrue(ok["allowed"])
        blocked = forest.extract(1, "sawmill_01", Decimal("100.00"), "over quota")
        self.assertFalse(blocked["allowed"])
        self.assertEqual(blocked["reason"], "quota_exceeded")
        self.assertEqual(len(forest.consumption_log), 2)

        stock_before = forest.stock
        forest.set_regeneration_program(True)
        forest.tick()
        self.assertGreater(forest.stock, stock_before)
        self.assertEqual(forest.extracted_this_tick, Decimal("0.00"))

    # Section D: Laws, Permits, EIA, Inspections, Decimal Fines, Remediation
    def test_laws_permits_eia_fines_and_remediation(self) -> None:
        domains = {law.domain for law in self.state.laws.laws.values()}
        self.assertEqual(domains, set(LawDomain))

        eia_bad = self.state.laws.run_eia(
            "eia_1", "fac_x", "central_basin",
            Decimal("30.00"), Decimal("20.00"), Decimal("10.00"),
            mitigation_plan_present=False,
        )
        self.assertFalse(eia_bad.approved)

        eia_good = self.state.laws.run_eia(
            "eia_2", "fac_y", "central_basin",
            Decimal("15.00"), Decimal("10.00"), Decimal("5.00"),
            mitigation_plan_present=True,
        )
        self.assertTrue(eia_good.approved)

        permit = self.state.laws.issue_permit(
            "perm_1", "fac_y", "industrial", "central_basin", Decimal("60.00"), 1, eia=eia_good
        )
        self.assertTrue(permit.active)

        vio = self.state.laws.inspect(2, "fac_y", "law_emissions", "central_basin", Decimal("85.00"))
        self.assertIsNotNone(vio)
        assert vio is not None
        # base_fine 7500 + (85 - 60) * 400 = 17500.00
        self.assertEqual(vio.fine_amount, Decimal("17500.00"))
        collected = self.state.laws.collect_fine(vio.violation_id)
        self.assertEqual(collected, Decimal("17500.00"))
        self.state.laws.start_remediation(vio.violation_id, "scrubber install")
        self.assertEqual(vio.remediation_status, "in_progress")
        self.state.laws.complete_remediation(vio.violation_id, "verified")
        self.assertEqual(vio.remediation_status, "completed")

        law = self.state.laws.laws["law_emissions"]
        old_ver = law.version
        law.revise(3, Decimal("50.00"), "Tighter fictional cap.", "سقف سخت‌گیرانه‌تر.")
        self.assertEqual(law.version, old_ver + 1)
        self.assertEqual(len(law.revisions), 2)

    # Section E: 4 Pollution Indices & Regional Comparison
    def test_monitoring_four_indices_and_comparison(self) -> None:
        mon = self.state.monitoring
        zone = mon.get_zone("central_basin")
        assert zone is not None
        self.assertIsInstance(zone.air_quality_index, Decimal)
        self.assertIsInstance(zone.water_quality_index, Decimal)
        self.assertIsInstance(zone.soil_quality_index, Decimal)
        self.assertIsInstance(zone.noise_pollution_index, Decimal)

        ranking = mon.compare_regions()
        self.assertEqual(len(ranking), 4)
        self.assertGreaterEqual(
            Decimal(ranking[0]["overall_health"]),
            Decimal(ranking[-1]["overall_health"]),
        )
        proj = mon.compute_policy_effect("central_basin", Decimal("50.00"))
        self.assertGreater(Decimal(proj["projected_air_quality"]), zone.air_quality_index)

    # Section F: All 10 Restoration Project Types & Measured Improvement
    def test_ten_restoration_types_and_improvement(self) -> None:
        projects = list(self.state.restoration.projects.values())
        types = {p.project_type for p in projects}
        self.assertEqual(len(RestorationType), 10)
        self.assertEqual(types, set(RestorationType))

        wetland = self.state.restoration.get("rest_wetland")
        assert wetland is not None
        wetland.hire_workers(10)
        gains = wetland.tick()
        self.assertGreater(gains["water"], Decimal("0.00"))
        self.assertGreater(wetland.progress_pct, Decimal("0.00"))
        self.assertGreater(wetland.spent_budget, Decimal("0.00"))

    # Section G: Green Policies, Taxes, Incentives, Leaderboard, Annual Report
    def test_green_policies_taxes_leaderboard_and_report(self) -> None:
        gp = self.state.green_policies
        self.assertEqual(len(gp.policies), 7)
        tax = gp.assess_green_tax("city_paradise", Decimal("10000.00"), Decimal("3.50"))
        self.assertEqual(tax, Decimal("350.00"))
        paid = gp.disburse_incentive("city_paradise", Decimal("5000.00"))
        self.assertEqual(paid, Decimal("5000.00"))
        board = gp.leaderboard()
        self.assertEqual(len(board), 3)
        self.assertGreaterEqual(
            Decimal(board[0]["green_index"]),
            Decimal(board[-1]["green_index"]),
        )
        report = gp.generate_annual_report(2026, total_fines_collected=Decimal("1000.00"))
        self.assertEqual(report.year, 2026)
        self.assertEqual(report.total_green_taxes, Decimal("350.00"))

    # Section H: All 11 Environmental Job Roles
    def test_eleven_environmental_job_roles(self) -> None:
        roles = self.state.jobs.list_roles()
        self.assertEqual(len(roles), 11)
        role_ids = {r.role_id for r in roles}
        self.assertEqual(role_ids, set(EnvironmentalJobId))
        for role in roles:
            self.assertIsInstance(role.monthly_salary, Decimal)
            self.assertGreater(role.salary_for_level(3), role.monthly_salary)
            self.assertTrue(role.title_en)
            self.assertTrue(role.title_fa)

    # Section I: Full Acceptance Demo
    def test_acceptance_demo_end_to_end(self) -> None:
        res = run_acceptance_demo()
        self.assertEqual(res["schema_version"], SCHEMA_VERSION)
        self.assertFalse(res["character_is_blind"])
        self.assertTrue(res["roundtrip_ticks_match"])
        self.assertTrue(res["roundtrip_fines_match"])
        self.assertTrue(res["factory_compliance"]["violation_issued"])
        self.assertGreater(Decimal(res["factory_compliance"]["fine_collected"]), Decimal("0.00"))
        self.assertLess(
            Decimal(res["factory_compliance"]["post_remediation_emissions"]),
            Decimal(res["factory_compliance"]["pre_remediation_emissions"]),
        )
        self.assertGreater(
            Decimal(res["restoration"]["habitat_health_after"]),
            Decimal(res["restoration"]["habitat_health_before"]),
        )
        self.assertGreaterEqual(
            res["restoration"]["silver_fox_after"],
            res["restoration"]["silver_fox_before"],
        )
        # Verify air/water/soil improved post-remediation
        for metric in ("central_air", "central_water", "central_soil"):
            before_s, after_s = res["factory_compliance"][metric].split(" -> ")
            self.assertGreater(Decimal(after_s), Decimal(before_s))

    # Delta JSON round-trip & schema_version=1
    def test_delta_json_roundtrip_and_schema_guard(self) -> None:
        base = EcologyProtectionPolicyState()
        mod = EcologyProtectionPolicyState.from_dict(base.to_dict())
        mod.monitoring.register_source(
            PollutionSource("src_test", "Test Mill", "کارگاه آزمایشی", "central_basin", "factory", air_emission=Decimal("20.00"))
        )
        mod.tick()
        delta_raw = mod.save_delta_json(base)
        parsed = json.loads(delta_raw)
        self.assertEqual(parsed["schema_version"], 1)
        restored = EcologyProtectionPolicyState.load_delta_json(base, delta_raw)
        self.assertEqual(restored.tick_count, 1)
        self.assertIn("src_test", restored.monitoring.sources)

        bad_payload = json.dumps({"schema_version": 99, "delta": {}})
        with self.assertRaises(ValueError):
            EcologyProtectionPolicyState.load_delta_json(base, bad_payload)

    # Bilingual fa/en, dir="rtl"/"ltr", aria-live, sighted-by-default
    def test_bilingual_rtl_ltr_aria_and_sighted_default(self) -> None:
        self.assertEqual(get_dir("en"), "ltr")
        self.assertEqual(get_dir("fa"), "rtl")
        self.assertEqual(get_aria_live("info"), "polite")
        self.assertEqual(get_aria_live("violation"), "assertive")
        self.assertEqual(get_aria_live("spike"), "assertive")

        fa_line = wrap_accessible_line(t("violation_alert", "fa", entity="X", metric="air", value=90, limit=60, fine=1000), "fa", "violation")
        self.assertIn('dir="rtl"', fa_line)
        self.assertIn('aria-live="assertive"', fa_line)

        en_menu = render_menu("en")
        fa_menu = render_menu("fa")
        self.assertIn('dir="ltr"', en_menu)
        self.assertIn('dir="rtl"', fa_menu)

        char = CharacterProfile("c1", "Sara")
        self.assertFalse(char.is_blind)

    # CLI keyboard flow & adapter hooks
    def test_cli_and_adapter_hooks(self) -> None:
        outputs: list[str] = []
        inputs = iter(["1", "l", "t", "0"])
        rc = cli_main(lang="en", input_fn=lambda _p: next(inputs), output_fn=outputs.append, state=self.state)
        self.assertEqual(rc, 0)
        self.assertEqual(self.state.tick_count, 1)
        self.assertTrue(any('dir="rtl"' in o for o in outputs))

        out, lang, done = handle_choice(self.state, "9", "en")
        self.assertFalse(done)
        self.assertEqual(lang, "en")
        self.assertIn("Environmental Specialist", out)

        called = {"restored": False}
        hub = EcologyAdapterHub()
        hub.natural_biomes.on_habitat_restored = lambda a, r, i: (called.__setitem__("restored", True) or {"ok": True})
        self.state.adapters = hub
        proj = self.state.restoration.get("rest_habitat")
        assert proj is not None
        proj.hire_workers(10)
        self.state.tick()
        self.assertTrue(called["restored"])
        self.assertEqual(money("10.005"), Decimal("10.01"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
