"""Text-first, NVDA-friendly bilingual (fa/en) CLI for npc_ai_engine.

Usage:
  python3 -m npc_ai_engine.cli --lang en demo
  python3 -m npc_ai_engine.cli --lang fa benchmark --count 1200 --ticks 10
  python3 -m npc_ai_engine.cli --lang en html --out report.html
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .group_coop import GroupGoal, GroupManager
from .i18n import (
    DEFAULT_LANG,
    build_accessible_html_document,
    format_aria_live,
    get_dir,
    normalize_lang,
    t,
)
from .lod_scheduler import LODScheduler
from .models import (
    SCHEMA_VERSION,
    Goal,
    GoalHorizon,
    NeedsState,
    NPCState,
    PersonalityTraits,
    Relationship,
    Vec2,
    WorldContext,
    load_state_json,
    save_state_json,
)
from .utility_ai import UtilityAIEngine


def generate_population(count: int, seed_offset: int = 0) -> Dict[str, NPCState]:
    """Deterministically generate a sighted-by-default NPC population across 3 LOD rings."""
    npcs: Dict[str, NPCState] = {}
    cohorts = ("harbor", "market", "highland", "orchard")
    roles = ("merchant", "artisan", "guard", "scholar", "farmer")
    for i in range(count):
        idx = i + seed_offset
        if i < max(10, int(count * 0.05)):
            # Nearby ring (FULL LOD)
            pos = Vec2(float((idx * 7) % 40) - 20.0, float((idx * 11) % 40) - 20.0)
        elif i < int(count * 0.25):
            # Distant ring (SUMMARY LOD)
            angle_step = (idx % 36) * 10
            pos = Vec2(80.0 + float(idx % 90), float(angle_step - 120))
        else:
            # Very distant ring (COHORT LOD)
            pos = Vec2(280.0 + float(idx % 200), 250.0 + float((idx * 3) % 200))

        nid = f"npc_{i:04d}"
        npcs[nid] = NPCState(
            npc_id=nid,
            name=f"Citizen {i}",
            position=pos,
            needs=NeedsState(
                hunger=0.25 + ((idx * 13) % 70) / 100.0,
                energy=0.30 + ((idx * 17) % 65) / 100.0,
                social=0.35 + ((idx * 19) % 60) / 100.0,
                wealth=0.20 + ((idx * 23) % 70) / 100.0,
                safety=0.60 + ((idx * 7) % 35) / 100.0,
                health=0.70 + ((idx * 5) % 28) / 100.0,
            ),
            traits=PersonalityTraits(
                extraversion=((idx * 11) % 100) / 100.0,
                conscientiousness=((idx * 29) % 100) / 100.0,
                risk=((idx * 31) % 100) / 100.0,
                ambition=((idx * 37) % 100) / 100.0,
                trust=0.3 + ((idx * 41) % 65) / 100.0,
            ),
            cohort_id=cohorts[i % len(cohorts)],
            role=roles[i % len(roles)],
            is_blind=False,  # Sighted by default.
            funds=50.0 + float((idx * 19) % 200),
            skills={
                "craft": 0.2 + ((idx * 13) % 80) / 100.0,
                "trade": 0.2 + ((idx * 17) % 80) / 100.0,
                "logistics": 0.2 + ((idx * 23) % 80) / 100.0,
            },
        )
    return npcs


def run_demo(lang: str = DEFAULT_LANG) -> List[str]:
    norm = normalize_lang(lang)
    lines: List[str] = [
        f"{t('app_title', norm)} [lang={norm}, dir={get_dir(norm)}, schema_version={SCHEMA_VERSION}]"
    ]
    world = WorldContext(tick=1, economy_index=0.72, job_demand=0.78, urban_safety=0.82, hour_of_day=10)
    alice = NPCState(
        npc_id="alice",
        name="Alice" if norm == "en" else "آلیس",
        position=Vec2(5.0, 5.0),
        needs=NeedsState(hunger=0.14, energy=0.75, wealth=0.45, social=0.6),
        traits=PersonalityTraits(extraversion=0.75, conscientiousness=0.8, risk=0.4, ambition=0.7, trust=0.8),
        goals=[Goal("g1", "Open bakery", GoalHorizon.LONG, "trade", priority=0.8)],
        skills={"craft": 0.9, "trade": 0.65},
    )
    bob = NPCState(
        npc_id="bob",
        name="Bob" if norm == "en" else "بابک",
        position=Vec2(8.0, 6.0),
        needs=NeedsState(hunger=0.8, energy=0.8, wealth=0.35, social=0.55),
        traits=PersonalityTraits(extraversion=0.85, conscientiousness=0.7, risk=0.55, ambition=0.65, trust=0.75),
        relationships={"alice": Relationship("alice", affinity=0.6, trust=0.8, role="partner")},
        skills={"craft": 0.45, "trade": 0.92},
    )

    ai = UtilityAIEngine()
    dec = ai.decide(alice, world, record_memory=True)
    lines.append(
        t(
            "decision_line",
            norm,
            npc=alice.name,
            action=t(f"action_{dec.chosen_action}", norm),
            score=dec.score,
            reason=dec.reason,
        )
    )
    lines.append(f"  sight_status={t('sighted_default', norm)} (is_blind={alice.is_blind})")

    gm = GroupManager()
    team = gm.create_team("t_bakery", "Bakery Guild", [alice, bob], GroupGoal("gg1", "Launch stall", 5.0))
    outcome = gm.negotiate(team, [alice, bob], world)
    if outcome.status.value == "agreed":
        lines.append(t("coop_agreed", norm, team=team.name, members=f"{alice.name}, {bob.name}"))
    else:
        lines.append(t("coop_failed", norm, team=team.name, reason=outcome.reason))

    gm.divide_tasks(
        team,
        [alice, bob],
        [("t1", "Bake loaves", "craft", 2.0), ("t2", "Manage sales", "trade", 2.0)],
    )
    part = gm.form_partnership("p1", "commercial", alice, bob, shared_capital=250.0)
    lines.append(
        t(
            "partnership_formed",
            norm,
            kind=t(f"kind_{part.kind}", norm),
            a=alice.name,
            b=bob.name,
            synergy=part.synergy,
        )
    )
    return lines


def run_benchmark(count: int = 1200, ticks: int = 10, lang: str = DEFAULT_LANG) -> Dict[str, object]:
    norm = normalize_lang(lang)
    npcs = generate_population(count)
    world = WorldContext(tick=0, economy_index=0.65, job_demand=0.7, urban_safety=0.8, hour_of_day=9)
    scheduler = LODScheduler()
    report = scheduler.benchmark(npcs, world, Vec2(0.0, 0.0), ticks=ticks)
    return {
        "title": t("lod_report_title", norm),
        "lang": norm,
        "dir": get_dir(norm),
        "schema_version": SCHEMA_VERSION,
        "report": report.to_dict(),
    }


def export_html_report(out_path: str | Path, count: int = 1000, ticks: int = 10, lang: str = DEFAULT_LANG) -> Path:
    norm = normalize_lang(lang)
    bench = run_benchmark(count=count, ticks=ticks, lang=norm)
    r = bench["report"]
    assert isinstance(r, dict)
    body = (
        f"<table>"
        f"<thead><tr><th>Metric</th><th>Value</th></tr></thead>"
        f"<tbody>"
        f"<tr><td>Total NPCs</td><td>{r['total_npcs']}</td></tr>"
        f"<tr><td>Ticks</td><td>{r['ticks_run']}</td></tr>"
        f"<tr><td>Elapsed (ms)</td><td>{r['elapsed_ms']}</td></tr>"
        f"<tr><td>Peak Memory (KB)</td><td>{r['peak_memory_kb']}</td></tr>"
        f"<tr><td>{t('lod_tier_full', norm)}</td><td>{r['full_count']} ({r['full_updates']} updates)</td></tr>"
        f"<tr><td>{t('lod_tier_summary', norm)}</td><td>{r['summary_count']} ({r['summary_updates']} updates)</td></tr>"
        f"<tr><td>{t('lod_tier_cohort', norm)}</td><td>{r['cohort_count']} ({r['cohort_updates']} updates)</td></tr>"
        f"<tr><td>Cache Hit Rate</td><td>{r['cache_hit_rate']:.2%}</td></tr>"
        f"</tbody></table>"
    )
    html_doc = build_accessible_html_document(
        title=t("app_title", norm),
        body_html=body,
        lang=norm,
        live_announcement=f"{t('lod_report_title', norm)}: {r['total_npcs']} NPCs in {r['elapsed_ms']} ms.",
    )
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html_doc, encoding="utf-8")
    return target


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="npc_ai_engine",
        description="Text-first NVDA-friendly CLI for Life in Paradise NPC AI Engine (Package F).",
    )
    parser.add_argument("--lang", choices=("en", "fa"), default=DEFAULT_LANG)
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("demo", help="Run Utility AI and group collaboration demo.")
    bench_p = sub.add_parser("benchmark", help="Run 3-tier LOD benchmark.")
    bench_p.add_argument("--count", type=int, default=1200)
    bench_p.add_argument("--ticks", type=int, default=10)
    bench_p.add_argument("--json", action="store_true")

    html_p = sub.add_parser("html", help="Export accessible bilingual HTML report.")
    html_p.add_argument("--out", required=True)
    html_p.add_argument("--count", type=int, default=1000)
    html_p.add_argument("--ticks", type=int, default=10)

    args = parser.parse_args(argv)
    cmd = args.command or "demo"

    if cmd == "demo":
        for line in run_demo(lang=args.lang):
            print(line)
        return 0
    if cmd == "benchmark":
        res = run_benchmark(count=args.count, ticks=args.ticks, lang=args.lang)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            r = res["report"]
            print(f"{res['title']} [dir={res['dir']}]")
            print(f"NPCs={r['total_npcs']} ticks={r['ticks_run']} elapsed_ms={r['elapsed_ms']} peak_kb={r['peak_memory_kb']}")
            print(f"Tiers: full={r['full_count']} summary={r['summary_count']} cohort={r['cohort_count']}")
            print(f"Cache: hits={r['cache_hits']} misses={r['cache_misses']} hit_rate={r['cache_hit_rate']:.2%}")
        return 0
    if cmd == "html":
        path = export_html_report(args.out, count=args.count, ticks=args.ticks, lang=args.lang)
        print(format_aria_live(f"Exported accessible report to {path}", lang=args.lang))
        return 0

    print(t("cli_unknown", args.lang, cmd=cmd), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
