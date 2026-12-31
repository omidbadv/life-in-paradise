"""Keyboard-first, screen-reader-friendly CLI for Package 04.

Designed for NVDA / system screen readers without forcing any custom TTS engine.
Supports bilingual English ('en') / Persian ('fa') with dir="ltr"/"rtl" and
aria-live="polite"/"assertive" tags on status lines.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from .core import AriaAnnouncement, dumps_json, get_locale_meta, tr
from .demo import run_acceptance_demo


def render_demo_text(lang: str = "en") -> str:
    result = run_acceptance_demo()
    state = result["state"]
    metrics = result["metrics"]
    circ = result["circular_totals"]
    rep = result["repair_summary"]
    meta = get_locale_meta(lang)

    header = AriaAnnouncement(
        message_en=f"Solstice Harbor Circular Economy Demo — dir={meta['dir']}",
        message_fa=f"دموی اقتصاد چرخشی سولستیس هاربر — dir={meta['dir']}",
        live="polite",
        category="header",
    ).format_cli(lang)

    lines = [
        header,
        f"{tr(lang, 'Schema Version', 'نسخه اسکیما')}: 1",
        f"{tr(lang, 'Waste Categories', 'دسته‌بندی پسماند')}: {len(state.catalog.all())}",
        f"{tr(lang, 'Recycling Plants', 'کارخانه‌های بازیافت')}: {len(state.recycling.plants)}",
        f"{tr(lang, 'Collection Cost', 'هزینه جمع‌آوری')}: {result['total_collection_cost']}",
        f"{tr(lang, 'Plant Operating Cost', 'هزینه عملیاتی کارخانه‌ها')}: {result['total_plant_operating_cost']}",
        f"{tr(lang, 'Recycled Feedstock Reused', 'مواد بازیافتی بازگشتی به تولید')}: {circ['total_reused_kg']} kg",
        f"{tr(lang, 'Virgin Material Cost Avoided', 'هزینه ماده خام اولیه صرفه‌جویی‌شده')}: {circ['total_virgin_baseline_cost']}",
        f"{tr(lang, 'Recycler Revenue', 'درآمد بازیافت‌کننده')}: {circ['total_recycler_revenue']}",
        f"{tr(lang, 'Net Circular Economic Savings', 'صرفه‌جویی اقتصادی خالص چرخشی')}: {circ['total_economic_savings']}",
        f"{tr(lang, 'Repair Waste Diverted', 'کاهش پسماند از طریق تعمیر')}: {rep['total_waste_diverted_kg']} kg",
        f"{tr(lang, 'Repair Net Margin', 'حاشیه سود خالص تعمیر')}: {rep['net_repair_margin']}",
        f"{tr(lang, 'Delta JSON Round-Trip', 'بازگشت دلتا JSON')}: {'OK' if result['delta_round_trip_ok'] else 'FAIL'}",
        "",
        state.indicators.format_monthly_report(metrics, lang=lang),
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ecology_waste_circular",
        description="Keyboard-first CLI for Life in Paradise — Waste Management, Recycling & Circular Economy",
    )
    parser.add_argument("--lang", choices=["en", "fa"], default="en", help="Display language (en/fa)")
    parser.add_argument("--demo", action="store_true", help="Run the Solstice Harbor acceptance demo")
    parser.add_argument("--save", type=str, default=None, help="Optional path to write schema_version=1 JSON state")
    parser.add_argument("--delta-save", type=str, default=None, help="Optional path to write delta JSON snapshot")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.demo or (not args.save and not args.delta_save):
        print(render_demo_text(args.lang))
    if args.save or args.delta_save:
        result = run_acceptance_demo()
        if args.save:
            Path(args.save).write_text(dumps_json(result["state"].to_dict()), encoding="utf-8")
        if args.delta_save:
            Path(args.delta_save).write_text(dumps_json(result["delta"]), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
