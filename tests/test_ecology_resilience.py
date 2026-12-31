"""Comprehensive integration tests covering all 18 Section J test areas."""

from __future__ import annotations

from decimal import Decimal
import io
from pathlib import Path
import tempfile
import unittest

from ecology_disasters_resilience import (
    ALL_DISASTER_TYPES,
    AccessibleEcologyCLI,
    BRIDGE_LINK_NAMES,
    ConservationProject,
    D,
    DisasterType,
    EcologyResilienceSimulation,
    PreventiveProject,
    SCHEMA_VERSION,
    extract_live_metrics,
    load_delta_json,
    load_snapshot_json,
    migrate_v0_to_v1,
    run_acceptance_scenario,
    run_long_run_benchmark,
    save_delta_json,
    save_snapshot_json,
    serialize_full_snapshot,
)


class TestEcologyResilienceSuite(unittest.TestCase):
    """Covers all 18 required test areas plus persistence/bridge/Decimal invariants."""

    def test_01_forest_biome_present(self) -> None:
        sim = EcologyResilienceSimulation()
        ids = [b.biome_id for b in sim.packages.biomes.get_biomes()]
        self.assertIn("biome_forest", ids)
        self.assertGreaterEqual(len(ids), 5)

    def test_02_plant_growth(self) -> None:
        sim = EcologyResilienceSimulation()
        forest_before = next(b for b in sim.packages.biomes.get_biomes() if b.biome_id == "biome_forest").vegetation_density
        res = sim.packages.biomes.advance_growth_tick(rainfall_mm=40.0, temperature_c=20.0)
        forest_after = next(b for b in sim.packages.biomes.get_biomes() if b.biome_id == "biome_forest").vegetation_density
        self.assertGreater(forest_after, forest_before)
        self.assertGreater(res["vegetation_delta_avg"], 0.0)

    def test_03_fauna_shift(self) -> None:
        sim = EcologyResilienceSimulation()
        species_before = sim.packages.biomes.get_total_species_count()
        sim.packages.biomes.advance_growth_tick(rainfall_mm=45.0, temperature_c=19.0)
        species_after = sim.packages.biomes.get_total_species_count()
        self.assertGreater(species_after, species_before)

    def test_04_drought_disaster_and_probability(self) -> None:
        sim = EcologyResilienceSimulation()
        sim.packages.climate_water.drought_index = 75.0
        probs = sim.disasters.compute_probabilities(sim.packages)
        self.assertEqual(len(probs), 11)
        self.assertEqual(len(ALL_DISASTER_TYPES), 11)
        self.assertGreater(probs[DisasterType.DROUGHT], 0.1)
        out = sim.handle_disaster(DisasterType.DROUGHT, ["dist_north"], severity=60.0)
        self.assertEqual(out["event"].disaster_type, DisasterType.DROUGHT)

    def test_05_rainfall_increases_water_reserve(self) -> None:
        sim = EcologyResilienceSimulation()
        before = sim.packages.climate_water.total_water_reserve_m3()
        inflow = sim.packages.climate_water.apply_rainfall(55.0)
        after = sim.packages.climate_water.total_water_reserve_m3()
        self.assertGreater(inflow, Decimal("0"))
        self.assertGreater(after, before)

    def test_06_water_management_and_rationing(self) -> None:
        sim = EcologyResilienceSimulation()
        sim.packages.climate_water.set_rationing_multiplier(0.7)
        info = sim.packages.climate_water.consume_water(D("10000.00"))
        self.assertEqual(info["adjusted_m3"], "7000.00")
        self.assertEqual(info["shortage_m3"], "0.00")

    def test_07_power_generation_and_demand(self) -> None:
        sim = EcologyResilienceSimulation()
        info = sim.packages.energy_grid.dispatch(D("410.00"))
        self.assertEqual(info["deficit_mw"], "0.00")
        self.assertFalse(info["outage_active"])

    def test_08_service_outage_and_restore(self) -> None:
        sim = EcologyResilienceSimulation()
        sim.handle_disaster(DisasterType.POWER_GRID_DISRUPTION, ["dist_central"], severity=80.0)
        self.assertTrue(sim.packages.energy_grid.outage_active)
        sim.packages.energy_grid.restore_grid()
        self.assertFalse(sim.packages.energy_grid.outage_active)

    def test_09_waste_collection(self) -> None:
        sim = EcologyResilienceSimulation()
        before = sim.packages.waste_circular.collected_waste_tons
        res = sim.packages.waste_circular.collect_and_process(120.0)
        self.assertGreater(sim.packages.waste_circular.collected_waste_tons, before)
        self.assertEqual(res["generated_tons"], 120.0)

    def test_10_recycling_plant_rate(self) -> None:
        sim = EcologyResilienceSimulation()
        rate = sim.packages.waste_circular.recycling_rate_pct()
        self.assertGreater(rate, 40.0)
        self.assertLessEqual(rate, 100.0)

    def test_11_pollution_response_to_wildfire(self) -> None:
        sim = EcologyResilienceSimulation()
        pol_before = sim.packages.waste_circular.pollution_index
        sim.handle_disaster(DisasterType.WILDFIRE, ["dist_north"], severity=70.0)
        self.assertGreater(sim.packages.waste_circular.pollution_index, pol_before)

    def test_12_nature_restoration_project(self) -> None:
        sim = EcologyResilienceSimulation()
        sim.packages.protection_policy.start_restoration_project(
            ConservationProject("cp_test", "Oak Belt", "biome_forest", D("500000.00"), 80.0, False)
        )
        completed = sim.packages.protection_policy.advance_projects(25.0)
        self.assertIn("cp_test", completed)

    def test_13_crisis_alert_assertive_and_bilingual(self) -> None:
        sim = EcologyResilienceSimulation()
        bundle = sim.handle_disaster(DisasterType.FLOOD, ["dist_harbor"], severity=75.0)
        alert = bundle["alert"]
        self.assertEqual(alert.aria_live, "assertive")
        rendered_fa = alert.render_accessible("fa")
        rendered_en = alert.render_accessible("en")
        self.assertIn('dir="rtl"', rendered_fa)
        self.assertIn('aria-live="assertive"', rendered_fa)
        self.assertIn('dir="ltr"', rendered_en)

    def test_14_city_rebuild_lifecycle(self) -> None:
        sim = EcologyResilienceSimulation()
        bundle = sim.handle_disaster(DisasterType.LANDSLIDE, ["dist_north"], severity=60.0)
        proj = bundle["reconstruction"]
        self.assertIsInstance(proj.budget, Decimal)
        updated = sim.reconstruction.advance_project(proj.project_id, 100.0, sim.districts, sim.packages)
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertTrue(updated.closed)
        self.assertGreater(updated.quality_score, 80.0)

    def test_15_npc_crisis_response_dedup_and_sighted_default(self) -> None:
        sim = EcologyResilienceSimulation()
        for npc in sim.npc_ai.npcs:
            self.assertFalse(npc.is_blind)
        bundle = sim.handle_disaster(DisasterType.STORM, ["dist_harbor"], severity=62.0)
        alert = bundle["alert"]
        first_count = len(bundle["npc_actions"])
        self.assertGreater(first_count, 0)
        # Re-processing identical alert must yield 0 duplicate reactions
        dup_actions = sim.npc_ai.process_alert(alert, safe_district_id="dist_central")
        self.assertEqual(len(dup_actions), 0)

    def test_16_persistence_roundtrip_migration_and_delta(self) -> None:
        sim = EcologyResilienceSimulation(seed=7)
        sim.handle_disaster(DisasterType.HEATWAVE, ["dist_central"], severity=58.0)
        sim.step_tick(allow_random_disasters=False)
        base = serialize_full_snapshot(sim)
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)

        with tempfile.TemporaryDirectory() as tmp:
            full_path = Path(tmp) / "full.json"
            delta_path = Path(tmp) / "delta.json"
            save_snapshot_json(sim, full_path)

            sim.step_tick(allow_random_disasters=False)
            save_delta_json(base, sim, delta_path)

            restored_full = load_snapshot_json(full_path)
            self.assertEqual(restored_full.tick, base["state"]["tick"])

            restored_delta = load_delta_json(base, delta_path)
            self.assertEqual(restored_delta.tick, sim.tick)
            self.assertEqual(restored_delta.economy.total_damage_recorded, sim.economy.total_damage_recorded)

        # v0 -> v1 backward-compatible migration
        legacy_v0 = {
            "schema_version": 0,
            "tick": 3,
            "npc_ai": {"npcs": [{"npc_id": "n0", "name": "Legacy", "role": "citizen", "home_district": "dist_central", "current_district": "dist_central"}]},
        }
        migrated = migrate_v0_to_v1(legacy_v0)
        self.assertEqual(migrated["schema_version"], 1)
        self.assertEqual(migrated["migrated_from"], 0)
        self.assertFalse(migrated["state"]["npc_ai"]["npcs"][0]["is_blind"])

    def test_17_long_run_benchmark(self) -> None:
        bench = run_long_run_benchmark(ticks=120, seed=99)
        self.assertEqual(bench["ticks"], 120)
        self.assertGreater(bench["ticks_per_second"], 10.0)
        self.assertGreater(bench["peak_memory_kb"], 0.0)

    def test_18_screen_reader_cli_bilingual(self) -> None:
        sim = EcologyResilienceSimulation()
        sim.handle_disaster(DisasterType.FLOOD, ["dist_harbor"], severity=70.0)
        cli = AccessibleEcologyCLI(sim, lang="en")
        inp = io.StringIO("1\n2\n3\n4\n5\n6\n7\n8\nL\n2\n7\nQ\n")
        out = io.StringIO()
        lines = cli.run_cli(input_stream=inp, output_stream=out)
        joined = "\n".join(lines)
        self.assertIn('dir="ltr"', joined)
        self.assertIn('dir="rtl"', joined)
        self.assertIn('aria-live="assertive"', joined)
        self.assertIn('aria-live="polite"', joined)

    def test_19_ecosystem_bridge_13_links_and_acceptance(self) -> None:
        result = run_acceptance_scenario(seed=2026)
        self.assertEqual(result["scenario_status"], "completed")
        self.assertGreater(result["reconstruction_closed_count"], 0)
        sim = result["simulation"]
        self.assertEqual(len(sim.bridge.last_sync), 13)
        for name in BRIDGE_LINK_NAMES:
            self.assertIn(name, sim.bridge.last_sync)
        metrics = extract_live_metrics(sim)
        self.assertEqual(metrics["disaster_scenario_types_count"], 11)
        self.assertEqual(metrics["bridge_links_count"], 13)

    def test_20_urban_resilience_investment_decimal(self) -> None:
        sim = EcologyResilienceSimulation()
        before_snap = sim.resilience.compute_snapshot(sim.districts, sim.packages)
        sim.resilience.invest_in_preventive_project(
            PreventiveProject("p1", "Drainage Upgrade", "dist_harbor", D("750000.00"), 5.0, 12.0, 6.0),
            sim.districts,
        )
        after_snap = sim.resilience.compute_snapshot(sim.districts, sim.packages)
        self.assertGreater(after_snap.resilience_index, before_snap.resilience_index)
        self.assertEqual(sim.resilience.total_preparedness_investment, D("750000.00"))


if __name__ == "__main__":
    unittest.main()
