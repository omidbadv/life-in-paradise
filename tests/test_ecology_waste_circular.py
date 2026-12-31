"""Comprehensive unittest suite for ecology_waste_circular (Sections A–I)."""

from __future__ import annotations

from decimal import Decimal
import unittest

from ecology_waste_circular.circular_economy import (
    CircularEconomyEngine,
    FeedstockSupplyContract,
)
from ecology_waste_circular.cli import render_demo_text
from ecology_waste_circular.collection import (
    CollectionRoute,
    CollectionTruck,
    MunicipalContract,
    NeighborhoodBin,
    SpecialPickupRequest,
    WasteAuthority,
)
from ecology_waste_circular.companies import COMPANY_TYPES, WasteMarket
from ecology_waste_circular.core import (
    AriaAnnouncement,
    CharacterProfile,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    dumps_json,
    get_direction,
    get_locale_meta,
    loads_json,
)
from ecology_waste_circular.demo import CitySimulationState, run_acceptance_demo
from ecology_waste_circular.indicators import EnvironmentalIndicatorEngine
from ecology_waste_circular.npc_behavior import CitizenBehaviorSimulator
from ecology_waste_circular.recycling_plants import PLANT_TYPES, RecyclingNetwork
from ecology_waste_circular.reuse_repair import (
    FACILITY_TYPES,
    RepairableItem,
    ReuseRepairNetwork,
)
from ecology_waste_circular.waste_types import WasteCatalog


class TestSectionAWasteTypes(unittest.TestCase):
    def test_all_14_categories_present_with_decimal_costs(self) -> None:
        catalog = WasteCatalog()
        expected = {
            "household",
            "commercial",
            "industrial",
            "construction",
            "agricultural",
            "electronic",
            "paper_cardboard",
            "plastic",
            "glass",
            "metals",
            "organic",
            "textiles",
            "recyclable",
            "non_recyclable",
        }
        self.assertEqual(set(catalog.codes()), expected)
        self.assertEqual(len(catalog.all()), 14)
        for cat in catalog.all():
            self.assertIsInstance(cat.collection_cost_per_kg, Decimal)
            self.assertGreater(cat.collection_cost_per_kg, Decimal("0"))
            self.assertTrue(cat.storage_trait)
            self.assertTrue(cat.processing_method)
            self.assertTrue(cat.localized_name("fa"))

    def test_catalog_round_trip(self) -> None:
        catalog = WasteCatalog()
        data = catalog.to_dict()
        self.assertEqual(data["schema_version"], SCHEMA_VERSION)
        restored = WasteCatalog.from_dict(data)
        self.assertEqual(len(restored.all()), 14)


class TestSectionBCollection(unittest.TestCase):
    def test_route_capacity_limit_and_special_pickup(self) -> None:
        catalog = WasteCatalog()
        auth = WasteAuthority()
        auth.add_bin(NeighborhoodBin("b1", "central", "paper_cardboard", Decimal("1000.000"), current_kg=Decimal("500.000")))
        auth.add_bin(NeighborhoodBin("b2", "central", "metals", Decimal("1000.000"), current_kg=Decimal("500.000")))
        # Truck limited to 600 kg
        auth.add_truck(CollectionTruck("t1", "central", Decimal("600.000"), Decimal("20.000"), Decimal("50.00")))
        auth.add_route(CollectionRoute("r1", "central", ["b1", "b2"], ["Mon"], Decimal("8.00")))
        auth.add_contract(MunicipalContract("c1", "HarborLine", "central", Decimal("12000.00"), Decimal("95.00")))

        res = auth.collect_route("r1", "t1", "Mon", catalog)
        self.assertTrue(res["executed"])
        self.assertEqual(res["collected_kg"], Decimal("600.000"))
        self.assertEqual(res["left_behind_kg"], Decimal("400.000"))
        self.assertIsInstance(res["cost"], Decimal)

        # Special pickup fits capacity
        auth.request_special_pickup(SpecialPickupRequest("sp1", "central", "construction", Decimal("400.000"), Decimal("90.00")))
        picked = auth.fulfill_special_pickup("sp1", "t1", "Mon", catalog)
        self.assertEqual(picked, Decimal("400.000"))
        self.assertEqual(auth.special_pickups["sp1"].status, "completed")

        report = auth.district_performance_report("central")
        self.assertEqual(report["collected_kg"], Decimal("1000.000"))
        self.assertEqual(auth.total_monthly_contract_value(), Decimal("12000.00"))


class TestSectionCRecyclingPlants(unittest.TestCase):
    def test_all_7_plant_types_and_maintenance(self) -> None:
        net = RecyclingNetwork()
        self.assertEqual(len(net.plants), 7)
        self.assertEqual({p.plant_type for p in net.plants.values()}, set(PLANT_TYPES))

        paper = net.get_by_type("paper")
        nominal = paper.effective_yield()
        # Push overdue maintenance
        paper.days_since_maintenance = paper.maintenance_interval_days + 5
        degraded = paper.effective_yield()
        self.assertLess(degraded, nominal)

        maint_cost = paper.perform_maintenance(Decimal("250.00"))
        self.assertEqual(maint_cost, Decimal("250.00"))
        self.assertEqual(paper.effective_yield(), nominal)

        batch = net.process_into_warehouse("paper", Decimal("1000.000"))
        self.assertEqual(batch["stored_kg"], batch["output_kg"])
        self.assertGreater(net.warehouse.total_stored_kg(), Decimal("0"))


class TestSectionDCircularEconomy(unittest.TestCase):
    def test_full_loop_savings_and_adapter_hooks(self) -> None:
        net = RecyclingNetwork()
        eng = CircularEconomyEngine()
        received = []
        eng.register_hook("construction", lambda p: received.append(("construction", p)))
        eng.register_hook("supply_chain", lambda p: received.append(("supply_chain", p)))

        eng.add_supply_contract(
            FeedstockSupplyContract("fc1", "HarborCrete", "construction", "glass", Decimal("2000.000"), Decimal("0.55"))
        )
        entry = eng.run_cycle(net, "glass", Decimal("1000.000"), Decimal("0.90"), contract_id="fc1")
        self.assertGreater(entry.reused_in_factory_kg, Decimal("0"))
        self.assertEqual(entry.virgin_demand_avoided_kg, entry.reused_in_factory_kg)
        self.assertGreater(entry.economic_savings, Decimal("0"))
        self.assertIsInstance(entry.recycler_revenue, Decimal)
        self.assertEqual(len(received), 2)  # construction + supply_chain


class TestSectionECompanies(unittest.TestCase):
    def test_4_company_types_operations_and_competition(self) -> None:
        market = WasteMarket()
        self.assertEqual(len(market.companies), 4)
        self.assertEqual({c.company_type for c in market.companies.values()}, set(COMPANY_TYPES))

        comp = market.companies["comp_collect_01"]
        comp.hire_staff(5, Decimal("400.00"))
        comp.expand_fleet(2, Decimal("15000.00"))
        comp.open_branch("north_ridge", Decimal("5000.00"))
        settlement = comp.settle_monthly_cycle(Decimal("100.00"), Decimal("200.00"))
        self.assertIn("net_period", settlement)
        self.assertIsInstance(comp.net_profit(), Decimal)

        shares = market.market_share_pct()
        self.assertAlmostEqual(float(sum(shares.values())), 100.0, places=1)
        self.assertGreater(market.score_bid("comp_recycle_01", Decimal("18000.00")), Decimal("0"))


class TestSectionFReuseRepair(unittest.TestCase):
    def test_repair_resale_and_part_harvesting(self) -> None:
        net = ReuseRepairNetwork()
        self.assertEqual(len(net.facilities), 7)
        self.assertEqual({f.facility_type for f in net.facilities.values()}, set(FACILITY_TYPES))

        net.register_item(
            RepairableItem("i1", "appliance", "Washer", "لباسشویی", Decimal("50.000"), Decimal("80.00"), Decimal("210.00"))
        )
        net.register_item(
            RepairableItem("i2", "equipment", "Pump", "پمپ", Decimal("30.000"), Decimal("140.00"), Decimal("120.00"))
        )
        res = net.repair_and_resell("i1")
        self.assertEqual(res["net_margin"], Decimal("130.00"))
        harvested = net.harvest_parts("i2", Decimal("0.60"))
        self.assertEqual(harvested, Decimal("18.000"))

        summary = net.summary()
        self.assertEqual(summary["total_waste_diverted_kg"], Decimal("68.000"))


class TestSectionGIndicators(unittest.TestCase):
    def test_metrics_penalty_and_monthly_report(self) -> None:
        engine = EnvironmentalIndicatorEngine()
        metrics = engine.compute(
            period_label="2026-12",
            total_generated_kg=Decimal("1000.000"),
            total_collected_kg=Decimal("800.000"),
            source_separated_kg=Decimal("500.000"),
            recycled_output_kg=Decimal("420.000"),
            repair_diverted_kg=Decimal("30.000"),
            processing_capacity_kg=Decimal("2000.000"),
            district_backlogs_kg={"central": Decimal("200.000")},
            district_generated_kg={"central": Decimal("1000.000")},
        )
        self.assertEqual(metrics.landfill_volume_kg, Decimal("550.000"))
        self.assertGreater(metrics.poor_management_penalty, Decimal("0"))
        self.assertTrue(engine.format_monthly_report(metrics, "en"))
        self.assertTrue(engine.format_monthly_report(metrics, "fa"))


class TestSectionHNpcBehavior(unittest.TestCase):
    def test_education_boost_assertive_alert_and_sighted_default(self) -> None:
        sim = CitizenBehaviorSimulator()
        for char in sim.characters:
            self.assertFalse(char.is_blind)
        self.assertFalse(CharacterProfile("p1", "Test", "تست").is_blind)

        before = sim.districts["harbor"].source_separation_prob
        edu = sim.run_education_program("harbor", Decimal("1.00"))
        after = sim.districts["harbor"].source_separation_prob
        self.assertGreater(after, before)
        self.assertEqual(edu.live, "polite")

        alert = sim.evaluate_service_reaction("harbor", Decimal("45.00"))
        self.assertEqual(alert.live, "assertive")
        self.assertIn('aria-live="assertive"', alert.format_cli("fa"))
        self.assertIn('dir="rtl"', alert.format_cli("fa"))


class TestSectionIAcceptanceAndAccessibility(unittest.TestCase):
    def test_acceptance_demo_delta_round_trip_and_cli(self) -> None:
        result = run_acceptance_demo()
        self.assertTrue(result["delta_round_trip_ok"])
        self.assertGreater(result["circular_totals"]["total_reused_kg"], Decimal("0"))
        self.assertGreater(result["circular_totals"]["total_economic_savings"], Decimal("0"))
        self.assertGreater(result["metrics"].city_cleanliness_index, Decimal("0"))

        raw = dumps_json(result["state"].to_dict())
        loaded = CitySimulationState.from_dict(loads_json(raw))
        self.assertEqual(loaded.city_name, "Solstice Harbor")

        # Explicit delta test with key deletion
        old = {"a": 1, "b": {"x": 10, "y": 20}, "c": 3}
        new = {"a": 1, "b": {"x": 11}, "d": 4}
        delta = compute_delta(old, new)
        self.assertEqual(apply_delta(old, delta), new)

        # Locale & CLI checks
        self.assertEqual(get_direction("fa"), "rtl")
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_locale_meta("fa")["force_custom_tts"], "false")

        out_en = render_demo_text("en")
        out_fa = render_demo_text("fa")
        self.assertIn('dir="ltr"', out_en)
        self.assertIn('dir="rtl"', out_fa)


if __name__ == "__main__":
    unittest.main()
