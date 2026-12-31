"""Unit tests for persistent_world_social (Sections 32, 48, 49)."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from persistent_world_social import (
    ACTIVITY_LEVELS,
    AntiSpamConfig,
    CatchUpConfig,
    EventDefinition,
    GlobalEventEngine,
    OfflineCatchUpEngine,
    SCHEMA_VERSION,
    SocialNetworkEngine,
    SpamGuardError,
    VALID_SCOPES,
    default_world_snapshot,
    text_direction,
)
from persistent_world_social.cli import run_demo


class TestSocialNetworkSection32(unittest.TestCase):
    def setUp(self) -> None:
        self.sn = SocialNetworkEngine(
            spam_config=AntiSpamConfig(
                duplicate_window_seconds=300,
                rate_window_seconds=60,
                max_actions_per_window=4,
                min_post_interval_seconds=2,
                penalty_on_spam=-3.0,
            ),
            locale="en",
        )
        self.sn.register_account("a1", "omid", "Omid", "امید", role="founder", verified=True)
        self.sn.register_account("a2", "sara", "Sara", "سارا")
        self.sn.register_account("a3", "reza", "Reza", "رضا")

    def test_full_social_features_and_online_to_offline_impact(self) -> None:
        page = self.sn.create_business_page("a1", "Paradise Cafe", "کافه بهشت", "dining")
        self.assertTrue(self.sn.follow("a2", "a1", timestamp="2026-12-01T10:00:00Z"))
        self.assertTrue(self.sn.follow("a2", page["page_id"], timestamp="2026-12-01T10:00:05Z"))

        group = self.sn.create_interest_group("a1", "Builders", "سازندگان", "architecture")
        self.assertTrue(self.sn.join_group(group["group_id"], "a2"))
        self.assertFalse(self.sn.join_group(group["group_id"], "a2"))

        post = self.sn.create_post(
            "a1",
            "Grand opening at Paradise Cafe!",
            "افتتاحیه بزرگ کافه بهشت!",
            business_page_id=page["page_id"],
            group_id=group["group_id"],
            timestamp="2026-12-01T10:01:00Z",
        )
        self.sn.add_comment(post["post_id"], "a2", "Count me in!", "من هم می‌آیم!", timestamp="2026-12-01T10:01:10Z")
        rx = self.sn.react_to_post(post["post_id"], "a2", "love", timestamp="2026-12-01T10:01:15Z")
        self.assertTrue(rx["changed"])

        ev = self.sn.create_social_event("a1", "Coffee Meetup", "دورهمی قهوه", "Main Square", "2026-12-05T18:00:00Z")
        self.sn.rsvp_event(ev["event_id"], "a2", "going", timestamp="2026-12-01T10:02:00Z")

        self.sn.send_dm("a2", "a1", "Congrats on the launch!", "تبریک بابت افتتاحیه!", timestamp="2026-12-01T10:03:00Z")
        self.sn.publish_public_notice(
            "a1",
            "Water Maintenance",
            "تعمیرات شبکه آب",
            "Short outage tonight.",
            "قطعی کوتاه امشب.",
            severity="urgent",
            timestamp="2026-12-01T10:04:00Z",
        )

        # Digital reputation & online-to-offline relationship impact must both be positive
        rep = self.sn.get_reputation_summary("a1", locale="fa")
        self.assertGreater(rep["score"], 0.0)
        self.assertEqual(rep["dir"], "rtl")
        self.assertGreater(self.sn.get_offline_relationship("a2", "a1"), 0.0)

        # Urgent public notice escalates notifications aria-live to assertive
        notif_fa = self.sn.get_notifications("a2", locale="fa")
        self.assertEqual(notif_fa["dir"], "rtl")
        self.assertEqual(notif_fa["aria_live"], "assertive")
        self.assertGreaterEqual(notif_fa["count"], 2)

    def test_anti_spam_duplicate_cooldown_and_rate_limit(self) -> None:
        self.sn.create_post("a2", "Hello Paradise!", "سلام بهشت!", timestamp="2026-12-01T10:00:00Z")
        rep_before = self.sn.digital_reputation["a2"]

        # Duplicate blocked even with extra whitespace/case
        with self.assertRaises(SpamGuardError) as dup_ctx:
            self.sn.create_post("a2", "  hello   paradise! ", timestamp="2026-12-01T10:00:10Z")
        self.assertEqual(dup_ctx.exception.code, "DUPLICATE_CONTENT")
        self.assertEqual(dup_ctx.exception.render("fa")["dir"], "rtl")
        self.assertEqual(dup_ctx.exception.render("fa")["aria_live"], "assertive")
        self.assertLess(self.sn.digital_reputation["a2"], rep_before)

        # Cooldown blocked
        with self.assertRaises(SpamGuardError) as cd_ctx:
            self.sn.create_post("a2", "Unique post 2", timestamp="2026-12-01T10:00:01Z")
        self.assertEqual(cd_ctx.exception.code, "COOLDOWN_ACTIVE")

        # Fill up rate window (max 4 actions per 60s; 1 already logged)
        self.sn.create_post("a2", "Unique post 2", timestamp="2026-12-01T10:00:15Z")
        self.sn.create_post("a2", "Unique post 3", timestamp="2026-12-01T10:00:20Z")
        self.sn.create_post("a2", "Unique post 4", timestamp="2026-12-01T10:00:25Z")

        with self.assertRaises(SpamGuardError) as rl_ctx:
            self.sn.create_post("a2", "Unique post 5", timestamp="2026-12-01T10:00:30Z")
        self.assertEqual(rl_ctx.exception.code, "RATE_LIMITED")
        self.assertGreaterEqual(self.sn.blocked_spam_count, 3)

    def test_delta_json_round_trip(self) -> None:
        self.sn.create_post("a1", "Base post", "پست پایه", timestamp="2026-12-01T09:00:00Z")
        full_json = self.sn.save_full_json()
        full_env = json.loads(full_json)
        self.assertEqual(full_env["schema_version"], SCHEMA_VERSION)
        self.assertFalse(full_env["is_delta"])
        base_state = full_env["data"]

        # Mutate and produce delta
        self.sn.follow("a2", "a1", timestamp="2026-12-01T09:05:00Z")
        self.sn.create_post("a2", "Second post", "پست دوم", timestamp="2026-12-01T09:06:00Z")
        delta_json = self.sn.save_delta_json(base_state=base_state)
        delta_env = json.loads(delta_json)
        self.assertEqual(delta_env["schema_version"], SCHEMA_VERSION)
        self.assertTrue(delta_env["is_delta"])

        # Rehydrate into a fresh instance using base + delta
        restored = SocialNetworkEngine()
        restored.load_json(full_json)
        restored.load_json(delta_json, base_state=base_state)
        self.assertEqual(restored.to_state(), self.sn.to_state())


class TestGlobalEventsSection48(unittest.TestCase):
    def test_scopes_priority_and_multi_stage_chain(self) -> None:
        engine = GlobalEventEngine(locale="en")
        for idx, scope in enumerate(VALID_SCOPES):
            engine.register_event(
                EventDefinition(
                    event_id=f"ev_scope_{scope}",
                    scope=scope,
                    title_en=f"{scope} update",
                    title_fa=f"رویداد {scope}",
                    priority=10 + idx,
                    one_shot=True,
                )
            )
            engine.enqueue(f"ev_scope_{scope}")

        engine.register_chain(
            [
                EventDefinition(
                    event_id="chain_1",
                    scope="economic",
                    title_en="Stage 1",
                    title_fa="مرحله ۱",
                    priority=100,
                    consequences={"set_flags": ["s1_done"], "value_deltas": {"market": 5}},
                ),
                EventDefinition(
                    event_id="chain_2",
                    scope="city",
                    title_en="Stage 2",
                    title_fa="مرحله ۲",
                    priority=95,
                    prerequisites={"required_flags": ["s1_done"]},
                    consequences={"set_flags": ["s2_done"], "value_deltas": {"market": 10}},
                    aria_live="assertive",
                ),
            ],
            chain_id="econ_chain",
        )
        engine.enqueue("chain_1")
        fired = engine.process_due_events(now="2026-12-01T12:00:00Z")
        fired_ids = [r["event_id"] for r in fired]
        # Highest priority chain fires first
        self.assertEqual(fired_ids[0], "chain_1")
        self.assertEqual(fired_ids[1], "chain_2")
        self.assertEqual(engine.world_values["market"], 15.0)

        archive_fa = engine.get_archive_view(locale="fa")
        self.assertEqual(archive_fa["dir"], "rtl")
        self.assertEqual(archive_fa["aria_live"], "assertive")
        self.assertEqual(archive_fa["count"], len(VALID_SCOPES) + 2)

    def test_one_shot_guard_blocks_refire_and_reregister(self) -> None:
        engine = GlobalEventEngine()
        ev = EventDefinition(
            event_id="ev_grand_opening",
            scope="city",
            title_en="Grand Opening",
            title_fa="افتتاحیه بزرگ",
            one_shot=True,
        )
        engine.register_event(ev)
        self.assertTrue(engine.enqueue("ev_grand_opening"))
        first = engine.process_due_events(now="2026-12-01T12:00:00Z")
        self.assertEqual(len(first), 1)

        # Re-enqueue and re-register must be blocked
        self.assertFalse(engine.enqueue("ev_grand_opening"))
        engine.register_event(ev)
        second = engine.process_due_events(now="2026-12-02T12:00:00Z")
        self.assertEqual(len(second), 0)
        self.assertEqual(engine.fired_counts["ev_grand_opening"], 1)
        reasons = {entry["reason"] for entry in engine.blocked_log}
        self.assertIn("one_shot_guard", reasons)

    def test_anti_loop_cycle_protection(self) -> None:
        engine = GlobalEventEngine(max_chain_depth=5)
        engine.register_event(
            EventDefinition(
                event_id="loop_a",
                scope="regional",
                title_en="Loop A",
                title_fa="حلقه الف",
                one_shot=False,
                consequences={"chain_next": ["loop_b"]},
            )
        )
        engine.register_event(
            EventDefinition(
                event_id="loop_b",
                scope="regional",
                title_en="Loop B",
                title_fa="حلقه ب",
                one_shot=False,
                consequences={"chain_next": ["loop_a"]},
            )
        )
        engine.enqueue("loop_a")
        fired = engine.process_due_events(now="2026-12-01T12:00:00Z")
        # Each executes once, then cycle detection stops loop_b -> loop_a
        self.assertEqual([r["event_id"] for r in fired], ["loop_a", "loop_b"])
        self.assertTrue(any(entry["reason"] == "cycle_detected" for entry in engine.blocked_log))

    def test_delta_json_round_trip(self) -> None:
        engine = GlobalEventEngine()
        engine.register_event(
            EventDefinition(
                event_id="ev_timed",
                scope="environmental",
                title_en="Spring Rain",
                title_fa="باران بهاری",
                trigger_at="2026-12-05T08:00:00Z",
                consequences={"set_flags": ["rainy"]},
            )
        )
        full_json = engine.save_full_json()
        base_state = json.loads(full_json)["data"]

        engine.process_due_events(now="2026-12-06T08:00:00Z")
        delta_json = engine.save_delta_json(base_state=base_state)
        self.assertTrue(json.loads(delta_json)["is_delta"])

        restored = GlobalEventEngine()
        restored.load_json(full_json)
        restored.load_json(delta_json, base_state=base_state)
        self.assertEqual(restored.to_state(), engine.to_state())


class TestOfflineCatchUpSection49(unittest.TestCase):
    def test_long_absence_365_days_damping_and_decimal_caps(self) -> None:
        cfg = CatchUpConfig(
            activity_level="full",
            max_effective_days="45.00",
            max_price_multiplier_delta="0.25",
            max_cash_gain="25000.00",
            max_business_profit_per_biz="15000.00",
            max_job_income="12000.00",
        )
        engine = OfflineCatchUpEngine(config=cfg, locale="en")
        base_snap = default_world_snapshot()
        exit_dt = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        return_dt = exit_dt + timedelta(days=365)

        engine.record_exit(base_snap, exit_timestamp=exit_dt.isoformat())
        report = engine.run_catchup(return_timestamp=return_dt.isoformat(), locale="fa")

        # Bilingual & RTL checks
        self.assertEqual(report["dir"], "rtl")
        self.assertEqual(report["locale"], "fa")
        self.assertIn("بازگشت به شهر", report["summary_text"])

        # Damping and hard bounds prevent runaway explosion after 365 days
        self.assertLessEqual(Decimal(report["effective_days_applied"]), Decimal("45.00"))
        new_price = Decimal(report["updated_snapshot"]["economy"]["price_index"])
        old_price = Decimal(base_snap["economy"]["price_index"])
        self.assertLessEqual(new_price, old_price * Decimal("1.2500"))

        new_cash = Decimal(report["updated_snapshot"]["economy"]["player_cash"])
        old_cash = Decimal(base_snap["economy"]["player_cash"])
        self.assertLessEqual(new_cash - old_cash, Decimal("25000.00"))

        # Store stock never exceeds max_qty
        for stock in report["updated_snapshot"]["store_stock"].values():
            self.assertLessEqual(stock["qty"], stock["max_qty"])

    def test_activity_levels_and_compute_budget_cap(self) -> None:
        self.assertEqual(ACTIVITY_LEVELS, ("off", "minimal", "normal", "full"))
        exit_dt = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
        return_dt = exit_dt + timedelta(days=10)

        off_eng = OfflineCatchUpEngine(config=CatchUpConfig(activity_level="off"))
        off_eng.record_exit(default_world_snapshot(), exit_timestamp=exit_dt.isoformat())
        off_rep = off_eng.run_catchup(return_timestamp=return_dt.isoformat())
        self.assertEqual(Decimal(off_rep["effective_days_applied"]), Decimal("0"))

        budget_eng = OfflineCatchUpEngine(config=CatchUpConfig(activity_level="full", max_compute_steps=2))
        budget_eng.record_exit(default_world_snapshot(), exit_timestamp=exit_dt.isoformat())
        budget_rep = budget_eng.run_catchup(return_timestamp=return_dt.isoformat())
        self.assertTrue(budget_rep["budget_hit"])
        self.assertEqual(budget_rep["aria_live"], "assertive")

    def test_delta_json_round_trip_and_cli(self) -> None:
        eng = OfflineCatchUpEngine(locale="en")
        eng.record_exit(default_world_snapshot(), exit_timestamp="2026-12-01T00:00:00Z", pending_events=["ev_x"])
        full_json = eng.save_full_json()
        base_state = json.loads(full_json)["data"]

        eng.set_activity_level("minimal")
        eng.run_catchup(return_timestamp="2026-12-05T00:00:00Z")
        delta_json = eng.save_delta_json(base_state=base_state)
        self.assertTrue(json.loads(delta_json)["is_delta"])

        restored = OfflineCatchUpEngine()
        restored.load_json(full_json)
        restored.load_json(delta_json, base_state=base_state)
        self.assertEqual(restored.to_state(), eng.to_state())

        # CLI checks: sighted default EN, screen-reader FA, and JSON output
        self.assertEqual(text_direction("fa"), "rtl")
        self.assertEqual(text_direction("en"), "ltr")
        out_en = run_demo(locale="en", sighted=True, days_away=7)
        self.assertIn('dir="ltr"', out_en)
        out_fa_sr = run_demo(locale="fa", sighted=False, days_away=7)
        self.assertIn("اعتبار دیجیتال", out_fa_sr)
        out_json = json.loads(run_demo(locale="fa", as_json=True))
        self.assertEqual(out_json["schema_version"], SCHEMA_VERSION)
        self.assertEqual(out_json["dir"], "rtl")


if __name__ == "__main__":
    unittest.main()
