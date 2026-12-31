"""Runnable demo for Package 03: Global Trade, Imports, Exports & Customs."""

from __future__ import annotations

import json
from typing import Dict

from .simulation import GlobalTradeEngine


def run_demo() -> Dict[str, object]:
    engine = GlobalTradeEngine()
    engine.seed_world()

    baseline_snapshot = engine.to_dict()
    cycle_summary = engine.run_three_country_cycle()
    day_summary = engine.advance_day()
    delta = engine.export_delta(baseline_snapshot)

    result: Dict[str, object] = {
        "schema_version": engine.schema_version,
        "categories_covered": len(engine.goods_market.covered_categories()),
        "cycle_summary": cycle_summary,
        "day_advance": day_summary,
        "delta_top_level_keys": sorted(delta.keys()),
        "fx_revenue_report": engine.fx.revenue_report(),
        "ari_customs_report": engine.customs.performance_report("CUS-ARI-SEA"),
    }
    return result


if __name__ == "__main__":
    print(json.dumps(run_demo(), ensure_ascii=False, indent=2))
