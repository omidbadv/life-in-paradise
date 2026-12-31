"""Unit, isolation, stability, benchmark, validator, and bilingual tests for world_devtools."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

from world_devtools import (
    ENTITY_TYPES,
    SCENARIO_NAMES,
    SCHEMA_VERSION,
    ContentPack,
    ContentPackManager,
    EntityTemplateRegistry,
    apply_delta_state,
    build_diagnostic_report,
    compute_delta_state,
    export_report_json,
    export_report_markdown,
    format_diagnostic_text,
    run_scenario_simulation,
    save_scenario_report,
    validate_world_data,
)
from world_devtools.cli import main as cli_main
from world_devtools.content_packs import (
    create_sample_world,
    load_delta_json,
    save_delta_json,
)


class TestWorldDevTools(unittest.TestCase):
    def setUp(self) -> None:
        self.world = create_sample_world()

    def test_all_16_templates_exist_and_build(self) -> None:
        self.assertEqual(len(ENTITY_TYPES), 16)
        reg = EntityTemplateRegistry()
        for etype in ENTITY_TYPES:
            tpl = reg.get_template(etype)
            self.assertIn("required", tpl)
            self.assertIn("defaults", tpl)
        self.assertTrue(validate_world_data(self.world).is_valid)

    def test_validator_detects_missing_fields_duplicate_ids_and_broken_links(self) -> None:
        broken = copy.deepcopy(self.world)
        # Missing required field
        broken["entities"]["cities"].append({"id": "city_bad", "name": "", "province_id": "prov_1"})
        # Duplicate ID
        broken["entities"]["provinces"].append({"id": "prov_1", "name": "Dup Province"})
        # Broken link
        broken["entities"]["npcs"].append({"id": "npc_bad", "name": "Ghost", "city_id": "city_missing"})

        report = validate_world_data(broken)
        self.assertFalse(report.is_valid)
        codes = {i.code for i in report.issues}
        self.assertIn("missing_field", codes)
        self.assertIn("duplicate_id", codes)
        self.assertIn("broken_link", codes)

    def test_content_pack_manager_lifecycle_and_blockers(self) -> None:
        mgr = ContentPackManager(engine_version="1.0.0")
        base_pack = ContentPack(
            pack_id="pack_core",
            name="Core Expansion",
            version="1.1.0",
            schema_version=SCHEMA_VERSION,
            entities={"provinces": [{"id": "prov_exp", "name": "Highlands"}]},
        )
        child_pack = ContentPack(
            pack_id="pack_child",
            name="Child Expansion",
            version="1.0.0",
            dependencies=["pack_core"],
            entities={"cities": [{"id": "city_exp", "name": "Peak City", "province_id": "prov_exp"}]},
        )
        collision_pack = ContentPack(
            pack_id="pack_collide",
            name="Collision Pack",
            version="1.0.0",
            entities={"provinces": [{"id": "prov_1", "name": "Overwrite Attempt"}]},
        )
        incompat_pack = ContentPack(
            pack_id="pack_future",
            name="Future Pack",
            version="2.0.0",
            schema_version=99,
            min_engine_version="9.0.0",
        )

        mgr.register_pack(base_pack)
        mgr.register_pack(child_pack)
        mgr.register_pack(collision_pack)
        mgr.register_pack(incompat_pack)

        # Dependency blocker before parent enabled
        ok, errs = mgr.enable_pack("pack_child", base_world=self.world)
        self.assertFalse(ok)
        self.assertTrue(any("dependencies" in e.lower() for e in errs))

        # Compatibility blocker
        ok, errs = mgr.enable_pack("pack_future", base_world=self.world)
        self.assertFalse(ok)
        self.assertTrue(any("compatibility" in e.lower() for e in errs))

        # ID collision blocker against base world
        ok, errs = mgr.enable_pack("pack_collide", base_world=self.world)
        self.assertFalse(ok)
        self.assertTrue(any("collides" in e.lower() for e in errs))

        # Proper enable order
        self.assertEqual(mgr.enable_pack("pack_core", base_world=self.world), (True, []))
        self.assertEqual(mgr.enable_pack("pack_child", base_world=self.world), (True, []))

        # Cannot disable parent while child is enabled
        ok, errs = mgr.disable_pack("pack_core")
        self.assertFalse(ok)

        merged = mgr.merge_enabled_into_world(self.world)
        self.assertEqual(len(merged["entities"]["provinces"]), 2)
        self.assertEqual(len(self.world["entities"]["provinces"]), 1)

        # Disable child then parent
        self.assertEqual(mgr.disable_pack("pack_child"), (True, []))
        self.assertEqual(mgr.disable_pack("pack_core"), (True, []))

    def test_delta_json_save_load_roundtrip(self) -> None:
        modified = copy.deepcopy(self.world)
        modified["entities"]["cities"][0]["population"] = 999
        modified["entities"]["provinces"].append({"id": "prov_2", "name": "Dune Bay", "gdp": "123456.78"})
        modified["entities"]["events"] = []

        delta = compute_delta_state(self.world, modified)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "delta.json"
            save_delta_json(delta, p)
            loaded = load_delta_json(p)
            restored = apply_delta_state(self.world, loaded)

        self.assertEqual(restored["entities"]["cities"][0]["population"], 999)
        self.assertEqual(len(restored["entities"]["provinces"]), 2)
        self.assertEqual(len(restored["entities"]["events"]), 0)
        # Original baseline untouched
        self.assertEqual(self.world["entities"]["cities"][0]["population"], 800)

    def test_diagnostics_dashboard_profiling_and_exports(self) -> None:
        report_en = build_diagnostic_report(self.world, lang="en")
        report_fa = build_diagnostic_report(self.world, lang="fa")

        self.assertEqual(report_en.direction, "ltr")
        self.assertEqual(report_fa.direction, "rtl")
        self.assertEqual(report_en.aria_live, "polite")
        self.assertEqual(report_en.population, 1200)
        self.assertEqual(report_en.data_error_count, 0)
        self.assertIsInstance(report_en.economy_total_capital, Decimal)
        self.assertGreaterEqual(report_en.profile.cpu_elapsed_ms, Decimal("0.00"))
        self.assertGreaterEqual(report_en.profile.ram_peak_bytes, 0)

        txt_en = format_diagnostic_text(report_en)
        txt_fa = format_diagnostic_text(report_fa)
        self.assertIn('dir="ltr"', txt_en)
        self.assertIn('dir="rtl"', txt_fa)
        self.assertIn("گزارش تشخیصی جهان", txt_fa)

        with tempfile.TemporaryDirectory() as tmp:
            jp = export_report_json(report_en, Path(tmp) / "diag.json")
            mp = export_report_markdown(report_fa, Path(tmp) / "diag_fa.md")
            parsed = json.loads(jp.read_text(encoding="utf-8"))
            self.assertEqual(parsed["schema_version"], SCHEMA_VERSION)
            self.assertIn('dir="rtl"', mp.read_text(encoding="utf-8"))

    def test_all_8_scenarios_isolated_and_stable_multi_year(self) -> None:
        self.assertEqual(len(SCENARIO_NAMES), 8)
        snapshot_before = copy.deepcopy(self.world)

        for name in SCENARIO_NAMES:
            comp = run_scenario_simulation(self.world, name, years=10)
            self.assertEqual(comp.years, 10)
            self.assertEqual(len(comp.baseline.snapshots), 11)
            self.assertEqual(len(comp.scenario.snapshots), 11)
            self.assertIn("population", comp.deltas)
            # Real world save NEVER mutated
            self.assertEqual(self.world, snapshot_before)

        # Economic recession drops capital vs baseline; industrial expansion raises production
        rec = run_scenario_simulation(self.world, "economic_recession", years=5)
        ind = run_scenario_simulation(self.world, "industrial_expansion", years=5)
        self.assertLess(Decimal(rec.deltas["economy_capital"]), Decimal("0"))
        self.assertGreater(Decimal(ind.deltas["production"]), Decimal("0"))

        with tempfile.TemporaryDirectory() as tmp:
            out = save_scenario_report(ind, Path(tmp) / "scenario.json")
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(loaded["scenario_name"], "industrial_expansion")

    def test_cli_bilingual_smoke(self) -> None:
        buf_en = io.StringIO()
        with redirect_stdout(buf_en):
            rc = cli_main(["--lang", "en", "diagnostics"])
        self.assertEqual(rc, 0)
        self.assertIn('dir="ltr"', buf_en.getvalue())

        buf_fa = io.StringIO()
        with redirect_stdout(buf_fa):
            rc = cli_main(["--lang", "fa", "simulate", "--scenario", "tourism_boom", "--years", "3"])
        self.assertEqual(rc, 0)
        self.assertIn('dir="rtl"', buf_fa.getvalue())
        self.assertIn("شبیه‌سازی سناریو", buf_fa.getvalue())

    def test_profiling_benchmark_medium_world(self) -> None:
        world = create_sample_world()
        # Scale up NPCs and businesses to benchmark realistic load
        for i in range(500):
            world["entities"]["npcs"].append(
                {
                    "id": f"npc_bench_{i}",
                    "name": f"Citizen {i}",
                    "city_id": "city_1",
                    "job_id": "job_1" if i % 5 != 0 else None,
                    "balance": "1000.00",
                }
            )
        report = build_diagnostic_report(world, lang="en")
        self.assertEqual(report.data_error_count, 0)
        self.assertEqual(report.npcs, 503)
        self.assertLess(report.profile.cpu_elapsed_ms, Decimal("2000.00"))


if __name__ == "__main__":
    unittest.main()
