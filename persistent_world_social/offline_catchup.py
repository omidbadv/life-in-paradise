"""Chapter 17, Section 49: Persistent Offline World Catch-Up Engine.

Records exit snapshots and timestamps with pending events, computes bounded offline
world progression on return using ``Decimal`` arithmetic for economy calculations,
prevents runaway economic explosions via damping and hard caps, enforces compute
budget caps, supports configurable activity levels (``off``, ``minimal``,
``normal``, ``full``), generates bilingual (fa/en) away-summary reports with
``dir="rtl"/"ltr"`` and ``aria-live`` metadata, and supports ``schema_version=1``
delta JSON save/load.
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple

from .global_events import GlobalEventEngine
from .i18n import (
    DEFAULT_LOCALE,
    apply_delta,
    compute_delta,
    dumps_json,
    loads_json,
    normalize_aria_live,
    normalize_locale,
    parse_iso_timestamp,
    pick_text,
    text_direction,
    unwrap_envelope,
    utc_now_iso,
    wrap_envelope,
)

MODULE_NAME = "offline_catchup"
ACTIVITY_LEVELS = ("off", "minimal", "normal", "full")
ACTIVITY_MULTIPLIERS: Dict[str, Decimal] = {
    "off": Decimal("0"),
    "minimal": Decimal("0.25"),
    "normal": Decimal("0.65"),
    "full": Decimal("1.00"),
}

TWO_DP = Decimal("0.01")
FOUR_DP = Decimal("0.0001")


def _d(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _q2(value: Decimal) -> Decimal:
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def _q4(value: Decimal) -> Decimal:
    return value.quantize(FOUR_DP, rounding=ROUND_HALF_UP)


def _clamp_decimal(value: Decimal, low: Decimal, high: Decimal) -> Decimal:
    return max(low, min(high, value))


def _damped_effective_days(raw_days: Decimal, half_life_days: float = 30.0, max_effective_days: Decimal = Decimal("45")) -> Decimal:
    """Apply concave logarithmic damping so very long absences cannot explode values.

    Example (half_life=30, max=45):
      - 1 day   -> ~0.98 effective days
      - 7 days  -> ~6.32 effective days
      - 30 days -> ~20.79 effective days
      - 365 days -> ~45.00 effective days (hard capped)
    """
    if raw_days <= 0:
        return Decimal("0")
    x = float(raw_days)
    damped = half_life_days * math.log1p(x / half_life_days)
    return _q4(_clamp_decimal(Decimal(f"{damped:.6f}"), Decimal("0"), max_effective_days))


@dataclass
class CatchUpConfig:
    """Bounds, damping, and compute budget configuration for offline catch-up."""

    activity_level: str = "normal"
    max_offline_days_considered: int = 365
    max_effective_days: str = "45.00"
    damping_half_life_days: float = 30.0
    max_price_multiplier_delta: str = "0.25"  # max +25% inflation per catch-up
    min_price_multiplier_delta: str = "-0.10"
    max_cash_gain: str = "25000.00"
    max_business_profit_per_biz: str = "15000.00"
    max_job_income: str = "12000.00"
    max_relationship_drift: str = "12.00"
    max_compute_steps: int = 200
    max_elapsed_ms: int = 250

    def validate(self) -> None:
        if self.activity_level not in ACTIVITY_LEVELS:
            raise ValueError(f"Invalid activity_level {self.activity_level!r}. Allowed: {ACTIVITY_LEVELS}")
        if self.max_compute_steps < 1:
            raise ValueError("max_compute_steps must be >= 1")


def default_world_snapshot() -> Dict[str, Any]:
    """Return a clean baseline world snapshot using string-serialized Decimals."""
    return {
        "economy": {
            "player_cash": "1500.00",
            "savings": "5000.00",
            "price_index": "1.0000",
            "daily_inflation_rate": "0.0020",
        },
        "businesses": {
            "biz_cafe": {
                "name_en": "Paradise Cafe",
                "name_fa": "کافه بهشت",
                "daily_revenue": "320.00",
                "daily_cost": "180.00",
                "cash": "2400.00",
                "reputation": "55.00",
            }
        },
        "jobs": {
            "primary_job": {
                "title_en": "Community Architect",
                "title_fa": "معمار جامعه",
                "daily_wage": "190.00",
                "attendance_rate": "0.85",
            }
        },
        "family": {
            "members": ["partner", "child"],
            "harmony": "72.00",
            "events_log": [],
        },
        "store_stock": {
            "groceries": {"qty": 40, "max_qty": 100, "daily_restock": 12},
            "electronics": {"qty": 10, "max_qty": 40, "daily_restock": 4},
        },
        "transit": {
            "on_time_rate": "92.00",
            "maintenance_backlog": 2,
            "active_routes": 6,
        },
        "relationships": {
            "neighbor_sara": "60.00",
            "colleague_reza": "45.00",
        },
        "city_status": {
            "stability": "78.00",
            "prosperity": "70.00",
            "cleanliness": "74.00",
        },
    }


class OfflineCatchUpEngine:
    """Manages exit snapshots, bounded offline progression, and bilingual away summaries."""

    def __init__(
        self,
        *,
        config: Optional[CatchUpConfig] = None,
        locale: str = DEFAULT_LOCALE,
    ) -> None:
        self.locale = normalize_locale(locale)
        self.config = config or CatchUpConfig()
        self.config.validate()
        self._revision: int = 1
        self.exit_snapshot: Optional[Dict[str, Any]] = None
        self.exit_timestamp: Optional[str] = None
        self.pending_events: List[str] = []
        self.last_report: Optional[Dict[str, Any]] = None
        self.history: List[Dict[str, Any]] = []
        self._last_saved_snapshot: Optional[Dict[str, Any]] = None

    def _bump(self) -> None:
        self._revision += 1

    def set_activity_level(self, level: str) -> None:
        if level not in ACTIVITY_LEVELS:
            raise ValueError(f"Invalid activity_level {level!r}. Allowed: {ACTIVITY_LEVELS}")
        self.config.activity_level = level
        self._bump()

    def record_exit(
        self,
        world_snapshot: Dict[str, Any],
        *,
        exit_timestamp: Optional[str] = None,
        pending_events: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Record the world snapshot, UTC exit timestamp, and pending global event IDs."""
        self.exit_snapshot = copy.deepcopy(world_snapshot)
        self.exit_timestamp = utc_now_iso() if exit_timestamp is None else parse_iso_timestamp(exit_timestamp).isoformat()
        self.pending_events = list(pending_events or [])
        self._bump()
        return {
            "exit_timestamp": self.exit_timestamp,
            "pending_events": list(self.pending_events),
        }

    def run_catchup(
        self,
        *,
        return_timestamp: Optional[str] = None,
        event_engine: Optional[GlobalEventEngine] = None,
        locale: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compute bounded offline world catch-up and build a bilingual away-summary report."""
        if self.exit_snapshot is None or self.exit_timestamp is None:
            raise ValueError("No exit snapshot recorded; call record_exit() first.")

        loc = normalize_locale(locale or self.locale)
        start_perf = time.perf_counter()
        ret_iso = utc_now_iso() if return_timestamp is None else parse_iso_timestamp(return_timestamp).isoformat()
        exit_dt = parse_iso_timestamp(self.exit_timestamp)
        ret_dt = parse_iso_timestamp(ret_iso)

        raw_seconds = max(0.0, (ret_dt - exit_dt).total_seconds())
        raw_days = _q4(Decimal(f"{raw_seconds / 86400.0:.6f}"))
        capped_raw_days = min(raw_days, Decimal(str(self.config.max_offline_days_considered)))
        level = self.config.activity_level
        mult = ACTIVITY_MULTIPLIERS[level]

        compute_steps = 0
        budget_hit = False

        def _spend_step() -> bool:
            nonlocal compute_steps, budget_hit
            compute_steps += 1
            elapsed_ms = (time.perf_counter() - start_perf) * 1000.0
            if compute_steps > self.config.max_compute_steps or elapsed_ms > self.config.max_elapsed_ms:
                budget_hit = True
                return False
            return True

        updated = copy.deepcopy(self.exit_snapshot)
        highlights_en: List[str] = []
        highlights_fa: List[str] = []
        processed_events: List[str] = []

        if level == "off" or capped_raw_days == 0:
            effective_days = Decimal("0")
            highlights_en.append("Offline world progression is paused or elapsed time is zero.")
            highlights_fa.append("پیشرفت آفلاین جهان متوقف است یا زمانی سپری نشده است.")
        else:
            effective_days = _q4(
                _damped_effective_days(
                    capped_raw_days,
                    half_life_days=self.config.damping_half_life_days,
                    max_effective_days=_d(self.config.max_effective_days),
                )
                * mult
            )

            # 1. Economy catch-up (Decimal, damped & capped)
            if _spend_step() and "economy" in updated:
                econ = updated["economy"]
                price_index = _d(econ.get("price_index", "1.0000"))
                daily_infl = _d(econ.get("daily_inflation_rate", "0.0020"))
                raw_infl_delta = daily_infl * effective_days
                bounded_infl_delta = _clamp_decimal(
                    raw_infl_delta,
                    _d(self.config.min_price_multiplier_delta),
                    _d(self.config.max_price_multiplier_delta),
                )
                new_price_index = _q4(max(Decimal("0.5000"), price_index * (Decimal("1") + bounded_infl_delta)))
                econ["price_index"] = str(new_price_index)

                # Modest capped savings interest
                savings = _d(econ.get("savings", "0.00"))
                interest = _q2(min(savings * Decimal("0.0005") * effective_days, Decimal("500.00")))
                econ["savings"] = str(_q2(savings + interest))
                highlights_en.append(
                    f"Price index adjusted from {price_index} to {new_price_index} (bounded damping)."
                )
                highlights_fa.append(
                    f"شاخص قیمت با میراگر کنترل‌شده از {price_index} به {new_price_index} رسید."
                )

            # 2. Businesses catch-up
            total_biz_profit = Decimal("0.00")
            biz_cap = _d(self.config.max_business_profit_per_biz)
            for biz_id, biz in updated.get("businesses", {}).items():
                if not _spend_step():
                    break
                rev = _d(biz.get("daily_revenue", "0.00"))
                cost = _d(biz.get("daily_cost", "0.00"))
                daily_net = rev - cost
                raw_profit = daily_net * effective_days
                bounded_profit = _q2(_clamp_decimal(raw_profit, -biz_cap / Decimal("2"), biz_cap))
                new_cash = _q2(max(Decimal("0.00"), _d(biz.get("cash", "0.00")) + bounded_profit))
                biz["cash"] = str(new_cash)
                total_biz_profit += bounded_profit

            if total_biz_profit != Decimal("0.00"):
                highlights_en.append(f"Businesses generated {total_biz_profit} net cash while away.")
                highlights_fa.append(f"کسب‌وکارها در غیاب شما {total_biz_profit} سود خالص ثبت کردند.")

            # 3. Jobs catch-up (capped)
            total_job_income = Decimal("0.00")
            job_cap = _d(self.config.max_job_income)
            for job_id, job in updated.get("jobs", {}).items():
                if not _spend_step():
                    break
                wage = _d(job.get("daily_wage", "0.00"))
                attendance = _d(job.get("attendance_rate", "0.80"))
                earned = _q2(_clamp_decimal(wage * attendance * effective_days, Decimal("0.00"), job_cap))
                total_job_income += earned

            if "economy" in updated and total_job_income > 0:
                econ = updated["economy"]
                cash_gain_cap = _d(self.config.max_cash_gain)
                actual_gain = _q2(min(total_job_income, cash_gain_cap))
                new_player_cash = _q2(_d(econ.get("player_cash", "0.00")) + actual_gain)
                econ["player_cash"] = str(new_player_cash)
                highlights_en.append(f"Job income accrued: {actual_gain} (capped).")
                highlights_fa.append(f"درآمد شغلی انباشته‌شده (سقف‌دار): {actual_gain}.")

            # 4. Family events
            if _spend_step() and "family" in updated:
                fam = updated["family"]
                harmony = _d(fam.get("harmony", "70.00"))
                harmony_delta = _q2(_clamp_decimal(Decimal("0.05") * effective_days, Decimal("-5.00"), Decimal("5.00")))
                fam["harmony"] = str(_q2(_clamp_decimal(harmony + harmony_delta, Decimal("0.00"), Decimal("100.00"))))
                if effective_days >= Decimal("1"):
                    fam.setdefault("events_log", []).append({
                        "en": "Shared weekend dinner strengthened family bonds.",
                        "fa": "شام خانوادگی پایان هفته پیوند خانواده را قوی‌تر کرد.",
                    })
                    highlights_en.append("Family remained steady with a small harmony boost.")
                    highlights_fa.append("وضعیت خانواده پایدار ماند و همدلی اندکی افزایش یافت.")

            # 5. Store stock replenishment (capped at max_qty)
            for item_key, stock in updated.get("store_stock", {}).items():
                if not _spend_step():
                    break
                qty = int(stock.get("qty", 0))
                max_qty = int(stock.get("max_qty", 100))
                daily_restock = int(stock.get("daily_restock", 5))
                restocked = min(max_qty, qty + int(Decimal(daily_restock) * effective_days))
                stock["qty"] = restocked

            # 6. Transit stabilization
            if _spend_step() and "transit" in updated:
                transit = updated["transit"]
                on_time = _d(transit.get("on_time_rate", "90.00"))
                shift = _q2(_clamp_decimal(Decimal("0.08") * effective_days, Decimal("-4.00"), Decimal("4.00")))
                transit["on_time_rate"] = str(_q2(_clamp_decimal(on_time + shift, Decimal("50.00"), Decimal("99.50"))))
                backlog = max(0, int(transit.get("maintenance_backlog", 0)) - int(effective_days // Decimal("5")))
                transit["maintenance_backlog"] = backlog

            # 7. Relationships gentle drift (bounded)
            rel_cap = _d(self.config.max_relationship_drift)
            for rel_key, score_val in updated.get("relationships", {}).items():
                if not _spend_step():
                    break
                score = _d(score_val)
                drift = _q2(_clamp_decimal(Decimal("-0.12") * effective_days, -rel_cap, rel_cap))
                updated["relationships"][rel_key] = str(
                    _q2(_clamp_decimal(score + drift, Decimal("-100.00"), Decimal("100.00")))
                )

            # 8. City status (clamped 0..100)
            if _spend_step() and "city_status" in updated:
                city = updated["city_status"]
                for metric in ("stability", "prosperity", "cleanliness"):
                    val = _d(city.get(metric, "70.00"))
                    delta = _q2(_clamp_decimal(Decimal("0.06") * effective_days, Decimal("-5.00"), Decimal("5.00")))
                    city[metric] = str(_q2(_clamp_decimal(val + delta, Decimal("0.00"), Decimal("100.00"))))

            # 9. Pending global events via optional GlobalEventEngine
            if event_engine is not None and not budget_hit:
                for ev_id in self.pending_events:
                    if not _spend_step():
                        break
                    if ev_id in event_engine.definitions:
                        event_engine.enqueue(ev_id)
                if not budget_hit:
                    fired = event_engine.process_due_events(now=ret_iso)
                    processed_events = [r["event_id"] for r in fired]
                    if processed_events:
                        highlights_en.append(f"Processed {len(processed_events)} pending global event(s).")
                        highlights_fa.append(f"{len(processed_events)} رویداد جهانی در انتظار پردازش شد.")

        elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 3)
        aria = "assertive" if budget_hit else "polite"

        report = {
            "schema_version": 1,
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": aria,
            "activity_level": level,
            "exit_timestamp": self.exit_timestamp,
            "return_timestamp": ret_iso,
            "raw_days_away": str(raw_days),
            "effective_days_applied": str(effective_days),
            "compute_steps_used": compute_steps,
            "compute_budget_cap": self.config.max_compute_steps,
            "budget_hit": budget_hit,
            "elapsed_ms": elapsed_ms,
            "processed_events": processed_events,
            "highlights_en": highlights_en,
            "highlights_fa": highlights_fa,
            "summary_text": (
                f"بازگشت به شهر: {raw_days} روز غیبت (روز مؤثر میراشده: {effective_days}). "
                + " ".join(highlights_fa)
                if loc == "fa"
                else f"Welcome back: {raw_days} day(s) away (damped effective: {effective_days}). "
                + " ".join(highlights_en)
            ),
            "updated_snapshot": updated,
        }

        self.last_report = copy.deepcopy(report)
        self.history.append({
            "exit_timestamp": self.exit_timestamp,
            "return_timestamp": ret_iso,
            "raw_days_away": str(raw_days),
            "effective_days_applied": str(effective_days),
            "activity_level": level,
            "budget_hit": budget_hit,
        })
        self.exit_snapshot = copy.deepcopy(updated)
        self.exit_timestamp = ret_iso
        self.pending_events = []
        self._bump()
        return report

    def render_away_summary(self, *, locale: Optional[str] = None, sighted: bool = True) -> str:
        """Render the latest away-summary report as NVDA-friendly text."""
        if not self.last_report:
            return pick_text(
                locale or self.locale,
                "No offline catch-up report available yet.",
                "هنوز گزارش بازگشت آفلاین ثبت نشده است.",
            )
        loc = normalize_locale(locale or self.last_report.get("locale", self.locale))
        direction = text_direction(loc)
        aria = normalize_aria_live(self.last_report.get("aria_live", "polite"))
        highlights = self.last_report["highlights_fa"] if loc == "fa" else self.last_report["highlights_en"]
        header = (
            f"گزارش غیبت ({self.last_report['raw_days_away']} روز | مؤثر: {self.last_report['effective_days_applied']})"
            if loc == "fa"
            else f"Away Summary ({self.last_report['raw_days_away']} days | effective: {self.last_report['effective_days_applied']})"
        )
        lines = []
        if sighted:
            lines.append(f'[{aria} | dir="{direction}"] {header}')
        else:
            lines.append(header)
        for item in highlights:
            lines.append(f"- {item}")
        return "\n".join(lines)

    # --- Persistence (schema_version=1 + Delta JSON) ---

    def to_state(self) -> Dict[str, Any]:
        return {
            "locale": self.locale,
            "config": asdict(self.config),
            "exit_snapshot": copy.deepcopy(self.exit_snapshot),
            "exit_timestamp": self.exit_timestamp,
            "pending_events": list(self.pending_events),
            "last_report": copy.deepcopy(self.last_report),
            "history": copy.deepcopy(self.history),
        }

    def load_state(self, state: Dict[str, Any]) -> None:
        self.locale = normalize_locale(state.get("locale", DEFAULT_LOCALE))
        cfg = CatchUpConfig(**state.get("config", {}))
        cfg.validate()
        self.config = cfg
        self.exit_snapshot = copy.deepcopy(state.get("exit_snapshot"))
        self.exit_timestamp = state.get("exit_timestamp")
        self.pending_events = list(state.get("pending_events", []))
        self.last_report = copy.deepcopy(state.get("last_report"))
        self.history = copy.deepcopy(state.get("history", []))

    def save_full_json(self) -> str:
        state = self.to_state()
        self._last_saved_snapshot = copy.deepcopy(state)
        envelope = wrap_envelope(MODULE_NAME, state, is_delta=False, revision=self._revision)
        return dumps_json(envelope)

    def save_delta_json(self, base_state: Optional[Dict[str, Any]] = None) -> str:
        base = base_state if base_state is not None else self._last_saved_snapshot
        if base is None:
            return self.save_full_json()
        current = self.to_state()
        delta = compute_delta(base, current)
        self._last_saved_snapshot = copy.deepcopy(current)
        envelope = wrap_envelope(
            MODULE_NAME,
            delta,
            is_delta=True,
            base_revision=max(1, self._revision - 1),
            revision=self._revision,
        )
        return dumps_json(envelope)

    def load_json(self, raw_json: str, *, base_state: Optional[Dict[str, Any]] = None) -> None:
        envelope = loads_json(raw_json)
        data, is_delta, revision = unwrap_envelope(envelope, MODULE_NAME)
        if is_delta:
            base = base_state if base_state is not None else self._last_saved_snapshot
            if base is None:
                raise ValueError("Cannot apply delta JSON without a base snapshot.")
            merged = apply_delta(base, data)
            self.load_state(merged)
            self._last_saved_snapshot = copy.deepcopy(merged)
        else:
            self.load_state(data)
            self._last_saved_snapshot = copy.deepcopy(data)
        self._revision = revision

    @property
    def revision(self) -> int:
        return self._revision
