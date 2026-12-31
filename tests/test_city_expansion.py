"""Unit tests for Package 05: city_expansion_municipal (Sections A–I)."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import tempfile
import unittest

from city_expansion_municipal import (
    AccessibilityAnnouncement,
    CharacterProfile,
    CityExpansionState,
    DepartmentType,
    DevelopmentTimeline,
    ExecutionStage,
    ExpansionBoundary,
    GrowthZone,
    ImpactAnalyzer,
    LocalEvent,
    LocalizedText,
    MasterPlan,
    Municipality,
    NPCDeveloperCompany,
    NPCDeveloperEngine,
    NeighborhoodMetricsSnapshot,
    NullRealEstateMarketAdapter,
    NullUrbanPlanningAdapter,
    PUBLIC_WORKS_CATALOG,
    ParcelCondition,
    PlanHorizon,
    PrivateProject,
    PrivateProjectKind,
    PrivateProjectStatus,
    ProjectStatus,
    PublicSpace,
    PublicSpaceManager,
    PublicSpaceType,
    PublicWorkType,
    RenewalPlan,
    RenewalStatus,
    RenewalTarget,
    RenewalType,
    ResourceBoundError,
    ResourceBoundGuard,
    ResourcePool,
    SCHEMA_VERSION,
    SatelliteTownship,
    SpaceAmenities,
    TenderBid,
    TimelineEntry,
    TransitLinkage,
    UrbanRenewalManager,
    ZoneType,
    apply_delta,
    compute_delta,
    create_public_work,
    locale_dir,
    run_east_meadow_simulation,
)
from city_expansion_municipal.cli import handle_choice, render_menu


class TestMasterPlan(unittest.TestCase):
    def test_master_plan_boundary_zones_and_population_forecast(self) -> None:
        adapter = NullUrbanPlanningAdapter({"P-1": {"parcel_id": "P-1", "zone_type": "vacant"}})
        boundary = ExpansionBoundary(
            "b1", LocalizedText("UGB", "محدوده"), Decimal("500.00"), Decimal("700.00"), date(2026, 1, 1)
        )
        mp = MasterPlan("mp1", LocalizedText("Paradise", "پردیس"), boundary, base_population=30000)

        zone = GrowthZone(
            "z1",
            LocalizedText("South Field", "مزرعه جنوبی"),
            ZoneType.RESIDENTIAL,
            PlanHorizon.SHORT,
            Decimal("100.00"),
            target_population=4000,
            parcel_ids=["P-1"],
        )
        mp.add_growth_zone(zone, planning_adapter=adapter)
        self.assertEqual(adapter.get_parcel("P-1")["zone_type"], "residential")
        self.assertEqual(mp.boundary.area_hectares, Decimal("600.00"))

        # Fringe zone does not consume UGB cap
        fringe = GrowthZone(
            "z_fringe",
            LocalizedText("Outer Fringe", "حاشیه بیرونی"),
            ZoneType.INDUSTRIAL,
            PlanHorizon.LONG,
            Decimal("250.00"),
            target_population=1500,
            is_fringe=True,
        )
        mp.add_growth_zone(fringe)
        self.assertEqual(mp.boundary.area_hectares, Decimal("600.00"))
        self.assertEqual(len(mp.list_fringe_zones()), 1)

        mp.add_satellite_township(
            SatelliteTownship(
                "st1",
                LocalizedText("West Town", "شهرک غرب"),
                Decimal("12.00"),
                7000,
                PlanHorizon.MEDIUM,
                estimated_budget=Decimal("5000000.00"),
            )
        )
        mp.add_transit_linkage(
            TransitLinkage("tl1", LocalizedText("Metro Ext", "توسعه مترو"), "z1", "metro", 2000, ["school", "hospital"])
        )
        self.assertIn("tl1", mp.growth_zones["z1"].linked_transit_ids)

        fc = mp.forecast_population_needs(PlanHorizon.SHORT, Decimal("0.05"), years=3)
        self.assertGreater(fc.projected_population, 30000)
        self.assertGreater(fc.housing_units_needed, 0)
        self.assertGreater(fc.schools_needed, 0)
        self.assertGreater(fc.hospitals_needed, 0)
        self.assertGreater(fc.transit_capacity_per_hour_needed, 0)


class TestUrbanRenewal(unittest.TestCase):
    def test_detection_relocation_and_value_lift(self) -> None:
        market = NullRealEstateMarketAdapter(land_values={"old_q": Decimal("200.00")})
        mgr = UrbanRenewalManager()
        mgr.register_target(
            RenewalTarget(
                "t_good", "P-10", "old_q", LocalizedText("Good Tower", "برج سالم"),
                ParcelCondition.GOOD, Decimal("500000.00"), 30, Decimal("85.00"),
            )
        )
        det = mgr.register_target(
            RenewalTarget(
                "t_det", "P-11", "old_q", LocalizedText("Old Row", "بافت فرسوده"),
                ParcelCondition.DETERIORATED, Decimal("400000.00"), 40, Decimal("25.00"),
            )
        )
        candidates = mgr.detect_candidates("old_q")
        self.assertEqual([c.target_id for c in candidates], ["t_det"])

        mgr.create_plan(
            RenewalPlan(
                "rp1", det.target_id, "old_q", RenewalType.BUILDING,
                LocalizedText("Row Renovation", "نوسازی بافت"),
                Decimal("150000.00"), "ctr_1", 60, date(2026, 4, 1), Decimal("20.00"),
            )
        )
        rel = mgr.relocate_residents("rp1", "rel1", "north_q", Decimal("500.00"), date(2026, 4, 1))
        self.assertEqual(rel.total_stipend, Decimal("20000.00"))
        mgr.start_plan("rp1")
        completed = mgr.complete_plan("rp1", date(2026, 6, 1), market_adapter=market)
        self.assertEqual(completed.status, RenewalStatus.COMPLETED)
        self.assertEqual(completed.actual_value_lift, Decimal("80000.00"))
        self.assertTrue(mgr.relocations["rel1"].returned)
        self.assertEqual(det.condition, ParcelCondition.GOOD)
        self.assertEqual(market.get_land_value("old_q"), Decimal("80200.00"))
        self.assertEqual(len(mgr.quality_log), 1)


class TestPublicWorks16Types(unittest.TestCase):
    def test_all_16_public_work_types_exist_and_instantiate(self) -> None:
        self.assertEqual(len(PublicWorkType), 16)
        self.assertEqual(len(PUBLIC_WORKS_CATALOG), 16)
        for wt in PublicWorkType:
            proj = create_public_work(f"pw_{wt.value}", wt, "east_meadow")
            self.assertIsInstance(proj.budget, Decimal)
            self.assertGreater(proj.budget, Decimal("0.00"))
            self.assertGreater(proj.duration_days, 0)
            self.assertGreater(proj.workforce, 0)
            self.assertTrue(proj.name.en)
            self.assertTrue(proj.name.fa)


class TestMunicipalityWorkflow(unittest.TestCase):
    def test_tender_contract_progress_payment_handover_archive_decimal(self) -> None:
        muni = Municipality(LocalizedText("Paradise", "پردیس"), Decimal("1000000.00"))
        self.assertEqual(len(muni.departments), 5)
        self.assertIn(DepartmentType.URBAN_DEVELOPMENT_ORG.value, muni.departments)

        p1 = muni.register_project(create_public_work("p1", PublicWorkType.LIBRARY, "nb1", priority=2))
        p2 = muni.register_project(create_public_work("p2", PublicWorkType.BIKE_LANE, "nb1", priority=1))
        ordered = muni.prioritize_projects()
        self.assertEqual(ordered[0].project_id, p2.project_id)

        muni.open_tender("t1", p1.project_id, date(2026, 2, 1))
        muni.submit_bid("t1", TenderBid("c1", "Alpha Build", Decimal("320000.00"), 100, Decimal("90.00")))
        muni.submit_bid("t1", TenderBid("c2", "Beta Build", Decimal("335000.00"), 105, Decimal("75.00")))
        contract = muni.award_tender_and_sign_contract("t1", "cnt1", date(2026, 2, 5))
        self.assertEqual(contract.contractor_id, "c1")
        self.assertEqual(contract.contract_amount, Decimal("320000.00"))

        p1.advance_progress(Decimal("50.00"))
        cert = muni.submit_progress_payment_certificate(
            "cert1", "cnt1", Decimal("50.00"), date(2026, 3, 20), retention_pct=Decimal("5.00")
        )
        # 50% of 320,000 = 160,000 gross; less 5% retention = 152,000.00
        self.assertEqual(cert.gross_amount, Decimal("160000.00"))
        self.assertEqual(cert.net_payable, Decimal("152000.00"))
        muni.approve_progress_payment_certificate("cert1", date(2026, 3, 22))
        self.assertEqual(muni.capital_budget, Decimal("848000.00"))
        self.assertEqual(contract.paid_to_date, Decimal("152000.00"))

        p1.advance_progress(Decimal("50.00"))
        archived = muni.handover_and_archive_project("p1", date(2026, 5, 15))
        self.assertEqual(p1.status, ProjectStatus.ARCHIVED)
        self.assertEqual(archived["project_id"], "p1")
        self.assertIn("p1", muni.archive)

        fin = muni.financial_report()
        self.assertEqual(fin.total_disbursed, Decimal("152000.00"))
        perf = muni.performance_report()
        self.assertEqual(perf.archived_projects, 1)


class TestPublicSpacesFootfall(unittest.TestCase):
    def test_footfall_varies_by_time_weather_and_event(self) -> None:
        mgr = PublicSpaceManager()
        park = mgr.add_space(
            PublicSpace(
                "sp1", PublicSpaceType.NEIGHBORHOOD_PARK,
                LocalizedText("Central Park", "پارک مرکزی"), "nb1",
                base_capacity=200,
                amenities=SpaceAmenities(seating_areas=10, public_restrooms=2, childrens_playground=True, lighting=True),
                maintenance_level=Decimal("90.00"),
            )
        )
        mgr.schedule_event(
            "sp1", LocalEvent("e1", LocalizedText("Fair", "جشنواره"), date(2026, 5, 1), "festival", Decimal("1.50"))
        )
        evening_clear = park.estimate_footfall(hour_of_day=18, weather="clear", is_weekend=True, event_active=True)
        night_storm = park.estimate_footfall(hour_of_day=2, weather="storm", is_weekend=False, event_active=False)
        self.assertGreater(evening_clear, night_storm)
        self.assertGreater(evening_clear, 0)


class TestImpactAnalyzer(unittest.TestCase):
    def test_before_after_report_decimal(self) -> None:
        ia = ImpactAnalyzer()
        ia.initialize_neighborhood(
            NeighborhoodMetricsSnapshot(
                "nb1", "before", Decimal("300.00"), Decimal("500.00"), Decimal("100.00"),
                1000, 400, Decimal("70.00"), 0, 200, Decimal("30.00"), 180, Decimal("40.00"),
            )
        )
        ia.apply_project_impact(
            "nb1", "after",
            land_value_delta=Decimal("100.00"),
            rent_delta=Decimal("120.00"),
            cost_of_living_delta=Decimal("4.25"),
            migration_population=300,
            new_housing_units=100,
            construction_jobs_added=40,
            permanent_jobs_added=50,
            service_capacity_boost=Decimal("20.00"),
        )
        rep = ia.before_after_report("nb1")
        self.assertEqual(rep.land_value_delta, Decimal("100.00"))
        self.assertEqual(rep.rent_delta, Decimal("120.00"))
        self.assertEqual(rep.population_delta, 300)
        self.assertEqual(rep.total_jobs_delta, 90)
        self.assertEqual(rep.service_capacity_delta, Decimal("20.00"))


class TestNPCDevelopers(unittest.TestCase):
    def test_success_and_underfunded_bankruptcy(self) -> None:
        eng = NPCDeveloperEngine()
        eng.register_company(
            NPCDeveloperCompany("c_rich", LocalizedText("Solid Dev", "سازنده معتبر"), Decimal("1000000.00"), reputation=Decimal("85.00"))
        )
        eng.register_company(
            NPCDeveloperCompany("c_poor", LocalizedText("Weak Dev", "سازنده ضعیف"), Decimal("50000.00"), reputation=Decimal("50.00"))
        )
        eng.launch_project(
            PrivateProject(
                "pr_ok", "c_rich", "nb1", "EM-1", PrivateProjectKind.RESIDENTIAL_COMPLEX,
                LocalizedText("Tower A", "برج الف"), Decimal("100000.00"), Decimal("400000.00"),
                Decimal("700000.00"), 60,
            ),
            date(2026, 3, 1),
        )
        eng.launch_project(
            PrivateProject(
                "pr_fail", "c_poor", "nb1", "EM-2", PrivateProjectKind.COMMERCIAL_CENTER,
                LocalizedText("Mall B", "مرکز ب"), Decimal("50000.00"), Decimal("300000.00"),
                Decimal("400000.00"), 10,
            ),
            date(2026, 3, 1),
        )
        eng.advance_autonomous_tick(Decimal("50.00"))
        eng.advance_autonomous_tick(Decimal("50.00"))
        self.assertEqual(eng.projects["pr_ok"].status, PrivateProjectStatus.COMPLETED)
        self.assertEqual(eng.projects["pr_fail"].status, PrivateProjectStatus.BANKRUPT)
        self.assertTrue(eng.companies["c_poor"].bankrupt)


class TestResourceBoundAndOfflineTimeline(unittest.TestCase):
    def test_resource_bound_guard_blocks_unfunded_build(self) -> None:
        pool = ResourcePool(budget=Decimal("1000.00"), materials={"steel": 2}, workforce=3)
        with self.assertRaises(ResourceBoundError):
            ResourceBoundGuard.validate_and_reserve(
                pool, Decimal("50000.00"), {"steel": 20}, 15, project_label="Unfunded Bridge"
            )
        # Pool must remain untouched when blocked
        self.assertEqual(pool.budget, Decimal("1000.00"))
        self.assertEqual(pool.materials["steel"], 2)
        self.assertEqual(pool.workforce, 3)

    def test_offline_away_report_and_opening(self) -> None:
        tl = DevelopmentTimeline(current_date=date(2026, 1, 1))
        tl.add_entry(
            TimelineEntry(
                "e1", "p1", "nb1", ExecutionStage.CONSTRUCTION,
                date(2026, 1, 1), date(2026, 1, 31),
            )
        )
        tl.record_delay("e1", 5, LocalizedText("Rain delay", "تأخیر بارندگی"))
        away = tl.advance_offline(date(2026, 2, 10))
        self.assertEqual(away.days_elapsed, 40)
        self.assertEqual(away.projects_completed, 1)
        self.assertEqual(away.delayed_projects, 1)
        self.assertIn("40", away.summary.en)
        self.assertIn("40", away.summary.fa)


class TestPersistenceAccessibilityAndDemo(unittest.TestCase):
    def test_east_meadow_simulation_delta_json_and_roundtrip(self) -> None:
        sim = run_east_meadow_simulation(locale="en")
        state: CityExpansionState = sim["state"]
        self.assertEqual(state.schema_version, SCHEMA_VERSION)
        self.assertEqual(state.schema_version, 1)
        # Characters sighted by default
        self.assertFalse(state.player.is_blind)

        # Save / load round-trip
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/save.json"
            state.save_json(path)
            loaded = CityExpansionState.load_json(path)
            self.assertEqual(loaded.to_dict(), state.to_dict())

        # Delta diff & apply round-trip
        baseline = state.to_dict()
        state.resources.budget = Decimal("999.99")
        delta = compute_delta(baseline, state.to_dict())
        self.assertIn("resources", delta)
        rebuilt = CityExpansionState.from_delta(baseline, delta)
        self.assertEqual(rebuilt.resources.budget, Decimal("999.99"))
        self.assertEqual(rebuilt.to_dict(), state.to_dict())

        # Before/after measurable impact
        rep = sim["before_after_report"]
        self.assertGreater(rep.land_value_delta, Decimal("0.00"))
        self.assertGreater(rep.rent_delta, Decimal("0.00"))
        self.assertGreater(rep.population_delta, 0)
        self.assertGreater(rep.total_jobs_delta, 0)
        self.assertGreater(rep.service_capacity_delta, Decimal("0.00"))

    def test_bilingual_rtl_ltr_aria_live_and_sighted_default(self) -> None:
        self.assertEqual(locale_dir("en"), "ltr")
        self.assertEqual(locale_dir("fa"), "rtl")

        profile = CharacterProfile("u1", "Omid")
        self.assertFalse(profile.is_blind)

        ann = AccessibilityAnnouncement(
            LocalizedText("Project opened", "پروژه افتتاح شد"), politeness="assertive"
        )
        en_out = ann.render("en")
        fa_out = ann.render("fa")
        self.assertIn('dir="ltr"', en_out)
        self.assertIn('aria-live="assertive"', en_out)
        self.assertIn('dir="rtl"', fa_out)
        self.assertIn('aria-live="assertive"', fa_out)

        sim = run_east_meadow_simulation(locale="fa")
        menu_fa = render_menu("fa")
        self.assertIn('dir="rtl"', menu_fa)
        self.assertIn('aria-live="polite"', menu_fa)
        out, new_loc = handle_choice("6", sim, "fa")
        self.assertEqual(new_loc, "en")
        self.assertIn('dir="ltr"', out)


if __name__ == "__main__":
    unittest.main()
