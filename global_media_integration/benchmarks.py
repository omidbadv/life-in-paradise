"""Section K: Multi-scale performance benchmarks.

Measures real CPU ms (time.perf_counter), peak memory KB (tracemalloc),
and serialized JSON save bytes across tick modes ('full', 'summary', 'cohort')
and NPC population scales.
"""

from __future__ import annotations

from decimal import Decimal
import json
import time
import tracemalloc
from typing import Any

from .acceptance_scenario import run_three_country_acceptance_scenario
from .persistence import export_world_state


def run_benchmark_suite(
    *,
    npc_scales: tuple[int, ...] = (100, 1000, 2500),
    ticks_per_run: int = 20,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    modes: tuple[str, ...] = ("full", "summary", "cohort")

    for npc_count in npc_scales:
        for mode in modes:
            bundle = run_three_country_acceptance_scenario()
            bundle.npc_manager.create_bulk_npcs(npc_count, ["SOL", "PRV", "VRD"])

            tracemalloc.start()
            t0 = time.perf_counter()
            for _ in range(ticks_per_run):
                bundle.simulator.tick(mode=mode, raw_shock=Decimal("0.008"))  # type: ignore[arg-type]
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            state = export_world_state(
                adapters=bundle.adapters,
                event_log=bundle.event_log,
                media_network=bundle.media_network,
                event_registry=bundle.event_registry,
                cultural_manager=bundle.cultural_manager,
                npc_manager=bundle.npc_manager,
                current_tick=bundle.simulator.current_tick,
            )
            save_bytes = len(json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

            results.append(
                {
                    "npc_count": len(bundle.npc_manager.npcs),
                    "mode": mode,
                    "ticks": ticks_per_run,
                    "cpu_ms": round(elapsed_ms, 2),
                    "peak_kb": round(peak_bytes / 1024.0, 2),
                    "save_bytes": save_bytes,
                }
            )
    return results
