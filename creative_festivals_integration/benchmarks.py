"""Section J — Performance & Memory Benchmarks using perf_counter and tracemalloc."""

from __future__ import annotations

import json
import time
import tracemalloc
from typing import Any

from .acceptance_scenario import build_live_simulation
from .persistence import apply_delta, compute_delta


def run_benchmarks(iterations: int = 50) -> dict[str, Any]:
    """Measure CPU milliseconds and peak memory KB for core simulation workloads."""
    tracemalloc.start()
    t0 = time.perf_counter()

    # Workload 1: Full simulation build + 12-link evaluation
    sim = build_live_simulation()
    _ = sim["bridge"].evaluate_all_links()
    t_build = time.perf_counter()

    # Workload 2: Repeated Decimal economy & spillover evaluations
    fest = sim["festivals"].get("fest_paradise_sound")
    for _ in range(iterations):
        _ = sim["economy"].evaluate_festival(fest)
    t_econ = time.perf_counter()

    # Workload 3: Repeated offline NPC cultural ticks
    sim["npc_engine"].offline_tick(ticks=iterations)
    t_npc = time.perf_counter()

    # Workload 4: Snapshot JSON + delta round-trip
    base_state = {
        "schema_version": 1,
        "festivals": sim["festivals"].to_dict(),
        "media": sim["media"].to_dict(),
        "tourism": sim["tourism"].to_dict(),
    }
    encoded = json.dumps(base_state, ensure_ascii=False)
    decoded = json.loads(encoded)
    modified = {**decoded, "tag": "benchmark_tick"}
    delta = compute_delta(decoded, modified)
    _ = apply_delta(decoded, delta)
    t_persist = time.perf_counter()

    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "iterations": iterations,
        "build_and_bridge_ms": round((t_build - t0) * 1000.0, 3),
        "economy_eval_ms": round((t_econ - t_build) * 1000.0, 3),
        "npc_offline_ticks_ms": round((t_npc - t_econ) * 1000.0, 3),
        "persistence_delta_ms": round((t_persist - t_npc) * 1000.0, 3),
        "total_cpu_ms": round((t_persist - t0) * 1000.0, 3),
        "current_memory_kb": round(current_bytes / 1024.0, 2),
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
        "snapshot_json_bytes": len(encoded.encode("utf-8")),
    }
