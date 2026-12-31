"""Section K — Live Extracted Final Metrics Report generator."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .acceptance_scenario import build_live_simulation
from .models import d_to_str, money


@dataclass(frozen=True, slots=True)
class CreativeMetricsSnapshot:
    """Exact counts and Decimal revenues extracted live from the running simulation."""

    cultural_centers: int
    studios: int
    art_companies: int
    npc_artists: int
    works_produced: int
    active_events: int
    festivals: int
    venues: int
    art_jobs: int
    digital_entertainment_firms: int
    festival_tickets_sold: int
    total_base_industry_revenue: Decimal
    total_festival_revenue: Decimal
    total_tourism_revenue: Decimal
    total_creative_industry_revenue: Decimal
    media_reputation_score: Decimal
    all_12_links_active: bool
    event_types_covered: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "cultural_centers": self.cultural_centers,
            "studios": self.studios,
            "art_companies": self.art_companies,
            "npc_artists": self.npc_artists,
            "works_produced": self.works_produced,
            "active_events": self.active_events,
            "festivals": self.festivals,
            "venues": self.venues,
            "art_jobs": self.art_jobs,
            "digital_entertainment_firms": self.digital_entertainment_firms,
            "festival_tickets_sold": self.festival_tickets_sold,
            "total_base_industry_revenue": d_to_str(self.total_base_industry_revenue),
            "total_festival_revenue": d_to_str(self.total_festival_revenue),
            "total_tourism_revenue": d_to_str(self.total_tourism_revenue),
            "total_creative_industry_revenue": d_to_str(self.total_creative_industry_revenue),
            "media_reputation_score": d_to_str(self.media_reputation_score),
            "all_12_links_active": self.all_12_links_active,
            "event_types_covered": self.event_types_covered,
        }


def extract_live_metrics(sim: dict[str, Any] | None = None) -> CreativeMetricsSnapshot:
    """Extract live exact metrics directly from an instantiated simulation state."""
    state = sim or build_live_simulation()
    adapters = state["adapters"]
    registry = state["registry"]
    festivals = state["festivals"]
    npc_engine = state["npc_engine"]
    media = state["media"]
    tourism = state["tourism"]
    bridge = state["bridge"]

    studios_count = (
        len(adapters.music_industry.studios)
        + 1  # film/theatre primary studio tracked in adapter summary
        + len(adapters.game_dev_digital_entertainment.firms)
    )
    art_companies_count = len(adapters.all_companies())
    works_count = len(adapters.all_works()) + sum(a.works_completed for a in npc_engine.artists.values())
    base_rev = adapters.total_base_revenue()
    fest_rev = festivals.total_revenue()
    tourism_rev = tourism.total_tourism_revenue()
    total_rev = money(base_rev + fest_rev + tourism_rev)

    return CreativeMetricsSnapshot(
        cultural_centers=len(adapters.cultural_infrastructure.centers),
        studios=studios_count,
        art_companies=art_companies_count,
        npc_artists=len(npc_engine.artists),
        works_produced=works_count,
        active_events=len(registry.active_events()),
        festivals=len(festivals.all_festivals()),
        venues=len(adapters.cultural_infrastructure.centers),
        art_jobs=adapters.total_art_jobs(),
        digital_entertainment_firms=len(adapters.game_dev_digital_entertainment.firms),
        festival_tickets_sold=festivals.total_tickets_sold(),
        total_base_industry_revenue=base_rev,
        total_festival_revenue=fest_rev,
        total_tourism_revenue=tourism_rev,
        total_creative_industry_revenue=total_rev,
        media_reputation_score=media.media_reputation_score(),
        all_12_links_active=bridge.all_active(),
        event_types_covered=len(registry.covered_types()),
    )


def render_final_metrics_report(
    metrics: CreativeMetricsSnapshot,
    benchmark: dict[str, Any],
    test_summary: str,
) -> str:
    """Render `FINAL_CREATIVE_METRICS_REPORT.md` from live extracted metrics."""
    return f"""# Final Creative Metrics Report — Package 06 (`creative_festivals_integration`)

Live metrics extracted directly from the executing Python stdlib simulation for `omidbadv/life-in-paradise` (branch `feat/creative-festivals-integration`).

## 1. Live Simulation Metrics

| Metric | Value |
| --- | --- |
| Cultural centers | {metrics.cultural_centers} |
| Studios (music, film/theatre, game/XR) | {metrics.studios} |
| Art & creative companies (total) | {metrics.art_companies} |
| NPC artists (`is_blind=False` default) | {metrics.npc_artists} |
| Works produced (catalog + autonomous ticks) | {metrics.works_produced} |
| Active city events | {metrics.active_events} |
| City event types covered (Section A) | {metrics.event_types_covered} / 15 |
| Festivals managed | {metrics.festivals} |
| Venues | {metrics.venues} |
| Creative / art jobs | {metrics.art_jobs} |
| Digital entertainment firms | {metrics.digital_entertainment_firms} |
| Festival tickets sold | {metrics.festival_tickets_sold} |
| Media reputation score | {metrics.media_reputation_score} / 100 |
| All 12 ecosystem bridge links active | {metrics.all_12_links_active} |

## 2. Revenue Breakdown (`Decimal`)

| Revenue Stream | Amount |
| --- | --- |
| Base creative industry revenue (Packages 01–05 adapters) | {metrics.total_base_industry_revenue} |
| Festival revenue (tickets, sponsors, booths, merch, ads) | {metrics.total_festival_revenue} |
| Cultural tourism package revenue | {metrics.total_tourism_revenue} |
| **Total creative industry revenue** | **{metrics.total_creative_industry_revenue}** |

## 3. Benchmarks (`perf_counter` & `tracemalloc`)

| Benchmark Workload | Metric |
| --- | --- |
| Build full simulation + 12-link bridge | {benchmark['build_and_bridge_ms']} ms |
| Economy & spillover evaluation ({benchmark['iterations']}x) | {benchmark['economy_eval_ms']} ms |
| NPC offline ticks ({benchmark['iterations']}x) | {benchmark['npc_offline_ticks_ms']} ms |
| Persistence snapshot + delta round-trip | {benchmark['persistence_delta_ms']} ms |
| Total benchmark CPU time | {benchmark['total_cpu_ms']} ms |
| Current traced memory | {benchmark['current_memory_kb']} KB |
| Peak traced memory | {benchmark['peak_memory_kb']} KB |
| Snapshot JSON size | {benchmark['snapshot_json_bytes']} bytes |

## 4. Verification & Integration Test Results

- Test suite: `{test_summary}`
- External dependencies: **None** (100% Python standard library)
- Accessibility: Bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` (`polite`/`assertive`), NVDA-compatible text-first CLI, independent music vs. speech volume controls, zero poster/image dependency.

## 5. Remaining Items & Deployment Status

- Packages 01–05 adapters currently execute with built-in typed seed data when run standalone; pass live runtime instances via `external_ref` once merged into the full monorepo.
- **GitHub push & PR merge await user execution** on branch `feat/creative-festivals-integration` (local repo `C:\\Users\\ECC\\life-in-paradise`).
"""
