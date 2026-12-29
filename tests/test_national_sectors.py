"""Comprehensive unit tests for `national_sectors` (unittest & pytest compatible)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import time
import unittest

from national_sectors import NationalSectorsManager, SCHEMA_VERSION, TOTAL_REGIONS


class TestNationalSectors(unittest.TestCase):
    def setUp(self) -> None:
        self.mgr = NationalSectorsManager(seed=12345)

    def test_all_1000_regions_and_fast_init_tick(self) -> None:
        t0 = time.perf_counter()
        mgr = NationalSectorsManager(seed=77)
        init_elapsed = time.perf_counter() - t0
        self.assertLess(init_elapsed, 2.0)

        t1 = time.perf_counter()
        mgr.tick()
        tick_elapsed = time.perf_counter() - t1
        self.assertLess(tick_elapsed, 2.0)

        summary = mgr.get_national_summary()
        self.assertEqual(summary["schema_version"], SCHEMA_VERSION)
        self.assertEqual(summary["regions"]["total"], TOTAL_REGIONS)
        self.assertEqual(summary["regions"]["provinces"], 500)
        self.assertEqual(summary["regions"]["states"], 500)
        self.assertIn("province_001", mgr.registry)
        self.assertIn("province_500", mgr.registry)
        self.assertIn("state_001", mgr.registry)
        self.assertIn("state_500", mgr.registry)

        for rid in ("province_001", "province_250", "province_500", "state_001", "state_500"):
            ov = mgr.get_region_overview(rid)
            self.assertGreaterEqual(ov["defense"]["bases_count"], 2)
            self.assertTrue(ov["aerospace"]["facility"])
            self.assertTrue(ov["ai_hubs"]["hub_id"])
            self.assertGreaterEqual(ov["knowledge_companies"]["companies_count"], 1)
            self.assertEqual(ov["charities_ngos"]["charities_count"], 1)
            self.assertEqual(ov["charities_ngos"]["ngos_count"], 1)

    def test_defense_branches_and_coastal_navy(self) -> None:
        coastal_seen = 0
        inland_with_command = 0
        for spec in self.mgr.registry.regions:
            bases = self.mgr.defense.get_region_bases(spec.region_id)
            branches = {b.branch for b in bases}
            self.assertIn("army", branches)
            self.assertIn("air_force", branches)
            if spec.is_coastal:
                self.assertIn("navy", branches)
                coastal_seen += 1
            else:
                self.assertNotIn("navy", branches)
                cmd = self.mgr.defense.get_naval_command_base(spec.region_id)
                self.assertIsNotNone(cmd)
                self.assertTrue(cmd.is_coastal_station)
                inland_with_command += 1

        self.assertGreater(coastal_seen, 0)
        self.assertGreater(inland_with_command, 0)

        dep = self.mgr.defense.deploy_disaster_relief("province_010", "flood", personnel_count=200)
        self.assertEqual(dep.status, "active")
        self.assertEqual(len(self.mgr.defense.get_active_deployments("province_010")), 1)

    def test_aerospace_weather_gated_launch(self) -> None:
        sat = self.mgr.aerospace.schedule_launch("province_020", "earth_observation", payload_kg=600.0)
        delayed = self.mgr.aerospace.attempt_launch(
            sat.satellite_id,
            weather={"severe": True, "condition": "thunderstorm", "wind_kmh": 80.0},
            tick=1,
        )
        self.assertEqual(delayed.status, "delayed_weather")

        alerts = self.mgr.get_announcements(aria_live="assertive", category="aerospace")
        self.assertGreaterEqual(len(alerts), 1)
        self.assertIn("message_fa", alerts[-1])
        self.assertIn("message_en", alerts[-1])

        launched = self.mgr.aerospace.attempt_launch(
            sat.satellite_id,
            weather={"severe": False, "condition": "clear", "wind_kmh": 12.0, "visibility_km": 15.0},
            tick=2,
        )
        self.assertEqual(launched.status, "launched")

    def test_ai_hub_power_throttling_and_safety_audit(self) -> None:
        rid = "state_025"  # supercomputer node
        hub = self.mgr.ai_hubs.get_region_hub(rid)
        self.assertIsNotNone(hub)
        self.assertGreater(hub.power_demand_mw, 0.0)
        self.assertGreater(hub.cooling_demand_mw, 0.0)

        res = self.mgr.tick(power_by_region={rid: {"outage": True}})
        self.assertGreaterEqual(res["throttled_ai_hubs"], 1)
        self.assertTrue(self.mgr.ai_hubs.get_region_hub(rid).throttled)

        audited = self.mgr.ai_hubs.run_safety_audit(rid, score=52.0, tick=2)
        self.assertEqual(audited.safety_status, "failed")
        self.assertTrue(audited.throttled)

    def test_knowledge_companies_rd_patents_funding_tax(self) -> None:
        comps = self.mgr.knowledge_companies.get_region_companies("province_001")
        self.assertGreaterEqual(len(comps), 1)
        c = comps[0]
        before_patents = c.patents
        self.mgr.knowledge_companies.register_patent(c.company_id, count=3, tick=1)
        self.assertEqual(c.patents, before_patents + 3)

        self.mgr.knowledge_companies.grant_tax_incentive(c.company_id, 42.5, tick=1)
        self.assertEqual(c.tax_incentive_pct, 42.5)

        if c.funding_stage != "public":
            old_stage = c.funding_stage
            self.mgr.knowledge_companies.advance_funding_stage(c.company_id, tick=2)
            self.assertNotEqual(c.funding_stage, old_stage)

    def test_charities_ngos_donations_volunteers_crisis(self) -> None:
        charity = self.mgr.charities_ngos.get_region_orgs("state_010", org_type="charity")[0]
        ngo = self.mgr.charities_ngos.get_region_orgs("state_010", org_type="ngo")[0]
        self.assertEqual(charity.org_type, "charity")
        self.assertEqual(ngo.org_type, "ngo")

        old_don = charity.donations_usd
        self.mgr.charities_ngos.record_donation(charity.org_id, 50_000.0, tick=1)
        self.assertEqual(charity.donations_usd, old_don + 50_000.0)

        old_vol = ngo.volunteers
        self.mgr.charities_ngos.launch_volunteer_drive(ngo.org_id, 40, tick=1)
        self.assertEqual(ngo.volunteers, old_vol + 40)

        camp = self.mgr.charities_ngos.launch_crisis_campaign("state_010", "earthquake", target_usd=200_000.0)
        self.assertEqual(camp.status, "active")
        self.assertEqual(len(self.mgr.charities_ngos.get_active_campaigns("state_010")), 1)

    def test_bilingual_aria_live_and_delta_json_roundtrip(self) -> None:
        self.mgr.defense.deploy_disaster_relief("province_005", "storm", tick=1)
        sat = self.mgr.aerospace.schedule_launch("state_020", "telecom", tick=1)
        self.mgr.aerospace.attempt_launch(sat.satellite_id, weather={"severe": True, "condition": "storm"}, tick=1)
        self.mgr.ai_hubs.run_safety_audit("province_025", score=91.5, tick=1)
        c = self.mgr.knowledge_companies.get_region_companies("state_005")[0]
        self.mgr.knowledge_companies.grant_tax_incentive(c.company_id, 30.0, tick=1)
        ch = self.mgr.charities_ngos.get_region_orgs("province_005", org_type="charity")[0]
        self.mgr.charities_ngos.record_donation(ch.org_id, 25_000.0, tick=1)

        fa_items = self.mgr.get_announcements(lang="fa")
        en_items = self.mgr.get_announcements(lang="en")
        self.assertGreaterEqual(len(fa_items), 5)
        self.assertEqual(len(fa_items), len(en_items))
        self.assertIn("sound_key", fa_items[0])
        self.assertIn(fa_items[0]["aria_live"], ("polite", "assertive"))

        raw_ann = self.mgr.a11y.list()[-1]
        self.assertIn('dir="rtl"', raw_ann.to_aria_html("fa"))
        self.assertIn('dir="ltr"', raw_ann.to_aria_html("en"))

        with tempfile.TemporaryDirectory() as td:
            save_path = Path(td) / "national_sectors_delta.json"
            self.mgr.save_delta_json(save_path)
            payload = json.loads(save_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema_version"], SCHEMA_VERSION)
            self.assertLess(save_path.stat().st_size, 250_000)  # compact delta!

            restored = NationalSectorsManager.load_delta_json(save_path)
            self.assertEqual(restored.seed, self.mgr.seed)
            self.assertEqual(
                restored.knowledge_companies.get_company(c.company_id).tax_incentive_pct,
                30.0,
            )
            self.assertEqual(
                restored.charities_ngos.get_org(ch.org_id).donations_usd,
                ch.donations_usd,
            )
            self.assertEqual(
                restored.aerospace.get_satellite(sat.satellite_id).status,
                "delayed_weather",
            )


if __name__ == "__main__":
    unittest.main()
