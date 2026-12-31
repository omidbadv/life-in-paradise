"""Section J: Long-run performance & memory benchmarks using perf_counter + tracemalloc."""

from __future__ import annotations

import time
import tracemalloc
from typing import Any, Dict

from .simulation import EcologyResilienceSimulation


def run_long_run_benchmark(ticks: int = 200, seed: int = 123) -> Dict[str, Any]:
    """Run a multi-tick simulation benchmark and capture timing and peak memory."""
    sim = EcologyResilienceSimulation(seed=seed)

    tracemalloc.start()
    t0 = time.perf_counter()
    for _ in range(ticks):
        sim.step_tick(allow_random_disasters=True, advance_reconstruction_pct=25.0)
    elapsed_s = time.perf_counter() - t0
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    avg_tick_ms = (elapsed_s / max(1, ticks)) * 1000.0
    return {
        "ticks": ticks,
        "elapsed_seconds": round(elapsed_s, 4),
        "avg_tick_ms": round(avg_tick_ms, 4),
        "ticks_per_second": round(ticks / max(elapsed_s, 1e-9), 1),
        "current_memory_kb": round(current_bytes / 1024.0, 2),
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
        "active_events_end": len(sim.disasters.active_events),
        "archived_events_end": len(sim.disasters.event_archive),
        "alerts_generated": len(sim.crisis.alerts),
        "reconstructions_total": len(sim.reconstruction.projects),
        "npc_reactions_total": len(sim.npc_ai.reaction_log),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_long_run_benchmark(200), indent=2))
