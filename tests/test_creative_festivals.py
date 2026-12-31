"""Comprehensive unit & integration test suite for Package 06 (`creative_festivals_integration`)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from creative_festivals_integration import (
    AccessibleFestivalCLI,
    EventType,
    PersistenceStore,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    extract_live_metrics,
    migrate_v0_to_v1,
    run_acceptance_scenario,
    run_benchmarks,
)
from creative_festivals_integration.acceptance_scenario import build_live_simulation
from creative_festivals_integration.events import seed_all_15_city_events


class TestCreativeFestivalsIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.sim = build_live_simulation()

    # Section A
    def test_all_15_event_types_covered(self) -> None:
        reg = seed_all_15_city_events()
        self.assertEqual(len(EventType), 15)
        self.assertEqual(len(reg.covered_types()), 15)
        street_art = reg.by_type(EventType.LEGAL_STREET_ART)
        self.assertTrue(street_art[0].requires_permit)
        self.assertTrue(street_art[0].permit_approved)

    # Section B & C
    def test_festival_decimal_economy_and_spillovers(self) -> None:
        fest = self.sim["festivals"].get("fest_paradise_sound")
        self.assertIsNotNone(fest)
        report = self.sim["economy"].evaluate_festival(fest)
        self.assertIsInstance(report.total_revenue, Decimal)
        self.assertIsInstance(report.profit_loss, Decimal)
        self.assertEqual(
            report.total_revenue,
            report.ticket_revenue
            + report.sponsorship_revenue
            + report.booth_revenue
            + report.product_sales_revenue
            + report.ad_contract_revenue,
        )
        self.assertGreater(report.spillover.hotels, Decimal("0.00"))
        self.assertGreater(report.spillover.restaurants, Decimal("0.00"))
        self.assertGreater(report.spillover.transit, Decimal("0.00"))
        self.assertGreater(report.spillover.neighborhood_economy, Decimal("0.00"))

    def test_festival_capacity_enforcement(self) -> None:
        fest = self.sim["festivals"].get("fest_paradise_sound")
        with self.assertRaises(ValueError):
            fest.sell_ticket("tkt_over", "evt_music_01", "npc_x", Decimal("45.00"), quantity=99999)

    # Section D
    def test_artists_and_audiences_sighted_by_default(self) -> None:
        for artist in self.sim["npc_engine"].artists.values():
            self.assertFalse(artist.is_blind)
        for npc in self.sim["npc_engine"].audiences.values():
            self.assertFalse(npc.is_blind)
        self.assertGreaterEqual(len(self.sim["npc_engine"].art_groups), 1)
        self.assertTrue(all(a.works_completed >= 2 for a in self.sim["npc_engine"].artists.values()))

    # Section E
    def test_media_pr_and_reputation(self) -> None:
        media = self.sim["media"]
        self.assertGreaterEqual(len(media.items), 6)
        self.assertGreater(media.total_ad_value(), Decimal("0.00"))
        rep = media.media_reputation_score()
        self.assertGreater(rep, Decimal("70.00"))
        self.assertLessEqual(rep, Decimal("100.00"))
        self.assertGreaterEqual(len(media.event_archive), 1)

    # Section F
    def test_cultural_tourism_packages_decimal(self) -> None:
        tourism = self.sim["tourism"]
        self.assertGreaterEqual(len(tourism.routes), 2)
        self.assertGreaterEqual(len(tourism.packages), 2)
        self.assertGreater(tourism.total_tourism_revenue(), Decimal("0.00"))
        self.assertGreaterEqual(len(tourism.cross_country_links), 1)

    # Section G
    def test_bilingual_nvda_accessible_cli(self) -> None:
        fest = self.sim["festivals"].get("fest_paradise_sound")
        reg = self.sim["registry"]
        cli_fa = AccessibleFestivalCLI(lang="fa")
        sched = cli_fa.announce_festival_schedule(fest)
        self.assertEqual(sched[0].direction, "rtl")
        self.assertIn('dir="rtl"', sched[0].format_cli())
        self.assertIn('aria-live="polite"', sched[0].format_cli())

        guide = cli_fa.get_audio_guide("museum")
        self.assertEqual(guide.direction, "rtl")
        search = cli_fa.search_events_voice(reg, "music")
        self.assertIn("جشنواره", search.message)

        cli_fa.update_volumes(music_volume=25, speech_volume=95)
        self.assertEqual(cli_fa.audio.music_volume, 25)
        self.assertEqual(cli_fa.audio.speech_volume, 95)

        alert = cli_fa.alert_new_event(reg.get("evt_music_01"))
        self.assertEqual(alert.politeness, "assertive")

    # Section H
    def test_all_12_ecosystem_links_active(self) -> None:
        links = self.sim["bridge"].evaluate_all_links()
        self.assertEqual(len(links), 12)
        self.assertTrue(all(link.active for link in links), [l for l in links if not l.active])

    # Section I
    def test_persistence_v0_migration_and_delta_json(self) -> None:
        legacy_v0 = {
            "works": ["Legacy Work"],
            "contracts": [{"contract_id": "c_leg", "fee": 500}],
            "artist_fame": {"art_01": 22.5},
            "event_revenue": {"evt_1": 1000},
            "audience_records": [{"npc_id": "aud_0", "wallet_budget": 150}],
        }
        migrated = migrate_v0_to_v1(legacy_v0)
        self.assertEqual(migrated["schema_version"], SCHEMA_VERSION)
        self.assertEqual(migrated["contracts"][0]["fee"], "500.00")
        self.assertEqual(migrated["artist_fame"]["art_01"], "22.50")
        self.assertFalse(migrated["audience_records"][0]["is_blind"])

        store = PersistenceStore()
        with tempfile.TemporaryDirectory() as tmp:
            snap = Path(tmp) / "state.json"
            dpath = Path(tmp) / "delta.json"
            store.save_snapshot(snap, migrated)
            loaded = store.load_snapshot(snap)
            updated = {**loaded, "event_revenue": {"evt_1": "1250.00"}}
            delta = store.save_delta(dpath, loaded, updated)
            self.assertIn("event_revenue", delta["set"])
            rebuilt = store.load_and_apply_delta(loaded, dpath)
            self.assertEqual(rebuilt["event_revenue"]["evt_1"], "1250.00")
            self.assertEqual(apply_delta(loaded, compute_delta(loaded, updated)), updated)

    # Section J
    def test_acceptance_scenario_and_benchmarks(self) -> None:
        acc = run_acceptance_scenario()
        self.assertEqual(acc["status"], "passed")
        self.assertTrue(acc["all_12_links_active"])
        self.assertTrue(acc["delta_roundtrip_verified"])
        self.assertEqual(acc["event_types_covered"], 15)

        bench = run_benchmarks(iterations=20)
        self.assertGreaterEqual(bench["total_cpu_ms"], 0.0)
        self.assertGreater(bench["peak_memory_kb"], 0.0)

    # Section K
    def test_live_metrics_extraction(self) -> None:
        metrics = extract_live_metrics(self.sim)
        self.assertEqual(metrics.cultural_centers, 5)
        self.assertEqual(metrics.event_types_covered, 15)
        self.assertGreater(metrics.total_creative_industry_revenue, Decimal("0.00"))
        self.assertTrue(metrics.all_12_links_active)


if __name__ == "__main__":
    unittest.main()
