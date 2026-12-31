"""Unit tests for ecology_climate_water (Sections A through H)."""

from __future__ import annotations

from decimal import Decimal
import unittest

from ecology_climate_water import (
    SCHEMA_VERSION,
    WEATHER_EVENT_TYPES,
    CharacterProfile,
    EcologyAdapterHub,
    EcologyClimateWaterSimulation,
    LocalizedText,
    apply_delta,
    compute_delta,
    create_default_agriculture,
    create_default_regions,
    create_default_urban_authority,
    create_default_water_quality,
    create_default_water_resources,
    lang_dir,
    run_drought_cascade_demo,
)
from ecology_climate_water.cli import handle_command, render_menu
from ecology_climate_water.schema import dumps_canonical_json, loads_canonical_json


class TestClimateEngine(unittest.TestCase):
    def test_regions_seasons_and_forecast(self) -> None:
        regions = create_default_regions()
        self.assertIn("marj_basin", regions)
        self.assertIn("sarv_highlands", regions)
        self.assertIn("neel_coast", regions)

        marj = regions["marj_basin"]
        snap1 = marj.ensure_snapshot()
        self.assertEqual(snap1.season, "spring")
        self.assertEqual(snap1.day_night_delta_c, Decimal("11.0"))

        forecast = marj.forecast(5)
        self.assertEqual(len(forecast), 5)
        self.assertEqual(forecast[0].day, 2)
        self.assertEqual(forecast[-1].day, 6)

        report_fa = marj.meteorological_report().render("fa")
        self.assertEqual(report_fa["lang"], "fa")
        self.assertEqual(report_fa["dir"], "rtl")
        self.assertEqual(report_fa["aria_live"], "polite")

        report_en = marj.meteorological_report().render("en")
        self.assertEqual(report_en["dir"], "ltr")

    def test_seasonal_progression_and_climate_drift(self) -> None:
        marj = create_default_regions()["marj_basin"]
        marj.current_day = 1
        d1 = marj.advance_day()
        marj.current_day = 35
        d35 = marj.advance_day()
        marj.current_day = 100
        d100 = marj.advance_day()
        self.assertEqual(d1.season, "spring")
        self.assertEqual(d35.season, "summer")
        self.assertEqual(d100.season, "winter")
        self.assertGreater(d100.climate_drift_c, d1.climate_drift_c)


class TestWeatherEvents(unittest.TestCase):
    def test_all_11_event_types_and_alerts_archive(self) -> None:
        self.assertEqual(len(WEATHER_EVENT_TYPES), 11)
        sim = EcologyClimateWaterSimulation()
        for idx, event_type in enumerate(WEATHER_EVENT_TYPES, start=1):
            alert = sim.trigger_weather_event(
                event_type=event_type,
                region_id="marj_basin",
                duration_days=1,
                severity=4 if idx % 2 == 0 else 3,
                notes=LocalizedText(en=f"Test {event_type}", fa=f"آزمایش {event_type}"),
            )
            self.assertEqual(alert.aria_live, "assertive")
            self.assertEqual(alert.render("fa")["dir"], "rtl")

        self.assertEqual(len(sim.weather_events.active_events), 11)
        sim.advance_day()
        # duration=1 events move into history archive
        self.assertEqual(len(sim.weather_events.active_events), 0)
        self.assertEqual(len(sim.weather_events.history), 11)


class TestWorldImpacts(unittest.TestCase):
    def test_energy_transit_sports_npc_and_adapters(self) -> None:
        sim = EcologyClimateWaterSimulation()
        received_domains = []
        for domain in (
            "ecology_natural_biomes",
            "energy",
            "transit",
            "tourism",
            "sports",
            "npc_attendance",
        ):
            sim.adapter_hub.register(domain, lambda _payload, d=domain: received_domains.append(d))

        sim.trigger_weather_event("natural_storm", "neel_coast", duration_days=2, severity=5)
        impact = sim.last_impacts["neel_coast"]
        self.assertEqual(impact.sports_event_status, "cancelled")
        self.assertLess(impact.npc_outdoor_attendance_multiplier, Decimal("0.50"))
        self.assertIn("outdoor_stadium", impact.temporary_closures)
        self.assertGreater(impact.transit_slowdown_pct, Decimal("20.0"))
        self.assertIn("energy", received_domains)
        self.assertIn("ecology_natural_biomes", received_domains)

    def test_extreme_heat_increases_electricity_and_water_demand(self) -> None:
        sim = EcologyClimateWaterSimulation()
        sim.trigger_weather_event("extreme_heat", "marj_basin", duration_days=3, severity=4)
        impact = sim.last_impacts["marj_basin"]
        self.assertGreater(impact.electricity_demand_multiplier, Decimal("1.00"))
        self.assertGreater(impact.water_demand_multiplier, Decimal("1.00"))


class TestWaterResources(unittest.TestCase):
    def test_supply_demand_balance_and_aquifer_recharge(self) -> None:
        net = create_default_water_resources()
        body_types = {b.body_type for b in net.bodies.values()}
        self.assertEqual(
            body_types,
            {"river", "lake", "natural_reservoir", "dam", "spring", "aquifer"},
        )
        step = net.step_day(
            rainfall_by_region={"marj_basin": Decimal("18.0"), "sarv_highlands": Decimal("12.0"), "neel_coast": Decimal("10.0")},
            drought_severity_by_region={"marj_basin": 0, "sarv_highlands": 0, "neel_coast": 0},
            demand_multiplier_by_region={"marj_basin": Decimal("1.00"), "sarv_highlands": Decimal("1.00"), "neel_coast": Decimal("1.00")},
        )
        self.assertGreater(step["aquifer_recharge_ml"], Decimal("0"))
        bal = net.supply_demand_balance()
        self.assertGreater(bal["total_capacity_ml"], Decimal("0"))
        self.assertGreater(bal["fill_pct"], Decimal("0"))


class TestUrbanWaterAuthority(unittest.TestCase):
    def test_decimal_billing_pipe_repair_and_shortage_policies(self) -> None:
        ua = create_default_urban_authority()
        bill = ua.record_district_consumption("Central Plaza", Decimal("100.00"))
        self.assertEqual(bill, Decimal("145.00"))

        budget_before = ua.conservation_budget
        loss_before = ua.distribution_loss_pct
        ua.open_pipe_repair("t-100", "Harbor Ward", Decimal("4.20"), Decimal("3500.00"))
        ua.complete_pipe_repair("t-100")
        self.assertEqual(ua.conservation_budget, budget_before - Decimal("3500.00"))
        self.assertLess(ua.distribution_loss_pct, loss_before)

        alert = ua.evaluate_shortage_policy(Decimal("32.0"), day=10)
        self.assertEqual(ua.shortage_level, "emergency")
        self.assertEqual(alert.aria_live, "assertive")
        self.assertGreater(ua.drought_surcharge_per_m3, Decimal("0"))
        self.assertEqual(ua.calculate_bill(Decimal("10.00")), Decimal("25.50"))


class TestWaterQuality(unittest.TestCase):
    def test_pollutant_remediation_and_restoration(self) -> None:
        wq = create_default_water_quality()
        before = wq.region_quality_index["marj_basin"]
        wq.record_pollutant("inc-1", "marj_basin", "Fictional Aether-Sludge", severity=4, wastewater_load_pct=Decimal("15.0"))
        after_drop = wq.region_quality_index["marj_basin"]
        self.assertLess(after_drop, before)

        after_remed = wq.remediate_incident("inc-1", Decimal("2200.00"))
        self.assertGreater(after_remed, after_drop)
        self.assertEqual(wq.remediation_budget_spent, Decimal("2200.00"))

        after_restore = wq.run_restoration_program("marj_basin", "Lotus Wetland Buffer", Decimal("5.0"))
        self.assertGreater(after_restore, after_remed)


class TestAgricultureClimate(unittest.TestCase):
    def test_drought_yield_loss_price_spike_and_crop_switching(self) -> None:
        agri = create_default_agriculture()
        base_price = agri.crops["golden_wheat"].base_price_per_kg

        agri.step_day(
            rainfall_by_region={"marj_basin": Decimal("0"), "sarv_highlands": Decimal("0"), "neel_coast": Decimal("0")},
            drought_severity_by_region={"marj_basin": 5, "sarv_highlands": 0, "neel_coast": 0},
            water_fill_pct=Decimal("42.0"),
        )
        self.assertLess(agri.crops["golden_wheat"].yield_index_pct, Decimal("100.0"))
        self.assertGreater(agri.crops["golden_wheat"].current_price_per_kg, base_price)

        agri.switch_crop("marj_basin", "desert_millet", day=2, reason="drought_adaptation")
        self.assertEqual(agri.active_crop_by_region["marj_basin"], "desert_millet")
        self.assertEqual(len(agri.rotation_history), 1)

    def test_rainfall_boost_improves_yield(self) -> None:
        agri = create_default_agriculture()
        agri.crops["coastal_citrus"].yield_index_pct = Decimal("90.0")
        agri.step_day(
            rainfall_by_region={"marj_basin": Decimal("0"), "sarv_highlands": Decimal("0"), "neel_coast": Decimal("12.0")},
            drought_severity_by_region={"marj_basin": 0, "sarv_highlands": 0, "neel_coast": 0},
            water_fill_pct=Decimal("80.0"),
        )
        self.assertGreater(agri.crops["coastal_citrus"].yield_index_pct, Decimal("90.0"))


class TestDemoPersistenceAndAccessibility(unittest.TestCase):
    def test_full_drought_cascade_demo(self) -> None:
        summary = run_drought_cascade_demo(days=12)
        self.assertEqual(summary["schema_version"], SCHEMA_VERSION)
        self.assertTrue(summary["round_trip_exact"])
        self.assertLess(Decimal(summary["river_ml"][1]), Decimal(summary["river_ml"][0]))
        self.assertLess(Decimal(summary["dam_ml"][1]), Decimal(summary["dam_ml"][0]))
        self.assertLess(Decimal(summary["aquifer_ml"][1]), Decimal(summary["aquifer_ml"][0]))
        self.assertLess(Decimal(summary["wheat_yield_pct"][1]), Decimal(summary["wheat_yield_pct"][0]))
        self.assertGreater(Decimal(summary["wheat_price_per_kg"][1]), Decimal(summary["wheat_price_per_kg"][0]))
        self.assertIn(summary["urban_shortage_level"], ("watch", "warning", "emergency"))

    def test_schema_version_delta_json_round_trip(self) -> None:
        sim = EcologyClimateWaterSimulation()
        base = sim.to_dict()
        sim.trigger_weather_event("drought", "marj_basin", duration_days=5, severity=4)
        sim.advance_day()
        delta = sim.diff_from(base)
        serialized = dumps_canonical_json(delta)
        restored = EcologyClimateWaterSimulation.restore_from_delta(base, loads_canonical_json(serialized))
        self.assertEqual(restored.to_dict(), sim.to_dict())

        bad = dict(base)
        bad["schema_version"] = 99
        with self.assertRaises(ValueError):
            EcologyClimateWaterSimulation.from_dict(bad)

    def test_sighted_by_default_and_bilingual_cli(self) -> None:
        char = CharacterProfile(character_id="c1", name="Test")
        self.assertFalse(char.is_blind)

        sim = EcologyClimateWaterSimulation()
        self.assertFalse(sim.characters["player_default"].is_blind)
        self.assertEqual(lang_dir("fa"), "rtl")
        self.assertEqual(lang_dir("en"), "ltr")

        menu_fa = render_menu("fa")
        self.assertIn("dir=rtl", menu_fa)
        out, next_lang, quit_flag = handle_command(sim, "l", lang="en")
        self.assertEqual(next_lang, "fa")
        self.assertFalse(quit_flag)
        self.assertIn("dir=rtl", out)

        report_out, _, _ = handle_command(sim, "1", lang="fa")
        self.assertIn("dir=rtl", report_out)
        self.assertIn("aria-live=polite", report_out)


if __name__ == "__main__":
    unittest.main()
