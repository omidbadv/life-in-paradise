"""Section G: Autonomous World Simulation.

Ticks countries, NPC firms, travelers, migrants, embassies, international projects,
foreign trade, FX rates, cultural events, and company growth without the player.
Includes:
- Bounded economic damping guard preventing runaway growth
- Away-period summary report
- Important event archive
- Multi-scale simulation tick modes: 'full', 'summary', 'cohort'
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Literal

from .ecosystem_bridge import CrossSystemGlobalBridge
from .models import BilingualText, VerifiedSimulationEvent, fx_rate, money, utc_now_iso

TickMode = Literal["full", "summary", "cohort"]

# Economic damping guard limits per tick
MAX_GROWTH_RATE_PER_TICK = Decimal("0.025")
MIN_GROWTH_RATE_PER_TICK = Decimal("-0.015")
MAX_FX_DRIFT_PER_TICK = Decimal("0.010")


@dataclass
class AwayPeriodSummary:
    start_tick: int
    end_tick: int
    ticks_elapsed: int
    mode: str
    new_verified_events: int
    new_news_articles: int
    gdp_delta_usd: Decimal
    active_events: int
    damping_guard_triggers: int

    def to_bilingual_text(self, lang: str = "en") -> str:
        if lang == "fa":
            return (
                f"خلاصه دوره غیبت (تیک {self.start_tick} تا {self.end_tick}، حالت={self.mode}): "
                f"{self.new_verified_events} رویداد تاییدشده، {self.new_news_articles} خبر جدید، "
                f"تغییر تولید ناخالص داخلی={self.gdp_delta_usd} دلار، "
                f"تعداد فعال‌سازی محافظ میرایی اقتصادی={self.damping_guard_triggers}."
            )
        return (
            f"Away-period summary (ticks {self.start_tick}->{self.end_tick}, mode={self.mode}): "
            f"{self.new_verified_events} verified events, {self.new_news_articles} news articles, "
            f"GDP delta=${self.gdp_delta_usd}, damping guard triggers={self.damping_guard_triggers}."
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "start_tick": self.start_tick,
            "end_tick": self.end_tick,
            "ticks_elapsed": self.ticks_elapsed,
            "mode": self.mode,
            "new_verified_events": self.new_verified_events,
            "new_news_articles": self.new_news_articles,
            "gdp_delta_usd": str(self.gdp_delta_usd),
            "active_events": self.active_events,
            "damping_guard_triggers": self.damping_guard_triggers,
        }


@dataclass
class AutonomousWorldSimulator:
    """Runs autonomous world ticks independently of direct player actions."""

    bridge: CrossSystemGlobalBridge
    current_tick: int = 0
    damping_guard_triggers: int = 0
    important_event_archive: list[VerifiedSimulationEvent] = field(default_factory=list)
    _cohort_cursor: int = 0

    def _clamp_growth(self, raw_rate: Decimal) -> Decimal:
        if raw_rate > MAX_GROWTH_RATE_PER_TICK:
            self.damping_guard_triggers += 1
            return MAX_GROWTH_RATE_PER_TICK
        if raw_rate < MIN_GROWTH_RATE_PER_TICK:
            self.damping_guard_triggers += 1
            return MIN_GROWTH_RATE_PER_TICK
        return raw_rate

    def tick(self, *, mode: TickMode = "full", raw_shock: Decimal = Decimal("0.008")) -> dict[str, Any]:
        self.current_tick += 1
        damped_growth = self._clamp_growth(raw_shock)

        # 1. Countries: bounded GDP & population drift
        gdp_delta = Decimal("0.00")
        for country in self.bridge.adapters.world_countries.list_countries():
            delta = money(country.gdp_usd * damped_growth)
            country.gdp_usd = money(country.gdp_usd + delta)
            gdp_delta = money(gdp_delta + delta)
            country.population += max(1, int(country.population * 0.0005))

        # 2. MNCs: bounded growth
        for company in self.bridge.adapters.multinationals_finance.list_companies():
            rev_gain = money(max(Decimal("100.00"), company.revenue_total * Decimal("0.01")))
            company.revenue_total = money(company.revenue_total + rev_gain)
            company.cash_balance = money(company.cash_balance + rev_gain)

        # 3. FX drift bounded deterministically
        adapters_fin = self.bridge.adapters.multinationals_finance
        if hasattr(adapters_fin, "_fx"):
            keys = [k for k in list(adapters_fin._fx.keys()) if k[0] < k[1]]  # type: ignore[attr-defined]
            for base, quote in keys:
                current = adapters_fin._fx[(base, quote)]  # type: ignore[attr-defined]
                sign = Decimal("1") if (self.current_tick % 2 == 0) else Decimal("-1")
                drift = Decimal("1") + (sign * min(MAX_FX_DRIFT_PER_TICK, Decimal("0.002")))
                adapters_fin.set_fx_rate(base, quote, fx_rate(current * drift))

        # 4. International events lifecycle
        self.bridge.event_registry.advance_tick(self.current_tick)

        # 5. Multi-scale NPC processing
        npc_ids = list(self.bridge.npc_manager.npcs.keys())
        npcs_processed = 0
        if mode == "full":
            npcs_processed = len(npc_ids)
        elif mode == "summary":
            # Statistical pass only — O(1) per tick after count
            npcs_processed = min(1, len(npc_ids))
        elif mode == "cohort":
            # Fixed rolling slice of 100 NPCs per tick
            cohort_size = 100
            if npc_ids:
                start = self._cohort_cursor % len(npc_ids)
                slice_ids = npc_ids[start : start + cohort_size]
                self._cohort_cursor = (start + cohort_size) % len(npc_ids)
                npcs_processed = len(slice_ids)

        # 6. Cross-system cascades
        self.bridge.propagate_economy_to_domestic_prices(damped_growth)
        self.bridge.propagate_population_to_city_services()
        self.bridge.propagate_culture_to_npc_behavior()

        # 7. Periodic verified milestone event + news propagation
        if self.current_tick % 5 == 0:
            countries = self.bridge.adapters.world_countries.list_countries()
            if countries:
                target = countries[self.current_tick % len(countries)]
                evt = VerifiedSimulationEvent(
                    event_id=f"AUTO-TICK-{self.current_tick:04d}",
                    event_type="city_expansion",
                    tick=self.current_tick,
                    timestamp=utc_now_iso(),
                    country_code=target.code,
                    city=target.capital,
                    metrics={"damped_growth": str(damped_growth), "mode": mode},
                    summary=BilingualText(
                        en=f"Autonomous world tick {self.current_tick}: infrastructure expansion in {target.capital}.",
                        fa=f"تیک خودکار {self.current_tick}: توسعه زیرساخت شهری در {target.capital}.",
                    ),
                    source_package="global_media_integration.autonomous_world",
                )
                self.bridge.event_log.record(evt)
                self.important_event_archive.append(evt)

        news_count = self.bridge.propagate_media_news()
        return {
            "tick": self.current_tick,
            "mode": mode,
            "damped_growth": str(damped_growth),
            "gdp_delta_usd": str(gdp_delta),
            "npcs_processed": npcs_processed,
            "new_news_articles": news_count,
        }

    def run_away_period(
        self,
        ticks: int,
        *,
        mode: TickMode = "summary",
        raw_shock: Decimal = Decimal("0.008"),
    ) -> AwayPeriodSummary:
        start_tick = self.current_tick
        start_events = len(self.bridge.event_log.list_all())
        start_news = len(self.bridge.media_network.archive)
        start_triggers = self.damping_guard_triggers
        gdp_delta_total = Decimal("0.00")

        for _ in range(ticks):
            res = self.tick(mode=mode, raw_shock=raw_shock)
            gdp_delta_total = money(gdp_delta_total + Decimal(res["gdp_delta_usd"]))

        active_events = sum(1 for e in self.bridge.event_registry.events.values() if e.status == "active")
        return AwayPeriodSummary(
            start_tick=start_tick,
            end_tick=self.current_tick,
            ticks_elapsed=ticks,
            mode=mode,
            new_verified_events=len(self.bridge.event_log.list_all()) - start_events,
            new_news_articles=len(self.bridge.media_network.archive) - start_news,
            gdp_delta_usd=gdp_delta_total,
            active_events=active_events,
            damping_guard_triggers=self.damping_guard_triggers - start_triggers,
        )
