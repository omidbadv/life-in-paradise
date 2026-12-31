"""Section I: High-Population Performance & Memory Benchmarks.

Uses only stdlib time.perf_counter and tracemalloc.
"""

from __future__ import annotations

import time
import tracemalloc
from decimal import Decimal
from typing import Dict

from .adapters import build_default_adapters, seed_integrated_world
from .major_events import seed_all_13_major_events
from .models import AthleteState, money
from .news_engine import DynamicSportsNewsEngine
from .npc_ai import AutonomousSportsAI
from .persistence import deserialize_world, serialize_world


def run_population_benchmark(
    extra_athletes: int = 500,
    simulation_days: int = 30,
) -> Dict[str, float | int]:
    adapters = build_default_adapters()
    tracemalloc.start()
    t0 = time.perf_counter()

    world = seed_integrated_world(adapters)
    seed_all_13_major_events(world)
    clubs = list(world.clubs.values())
    for i in range(extra_athletes):
        club = clubs[i % len(clubs)]
        aid = f"ATH-BMK-{i + 1:04d}"
        world.athletes[aid] = AthleteState(
            athlete_id=aid,
            name=f"Benchmark Athlete {i + 1}",
            sport=club.sport,
            age=18 + (i % 22),
            skill=money(Decimal("50.00") + Decimal(i % 35)),
            club_id=club.club_id,
            team_id=club.team_ids[0],
            is_player=False,
            is_blind=False,
        )

    ai = AutonomousSportsAI(seed=42)
    news_engine = DynamicSportsNewsEngine()
    t_sim_start = time.perf_counter()
    for day in range(1, simulation_days + 1):
        world.current_date = f"2026-06-{min(28, day):02d}"
        ai.run_daily_cycle(world, adapters, player_present=False)
    news_published = news_engine.publish_all_pending(world)
    t_sim_end = time.perf_counter()

    t_ser_start = time.perf_counter()
    payload = serialize_world(world)
    restored = deserialize_world(payload)
    t_ser_end = time.perf_counter()

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "athletes_total": len(restored.athletes),
        "clubs_total": len(restored.clubs),
        "matches_simulated": len(restored.matches),
        "news_published": news_published,
        "simulation_days": simulation_days,
        "sim_and_news_ms": round((t_sim_end - t_sim_start) * 1000.0, 2),
        "roundtrip_persistence_ms": round((t_ser_end - t_ser_start) * 1000.0, 2),
        "total_ms": round((t_ser_end - t0) * 1000.0, 2),
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
    }
