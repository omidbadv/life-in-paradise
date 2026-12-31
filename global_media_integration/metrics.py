"""Section L: Live metrics extractor and markdown report generator."""

from __future__ import annotations

from typing import Any

from .acceptance_scenario import run_three_country_acceptance_scenario
from .benchmarks import run_benchmark_suite
from .events import INTERNATIONAL_EVENT_TYPES
from .media import OUTLET_TYPES


def collect_live_metrics() -> dict[str, Any]:
    bundle = run_three_country_acceptance_scenario()
    benchmarks = run_benchmark_suite(npc_scales=(100, 1000, 2500), ticks_per_run=20)
    return {
        "package": "global_media_integration",
        "schema_version": 1,
        "media_outlet_types": list(OUTLET_TYPES),
        "media_outlets_seeded": len(bundle.media_network.outlets),
        "media_programs_seeded": len(bundle.media_network.programs),
        "fictional_interviews": len(bundle.media_network.interviews),
        "international_event_types_supported": len(INTERNATIONAL_EVENT_TYPES),
        "acceptance_summary": bundle.summary,
        "news_stats": bundle.news_engine.stats(),
        "bridge_link_metrics": bundle.bridge.link_metrics.to_dict(),
        "benchmarks": benchmarks,
    }


def render_metrics_report_markdown(metrics: dict[str, Any]) -> str:
    acc = metrics["acceptance_summary"]
    ns = metrics["news_stats"]
    bm = metrics["bridge_link_metrics"]
    lines = [
        "# Global Civilization Package 06 — Final Live Metrics Report",
        "",
        "All numbers below are extracted directly from executing `global_media_integration` live in Python stdlib (no mocked figures).",
        "",
        "## Live Simulation Counts",
        "",
        f"- Schema version: `{metrics['schema_version']}`",
        f"- Media outlet tiers seeded: `{metrics['media_outlets_seeded']}` ({', '.join(metrics['media_outlet_types'])})",
        f"- Media programs seeded: `{metrics['media_programs_seeded']}`",
        f"- Fictional interviews published: `{metrics['fictional_interviews']}`",
        f"- International event types supported & scheduled: `{metrics['international_event_types_supported']}`",
        f"- Countries in acceptance scenario: `{acc['countries']}` (SOL, PRV, VRD)",
        f"- Diplomatic relations established: `{acc['diplomatic_relations']}`",
        f"- Agreed tariff after pact: `{acc['agreed_tariff']}`",
        f"- Trade shipment status: `{acc['shipment_status']}`",
        f"- Multi-currency settlement: `{acc['settlement']['invoice_amount']} {acc['settlement']['invoice_currency']}` -> debited `{acc['settlement']['debited_amount']} {acc['settlement']['debited_currency']}`, credited `{acc['settlement']['credited_amount']} {acc['settlement']['credited_currency']}`",
        f"- Migrated NPC: `{acc['migrated_npc']}` (`is_blind={acc['migrated_npc_is_blind']}`, birth=`{acc['migrated_npc_birth_country']}`, current=`{acc['migrated_npc_current_country']}`)",
        f"- Cultural ticket revenue (USD): `${acc['ticket_revenue_usd']}`",
        f"- Verified news published in archive: `{ns['published_articles']}`",
        f"- Unique verified events covered: `{ns['unique_verified_events_covered']}`",
        f"- Blocked hallucination attempts: `{ns['blocked_hallucination_attempts']}`",
        "",
        "## Cross-System Bridge Links Executed",
        "",
        f"- Diplomacy -> Trade links: `{bm['diplomacy_to_trade_links']}`",
        f"- Organizations -> Events links: `{bm['organizations_to_events_links']}`",
        f"- Media -> Grounded News links: `{bm['media_to_news_links']}`",
        f"- Global Economy -> Domestic Price adjustments: `{bm['economy_to_price_adjustments']}`",
        f"- Population -> City Service adjustments: `{bm['population_to_service_adjustments']}`",
        f"- Culture -> NPC Behavior evaluations: `{bm['culture_to_npc_behaviors']}`",
        f"- Travel -> Labor Market links: `{bm['travel_to_labor_links']}`",
        f"- Trade -> FX Settlements: `{bm['trade_to_fx_settlements']}`",
        "",
        "## Multi-Scale Performance Benchmarks (20 ticks per run)",
        "",
        "| NPC Count | Mode | Ticks | CPU (ms) | Peak Memory (KB) | Save Size (bytes) |",
        "|---:|:---|---:|---:|---:|---:|",
    ]
    for row in metrics["benchmarks"]:
        lines.append(
            f"| {row['npc_count']} | `{row['mode']}` | {row['ticks']} | {row['cpu_ms']:.2f} | {row['peak_kb']:.2f} | {row['save_bytes']} |"
        )
    lines.extend(
        [
            "",
            "## Delivery Status Note",
            "",
            "- GitHub push and PR merge for branch `feat/global-media-integration` await user execution locally via Windows `cmd`.",
            "- Google Drive upload was intentionally skipped per user instruction.",
        ]
    )
    return "\n".join(lines) + "\n"
