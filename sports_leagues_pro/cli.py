"""Keyboard-first, text-first CLI compatible with NVDA / system screen readers.

Supports bilingual Persian (fa, dir="rtl") and English (en, dir="ltr") with
aria-live metadata markers. Does NOT force any custom TTS engine.
"""

from __future__ import annotations

import argparse
from typing import Optional, Sequence

from .core import get_text_direction, make_aria_event
from .demo import run_acceptance_season
from .sports_types import DEFAULT_SPORT_REGISTRY


def _announce(text_en: str, text_fa: str, locale: str, politeness: str = "polite") -> str:
    ev = make_aria_event(text_en, text_fa, locale=locale, politeness=politeness)
    return f"[dir={ev['dir']} aria-live={ev['aria_live']}] {ev['text']}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sports_leagues_pro",
        description="Keyboard-first, screen-reader-friendly CLI for Paradise Pro Sports Leagues.",
    )
    parser.add_argument(
        "--locale",
        choices=("en", "fa"),
        default="en",
        help="Interface language: en (LTR) or fa (RTL).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Deterministic RNG seed for season simulation.",
    )
    parser.add_argument(
        "command",
        choices=("sports", "demo-season"),
        nargs="?",
        default="demo-season",
        help="Action to execute.",
    )
    args = parser.parse_args(argv)
    locale = args.locale
    _ = get_text_direction(locale)

    if args.command == "sports":
        print(_announce("Registered Team Sports:", "ورزش‌های تیمی ثبت‌شده:", locale))
        for sp in DEFAULT_SPORT_REGISTRY.list_sports():
            label = sp.name_fa if locale == "fa" else sp.name_en
            print(f"- {label} ({sp.sport_id}) | score bounds: {sp.min_score}..{sp.max_score}")
        return 0

    summary = run_acceptance_season(seed=args.seed, locale=locale)
    print(
        _announce(
            f"Full season completed. Champion: {summary['pro_champion_id']}.",
            f"فصل کامل شبیه‌سازی شد. قهرمان: {summary['pro_champion_id']}.",
            locale,
            politeness="assertive",
        )
    )
    for pos, row in enumerate(summary["pro_standings"], start=1):  # type: ignore[arg-type]
        print(
            f"{pos}. {row['club_name']} | P={row['played']} W={row['won']} "
            f"D={row['drawn']} L={row['lost']} GD={row['goal_difference']:+d} PTS={row['points']}"
        )
    print(
        _announce(
            f"Promoted: {summary['promoted']} | Relegated: {summary['relegated']} | Delta JSON OK: {summary['delta_roundtrip_ok']}",
            f"صعودکرده: {summary['promoted']} | سقوط‌کرده: {summary['relegated']} | ذخیره دلتا موفق: {summary['delta_roundtrip_ok']}",
            locale,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
