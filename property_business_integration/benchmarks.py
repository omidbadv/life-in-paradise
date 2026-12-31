"""Section J: Performance & Scalability Benchmarks.

Measures:
- Memory usage via ``tracemalloc``
- Land search speed via ``perf_counter``
- Market throughput (trades/sec)
- Concurrent project updates
- Historical data growth cap enforcement
"""

from __future__ import annotations

import time
import tracemalloc
from decimal import Decimal
from typing import Any, Dict

from .adapters import ParcelRecord, UrbanPlatformAdapters
from .company_founding import CompanyProject, ConstructionCompany
from .ecosystem_bridge import EcosystemBridge
from .guards import IntegrityGuards


def run_benchmarks(
    parcel_count: int = 1000,
    market_trades: int = 500,
    concurrent_projects: int = 50,
    history_events: int = 1000,
) -> Dict[str, Any]:
    tracemalloc.start()
    t_total_start = time.perf_counter()

    # 1. Populate & search land parcels
    adapters = UrbanPlatformAdapters()
    zones = ("residential", "commercial", "mixed_use", "hospitality", "industrial")
    for i in range(parcel_count):
        adapters.planning.register_parcel(
            ParcelRecord(
                parcel_id=f"P-{i:05d}",
                district=f"D-{i % 10}",
                zone_type=zones[i % len(zones)],
                area_sqm=Decimal("250.00"),
                appraised_value=Decimal("100000.00"),
            )
        )

    t0 = time.perf_counter()
    matches = adapters.planning.list_parcels(zone_type="commercial", district="D-1")
    land_search_ms = (time.perf_counter() - t0) * 1000.0

    # 2. Market throughput
    assert adapters.market is not None
    t0 = time.perf_counter()
    for i in range(market_trades):
        pid = f"P-{i % parcel_count:05d}"
        parcel = adapters.planning.get_parcel(pid)
        assert parcel is not None
        prev_owner = parcel.owner_id
        buyer = f"npc_{i}"
        adapters.market.transfer_ownership(pid, prev_owner, buyer, Decimal("105000.00"))
    market_elapsed = max(time.perf_counter() - t0, 1e-9)
    market_tps = market_trades / market_elapsed

    # 3. Concurrent projects benchmark
    company = ConstructionCompany(
        company_id="BENCH-CO",
        name="Benchmark Builders",
        owner_id="player_bench",
        specialization="mixed_use",
        hq_office="Central Tower",
        initial_capital=Decimal("50000000.00"),
    )
    company.obtain_license("LIC-BENCH", Decimal("1000.00"))
    t0 = time.perf_counter()
    for i in range(concurrent_projects):
        proj = CompanyProject(
            project_id=f"PRJ-{i:04d}",
            name=f"Tower {i}",
            parcel_id=f"P-{i % parcel_count:05d}",
            contract_value=Decimal("200000.00"),
            estimated_cost=Decimal("140000.00"),
            delivery_date="2027-06-30",
        )
        company.start_project(proj)
        company.advance_project(proj.project_id, Decimal("50.00"), Decimal("50000.00"))
        company.advance_project(proj.project_id, Decimal("50.00"), Decimal("50000.00"))
    concurrent_ms = (time.perf_counter() - t0) * 1000.0

    # 4. Historical growth cap enforcement
    bridge = EcosystemBridge()
    guards = IntegrityGuards(history_cap=200)
    for i in range(history_events):
        bridge.link_rental_to_cashflow(Decimal("1000.00"))
        try:
            guards.record_trade(f"DUP-{i % 5}")
        except ValueError:
            pass

    total_ms = (time.perf_counter() - t_total_start) * 1000.0
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "parcel_count": parcel_count,
        "land_search_matches": len(matches),
        "land_search_ms": round(land_search_ms, 3),
        "market_trades": market_trades,
        "market_trades_per_sec": round(market_tps, 1),
        "concurrent_projects": concurrent_projects,
        "concurrent_projects_ms": round(concurrent_ms, 3),
        "bridge_events_retained": len(bridge.event_log),
        "bridge_event_cap": bridge._log_cap,
        "guard_violations_retained": len(guards.violation_log),
        "guard_history_cap": guards.history_cap,
        "memory_current_kb": round(current_mem / 1024.0, 2),
        "memory_peak_kb": round(peak_mem / 1024.0, 2),
        "total_benchmark_ms": round(total_ms, 3),
    }
