"""Comprehensive unittest suite for Package 03: ecology_energy_grid (Sections A–H)."""

from __future__ import annotations

import io
import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

# Ensure repo root is importable regardless of working directory
_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ecology_energy_grid import (
    Character,
    CompanyType,
    ConsumerAccount,
    ConsumerSector,
    ENERGY_JOB_ROLES,
    ElectricityGrid,
    EnergyCompany,
    EnergySimulationEngine,
    EnergyStorageUnit,
    GridNode,
    PLANT_SPECS,
    PlantType,
    PowerPurchaseContract,
    SCHEMA_VERSION,
    StorageTier,
    TransmissionLine,
    WeatherSnapshot,
    absorb_renewable_surplus,
    apply_delta,
    calculate_fictional_incentive,
    compute_delta,
    create_power_plant,
    dispatch_storage_for_peak_shaving,
    evaluate_energy_mix,
    format_aria_announcement,
    found_player_company,
    get_direction,
    get_promotion_role,
    list_energy_roles,
    source_cost_comparison,
    translate,
    update_market_competition,
)
from ecology_energy_grid.cli import run_cli
from ecology_energy_grid.demo import build_sample_city_engine, run_acceptance_demo


class TestPowerPlantsSectionA(unittest.TestCase):
    def test_all_eight_plant_types_and_expansion(self) -> None:
        self.assertEqual(len(PlantType), 8)
        self.assertEqual(len(PLANT_SPECS), 8)

        weather = WeatherSnapshot(
            temperature_c=Decimal("25"),
            solar_irradiance_ratio=Decimal("0.80"),
            wind_speed_ms=Decimal("9.0"),
            hydro_inflow_ratio=Decimal("0.90"),
        )
        for ptype in PlantType:
            plant = create_power_plant(f"pl_{ptype.value}", f"Test {ptype.value}", ptype, "50")
            self.assertEqual(plant.capacity_mw, Decimal("50.000"))
            self.assertIsInstance(plant.maintenance_cost_monthly, Decimal)
            self.assertGreater(plant.lifespan_years, 0)
            out = plant.effective_output_mw(weather=weather)
            self.assertGreater(out, Decimal("0"))

            capex = plant.expand_capacity("25", day=10)
            self.assertEqual(plant.capacity_mw, Decimal("75.000"))
            self.assertGreater(capex, Decimal("0"))
            self.assertEqual(len(plant.expansion_history), 1)

            plant.advance_days(plant.maintenance_interval_days + 5)
            self.assertTrue(plant.maintenance_due)
            maint_cost = plant.perform_maintenance()
            self.assertGreater(maint_cost, Decimal("0"))
            self.assertEqual(plant.days_since_maintenance, 0)
            self.assertEqual(plant.health_ratio, Decimal("1.0000"))


class TestElectricityGridSectionB(unittest.TestCase):
    def test_balance_losses_blackout_repair_and_new_city(self) -> None:
        grid = ElectricityGrid("g1", "Test Grid")
        grid.add_node(GridNode("n_gen", "Gen Hub", "generation", "CityA", Decimal("200")))
        grid.add_node(GridNode("n_sub", "Substation 1", "substation", "CityA", Decimal("200")))
        grid.add_node(GridNode("n_z1", "Hospital Zone", "consumption_zone", "CityA", Decimal("40"), priority=1))
        grid.add_node(GridNode("n_z2", "Industrial Zone", "consumption_zone", "CityA", Decimal("120"), priority=3))
        grid.add_line(TransmissionLine("l1", "n_gen", "n_sub", Decimal("200"), Decimal("5.0000")))

        # Healthy surplus
        ok = grid.evaluate_balance("150", "100", base_load_mw="60")
        self.assertFalse(ok.rolling_blackout_active)
        self.assertGreater(ok.transmission_loss_mw, Decimal("0"))
        self.assertGreater(ok.spinning_reserve_mw, Decimal("0"))

        # Shortage triggers rolling blackout with assertive aria-live
        fail = grid.evaluate_balance("100", "150", base_load_mw="60", locale="fa")
        self.assertTrue(fail.rolling_blackout_active)
        self.assertIn("Industrial Zone", fail.blackout_zones)
        self.assertEqual(fail.announcements[0]["aria_live"], "assertive")
        self.assertEqual(fail.announcements[0]["dir"], "rtl")

        # Fault & repair workflow
        alert = grid.trigger_fault("l1", reason="storm_damage", locale="en")
        self.assertEqual(alert["aria_live"], "assertive")
        self.assertFalse(grid.lines["l1"].is_online)
        rep = grid.repair("l1", locale="en")
        self.assertTrue(grid.lines["l1"].is_online)
        self.assertGreater(rep["cost"], Decimal("0"))

        # Connect new city
        link = grid.connect_new_city("New Haven", "n_sub", "80")
        self.assertIn("New Haven", grid.connected_cities)
        self.assertIn(link["node_id"], grid.nodes)
        self.assertGreater(link["capex"], Decimal("0"))


class TestEnergyCompaniesSectionC(unittest.TestCase):
    def test_companies_competition_and_player_founding(self) -> None:
        gen = EnergyCompany("c1", "Apex Gen", CompanyType.GENERATION, Decimal("5000000.00"))
        esco = EnergyCompany("c2", "Green ESCO", CompanyType.ESCO, Decimal("1200000.00"))
        player_co = found_player_company(
            "c_player", "Player Solar Utility", CompanyType.DISTRIBUTION, "500000.00", "player_1", "0.13"
        )
        self.assertTrue(player_co.is_player_founded)
        self.assertEqual(player_co.founder_character_id, "player_1")

        player_co.hire_staff("e1", "electrical_engineer", "6800.00")
        player_co.assign_plant_manager("pl_1", "e1")
        rev = player_co.record_energy_sale("100")
        self.assertEqual(rev, Decimal("13000.00"))
        player_co.record_expense(player_co.monthly_payroll())
        self.assertGreater(player_co.net_profit, Decimal("0"))

        gen.record_energy_sale("300")
        esco.record_energy_sale("100")
        shares = update_market_competition({"c1": gen, "c2": esco, "c_player": player_co})
        self.assertEqual(shares["c1"], Decimal("60.0000"))

        ppa = PowerPurchaseContract("ppa1", "c1", "c_player", Decimal("20"), Decimal("50.00"))
        self.assertEqual(ppa.monthly_value(hours=100), Decimal("100000.00"))


class TestConsumersAndBillingSectionD(unittest.TestCase):
    def test_all_seven_sectors_billing_history_and_dsm(self) -> None:
        self.assertEqual(len(ConsumerSector), 7)
        weather = WeatherSnapshot(temperature_c=Decimal("34"), season="summer")
        for idx, sector in enumerate(ConsumerSector):
            acc = ConsumerAccount(f"acc_{idx}", f"Site {sector.value}", sector, Decimal("20"))
            demand = acc.current_demand_mw(hour=19, weather=weather)
            self.assertGreater(demand, Decimal("0"))
            bill = acc.generate_bill(f"b_{idx}", "2026-07", demand, "0.15")
            self.assertIsInstance(bill.amount_due, Decimal)
            paid = acc.pay_bill(bill.bill_id, payment_date="2026-07-05")
            self.assertEqual(paid, bill.amount_due)
            self.assertEqual(len(acc.payment_history), 1)
            acc.apply_efficiency_upgrade("0.10")
            acc.activate_load_shedding("0.20")
            reduced = acc.current_demand_mw(hour=19, weather=weather)
            self.assertLess(reduced, demand)


class TestStorageSectionE(unittest.TestCase):
    def test_three_tiers_peak_shaving_and_renewable_coupling(self) -> None:
        units = [
            EnergyStorageUnit("s_grid", "Grid Batt", StorageTier.GRID_SCALE, Decimal("100"), Decimal("60"), Decimal("40"), Decimal("50")),
            EnergyStorageUnit("s_com", "Comm Batt", StorageTier.COMMERCIAL, Decimal("40"), Decimal("20"), Decimal("15"), Decimal("20")),
            EnergyStorageUnit("s_res", "Home Batt", StorageTier.RESIDENTIAL, Decimal("10"), Decimal("5"), Decimal("5"), Decimal("5")),
        ]
        absorbed = absorb_renewable_surplus(units, surplus_mw="30", hours="1.0")
        self.assertEqual(absorbed, Decimal("30.000"))
        discharged = dispatch_storage_for_peak_shaving(units, deficit_mw="65", hours="1.0")
        self.assertEqual(discharged, Decimal("65.000"))


class TestCleanEnergySectionF(unittest.TestCase):
    def test_metrics_incentives_and_mix(self) -> None:
        table = source_cost_comparison()
        self.assertEqual(len(table), 8)
        solar = create_power_plant("ps", "Solar", PlantType.SOLAR, "50")
        gas = create_power_plant("pg", "Gas", PlantType.GAS, "50")
        inc = calculate_fictional_incentive(solar, "10")
        self.assertEqual(inc, Decimal("185.00"))
        self.assertEqual(calculate_fictional_incentive(gas, "10"), Decimal("0.00"))

        mix = evaluate_energy_mix(
            {"ps": Decimal("60"), "pg": Decimal("40")},
            {"ps": solar, "pg": gas},
            reduction_program_bonus=Decimal("0.10"),
        )
        self.assertEqual(mix["renewable_share_percent"], "60.0000")
        self.assertGreater(Decimal(mix["environmental_quality_score"]), Decimal("70"))


class TestJobsSectionG(unittest.TestCase):
    def test_all_eleven_roles_and_promotions(self) -> None:
        roles = list_energy_roles()
        self.assertEqual(len(roles), 11)
        self.assertEqual(len(ENERGY_JOB_ROLES), 11)
        for role in roles:
            self.assertGreater(len(role.skills), 0)
            self.assertGreater(len(role.duties), 0)
            self.assertIsInstance(role.monthly_salary, Decimal)
            self.assertGreater(role.monthly_salary, Decimal("0"))
        promo = get_promotion_role("electrical_engineer")
        self.assertIsNotNone(promo)
        self.assertEqual(promo.role_id, "grid_specialist")


class TestDemoDeltaI18nAndDefaultsSectionH(unittest.TestCase):
    def test_acceptance_demo(self) -> None:
        res = run_acceptance_demo(locale="en")
        self.assertTrue(res["delta_roundtrip_ok"])
        self.assertGreater(Decimal(res["peak_storage_discharged_mw"]), Decimal("0"))
        self.assertEqual(res["new_plant_id"], "pl_geo_new")
        self.assertGreater(Decimal(res["utility_pnl"]["revenue_total"]), Decimal("0"))
        self.assertGreater(
            Decimal(res["post_plant_renewable_share_percent"]),
            Decimal("0"),
        )

    def test_delta_json_schema_v1_round_trip(self) -> None:
        engine = build_sample_city_engine()
        base = engine.to_dict()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)
        engine.add_plant(create_power_plant("pl_bio", "Bio Plant", PlantType.BIOMASS, "30"))
        delta = compute_delta(base, engine.to_dict())
        merged = apply_delta(base, json.loads(json.dumps(delta)))
        restored = EnergySimulationEngine.from_dict(merged)
        self.assertIn("pl_bio", restored.plants)
        self.assertEqual(restored.plants["pl_bio"].capacity_mw, Decimal("30.000"))

    def test_bilingual_i18n_and_sighted_default(self) -> None:
        char = Character("c_default", "Sara")
        self.assertFalse(char.is_blind)

        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")
        self.assertIn("شبکه", translate("app_title", "fa"))
        ann = format_aria_announcement("grid_fault", locale="fa", politeness="assertive", target="Line 1")
        self.assertEqual(ann["dir"], "rtl")
        self.assertEqual(ann["aria_live"], "assertive")

    def test_cli_keyboard_flow(self) -> None:
        inputs = iter(["1", "l", "6", "q"])
        buf = io.StringIO()
        code = run_cli(locale="en", input_fn=lambda _: next(inputs), output=buf)
        self.assertEqual(code, 0)
        text = buf.getvalue()
        self.assertIn("dir=ltr", text)
        self.assertIn("dir=rtl", text)
        self.assertIn("مهندس برق", text)


if __name__ == "__main__":
    unittest.main()
