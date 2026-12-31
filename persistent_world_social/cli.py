"""Text-first, NVDA-friendly CLI for persistent_world_social (sighted by default)."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from .global_events import EventDefinition, GlobalEventEngine
from .i18n import (
    DEFAULT_LOCALE,
    DEFAULT_SIGHTED_MODE,
    SCHEMA_VERSION,
    dumps_json,
    normalize_locale,
    pick_text,
    text_direction,
)
from .offline_catchup import (
    ACTIVITY_LEVELS,
    CatchUpConfig,
    OfflineCatchUpEngine,
    default_world_snapshot,
)
from .social_network import SocialNetworkEngine


def _header(locale: str, sighted: bool, title_en: str, title_fa: str, aria_live: str = "polite") -> str:
    loc = normalize_locale(locale)
    direction = text_direction(loc)
    title = pick_text(loc, title_en, title_fa)
    if sighted:
        return f'[{aria_live} | dir="{direction}" | schema_v{SCHEMA_VERSION}] {title}'
    return title


def run_demo(
    *,
    locale: str = DEFAULT_LOCALE,
    sighted: bool = DEFAULT_SIGHTED_MODE,
    days_away: int = 14,
    activity_level: str = "normal",
    as_json: bool = False,
) -> str:
    """Run an end-to-end showcase of Sections 32, 48, and 49."""
    loc = normalize_locale(locale)

    # Section 32: Social Network
    social = SocialNetworkEngine(locale=loc)
    social.register_account("u_omid", "omid", "Omid", "امید", role="founder", verified=True)
    social.register_account("u_sara", "sara", "Sara", "سارا", role="citizen")
    social.follow("u_sara", "u_omid", timestamp="2026-12-01T10:00:00Z")
    post = social.create_post(
        "u_omid",
        "Opening the new community garden today!",
        "امروز باغچه اجتماعی جدید را افتتاح می‌کنیم!",
        tags=["community", "garden"],
        timestamp="2026-12-01T10:05:00Z",
    )
    social.react_to_post(post["post_id"], "u_sara", "celebrate", timestamp="2026-12-01T10:06:00Z")
    rep = social.get_reputation_summary("u_omid", locale=loc)

    # Section 48: Global Events
    events = GlobalEventEngine(locale=loc)
    events.register_chain(
        [
            EventDefinition(
                event_id="ev_harvest_notice",
                scope="city",
                title_en="Autumn Harvest Announced",
                title_fa="اعلام جشن برداشت پاییزی",
                priority=80,
                one_shot=True,
                consequences={"set_flags": ["harvest_announced"], "value_deltas": {"city_mood": 5}},
                aria_live="polite",
            ),
            EventDefinition(
                event_id="ev_harvest_festival",
                scope="city",
                title_en="Harvest Festival Begins",
                title_fa="آغاز جشن برداشت",
                priority=75,
                one_shot=True,
                prerequisites={"required_flags": ["harvest_announced"]},
                consequences={"set_flags": ["festival_live"], "value_deltas": {"tourism": 12}},
                aria_live="assertive",
            ),
        ],
        chain_id="chain_harvest",
    )
    events.enqueue("ev_harvest_notice")
    fired = events.process_due_events(now="2026-12-01T12:00:00Z")

    # Section 49: Offline Catch-Up
    catchup = OfflineCatchUpEngine(config=CatchUpConfig(activity_level=activity_level), locale=loc)
    exit_dt = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
    return_dt = exit_dt + timedelta(days=max(0, days_away))
    catchup.record_exit(default_world_snapshot(), exit_timestamp=exit_dt.isoformat())
    report = catchup.run_catchup(return_timestamp=return_dt.isoformat(), event_engine=events, locale=loc)

    if as_json:
        return dumps_json({
            "schema_version": SCHEMA_VERSION,
            "locale": loc,
            "dir": text_direction(loc),
            "sighted": sighted,
            "social_reputation": rep,
            "fired_events": [e["event_id"] for e in fired],
            "away_summary": report,
        })

    lines = [
        _header(
            loc,
            sighted,
            "Life in Paradise — Persistent World & Social Demo",
            "زندگی در بهشت — نمایش جهان پایدار و شبکه اجتماعی",
            aria_live=report["aria_live"],
        ),
        pick_text(
            loc,
            f"Social Reputation (@omid): {rep['score']} ({rep['tier']}) | Offline Sara->Omid: {social.get_offline_relationship('u_sara', 'u_omid')}",
            f"اعتبار دیجیتال (@omid): {rep['score']} ({rep['tier']}) | رابطه آفلاین سارا به امید: {social.get_offline_relationship('u_sara', 'u_omid')}",
        ),
        pick_text(
            loc,
            f"Global Event Chain Fired: {len(fired)} event(s) -> {[e['event_id'] for e in fired]}",
            f"رویدادهای زنجیره‌ای اجراشده: {len(fired)} مورد -> {[e['event_id'] for e in fired]}",
        ),
        catchup.render_away_summary(locale=loc, sighted=sighted),
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="persistent-world-social",
        description="NVDA-friendly text-first CLI for Social Network, Global Events, and Offline Catch-Up.",
    )
    parser.add_argument("--lang", choices=("en", "fa"), default=DEFAULT_LOCALE, help="Display locale (en or fa).")
    parser.add_argument(
        "--screen-reader",
        action="store_true",
        help="Switch from sighted default to linear NVDA/screen-reader output.",
    )
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    sub = parser.add_subparsers(dest="command")
    demo_cmd = sub.add_parser("demo", help="Run integrated Sections 32, 48, and 49 demo.")
    demo_cmd.add_argument("--lang", choices=("en", "fa"), default=argparse.SUPPRESS, help="Display locale (en or fa).")
    demo_cmd.add_argument("--screen-reader", action="store_true", default=argparse.SUPPRESS, help="Switch to linear NVDA/screen-reader output.")
    demo_cmd.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit structured JSON output.")
    demo_cmd.add_argument("--days-away", type=int, default=14, help="Simulated offline duration in days.")
    demo_cmd.add_argument(
        "--activity-level",
        choices=ACTIVITY_LEVELS,
        default="normal",
        help="Offline activity level.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    sighted = not args.screen_reader
    if args.command in (None, "demo"):
        days_away = getattr(args, "days_away", 14)
        activity_level = getattr(args, "activity_level", "normal")
        output = run_demo(
            locale=args.lang,
            sighted=sighted,
            days_away=days_away,
            activity_level=activity_level,
            as_json=args.json,
        )
        print(output)
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
