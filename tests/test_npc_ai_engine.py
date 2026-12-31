"""Comprehensive unit, social, anti-absurd, LOD benchmark, delta JSON, and i18n tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from npc_ai_engine.cli import generate_population, main as cli_main, run_demo
from npc_ai_engine.group_coop import CooperationStatus, GroupGoal, GroupManager
from npc_ai_engine.i18n import (
    build_accessible_html_document,
    format_aria_live,
    get_dir,
    t,
)
from npc_ai_engine.lod_scheduler import LODScheduler, LODTier
from npc_ai_engine.models import (
    SCHEMA_VERSION,
    DeltaSaveManager,
    Goal,
    GoalHorizon,
    MemoryEntry,
    NeedsState,
    NPCState,
    PersonalityTraits,
    Relationship,
    Vec2,
    WorldContext,
    apply_delta_json,
    compute_delta,
    load_state_json,
    save_state_json,
    serialize_world_state,
)
from npc_ai_engine.utility_ai import UtilityAIEngine


class TestModelsAndDeltaSave(unittest.TestCase):
    def test_sighted_by_default(self) -> None:
        npc = NPCState(npc_id="n1", name="Sara")
        self.assertFalse(npc.is_blind)

    def test_schema_version_and_delta_round_trip(self) -> None:
        self.assertEqual(SCHEMA_VERSION, 1)
        world = WorldContext(tick=10, economy_index=0.65, hour_of_day=14)
        npcs = {
            "a": NPCState("a", "Alice", position=Vec2(1, 2), funds=120.0),
            "b": NPCState("b", "Bob", position=Vec2(10, 20), funds=80.0),
        }
        mgr = DeltaSaveManager()
        base = mgr.capture_base(npcs, world)

        # Mutate state
        world.tick = 11
        npcs["a"].needs.hunger = 0.25
        npcs["a"].current_action = "eat"
        npcs["b"].funds = 95.0
        npcs["c"] = NPCState("c", "Cyrus", position=Vec2(5, 5))

        delta = mgr.export_delta(npcs, world)
        self.assertEqual(delta["schema_version"], 1)
        self.assertEqual(delta["format"], "delta_v1")

        restored_npcs, restored_world, _ = mgr.import_payload(delta)
        self.assertEqual(restored_world.tick, 11)
        self.assertAlmostEqual(restored_npcs["a"].needs.hunger, 0.25, places=4)
        self.assertEqual(restored_npcs["a"].current_action, "eat")
        self.assertAlmostEqual(restored_npcs["b"].funds, 95.0, places=2)
        self.assertIn("c", restored_npcs)
        self.assertFalse(restored_npcs["c"].is_blind)

        # File round-trip
        with tempfile.TemporaryDirectory() as tmp:
            full_path = Path(tmp) / "full.json"
            delta_path = Path(tmp) / "delta.json"
            save_state_json(full_path, restored_npcs, restored_world)
            save_state_json(delta_path, restored_npcs, restored_world, base_snapshot=base)
            raw_delta = json.loads(delta_path.read_text(encoding="utf-8"))
            self.assertEqual(raw_delta["format"], "delta_v1")

            loaded_npcs, loaded_world, _ = load_state_json(delta_path, base_snapshot=base)
            self.assertEqual(loaded_world.tick, 11)
            self.assertEqual(set(loaded_npcs.keys()), {"a", "b", "c"})

        # Direct helper test
        full_new = serialize_world_state(restored_npcs, restored_world)
        merged = apply_delta_json(base, compute_delta(base, full_new))
        self.assertEqual(merged["world"]["tick"], 11)


class TestUtilityAI(unittest.TestCase):
    def setUp(self) -> None:
        self.ai = UtilityAIEngine()
        self.world = WorldContext(tick=5, economy_index=0.8, job_demand=0.8, urban_safety=0.85, hour_of_day=10)

    def test_critical_hunger_prioritizes_eat(self) -> None:
        npc = NPCState("n1", "Mina", needs=NeedsState(hunger=0.05, energy=0.8, wealth=0.5))
        dec = self.ai.decide(npc, self.world)
        self.assertEqual(dec.chosen_action, "eat")
        self.assertGreater(dec.score, 1.0)

    def test_memory_influences_decision_log(self) -> None:
        npc_pos = NPCState(
            "p",
            "Pos",
            needs=NeedsState(hunger=0.8, energy=0.8, wealth=0.4, social=0.6),
            traits=PersonalityTraits(extraversion=0.5, conscientiousness=0.5, risk=0.6, ambition=0.6, trust=0.6),
            memories=[MemoryEntry(tick=4, action="trade", outcome="success", valence=0.9)],
            funds=100.0,
        )
        npc_neg = NPCState(
            "n",
            "Neg",
            needs=NeedsState(hunger=0.8, energy=0.8, wealth=0.4, social=0.6),
            traits=PersonalityTraits(extraversion=0.5, conscientiousness=0.5, risk=0.6, ambition=0.6, trust=0.6),
            memories=[MemoryEntry(tick=4, action="trade", outcome="failure", valence=-0.9)],
            funds=100.0,
        )
        s_pos = self.ai.score_action(npc_pos, self.ai.catalog["trade"], self.world)
        s_neg = self.ai.score_action(npc_neg, self.ai.catalog["trade"], self.world)
        self.assertGreater(s_pos.memory, 0.0)
        self.assertLess(s_neg.memory, 0.0)
        self.assertGreater(s_pos.total, s_neg.total)

    def test_fallback_recovery_on_plan_failure(self) -> None:
        npc = NPCState("n1", "Dara", needs=NeedsState(hunger=0.08, energy=0.8))
        dec = self.ai.decide(npc, self.world, fail_actions=["eat"], record_memory=True)
        self.assertEqual(dec.fallback_from, "eat")
        self.assertEqual(dec.chosen_action, "rest")
        self.assertTrue(any(m.outcome == "failure" and m.action == "eat" for m in npc.memories))

    def test_anti_absurd_behavior_guard(self) -> None:
        # Broke & starving in a severe storm: must NOT invest, trade, or explore
        storm_world = WorldContext(tick=2, weather_hazard=0.9, urban_safety=0.2, economy_index=0.9)
        npc = NPCState(
            "broke",
            "Kian",
            needs=NeedsState(hunger=0.1, energy=0.12, safety=0.2, health=0.5),
            funds=0.0,
            active_tags=["sleep"],
        )
        ranked = self.ai.rank_actions(npc, storm_world)
        by_name = {b.action: b for b in ranked}
        self.assertTrue(by_name["invest"].blocked)
        self.assertTrue(by_name["trade"].blocked)
        self.assertTrue(by_name["explore"].blocked)
        # eat conflicts with active "sleep" tag
        self.assertTrue(by_name["eat"].blocked)
        self.assertIn("conflicts_with:sleep", by_name["eat"].block_reason)

    def test_no_redundant_eat_when_full(self) -> None:
        npc = NPCState("full", "Neda", needs=NeedsState(hunger=0.99, energy=0.99))
        ranked = {b.action: b for b in self.ai.rank_actions(npc, self.world)}
        self.assertTrue(ranked["eat"].blocked)
        self.assertTrue(ranked["sleep"].blocked)

    def test_short_vs_long_term_goal_boost(self) -> None:
        npc_short = NPCState(
            "s", "Short",
            goals=[Goal("g1", "Study now", GoalHorizon.SHORT, "study", priority=0.9, progress=0.1)],
        )
        npc_long = NPCState(
            "l", "Long",
            goals=[Goal("g2", "Study later", GoalHorizon.LONG, "study", priority=0.9, progress=0.1)],
        )
        bs = self.ai.score_action(npc_short, self.ai.catalog["study"], self.world)
        bl = self.ai.score_action(npc_long, self.ai.catalog["study"], self.world)
        self.assertGreater(bs.goals, bl.goals)


class TestGroupCollaboration(unittest.TestCase):
    def setUp(self) -> None:
        self.gm = GroupManager()
        self.world = WorldContext(tick=1, economy_index=0.75)

    def test_cooperation_agreement_and_task_division(self) -> None:
        a = NPCState(
            "a", "Alice",
            traits=PersonalityTraits(extraversion=0.8, conscientiousness=0.85, trust=0.85),
            skills={"craft": 0.95, "trade": 0.3},
        )
        b = NPCState(
            "b", "Bob",
            traits=PersonalityTraits(extraversion=0.75, conscientiousness=0.8, trust=0.8),
            skills={"craft": 0.35, "trade": 0.92},
        )
        team = self.gm.create_team("t1", "Artisan Guild", [a, b], GroupGoal("gg1", "Build shop", 4.0))
        outcome = self.gm.negotiate(team, [a, b], self.world)
        self.assertEqual(outcome.status, CooperationStatus.AGREED)
        self.assertAlmostEqual(sum(outcome.profit_split.values()), 1.0, places=4)

        tasks = self.gm.divide_tasks(
            team, [a, b],
            [("k1", "Craft goods", "craft", 1.0), ("k2", "Sell goods", "trade", 1.0)],
        )
        assigned = {t.task_id: t.assigned_npc_id for t in tasks}
        self.assertEqual(assigned["k1"], "a")
        self.assertEqual(assigned["k2"], "b")

        gained = self.gm.step_team_goal(team, {"a": a, "b": b})
        self.assertGreater(gained, 0.0)
        self.assertGreater(team.goal.progress, 0.0)

        # Group voting
        dec = self.gm.group_decide(
            "location",
            [a, b],
            {"a": {"harbor": 0.9, "hill": 0.2}, "b": {"harbor": 0.8, "hill": 0.3}},
        )
        self.assertTrue(dec.agreed)
        self.assertEqual(dec.chosen_option, "harbor")

        # Commercial & social partnerships
        p_comm = self.gm.form_partnership("pc", "commercial", a, b, shared_capital=500.0)
        p_soc = self.gm.form_partnership("ps", "social", a, b)
        self.assertEqual(p_comm.status, CooperationStatus.ACTIVE)
        self.assertEqual(p_soc.kind, "social")

    def test_conflict_of_interest_causes_failed_cooperation(self) -> None:
        r1 = NPCState(
            "r1", "Rival1", role="merchant",
            traits=PersonalityTraits(trust=0.1, ambition=0.95, conscientiousness=0.3, extraversion=0.2),
            relationships={"r2": Relationship("r2", affinity=-0.8, trust=0.1)},
        )
        r2 = NPCState(
            "r2", "Rival2", role="merchant",
            traits=PersonalityTraits(trust=0.12, ambition=0.92, conscientiousness=0.3, extraversion=0.2),
            relationships={"r1": Relationship("r1", affinity=-0.75, trust=0.12)},
        )
        team = self.gm.create_team("t_fail", "Rival Pact", [r1, r2])
        outcome = self.gm.negotiate(team, [r1, r2], self.world, proposed_split={"r1": 0.9, "r2": 0.1})
        self.assertEqual(outcome.status, CooperationStatus.FAILED)
        self.assertGreaterEqual(len(outcome.conflicts), 2)


class TestLODSchedulerAndBenchmark(unittest.TestCase):
    def test_three_tier_classification(self) -> None:
        sched = LODScheduler(full_radius=50.0, summary_radius=200.0)
        obs = Vec2(0.0, 0.0)
        self.assertEqual(sched.classify_tier(NPCState("1", "Near", position=Vec2(10, 10)), obs), LODTier.FULL)
        self.assertEqual(sched.classify_tier(NPCState("2", "Mid", position=Vec2(120, 0)), obs), LODTier.SUMMARY)
        self.assertEqual(sched.classify_tier(NPCState("3", "Far", position=Vec2(300, 300)), obs), LODTier.COHORT)

    def test_benchmark_1200_npcs_and_determinism(self) -> None:
        npcs_a = generate_population(1200)
        npcs_b = generate_population(1200)
        world_a = WorldContext(tick=0, economy_index=0.65, job_demand=0.7, hour_of_day=9)
        world_b = WorldContext(tick=0, economy_index=0.65, job_demand=0.7, hour_of_day=9)
        obs = Vec2(0.0, 0.0)

        sched_a = LODScheduler()
        sched_b = LODScheduler()
        report_a = sched_a.benchmark(npcs_a, world_a, obs, ticks=10)
        report_b = sched_b.benchmark(npcs_b, world_b, obs, ticks=10)

        self.assertEqual(report_a.total_npcs, 1200)
        self.assertGreater(report_a.full_count, 0)
        self.assertGreater(report_a.summary_count, 0)
        self.assertGreater(report_a.cohort_count, 0)
        self.assertEqual(report_a.full_count + report_a.summary_count + report_a.cohort_count, 1200)
        self.assertGreater(report_a.elapsed_ms, 0.0)
        self.assertGreater(report_a.peak_memory_kb, 0.0)

        # Deterministic consistency across runs
        self.assertEqual(
            {k: v.current_action for k, v in npcs_a.items()},
            {k: v.current_action for k, v in npcs_b.items()},
        )
        self.assertEqual(report_a.cache_hits, report_b.cache_hits)


class TestBilingualAccessibilityAndCLI(unittest.TestCase):
    def test_fa_en_direction_and_aria_live(self) -> None:
        self.assertEqual(get_dir("fa"), "rtl")
        self.assertEqual(get_dir("en"), "ltr")
        self.assertNotEqual(t("app_title", "fa"), t("app_title", "en"))

        live_fa = format_aria_live("تست", lang="fa")
        self.assertIn('dir="rtl"', live_fa)
        self.assertIn('aria-live="polite"', live_fa)
        self.assertIn('lang="fa"', live_fa)

        doc = build_accessible_html_document("Title", "<p>Body</p>", lang="fa", live_announcement="اعلان")
        self.assertIn('<html lang="fa" dir="rtl">', doc)
        self.assertIn('aria-live="polite"', doc)

    def test_cli_demo_and_html_export(self) -> None:
        lines_en = run_demo("en")
        lines_fa = run_demo("fa")
        self.assertTrue(any("sighted" in ln for ln in lines_en))
        self.assertTrue(any("بینا" in ln for ln in lines_fa))

        with tempfile.TemporaryDirectory() as tmp:
            out_html = Path(tmp) / "report_fa.html"
            rc = cli_main(["--lang", "fa", "html", "--out", str(out_html), "--count", "1000", "--ticks", "5"])
            self.assertEqual(rc, 0)
            content = out_html.read_text(encoding="utf-8")
            self.assertIn('dir="rtl"', content)
            self.assertIn('aria-live="polite"', content)


if __name__ == "__main__":
    unittest.main()
