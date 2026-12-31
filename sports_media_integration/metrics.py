"""Section K: Live Extracted Final Metrics Report Generator.

Computes exact live counts and exact Decimal totals directly from the executed
simulation world (never hardcoded placeholders).
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Dict

from .acceptance_scenario import run_final_acceptance_scenario
from .benchmarks import run_population_benchmark
from .models import SimulationWorld, ZERO, money


def extract_live_metrics(world: SimulationWorld) -> Dict[str, str | int]:
    business_rev = sum((b.annual_revenue for b in world.businesses.values()), ZERO)
    club_rev = sum((c.total_revenue for c in world.clubs.values()), ZERO)
    event_rev = sum(
        (ev.economic_report.total_revenue for ev in world.major_events.values() if ev.economic_report),
        ZERO,
    )
    total_industry_rev = money(business_rev + club_rev + event_rev + world.equipment_market_sales)

    return {
        "clubs": len(world.clubs),
        "stadiums": len(world.stadiums),
        "active_sports": len(world.active_sports),
        "teams": len(world.teams),
        "athletes": len(world.athletes),
        "leagues": len(world.leagues),
        "matches": len(world.matches),
        "events": len(world.major_events),
        "training_centers": len(world.training_centers),
        "sports_businesses": len(world.businesses),
        "verified_news_items": len(world.news_items),
        "business_annual_revenue": str(money(business_rev)),
        "club_total_revenue": str(money(club_rev)),
        "major_event_revenue": str(money(event_rev)),
        "equipment_market_sales": str(world.equipment_market_sales),
        "total_sports_industry_revenue": str(total_industry_rev),
    }


def generate_metrics_report_markdown(
    output_path: str | Path,
    test_summary: str = "Executed via python3 -m unittest discover -s tests -v",
) -> Path:
    acc = run_final_acceptance_scenario()
    m = extract_live_metrics(acc.world)
    bmk = run_population_benchmark(extra_athletes=500, simulation_days=30)

    lines = [
        "# FINAL SPORTS METRICS REPORT — Package 06 (`sports_media_integration/`)",
        "",
        "Generated live from the integrated Python stdlib simulation (`omidbadv/life-in-paradise`).",
        "All sports media, clubs, events, athletes, and Olympiads are strictly fictional / in-world.",
        "",
        "## Live Extracted Metrics",
        "",
        "| Metric | Live Value |",
        "|---|---|",
        f"| Clubs | {m['clubs']} |",
        f"| Stadiums | {m['stadiums']} |",
        f"| Active Sports | {m['active_sports']} |",
        f"| Teams | {m['teams']} |",
        f"| Athletes | {m['athletes']} |",
        f"| Leagues | {m['leagues']} |",
        f"| Matches Recorded | {m['matches']} |",
        f"| Major Events (13 Types) | {m['events']} |",
        f"| Training Centers | {m['training_centers']} |",
        f"| Sports Businesses | {m['sports_businesses']} |",
        f"| Verified News Items | {m['verified_news_items']} |",
        f"| Business Annual Revenue (`Decimal`) | ${m['business_annual_revenue']} |",
        f"| Club Total Revenue (`Decimal`) | ${m['club_total_revenue']} |",
        f"| Major Event Revenue (`Decimal`) | ${m['major_event_revenue']} |",
        f"| Equipment Market Sales (`Decimal`) | ${m['equipment_market_sales']} |",
        f"| **Total Sports Industry Revenue (`Decimal`)** | **${m['total_sports_industry_revenue']}** |",
        "",
        "## Acceptance Scenario Summary (Section J)",
        "",
        f"- Player: `{acc.summary['player_name']}` (`is_blind={acc.summary['player_is_blind']}`)",
        f"- Skill Progression: `{acc.summary['player_initial_skill']}` -> `{acc.summary['player_final_skill']}`",
        f"- Pro Contract: salary `${acc.summary['contract_salary']}`, signing bonus `${acc.summary['contract_bonus']}`",
        f"- Home Club Revenue / Net Profit: `${acc.summary['home_club_total_revenue']}` / `${acc.summary['home_club_net_profit']}`",
        f"- International Event Net Profit: `${acc.summary['international_event_net_profit']}`",
        f"- Dynamic News Published: `{acc.summary['news_published']}` (all verified: `{acc.summary['all_news_verified']}`)",
        f"- Media Shows Produced: `{acc.summary['media_shows_produced']}`",
        "",
        "## High-Population Benchmark (`perf_counter` & `tracemalloc`)",
        "",
        f"- Population: `{bmk['athletes_total']}` athletes, `{bmk['clubs_total']}` clubs, `{bmk['simulation_days']}` simulated days",
        f"- Matches Simulated: `{bmk['matches_simulated']}` | News Published: `{bmk['news_published']}`",
        f"- Simulation + News Time: `{bmk['sim_and_news_ms']} ms`",
        f"- Save/Load Roundtrip Time: `{bmk['roundtrip_persistence_ms']} ms`",
        f"- Total Benchmark Time: `{bmk['total_ms']} ms`",
        f"- Peak Traced Memory: `{bmk['peak_memory_kb']} KB`",
        "",
        "## Verification & Caveats",
        "",
        f"- Unit Tests: {test_summary}",
        "- Adapter bridges for Packages 01–05 run via typed `Protocol` interfaces with standalone in-world default implementations; swap in live Package 01–05 modules at runtime when integrating in the monorepo.",
        "- Screen-reader CLI is text-first/keyboard-first with `lang`, `dir=\"rtl\"`/`\"ltr\"`, and `aria-live` (`polite`/`assertive`) envelopes — no forced custom TTS engine.",
        "- **GitHub push / PR merge awaits user execution** (packaged locally only per user instructions; not uploaded to Google Drive or pushed to GitHub).",
        "",
    ]
    target = Path(output_path)
    target.write_text("\n".join(lines), encoding="utf-8")
    return target
