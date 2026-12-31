"""Section 40: 3-Tier Distance LOD Optimizer, Caching & Performance Profiling.

Tiers:
1. FULL      (distance <= full_radius):     Full Utility AI + Behavior Tree execution
2. SUMMARY   (distance <= summary_radius):  Throttled summarized ticks (lightweight need/goal update)
3. COHORT    (distance >  summary_radius):  Statistical cohort aggregate updates

Includes:
- Decision cache keyed by quantized NPC state + world context
- Throttled scheduling intervals per tier
- Performance report using time.perf_counter() and tracemalloc
- Deterministic tick execution & save/load consistency
"""

from __future__ import annotations

import time
import tracemalloc
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .models import NPCState, Vec2, WorldContext, clamp
from .utility_ai import DecisionLogEntry, UtilityAIEngine


class LODTier(str, Enum):
    FULL = "full"
    SUMMARY = "summary"
    COHORT = "cohort"


@dataclass
class CohortStats:
    cohort_id: str
    population: int = 0
    avg_hunger: float = 0.0
    avg_energy: float = 0.0
    avg_wealth: float = 0.0
    dominant_action: str = "work"
    last_updated_tick: int = -1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cohort_id": self.cohort_id,
            "population": self.population,
            "avg_hunger": round(self.avg_hunger, 4),
            "avg_energy": round(self.avg_energy, 4),
            "avg_wealth": round(self.avg_wealth, 4),
            "dominant_action": self.dominant_action,
            "last_updated_tick": self.last_updated_tick,
        }


class DecisionCache:
    """Lightweight LRU-bounded cache keyed by quantized NPC state & world context."""

    def __init__(self, max_entries: int = 2048, ttl_ticks: int = 3) -> None:
        self.max_entries = max_entries
        self.ttl_ticks = ttl_ticks
        self._store: Dict[Tuple[Any, ...], Tuple[int, str, float]] = {}
        self.hits = 0
        self.misses = 0

    @staticmethod
    def make_key(npc: NPCState, world: WorldContext) -> Tuple[Any, ...]:
        return (
            npc.npc_id,
            int(npc.needs.hunger * 10),
            int(npc.needs.energy * 10),
            int(npc.needs.social * 10),
            int(npc.needs.wealth * 10),
            int(npc.needs.safety * 10),
            int(npc.needs.health * 10),
            int(world.economy_index * 10),
            int(world.weather_hazard * 10),
            world.hour_of_day,
            tuple(sorted(npc.active_tags)),
            int(npc.funds // 50),
        )

    def get(self, key: Tuple[Any, ...], current_tick: int) -> Optional[Tuple[str, float]]:
        item = self._store.get(key)
        if item is None:
            self.misses += 1
            return None
        cached_tick, action, score = item
        if current_tick - cached_tick > self.ttl_ticks:
            self._store.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        return action, score

    def put(self, key: Tuple[Any, ...], current_tick: int, action: str, score: float) -> None:
        if len(self._store) >= self.max_entries:
            oldest_key = next(iter(self._store))
            self._store.pop(oldest_key, None)
        self._store[key] = (current_tick, action, score)

    def clear(self) -> None:
        self._store.clear()
        self.hits = 0
        self.misses = 0

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return (self.hits / total) if total > 0 else 0.0


@dataclass
class LODPerformanceReport:
    total_npcs: int
    ticks_run: int
    elapsed_ms: float
    peak_memory_kb: float
    full_count: int
    summary_count: int
    cohort_count: int
    full_updates: int
    summary_updates: int
    cohort_updates: int
    cache_hits: int
    cache_misses: int
    cache_hit_rate: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_npcs": self.total_npcs,
            "ticks_run": self.ticks_run,
            "elapsed_ms": round(self.elapsed_ms, 3),
            "peak_memory_kb": round(self.peak_memory_kb, 2),
            "full_count": self.full_count,
            "summary_count": self.summary_count,
            "cohort_count": self.cohort_count,
            "full_updates": self.full_updates,
            "summary_updates": self.summary_updates,
            "cohort_updates": self.cohort_updates,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_rate": round(self.cache_hit_rate, 4),
        }


class LODScheduler:
    """3-tier distance LOD scheduler for large autonomous NPC populations."""

    def __init__(
        self,
        ai_engine: Optional[UtilityAIEngine] = None,
        full_radius: float = 50.0,
        summary_radius: float = 200.0,
        summary_interval: int = 3,
        cohort_interval: int = 5,
        cache: Optional[DecisionCache] = None,
    ) -> None:
        self.ai = ai_engine if ai_engine is not None else UtilityAIEngine()
        self.full_radius = float(full_radius)
        self.summary_radius = float(summary_radius)
        self.summary_interval = max(1, int(summary_interval))
        self.cohort_interval = max(1, int(cohort_interval))
        self.cache = cache if cache is not None else DecisionCache()
        self.cohorts: Dict[str, CohortStats] = {}
        self.last_decisions: Dict[str, DecisionLogEntry] = {}

    def classify_tier(self, npc: NPCState, observer_pos: Vec2) -> LODTier:
        dist = npc.position.distance_to(observer_pos)
        if dist <= self.full_radius:
            return LODTier.FULL
        if dist <= self.summary_radius:
            return LODTier.SUMMARY
        return LODTier.COHORT

    def _summarized_tick(self, npc: NPCState, world: WorldContext) -> None:
        """Lightweight need drift + coarse action selection without BT expansion."""
        npc.needs.hunger = clamp(npc.needs.hunger - 0.015)
        npc.needs.energy = clamp(npc.needs.energy - 0.012)
        if npc.needs.hunger < 0.35:
            npc.current_action = "eat"
            npc.needs.hunger = clamp(npc.needs.hunger + 0.12)
        elif npc.needs.energy < 0.35:
            npc.current_action = "sleep"
            npc.needs.energy = clamp(npc.needs.energy + 0.14)
        elif world.weather_hazard >= 0.75:
            npc.current_action = "seek_shelter"
        else:
            npc.current_action = "work" if 8 <= world.hour_of_day <= 17 else "rest"
        npc.last_decision_tick = world.tick

    def _cohort_tick(self, cohort_id: str, members: List[NPCState], world: WorldContext) -> CohortStats:
        """Statistical cohort aggregate update for very distant populations."""
        n = len(members)
        if n == 0:
            stats = CohortStats(cohort_id=cohort_id, last_updated_tick=world.tick)
            self.cohorts[cohort_id] = stats
            return stats

        avg_h = sum(m.needs.hunger for m in members) / n
        avg_e = sum(m.needs.energy for m in members) / n
        avg_w = sum(m.needs.wealth for m in members) / n

        if avg_h < 0.35:
            dom = "eat"
            delta_h, delta_e, delta_w = 0.08, -0.01, -0.005
        elif avg_e < 0.35:
            dom = "sleep"
            delta_h, delta_e, delta_w = -0.01, 0.1, 0.0
        elif world.weather_hazard >= 0.75:
            dom = "seek_shelter"
            delta_h, delta_e, delta_w = -0.005, 0.01, 0.0
        else:
            dom = "work" if world.job_demand >= 0.45 else "rest"
            delta_h, delta_e, delta_w = -0.01, -0.01, 0.015 * world.economy_index

        for m in members:
            m.needs.hunger = clamp(m.needs.hunger + delta_h)
            m.needs.energy = clamp(m.needs.energy + delta_e)
            m.needs.wealth = clamp(m.needs.wealth + delta_w)
            m.current_action = dom
            m.last_decision_tick = world.tick

        stats = CohortStats(
            cohort_id=cohort_id,
            population=n,
            avg_hunger=clamp(avg_h + delta_h),
            avg_energy=clamp(avg_e + delta_e),
            avg_wealth=clamp(avg_w + delta_w),
            dominant_action=dom,
            last_updated_tick=world.tick,
        )
        self.cohorts[cohort_id] = stats
        return stats

    def step(
        self,
        npcs: Mapping[str, NPCState],
        world: WorldContext,
        observer_pos: Vec2,
    ) -> Dict[str, int]:
        """Execute one deterministic tick across all 3 LOD tiers."""
        counts = {
            "full_count": 0,
            "summary_count": 0,
            "cohort_count": 0,
            "full_updates": 0,
            "summary_updates": 0,
            "cohort_updates": 0,
        }
        cohort_buckets: Dict[str, List[NPCState]] = defaultdict(list)

        for npc_id in sorted(npcs.keys()):
            npc = npcs[npc_id]
            tier = self.classify_tier(npc, observer_pos)
            if tier == LODTier.FULL:
                counts["full_count"] += 1
                key = self.cache.make_key(npc, world)
                cached = self.cache.get(key, world.tick)
                if cached is not None:
                    npc.current_action = cached[0]
                    npc.last_decision_tick = world.tick
                else:
                    entry = self.ai.decide(npc, world)
                    self.cache.put(key, world.tick, entry.chosen_action, entry.score)
                    self.last_decisions[npc_id] = entry
                counts["full_updates"] += 1
            elif tier == LODTier.SUMMARY:
                counts["summary_count"] += 1
                # Deterministic stagger per NPC hash so work spreads across frames
                phase = sum(ord(ch) for ch in npc_id) % self.summary_interval
                if world.tick % self.summary_interval == phase:
                    self._summarized_tick(npc, world)
                    counts["summary_updates"] += 1
            else:
                counts["cohort_count"] += 1
                cohort_buckets[npc.cohort_id].append(npc)

        if world.tick % self.cohort_interval == 0:
            for cohort_id in sorted(cohort_buckets.keys()):
                self._cohort_tick(cohort_id, cohort_buckets[cohort_id], world)
                counts["cohort_updates"] += 1

        return counts

    def benchmark(
        self,
        npcs: Mapping[str, NPCState],
        world: WorldContext,
        observer_pos: Vec2,
        ticks: int = 10,
    ) -> LODPerformanceReport:
        """Run a profiled multi-tick simulation using perf_counter + tracemalloc."""
        self.cache.clear()
        last_counts = {
            "full_count": 0,
            "summary_count": 0,
            "cohort_count": 0,
        }
        total_full_u = 0
        total_summary_u = 0
        total_cohort_u = 0

        was_tracing = tracemalloc.is_tracing()
        if not was_tracing:
            tracemalloc.start()
        else:
            tracemalloc.reset_peak()

        t0 = time.perf_counter()
        start_tick = world.tick
        for i in range(ticks):
            world.tick = start_tick + i
            world.hour_of_day = (world.hour_of_day + (1 if i > 0 and i % 4 == 0 else 0)) % 24
            counts = self.step(npcs, world, observer_pos)
            last_counts = counts
            total_full_u += counts["full_updates"]
            total_summary_u += counts["summary_updates"]
            total_cohort_u += counts["cohort_updates"]
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        _, peak_bytes = tracemalloc.get_traced_memory()
        if not was_tracing:
            tracemalloc.stop()

        return LODPerformanceReport(
            total_npcs=len(npcs),
            ticks_run=ticks,
            elapsed_ms=elapsed_ms,
            peak_memory_kb=peak_bytes / 1024.0,
            full_count=last_counts["full_count"],
            summary_count=last_counts["summary_count"],
            cohort_count=last_counts["cohort_count"],
            full_updates=total_full_u,
            summary_updates=total_summary_u,
            cohort_updates=total_cohort_u,
            cache_hits=self.cache.hits,
            cache_misses=self.cache.misses,
            cache_hit_rate=self.cache.hit_rate,
        )
