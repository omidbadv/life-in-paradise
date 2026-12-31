"""Comprehensive unittest suite for Package 06: property_business_integration."""

from __future__ import annotations

import os
import tempfile
import unittest
from decimal import Decimal

from property_business_integration import (
    COMPLEX_TYPES,
    DEFAULT_MISSION_SPECS,
    HOTEL_TYPES,
    PROPERTY_BUSINESS_TYPES,
    SCHEMA_VERSION,
    AssetPortfolio,
    CharacterProfile,
    CompanyProject,
    ComplexUnit,
    ConstructionCompany,
    EcosystemBridge,
    GuardViolation,
    HospitalityProperty,
    HotelRoom,
    I18nManager,
    IntegrityGuards,
    LargeComplex,
    ManagementContext,
    MissionTracker,
    ParcelRecord,
    PropertyAsset,
    PropertyBusinessInstance,
    PropertyManagementCLI,
    TenderOffer,
    UrbanPlatformAdapters,
    apply_delta,
    compute_delta,
    dumps_json,
    load_state_file,
    loads_json,
    run_acceptance_scenario,
    run_benchmarks,
    save_state_file,
)


class TestI18nAndDefaults(unittest.TestCase):
    def test_character_sighted_by_default(self) -> None:
        ch = CharacterProfile("p1", "Omid")
        self.assertFalse(ch.is_blind)
        self.assertEqual(ch.direction, "ltr")

    def test_bilingual_rtl_ltr_and_aria_live(self) -> None:
        i18n = I18nManager("en")
        self.assertEqual(i18n.direction, "ltr")
        note = i18n.toggle_locale()
        self.assertEqual(i18n.locale, "fa")
        self.assertEqual(i18n.direction, "rtl")
        self.assertEqual(note.aria_live, "polite")
        self.assertIn('dir="rtl"', note.to_html_attr())
        self.assertIn('aria-live="polite"', note.to_html_attr())


class TestPersistenceAndDelta(unittest.TestCase):
    def test_decimal_json_roundtrip_and_delta(self) -> None:
        base = {"schema_version": SCHEMA_VERSION, "cash": Decimal("1000.50"), "meta": {"a": 1, "b": 2}, "drop": "x"}
        updated = {"schema_version": SCHEMA_VERSION, "cash": Decimal("1250.75"), "meta": {"a": 1, "b": 9}, "add": "y"}
        delta = compute_delta(base, updated)
        rebuilt = apply_delta(base, delta)
        self.assertEqual(rebuilt, updated)

        encoded = dumps_json(rebuilt)
        decoded = loads_json(encoded)
        self.assertIsInstance(decoded["cash"], Decimal)
        self.assertEqual(decoded["cash"], Decimal("1250.75"))

    def test_save_and_load_state_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "state.json")
            save_state_file(path, {"balance": Decimal("99999.99"), "name": "تست"})
            loaded = load_state_file(path)
            self.assertEqual(loaded["balance"], Decimal("99999.99"))
            self.assertEqual(loaded["name"], "تست")


class TestSectionACompanyFounding(unittest.TestCase):
    def test_full_company_lifecycle_and_concurrent_projects(self) -> None:
        co = ConstructionCompany(
            company_id="C1",
            name="Apex Builders",
            owner_id="p1",
            specialization="residential",
            hq_office="Main St",
            initial_capital=Decimal("1000000.00"),
        )
        co.register_in_economy("ACC-01")
        co.obtain_license("LIC-01", Decimal("2000.00"))
        co.lease_office("Tower A", Decimal("2500.00"))
        co.hire_staff("S1", "Ali", "manager", Decimal("4000.00"))
        co.hire_staff("S2", "Mina", "engineer", Decimal("3500.00"))
        co.purchase_equipment("E1", "Excavator", Decimal("45000.00"))
        co.expand_branch("Westside", Decimal("25000.00"))

        tender = TenderOffer("T1", "Bridge Repair", "City", Decimal("200000.00"), "public_works")
        co.receive_tender(tender)
        co.submit_bid("T1", Decimal("180000.00"))
        award = co.award_tender("T1")
        self.assertTrue(award["awarded"])

        co.start_project(CompanyProject("PR1", "Alpha", "P1", Decimal("150000.00"), Decimal("90000.00"), "2027-05-01"))
        co.start_project(CompanyProject("PR2", "Beta", "P2", Decimal("220000.00"), Decimal("140000.00"), "2027-08-01"))
        co.advance_project("PR1", Decimal("100.00"), Decimal("90000.00"))
        co.advance_project("PR2", Decimal("50.00"), Decimal("70000.00"))
        self.assertEqual(co.projects["PR1"].status, "completed")
        self.assertEqual(co.projects["PR2"].status, "active")

        pl = co.calculate_profit_loss()
        self.assertEqual(pl["monthly_payroll"], Decimal("7500.00"))
        self.assertEqual(pl["total_revenue"], Decimal("150000.00"))

        reloaded = ConstructionCompany.from_dict(loads_json(dumps_json(co.to_dict())))
        self.assertEqual(reloaded.bank_balance, co.bank_balance)
        self.assertEqual(len(reloaded.projects), 2)

        sale = co.sell_or_transfer("p2", Decimal("300000.00"))
        self.assertEqual(sale, Decimal("300000.00"))
        self.assertEqual(co.status, "sold")


class TestSectionBBusinessTypes(unittest.TestCase):
    def test_all_14_business_types_exist(self) -> None:
        self.assertEqual(len(PROPERTY_BUSINESS_TYPES), 14)
        expected = {
            "brokerage",
            "building_management",
            "property_investment",
            "housing_rental",
            "residential_complex_developer",
            "shopping_mall_management",
            "office_building_management",
            "building_maintenance",
            "renovation",
            "interior_design",
            "architecture",
            "mep_facilities_services",
            "materials_manufacturing",
            "building_fitout_equipment",
        }
        self.assertEqual(set(PROPERTY_BUSINESS_TYPES.keys()), expected)

    def test_business_instance_capital_validation(self) -> None:
        biz = PropertyBusinessInstance("B1", "brokerage", "Best Realty", "p1", Decimal("30000.00"))
        self.assertGreater(biz.estimate_annual_profit(Decimal("100000.00")), Decimal("0.00"))
        with self.assertRaises(ValueError):
            PropertyBusinessInstance("B2", "residential_complex_developer", "Too Small", "p1", Decimal("100.00"))


class TestSectionCLargeComplexes(unittest.TestCase):
    def test_all_6_complex_types_and_financials(self) -> None:
        self.assertEqual(len(COMPLEX_TYPES), 6)
        cx = LargeComplex("CX1", "Grand Plaza", "commercial_complex", "Downtown", "MGR1", ["S1", "S2"])
        cx.add_unit(ComplexUnit("U1", "office", Decimal("120"), Decimal("5000.00"), owner_id="O1"))
        cx.add_unit(ComplexUnit("U2", "office", Decimal("100"), Decimal("4000.00"), owner_id="O2"))
        cx.assign_tenant("U1", "T1")
        cx.record_shared_expense(Decimal("800.00"))
        cx.add_maintenance_service("Elevator", Decimal("300.00"))
        rep = cx.financial_report()
        self.assertEqual(rep["occupancy_rate_pct"], Decimal("50.00"))
        self.assertEqual(rep["monthly_rental_income"], Decimal("5000.00"))
        self.assertEqual(rep["net_operating_income"], Decimal("3900.00"))


class TestSectionDHospitality(unittest.TestCase):
    def test_all_6_hotel_types_and_dynamic_pricing(self) -> None:
        self.assertEqual(len(HOTEL_TYPES), 6)
        hotel = HospitalityProperty("H1", "Sea View Resort", "resort_lodge", "Coast", peak_season_multiplier=Decimal("1.50"))
        hotel.add_room(HotelRoom("R1", "suite", 3, Decimal("200.00")))
        self.assertEqual(hotel.get_effective_rate("R1"), Decimal("200.00"))
        hotel.is_peak_season = True
        self.assertEqual(hotel.get_effective_rate("R1"), Decimal("300.00"))

        res = hotel.book_room("R1", "Guest A", 2, 2)
        self.assertEqual(res.total_amount, Decimal("600.00"))
        hotel.check_in(res.reservation_id)
        hotel.check_out(res.reservation_id, Decimal("4.50"))
        hotel.complete_housekeeping("R1")
        hotel.record_restaurant_sale(Decimal("150.00"))

        res2 = hotel.book_room("R1", "Guest B", 1, 1)
        fee = hotel.cancel_reservation(res2.reservation_id, Decimal("10.00"))
        self.assertEqual(fee, Decimal("30.00"))
        self.assertEqual(hotel.total_revenue, Decimal("780.00"))
        self.assertEqual(hotel.cancellation_count, 1)


class TestSectionEAssetPortfolio(unittest.TestCase):
    def test_portfolio_profit_alerts_and_delegation(self) -> None:
        pf = AssetPortfolio()
        asset = PropertyAsset(
            "A1", "P1", "Office Unit", "office", "p1",
            appraised_value=Decimal("240000.00"),
            monthly_rental_income=Decimal("3000.00"),
            monthly_maintenance_cost=Decimal("400.00"),
            annual_tax_rate_pct=Decimal("1.20"),
            contract_id="L1",
            contract_end_date="2027-01-15",
            next_payment_due_date="2027-01-05",
        )
        asset.delegate_management("MGR-9")
        asset.add_repair_request("REQ-1", "AC Fix", Decimal("100.00"))
        pf.add_asset(asset)
        alerts = pf.expiring_contract_alerts("2027-01-01", 30)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(asset.monthly_tax, Decimal("240.00"))
        rep = pf.profitability_report("p1")
        self.assertEqual(rep["monthly_net_profit"], Decimal("2360.00"))
        self.assertEqual(rep["open_repairs"], 1)


class TestSectionFEcosystemBridge(unittest.TestCase):
    def test_ecosystem_links_and_city_report(self) -> None:
        adapters = UrbanPlatformAdapters()
        adapters.planning.register_parcel(ParcelRecord("P1", "D1", "residential", Decimal("300"), Decimal("100000.00")))
        bridge = EcosystemBridge()
        bridge.link_construction_to_hiring("PR1", 10)
        bridge.link_materials_to_goods_market(Decimal("50000.00"))
        bridge.link_project_to_banking("PR1", Decimal("120000.00"))
        bridge.link_ownership_to_asset_ledger("A1")
        bridge.link_rental_to_cashflow(Decimal("4000.00"))
        new_val = bridge.link_renewal_to_property_value(adapters, "P1", Decimal("20000.00"), Decimal("25.00"))
        self.assertEqual(new_val, Decimal("125000.00"))
        bridge.link_hotel_to_tourism("H1", 40)
        bridge.link_mall_to_retail("M1", 12)
        bridge.link_building_to_utilities(adapters, "B1", Decimal("80.00"), Decimal("30.00"))
        bridge.link_complex_to_population_transit(adapters, "C1", 200, 150)

        rep = bridge.city_economic_report(adapters)
        self.assertEqual(rep["hired_jobs_count"], 10)
        self.assertEqual(rep["tourism_visitors"], 40)
        self.assertEqual(rep["retail_shops_opened"], 12)
        self.assertEqual(rep["population_added"], 200)


class TestSectionGMissions(unittest.TestCase):
    def test_all_16_missions_and_prerequisites(self) -> None:
        self.assertEqual(len(DEFAULT_MISSION_SPECS), 16)
        tracker = MissionTracker()
        self.assertFalse(tracker.advance("m02_first_house"))
        self.assertTrue(tracker.advance("m01_first_land"))
        self.assertEqual(tracker.claim_reward("m01_first_land"), Decimal("5000.00"))
        self.assertTrue(tracker.advance("m02_first_house"))
        self.assertEqual(tracker.completed_count(), 2)


class TestSectionHCLI(unittest.TestCase):
    def test_keyboard_cli_navigation_bilingual(self) -> None:
        scenario = run_acceptance_scenario()
        ctx = ManagementContext(
            adapters=scenario.adapters,
            portfolio=scenario.portfolio,
            ecosystem=scenario.ecosystem,
            missions=scenario.missions,
            companies={"CO-001": scenario.company},
            complexes={"CPX-001": scenario.complex_obj},
            hotels={"HTL-001": scenario.hotel},
        )
        cli = PropertyManagementCLI(ctx, locale="en")
        menu_en = cli.render_menu()
        self.assertIn("LTR", menu_en)
        self.assertEqual(cli.handle_choice("1").aria_live, "polite")
        self.assertEqual(cli.handle_choice("6").aria_live, "polite")
        self.assertEqual(cli.handle_choice("99").aria_live, "assertive")
        note_fa = cli.handle_choice("L")
        self.assertEqual(note_fa.direction, "rtl")
        self.assertIn("RTL", cli.render_menu())


class TestSectionIGuards(unittest.TestCase):
    def test_all_five_integrity_guards(self) -> None:
        guards = IntegrityGuards()
        guards.record_trade("TR1")
        with self.assertRaises(GuardViolation):
            guards.record_trade("TR1")

        guards.set_owner("P1", "owner_a")
        with self.assertRaises(GuardViolation):
            guards.check_ownership("P1", "owner_b")

        guards.register_contract("P1", "exclusive_sale")
        with self.assertRaises(GuardViolation):
            guards.register_contract("P1", "long_term_lease")

        with self.assertRaises(GuardViolation):
            guards.check_permit("P2", False)

        with self.assertRaises(GuardViolation):
            guards.check_economic_growth(Decimal("100.00"), Decimal("500.00"), "price")


class TestSectionsJKAcceptanceAndBenchmarks(unittest.TestCase):
    def test_acceptance_scenario_end_to_end(self) -> None:
        result = run_acceptance_scenario()
        self.assertTrue(result.roundtrip_verified)
        self.assertEqual(result.npc_trades_completed, 3)
        self.assertEqual(result.player_sale_price, Decimal("520000.00"))
        self.assertFalse(result.player.is_blind)
        self.assertGreater(result.delta_keys_changed, 0)

    def test_benchmarks_and_history_cap(self) -> None:
        bench = run_benchmarks(parcel_count=200, market_trades=100, concurrent_projects=20, history_events=400)
        self.assertLessEqual(bench["bridge_events_retained"], bench["bridge_event_cap"])
        self.assertLessEqual(bench["guard_violations_retained"], bench["guard_history_cap"])
        self.assertGreater(bench["market_trades_per_sec"], 0)


if __name__ == "__main__":
    unittest.main()
