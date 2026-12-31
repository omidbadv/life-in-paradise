"""Text-first NVDA-friendly bilingual (fa/en) CLI for World DevTools.

Sighted by default with explicit ``dir="rtl"``/``"ltr"`` and ``aria-live`` metadata.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .content_packs import (
    SCHEMA_VERSION,
    ContentPack,
    ContentPackManager,
    create_sample_world,
    validate_world_data,
)
from .diagnostics_dashboard import (
    build_diagnostic_report,
    export_report_json,
    export_report_markdown,
    format_diagnostic_text,
)
from .scenario_simulator import (
    SCENARIO_NAMES,
    run_scenario_simulation,
    save_scenario_report,
)


def _direction(lang: str) -> str:
    return "rtl" if lang == "fa" else "ltr"


def _load_world(world_file: Optional[str]) -> dict:
    if not world_file:
        return create_sample_world()
    return json.loads(Path(world_file).read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="world_devtools",
        description="Life in Paradise — World DevTools (text-first NVDA-friendly CLI)",
    )
    parser.add_argument("--lang", choices=("en", "fa"), default="en", help="UI language (en/fa)")
    parser.add_argument("--world", default=None, help="Path to world JSON file (defaults to sample world)")

    sub = parser.add_subparsers(dest="command", required=True)

    diag = sub.add_parser("diagnostics", help="Print developer diagnostics dashboard")
    diag.add_argument("--export-json", default=None, help="Export JSON report path")
    diag.add_argument("--export-md", default=None, help="Export Markdown report path")

    sub.add_parser("validate", help="Validate world data (missing fields, duplicate IDs, broken links)")

    sim = sub.add_parser("simulate", help="Run sandboxed multi-year scenario simulation")
    sim.add_argument("--scenario", choices=SCENARIO_NAMES, required=True)
    sim.add_argument("--years", type=int, default=5)
    sim.add_argument("--output", default=None, help="Optional JSON output report path")

    packs = sub.add_parser("packs", help="Inspect sample expansion content packs")
    packs.add_argument("--pack-file", default=None, help="Optional pack JSON file to validate & inspect")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    lang: str = args.lang
    direction = _direction(lang)
    world = _load_world(args.world)

    if args.command == "diagnostics":
        report = build_diagnostic_report(world, lang=lang)
        print(format_diagnostic_text(report))
        if args.export_json:
            export_report_json(report, args.export_json)
        if args.export_md:
            export_report_markdown(report, args.export_md)
        return 0

    if args.command == "validate":
        res = validate_world_data(world)
        header = (
            f"[اعتبارسنجی جهان | dir=\"{direction}\" | aria-live=\"polite\"]"
            if lang == "fa"
            else f"[World Validation | dir=\"{direction}\" | aria-live=\"polite\"]"
        )
        print(header)
        print(f"schema_version={SCHEMA_VERSION} valid={res.is_valid} errors={res.error_count} warnings={res.warning_count}")
        for issue in res.issues:
            msg = issue.message_fa if lang == "fa" else issue.message_en
            print(f"- [{issue.severity.upper()}] {issue.code}: {msg}")
        return 0 if res.is_valid else 1

    if args.command == "simulate":
        comp = run_scenario_simulation(world, args.scenario, years=args.years)
        header = (
            f"[شبیه‌سازی سناریو | dir=\"{direction}\" | aria-live=\"polite\"]"
            if lang == "fa"
            else f"[Scenario Simulation | dir=\"{direction}\" | aria-live=\"polite\"]"
        )
        print(header)
        print(f"scenario={comp.scenario_name} years={comp.years}")
        for k, v in comp.deltas.items():
            print(f"- delta.{k}: {v}")
        if args.output:
            save_scenario_report(comp, args.output)
        return 0

    if args.command == "packs":
        mgr = ContentPackManager()
        if args.pack_file:
            data = json.loads(Path(args.pack_file).read_text(encoding="utf-8"))
            pack = ContentPack.from_dict(data)
            mgr.register_pack(pack)
            ok, errs = mgr.enable_pack(pack.pack_id, base_world=world)
            status = "enabled" if ok else f"blocked ({'; '.join(errs)})"
            print(f"[Content Packs | dir=\"{direction}\" | aria-live=\"polite\"]")
            print(f"- {pack.pack_id} v{pack.version}: {status}")
            return 0 if ok else 1
        print(f"[Content Packs | dir=\"{direction}\" | aria-live=\"polite\"]")
        msg = "هیچ بسته‌ای بارگذاری نشده است." if lang == "fa" else "No packs loaded."
        print(msg)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
