"""Pytest- and unittest-compatible tests for infrastructure_system (1,000 regions)."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from infrastructure_system import (
    REGION_COUNT_PROVINCES,
    REGION_COUNT_STATES,
    SCHEMA_VERSION,
    TOTAL_REGIONS,
    IncidentSeverity,
    InfrastructureSystem,
    ServiceStatus,
    TicketStatus,
    UtilityType,
)


class TestInfrastructureSystem(unittest.TestCase):
    def setUp(self) -> None:
        t0 = time.perf_counter()
        self.infra = InfrastructureSystem(seed=77)
        self.init_elapsed = time.perf_counter() - t0

    def test_topology_covers_500_provinces_500_states_and_four_utilities(self) -> None:
        self.assertLess(self.init_elapsed, 2.0, f"Init too slow: {self.init_elapsed:.3f}s")
        summary = self.infra.get_national_summary()
        self.assertEqual(summary["total_provinces"], REGION_COUNT_PROVINCES)
        self.assertEqual(summary["total_states"], REGION_COUNT_STATES)
        self.assertEqual(summary["total_regions"], TOTAL_REGIONS)
        self.assertEqual(summary["total_corridors"], 50)
        self.assertEqual(summary["total_facilities"], 5000)
        self.assertEqual(summary["total_links"], 4000)
        self.assertEqual(summary["total_crews"], 4000)

        utils_present = {f.utility for f in self.infra.facilities.values()}
        self.assertEqual(
            utils_present,
            {UtilityType.POWER, UtilityType.WATER, UtilityType.GAS, UtilityType.TELECOM},
        )

    def test_fast_tick_and_selective_regional_weather_spikes(self) -> None:
        t0 = time.perf_counter()
        self.infra.tick(hour=12, season="spring", temperature_c=20.0)
        tick_elapsed = time.perf_counter() - t0
        self.assertLess(tick_elapsed, 1.0, f"Tick across 1,000 regions too slow: {tick_elapsed:.3f}s")

        base_p = self.infra.districts["dist_province_001"].power_demand_mw
        base_unaffected = self.infra.districts["dist_state_001"].power_demand_mw

        # Heatwave ONLY in province_001
        self.infra.tick(
            hour=19,
            season="summer",
            temperature_c=42.0,
            weather_alert="heatwave",
            region_ids={"province_001"},
        )
        self.assertGreater(self.infra.districts["dist_province_001"].power_demand_mw, base_p * 1.4)
        self.assertLess(
            self.infra.districts["dist_state_001"].power_demand_mw,
            base_unaffected * 1.55,
        )

        # Cold snap ONLY in state_003
        base_gas = self.infra.districts["dist_state_003"].gas_demand_m3h
        self.infra.tick(
            hour=20,
            season="winter",
            temperature_c=-10.0,
            weather_alert="cold_snap",
            region_ids={"state_003"},
        )
        self.assertGreater(self.infra.districts["dist_state_003"].gas_demand_m3h, base_gas * 1.5)

    def test_outage_dispatch_repair_and_restoration_in_state(self) -> None:
        did = "dist_state_250"
        ticket = self.infra.trigger_incident(
            UtilityType.POWER,
            did,
            severity=IncidentSeverity.CRITICAL,
            reason_fa="سقوط دکل انتقال برق در طوفان",
            reason_en="Storm knocked out transmission tower",
            repair_ticks=2,
        )
        self.assertEqual(self.infra.districts[did].power_status, ServiceStatus.OUTAGE)
        alerts_fa = self.infra.pop_alerts("fa")
        self.assertTrue(any(a["aria-live"] == "assertive" and a["sound_key"] == "infra_power_outage" for a in alerts_fa))

        self.infra.tick(hour=18, season="autumn", temperature_c=15.0)
        self.assertTrue(self.infra.districts[did].backup_generator_active)

        crew = self.infra.dispatch_crew(ticket.ticket_id)
        self.assertFalse(crew.available)
        self.assertEqual(ticket.status, TicketStatus.REPAIRING)

        self.infra.tick(hour=19, season="autumn", temperature_c=15.0)
        self.assertEqual(ticket.status, TicketStatus.REPAIRING)

        result = self.infra.tick(hour=20, season="autumn", temperature_c=15.0)
        self.assertIn(ticket.ticket_id, result["resolved_tickets"])
        self.assertEqual(ticket.status, TicketStatus.RESOLVED)
        self.assertTrue(crew.available)
        self.assertEqual(self.infra.districts[did].power_status, ServiceStatus.OPERATIONAL)

    def test_gas_leak_safety_shutoff_and_telecom_coverage(self) -> None:
        did = "dist_province_499"
        ticket = self.infra.trigger_incident(
            UtilityType.GAS,
            did,
            severity=IncidentSeverity.CRITICAL,
            reason_fa="نشت گاز در خط اصلی",
            reason_en="Main pipeline gas leak",
            is_gas_leak=True,
            repair_ticks=1,
        )
        self.assertEqual(self.infra.districts[did].gas_status, ServiceStatus.SHUTOFF_SAFETY)
        self.assertEqual(self.infra.districts[did].gas_pressure_pct, 0.0)
        alerts = self.infra.pop_alerts("en")
        self.assertTrue(any(a["sound_key"] == "infra_gas_alarm" and a["aria-live"] == "assertive" for a in alerts))

        self.infra.dispatch_crew(ticket.ticket_id)
        self.infra.tick(hour=10, season="winter", temperature_c=2.0)
        self.assertEqual(self.infra.districts[did].gas_status, ServiceStatus.OPERATIONAL)

        cov = self.infra.query_telecom_coverage("dist_state_500")
        self.assertEqual(cov["region_id"], "state_500")
        self.assertTrue(cov["voice_ok"])
        self.assertTrue(cov["sms_ok"])

    def test_meter_billing_and_compact_json_round_trip(self) -> None:
        meter = self.infra.register_meter("M-100", "Paradise House #1", "city_province_001", "dist_province_001")
        self.infra.tick(hour=14, season="spring", temperature_c=22.0)
        self.assertGreater(meter.power_kwh, 0.0)
        self.assertGreater(meter.balance_due, 0.0)
        self.assertEqual(self.infra.pay_bill("M-100", meter.balance_due), 0.0)

        ticket = self.infra.trigger_incident(UtilityType.WATER, "dist_state_010", is_water_leak=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "infra_save.json"
            self.infra.save_json(path)
            loaded = InfrastructureSystem.load_json(path)
            self.assertEqual(loaded.schema_version, SCHEMA_VERSION)
            self.assertEqual(loaded.get_national_summary()["total_regions"], TOTAL_REGIONS)
            self.assertIn("M-100", loaded.meters)
            self.assertIn(ticket.ticket_id, loaded.tickets)
            self.assertTrue(loaded.links["pipe_wtr_state_010"].leak_detected)


if __name__ == "__main__":
    unittest.main()
