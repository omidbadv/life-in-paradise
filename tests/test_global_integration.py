"""Comprehensive unittest suite for Global Civilization Package 06 (Sections A-L)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from global_media_integration import (
    AuthoritativeEventLog,
    BilingualText,
    CulturalEventsManager,
    CulturalExchangeProgram,
    GlobalNPC,
    GroundedWorldNewsEngine,
    HallucinatedNewsError,
    INTERNATIONAL_EVENT_TYPES,
    InternationalEvent,
    InternationalEventRegistry,
    InternationalMediaNetwork,
    ParticipantStay,
    PersistenceError,
    SCHEMA_VERSION,
    SecurityViolationError,
    ValidationError,
    VerifiedSimulationEvent,
    apply_delta,
    compute_delta,
    export_world_state,
    load_json_with_recovery,
    migrate_v0_to_v1,
    restore_world_state,
    run_benchmark_suite,
    run_three_country_acceptance_scenario,
    save_json_with_backup,
)
from global_media_integration.media import OUTLET_TYPES


class TestGlobalMediaIntegration(unittest.TestCase):
    def test_section_a_media_network(self) -> None:
        net = InternationalMediaNetwork()
        net.bootstrap_default_network()
        present_types = {o.outlet_type for o in net.outlets.values()}
        self.assertEqual(present_types, set(OUTLET_TYPES))
        self.assertGreaterEqual(len(net.programs), 5)
        self.assertGreaterEqual(len(net.interviews), 1)
        self.assertTrue(all(o.text_first and o.listenable for o in net.outlets.values()))

    def test_section_b_grounded_news_blocks_hallucinations(self) -> None:
        log = AuthoritativeEventLog()
        net = InternationalMediaNetwork()
        net.bootstrap_default_network()
        engine = GroundedWorldNewsEngine(log, net)

        # Fake event MUST be blocked
        with self.assertRaises(HallucinatedNewsError):
            engine.publish_from_event_id("NON-EXISTENT-EVENT-999")
        self.assertEqual(len(engine.blocked_attempts), 1)
        self.assertEqual(len(net.archive), 0)

        # Real verified event MUST publish cleanly in EN & FA
        log.record(
            VerifiedSimulationEvent(
                event_id="REAL-FAC-01",
                event_type="factory_opening",
                tick=1,
                timestamp="2026-12-30T08:00:00+00:00",
                country_code="PRV",
                city="Tehran Nova",
                metrics={"investment_usd": "2500000.00"},
                summary=BilingualText("Solar plant opened.", "نیروگاه خورشیدی افتتاح شد."),
            )
        )
        article = engine.publish_from_event_id("REAL-FAC-01")
        self.assertEqual(article.source_event_id, "REAL-FAC-01")
        self.assertIn("PRV", article.headline.en)
        self.assertIn("افتتاح", article.headline.fa)
        self.assertTrue(article.verified_grounded)

    def test_section_c_all_15_international_events(self) -> None:
        self.assertEqual(len(INTERNATIONAL_EVENT_TYPES), 15)
        log = AuthoritativeEventLog()
        reg = InternationalEventRegistry(log)
        for i, ev_type in enumerate(INTERNATIONAL_EVENT_TYPES, start=1):
            ev = InternationalEvent(
                event_id=f"EV-{i:02d}",
                event_type=ev_type,
                title=BilingualText(f"Event {i}", f"رویداد {i}"),
                host_country="SOL",
                city="Helios",
                venue="Grand Hall",
                start_tick=2,
                end_tick=4,
                capacity=100,
                cost_usd=Decimal("1000.50"),
                organizer="Global Org",
            )
            ev.add_participant("NPC-1")
            reg.schedule_event(ev)
        self.assertEqual(len(reg.events), 15)
        self.assertEqual(reg.total_budget_usd(), Decimal("15007.50"))
        reg.advance_tick(3)
        self.assertTrue(all(e.status == "active" for e in reg.events.values()))

    def test_section_d_cultural_competitions_and_ticket_revenue(self) -> None:
        log = AuthoritativeEventLog()
        mgr = CulturalEventsManager(log)
        prog = CulturalExchangeProgram(
            program_id="CP-01",
            program_type="fictional_music_competition",
            title=BilingualText("World Melody Cup", "جام ملودی جهان"),
            host_country="PRV",
            city="Tehran Nova",
            participating_countries=["PRV", "SOL"],
            tick=5,
            ticket_price_usd=Decimal("25.50"),
        )
        prog.add_participant_stay(ParticipantStay("NPC-A", "SOL", Decimal("400.00"), Decimal("200.00")))
        rev = prog.sell_tickets(40)
        mgr.register_program(prog)
        self.assertEqual(rev, Decimal("1020.00"))
        self.assertEqual(mgr.total_ticket_revenue_usd(), Decimal("1020.00"))
        self.assertEqual(prog.total_travel_and_accommodation_usd(), Decimal("600.00"))
        self.assertGreater(prog.tourism_boost_index, Decimal("0.00"))

    def test_section_e_npc_lifecycle_sighted_by_default(self) -> None:
        npc = GlobalNPC(
            npc_id="NPC-TEST-01",
            full_name="Sara Kiani",
            birth_country="PRV",
            upbringing_country="PRV",
            current_country="PRV",
            current_city="Tehran Nova",
            citizenships=["PRV"],
            learned_languages=["fa"],
        )
        self.assertFalse(npc.is_blind)
        npc.study_abroad("SOL", "Helios U", tick=1)
        npc.migrate_for_work(
            to_country="VRD",
            to_city="Port Azure",
            employer_company_id="CMP-1",
            role="Engineer",
            tick=2,
            new_language="en",
        )
        npc.connect_friend("NPC-FRIEND-01")
        npc.add_family_member("NPC-FAM-01")
        npc.add_cross_border_business("CMP-1")
        self.assertEqual(npc.birth_country, "PRV")
        self.assertEqual(npc.current_country, "VRD")
        self.assertIn("PRV", npc.citizenships)
        self.assertEqual(npc.learned_languages, ["fa", "en"])
        self.assertEqual(npc.migration_count, 1)
        self.assertEqual(len(npc.travel_history), 2)

    def test_section_f_g_h_bridge_autonomous_damping_and_cli(self) -> None:
        bundle = run_three_country_acceptance_scenario()
        # Economic damping guard clamps extreme shock
        res = bundle.simulator.tick(mode="cohort", raw_shock=Decimal("0.999"))
        self.assertEqual(res["damped_growth"], "0.025")
        self.assertGreaterEqual(bundle.simulator.damping_guard_triggers, 1)

        # CLI bilingual EN (ltr) and FA (rtl) + aria-live
        cli = bundle.cli
        base_dt = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
        en_ann = cli.announce_country("SOL", base_utc=base_dt)
        self.assertEqual(en_ann.direction, "ltr")
        self.assertEqual(en_ann.aria_live, "polite")
        self.assertIn("13:00", en_ann.text)  # UTC+1

        toggle_ann = cli.toggle_language()
        self.assertEqual(toggle_ann.direction, "rtl")
        self.assertEqual(toggle_ann.aria_live, "assertive")
        fa_ann = cli.announce_country("PRV", base_utc=base_dt)
        self.assertEqual(fa_ann.direction, "rtl")
        self.assertIn("15:00", fa_ann.text)  # UTC+3
        self.assertIn("پارسیا", fa_ann.text)

    def test_section_i_persistence_migration_backup_recovery_delta_security(self) -> None:
        bundle = run_three_country_acceptance_scenario()
        state = export_world_state(
            adapters=bundle.adapters,
            event_log=bundle.event_log,
            media_network=bundle.media_network,
            event_registry=bundle.event_registry,
            cultural_manager=bundle.cultural_manager,
            npc_manager=bundle.npc_manager,
            current_tick=bundle.simulator.current_tick,
        )
        self.assertEqual(state["schema_version"], SCHEMA_VERSION)

        # v0 -> v1 migration
        v0 = {"countries": [], "relations": []}
        migrated = migrate_v0_to_v1(v0)
        self.assertEqual(migrated["schema_version"], 1)
        self.assertEqual(migrated["migrated_from"], 0)

        # Ownership / financial contradiction guard
        bad_state = json.loads(json.dumps(state))
        bad_state["companies"][0]["cash_balance"] = "-10.00"
        with self.assertRaises(SecurityViolationError):
            restore_world_state(bad_state)

        bad_owner = json.loads(json.dumps(state))
        bad_owner["companies"][0]["owner_npc_id"] = "GHOST-NPC-404"
        with self.assertRaises(SecurityViolationError):
            restore_world_state(bad_owner)

        # Invalid ID guard
        bad_id = json.loads(json.dumps(state))
        bad_id["countries"][0]["code"] = "BAD ID!!"
        with self.assertRaises(ValidationError):
            restore_world_state(bad_id)

        # Backup creation & corrupted-save recovery
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = Path(tmpdir) / "world_save.json"
            save_json_with_backup(save_path, state)
            # Second save creates .bak
            state_v2 = dict(state)
            state_v2["current_tick"] = state["current_tick"] + 1
            save_json_with_backup(save_path, state_v2)

            # Corrupt primary file
            save_path.write_text("{corrupted json", encoding="utf-8")
            recovered, from_bak = load_json_with_recovery(save_path)
            self.assertTrue(from_bak)
            self.assertEqual(recovered["current_tick"], state["current_tick"])

            # Delete backup too -> must raise PersistenceError
            bak_path = save_path.with_suffix(".json.bak")
            bak_path.unlink()
            with self.assertRaises(PersistenceError):
                load_json_with_recovery(save_path)

        # Delta JSON roundtrip
        delta = compute_delta(state, state_v2)
        self.assertTrue(delta["is_delta"])
        self.assertEqual(list(delta["changes"].keys()), ["current_tick"])
        applied = apply_delta(state, delta)
        self.assertEqual(applied["current_tick"], state_v2["current_tick"])

    def test_section_j_three_country_acceptance_scenario(self) -> None:
        bundle = run_three_country_acceptance_scenario()
        s = bundle.summary
        self.assertEqual(s["countries"], 3)
        self.assertEqual(s["diplomatic_relations"], 3)
        self.assertEqual(s["shipment_status"], "settled")
        self.assertEqual(s["settlement"]["invoice_amount"], "50000.00")
        self.assertEqual(s["settlement"]["debited_amount"], "62500.00")  # USD->SLR @ 1.25
        self.assertEqual(s["settlement"]["credited_amount"], "200000.00")  # USD->PRR @ 4.00
        self.assertEqual(s["migrated_npc_birth_country"], "PRV")
        self.assertEqual(s["migrated_npc_current_country"], "VRD")
        self.assertFalse(s["migrated_npc_is_blind"])
        self.assertEqual(s["international_event_types_scheduled"], 15)
        self.assertEqual(s["ticket_revenue_usd"], "5400.00")
        self.assertTrue(s["hallucination_blocked"])
        self.assertGreater(s["total_news_archive"], 15)

    def test_section_k_benchmarks_smoke(self) -> None:
        rows = run_benchmark_suite(npc_scales=(50,), ticks_per_run=5)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertGreaterEqual(row["cpu_ms"], 0.0)
            self.assertGreater(row["peak_kb"], 0.0)
            self.assertGreater(row["save_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
