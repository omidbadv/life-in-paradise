"""Unit tests for Package 02: construction_industry."""

from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from construction_industry import (
    PROJECT_TEMPLATES,
    ROLE_SPECS,
    SCHEMA_VERSION,
    STAGE_SEQUENCE,
    Character,
    CompanyType,
    ConstructionWorld,
    EquipmentManager,
    EquipmentType,
    InMemoryUrbanPlanningAdapter,
    MaterialType,
    ParcelRef,
    ProjectTypeCode,
    StageCode,
    WorkerRole,
    ZoningPermitRef,
    apply_delta,
    build_default_companies,
    build_default_market,
    build_default_roster,
    compute_delta,
    format_aria_live_block,
    lang_direction,
    load_delta,
    load_snapshot,
    render_accessible_html_report,
    save_delta,
    save_snapshot,
)
from construction_industry.demo import run_end_to_end_demo


class TestConstructionIndustry(unittest.TestCase):
    def test_all_9_company_types_and_rating_update(self) -> None:
        companies = build_default_companies()
        found_types = {c.company_type for c in companies.values()}
        self.assertEqual(found_types, set(CompanyType))
        self.assertEqual(len(found_types), 9)

        contractor = companies["COMP-01"]
        before = contractor.rating
        self.assertIsInstance(before, Decimal)
        after_good = contractor.record_project_completion(
            "PRJ-T1", "On-Time Tower", on_time=True, quality_score=Decimal("5.00"), contract_value=Decimal("900000.00")
        )
        self.assertGreater(after_good, before)
        self.assertEqual(len(contractor.work_history), 1)
        after_bad = contractor.record_project_completion(
            "PRJ-T2", "Delayed Mall", on_time=False, quality_score=Decimal("2.50"), contract_value=Decimal("500000.00"), had_dispute=True
        )
        self.assertLess(after_bad, after_good)

    def test_all_16_project_templates(self) -> None:
        self.assertEqual(len(PROJECT_TEMPLATES), 16)
        self.assertEqual(set(PROJECT_TEMPLATES.keys()), set(ProjectTypeCode))
        for tpl in PROJECT_TEMPLATES.values():
            self.assertIsInstance(tpl.base_cost_per_sqm, Decimal)
            self.assertTrue(tpl.name_fa)
            self.assertTrue(tpl.name_en)

    def test_all_15_materials_invoicing_shortage_and_freight(self) -> None:
        market = build_default_market()
        self.assertEqual(len(market.prices), 15)
        self.assertEqual(set(market.prices.keys()), set(MaterialType))
        self.assertEqual(len(market.nodes), 5)

        market.set_stock(MaterialType.CEMENT, 10)
        po, inv, shortage = market.place_order("PRJ-10", MaterialType.CEMENT, 25, "SUP-01", distance_km=20)
        self.assertEqual(po.delivered_qty, 10)
        self.assertEqual(shortage, 15)
        self.assertEqual(po.status, "shortage")
        self.assertIsNotNone(inv)
        self.assertIsInstance(inv.subtotal, Decimal)
        self.assertIsInstance(inv.freight_cost, Decimal)
        self.assertEqual(inv.total, inv.subtotal + inv.freight_cost)

        old_price = market.prices[MaterialType.STEEL]
        new_price = market.apply_price_change(MaterialType.STEEL, Decimal("10.00"), "test surge")
        self.assertGreater(new_price, old_price)

    def test_equipment_buy_rent_fuel_depreciation_repair(self) -> None:
        mgr = EquipmentManager()
        owned, purchase_price = mgr.purchase_equipment(EquipmentType.EXCAVATOR)
        self.assertEqual(owned.ownership, "owned")
        self.assertIsInstance(purchase_price, Decimal)

        rented = mgr.rent_equipment(EquipmentType.CRANE)
        self.assertEqual(rented.ownership, "rented")

        owned_usage = mgr.log_usage(owned.asset_id, "PRJ-1", StageCode.EXCAVATION.value, days=5)
        self.assertGreater(owned_usage["fuel_cost"], Decimal("0.00"))
        self.assertGreater(owned_usage["depreciation_cost"], Decimal("0.00"))
        self.assertEqual(owned_usage["rental_cost"], Decimal("0.00"))
        self.assertLess(owned.book_value, owned.purchase_price)

        rented_usage = mgr.log_usage(rented.asset_id, "PRJ-1", StageCode.STRUCTURAL_FRAME.value, days=4)
        self.assertGreater(rented_usage["rental_cost"], Decimal("0.00"))
        self.assertEqual(rented_usage["depreciation_cost"], Decimal("0.00"))

        rep_cost = mgr.repair_equipment(owned.asset_id, Decimal("1500.00"))
        self.assertEqual(rep_cost, Decimal("1500.00"))
        self.assertEqual(owned.condition_pct, Decimal("100.00"))

    def test_all_12_workforce_roles_and_labor_shortage_delay(self) -> None:
        self.assertEqual(len(ROLE_SPECS), 12)
        roster = build_default_roster(project_id="PRJ-9")
        counts = roster.count_by_role("PRJ-9")
        for role in WorkerRole:
            self.assertGreaterEqual(counts[role], 1)

        missing, delay = roster.evaluate_shortage({WorkerRole.CIVIL_ENGINEER: 3, WorkerRole.ARCHITECT: 1}, "PRJ-9")
        self.assertEqual(missing[WorkerRole.CIVIL_ENGINEER], 2)
        self.assertEqual(delay, 4)

    def test_full_17_stage_lifecycle_with_pause_resume_dispute_change_order_penalty(self) -> None:
        self.assertEqual(len(STAGE_SEQUENCE), 17)
        result = run_end_to_end_demo()
        project = result["project"]
        summary = result["summary"]

        self.assertEqual(summary["stages_completed"], 17)
        self.assertEqual(project.status, "completed")
        self.assertIsNotNone(project.occupancy_certificate_id)
        self.assertIsNotNone(project.building_deed_id)
        self.assertGreater(project.risks.total_delay_days, 0)
        self.assertGreater(project.risks.total_penalties, Decimal("0.00"))

        categories = {e.category for e in project.risks.events}
        for required in ("material_shortage", "price_change", "pause", "resume", "change_order", "dispute", "penalty"):
            self.assertIn(required, categories)

    def test_delta_json_save_load_round_trip(self) -> None:
        result = run_end_to_end_demo()
        initial_state = result["initial_state"]
        final_state = result["final_state"]

        self.assertEqual(final_state["schema_version"], SCHEMA_VERSION)
        delta = compute_delta(initial_state, final_state)
        rebuilt = apply_delta(initial_state, delta)
        self.assertEqual(rebuilt, final_state)

        with tempfile.TemporaryDirectory() as tmp:
            snap_file = Path(tmp) / "snap.json"
            delta_file = Path(tmp) / "delta.json"
            save_snapshot(final_state, snap_file)
            save_delta(initial_state, final_state, delta_file)

            loaded_snap = load_snapshot(snap_file)
            loaded_delta = load_delta(delta_file)
            rebuilt_disk = apply_delta(initial_state, loaded_delta)
            self.assertEqual(rebuilt_disk, loaded_snap)

            world_restored = ConstructionWorld.from_dict(loaded_snap)
            self.assertIn("PRJ-204", world_restored.projects)
            self.assertEqual(world_restored.projects["PRJ-204"].status, "completed")

    def test_bilingual_rtl_ltr_aria_live_and_sighted_default(self) -> None:
        self.assertEqual(lang_direction("fa"), "rtl")
        self.assertEqual(lang_direction("en"), "ltr")

        live_fa = format_aria_live_block("وضعیت به‌روز شد", priority="polite", lang="fa")
        self.assertIn('dir="rtl"', live_fa)
        self.assertIn('aria-live="polite"', live_fa)

        live_en = format_aria_live_block("Delay alert", priority="assertive", lang="en")
        self.assertIn('dir="ltr"', live_en)
        self.assertIn('aria-live="assertive"', live_en)

        html_fa = render_accessible_html_report("گزارش", [("بخش", ["آیتم"])], lang="fa", status_message="آماده", alert_message="هشدار")
        self.assertIn('lang="fa" dir="rtl"', html_fa)
        self.assertIn('aria-live="polite"', html_fa)
        self.assertIn('aria-live="assertive"', html_fa)

        char = Character("C-1", "Test Citizen")
        self.assertFalse(char.is_blind)

        roster = build_default_roster()
        for w in roster.workers.values():
            self.assertFalse(w.is_blind)

    def test_end_to_end_export_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_end_to_end_demo(export_dir=tmp)
            self.assertEqual(len(result["exported_files"]), 6)
            fa_html = (Path(tmp) / "project_report_fa.html").read_text(encoding="utf-8")
            self.assertIn('dir="rtl"', fa_html)
            self.assertIn("پایان کار", fa_html)

            # Verify JSON valid and schema_version = 1
            snap = json.loads((Path(tmp) / "world_snapshot.json").read_text(encoding="utf-8"))
            self.assertEqual(snap["schema_version"], 1)

    def test_adapter_zoning_rejection(self) -> None:
        adapter = InMemoryUrbanPlanningAdapter()
        adapter.register_parcel(
            ParcelRef("P-RES", "District 1", "residential", Decimal("500.00"), max_floors=3, max_coverage_ratio=Decimal("0.60"))
        )
        world = ConstructionWorld(adapter=adapter)
        with self.assertRaises(ValueError):
            world.create_project("P-BAD", "Illegal Factory", "Owner", "P-RES", ProjectTypeCode.FACTORY)


if __name__ == "__main__":
    unittest.main()
