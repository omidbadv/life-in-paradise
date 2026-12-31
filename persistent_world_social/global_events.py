"""Chapter 17, Section 48: Central Global Event Chain Engine.

Supports regional, city, org, individual, family, economic, and environmental events
with prerequisites, consequences, priority queue scheduling, one-shot event guard,
timed & condition-triggered events, multi-stage event chains, anti-loop protection,
full event archive, bilingual fa/en output with RTL/LTR and aria-live metadata, and
schema_version=1 delta JSON save/load.
"""

from __future__ import annotations

import copy
import heapq
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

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

MODULE_NAME = "global_events"
VALID_SCOPES = (
    "regional",
    "city",
    "org",
    "individual",
    "family",
    "economic",
    "environmental",
)


@dataclass
class EventDefinition:
    """Declarative specification for a global world event or chain stage."""

    event_id: str
    scope: str
    title_en: str
    title_fa: str
    description_en: str = ""
    description_fa: str = ""
    priority: int = 50  # higher runs first
    one_shot: bool = True
    trigger_at: Optional[str] = None  # ISO timestamp for timed events
    prerequisites: Dict[str, Any] = field(default_factory=dict)
    # prerequisites keys:
    #   required_flags: [str]
    #   forbidden_flags: [str]
    #   completed_events: [str]
    #   min_values: {key: number}
    #   max_values: {key: number}
    consequences: Dict[str, Any] = field(default_factory=dict)
    # consequences keys:
    #   set_flags: [str]
    #   clear_flags: [str]
    #   value_deltas: {key: number}
    #   set_values: {key: any}
    #   chain_next: [event_id] or [{"event_id": ..., "delay_seconds": ...}]
    #   public_notice: {title_en, title_fa, body_en, body_fa, severity}
    aria_live: str = "polite"
    stage: int = 1
    chain_id: Optional[str] = None
    max_repeats: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "EventDefinition":
        return cls(**copy.deepcopy(raw))


class LoopGuardError(RuntimeError):
    """Raised when anti-loop protection detects a cycle or runaway chain."""


class GlobalEventEngine:
    """Priority-queue global event & chain engine with one-shot and anti-loop guards."""

    def __init__(
        self,
        *,
        max_chain_depth: int = 12,
        max_events_per_tick: int = 50,
        locale: str = DEFAULT_LOCALE,
    ) -> None:
        self.locale = normalize_locale(locale)
        self.max_chain_depth = max_chain_depth
        self.max_events_per_tick = max_events_per_tick
        self._revision: int = 1
        self._seq: int = 0
        self.definitions: Dict[str, EventDefinition] = {}
        # Queue entries stored as dicts for clean JSON serialization, ordered via heapq on drain
        self.queue: List[Dict[str, Any]] = []
        self.fired_counts: Dict[str, int] = {}
        self.one_shot_fired: Set[str] = set()
        self.archive: List[Dict[str, Any]] = []
        self.blocked_log: List[Dict[str, Any]] = []
        self.world_flags: Set[str] = set()
        self.world_values: Dict[str, float] = {}
        self._last_saved_snapshot: Optional[Dict[str, Any]] = None

    def _bump(self) -> None:
        self._revision += 1

    def register_event(self, definition: EventDefinition) -> None:
        if definition.scope not in VALID_SCOPES:
            raise ValueError(f"Invalid event scope {definition.scope!r}. Must be one of {VALID_SCOPES}.")
        if definition.one_shot and definition.event_id in self.one_shot_fired:
            self.blocked_log.append({
                "event_id": definition.event_id,
                "reason": "one_shot_already_fired",
                "timestamp": utc_now_iso(),
            })
            return
        defn = EventDefinition.from_dict(definition.to_dict())
        defn.aria_live = normalize_aria_live(defn.aria_live)
        self.definitions[defn.event_id] = defn
        self._bump()

    def register_chain(self, stages: List[EventDefinition], chain_id: str) -> None:
        """Register a multi-stage event chain, tagging each stage with ``chain_id``."""
        for idx, stage_def in enumerate(stages, start=1):
            d = EventDefinition.from_dict(stage_def.to_dict())
            d.chain_id = chain_id
            d.stage = idx
            if idx < len(stages):
                next_id = stages[idx].event_id
                existing_next = list(d.consequences.get("chain_next", []))
                already = any(
                    (n == next_id) or (isinstance(n, dict) and n.get("event_id") == next_id)
                    for n in existing_next
                )
                if not already:
                    existing_next.append({"event_id": next_id, "delay_seconds": 0})
                d.consequences["chain_next"] = existing_next
            self.register_event(d)

    def enqueue(
        self,
        event_id: str,
        *,
        trigger_at: Optional[str] = None,
        lineage: Optional[List[str]] = None,
        priority_override: Optional[int] = None,
    ) -> bool:
        """Add a registered event to the priority queue with one-shot & anti-loop checks."""
        if event_id not in self.definitions:
            raise KeyError(f"Event not registered: {event_id}")
        defn = self.definitions[event_id]

        # One-shot guard
        if defn.one_shot and event_id in self.one_shot_fired:
            self.blocked_log.append({
                "event_id": event_id,
                "reason": "one_shot_guard",
                "timestamp": utc_now_iso(),
            })
            return False

        # Max repeats guard
        if defn.max_repeats is not None and self.fired_counts.get(event_id, 0) >= defn.max_repeats:
            self.blocked_log.append({
                "event_id": event_id,
                "reason": "max_repeats_reached",
                "timestamp": utc_now_iso(),
            })
            return False

        trail = list(lineage or [])
        # Anti-loop cycle detection
        if event_id in trail:
            self.blocked_log.append({
                "event_id": event_id,
                "reason": "cycle_detected",
                "lineage": trail,
                "timestamp": utc_now_iso(),
            })
            return False

        # Anti-loop depth limit
        if len(trail) >= self.max_chain_depth:
            self.blocked_log.append({
                "event_id": event_id,
                "reason": "max_chain_depth_exceeded",
                "lineage": trail,
                "timestamp": utc_now_iso(),
            })
            return False

        # Deduplicate pending identical event_id in queue for one-shot events
        if defn.one_shot and any(item["event_id"] == event_id for item in self.queue):
            return False

        self._seq += 1
        eff_priority = int(defn.priority if priority_override is None else priority_override)
        eff_trigger = trigger_at or defn.trigger_at
        if eff_trigger is not None:
            eff_trigger = parse_iso_timestamp(eff_trigger).isoformat()

        entry = {
            "seq": self._seq,
            "event_id": event_id,
            "priority": eff_priority,
            "trigger_at": eff_trigger,
            "lineage": trail,
        }
        self.queue.append(entry)
        self._bump()
        return True

    def check_prerequisites(self, defn: EventDefinition) -> Tuple[bool, Optional[str]]:
        """Check whether an event's prerequisites are satisfied against current world state."""
        pre = defn.prerequisites or {}
        for flag in pre.get("required_flags", []):
            if flag not in self.world_flags:
                return False, f"missing_flag:{flag}"
        for flag in pre.get("forbidden_flags", []):
            if flag in self.world_flags:
                return False, f"forbidden_flag:{flag}"
        for req_ev in pre.get("completed_events", []):
            if self.fired_counts.get(req_ev, 0) < 1:
                return False, f"missing_event:{req_ev}"
        for key, min_val in pre.get("min_values", {}).items():
            if self.world_values.get(key, 0.0) < float(min_val):
                return False, f"below_min:{key}"
        for key, max_val in pre.get("max_values", {}).items():
            if self.world_values.get(key, 0.0) > float(max_val):
                return False, f"above_max:{key}"
        return True, None

    def _apply_consequences(self, defn: EventDefinition, lineage: List[str], now_iso: str) -> List[str]:
        cons = defn.consequences or {}
        for flag in cons.get("set_flags", []):
            self.world_flags.add(flag)
        for flag in cons.get("clear_flags", []):
            self.world_flags.discard(flag)
        for key, delta in cons.get("value_deltas", {}).items():
            self.world_values[key] = round(self.world_values.get(key, 0.0) + float(delta), 4)
        for key, val in cons.get("set_values", {}).items():
            self.world_values[key] = float(val)

        chained: List[str] = []
        now_dt = parse_iso_timestamp(now_iso)
        for nxt in cons.get("chain_next", []):
            if isinstance(nxt, str):
                next_id = nxt
                delay_s = 0
            elif isinstance(nxt, dict):
                next_id = str(nxt["event_id"])
                delay_s = int(nxt.get("delay_seconds", 0))
            else:
                continue
            if next_id not in self.definitions:
                continue
            next_trigger = None
            if delay_s > 0:
                from datetime import timedelta

                next_trigger = (now_dt + timedelta(seconds=delay_s)).isoformat()
            new_lineage = lineage + [defn.event_id]
            if self.enqueue(next_id, trigger_at=next_trigger, lineage=new_lineage):
                chained.append(next_id)
        return chained

    def process_due_events(self, *, now: Optional[str] = None, auto_queue_conditions: bool = True) -> List[Dict[str, Any]]:
        """Process ready timed and condition-triggered events in priority order.

        Protected by one-shot guard, cycle detection, chain depth cap, and per-tick cap.
        """
        now_iso = utc_now_iso() if now is None else parse_iso_timestamp(now).isoformat()
        now_dt = parse_iso_timestamp(now_iso)

        if auto_queue_conditions:
            for ev_id, defn in self.definitions.items():
                if defn.one_shot and ev_id in self.one_shot_fired:
                    continue
                if defn.trigger_at is not None:
                    if parse_iso_timestamp(defn.trigger_at) <= now_dt:
                        if not any(q["event_id"] == ev_id for q in self.queue):
                            self.enqueue(ev_id, trigger_at=defn.trigger_at)
                elif defn.prerequisites:
                    ok, _ = self.check_prerequisites(defn)
                    if ok and not any(q["event_id"] == ev_id for q in self.queue):
                        if defn.one_shot or self.fired_counts.get(ev_id, 0) == 0:
                            self.enqueue(ev_id)

        executed: List[Dict[str, Any]] = []
        deferred: List[Dict[str, Any]] = []

        # Build min-heap ordered by (-priority, trigger_at_or_empty, seq)
        heap: List[Tuple[int, str, int, Dict[str, Any]]] = []
        for entry in self.queue:
            heapq.heappush(heap, (-int(entry["priority"]), entry["trigger_at"] or "", int(entry["seq"]), entry))
        self.queue = []

        tick_count = 0
        while heap and tick_count < self.max_events_per_tick:
            _, _, _, entry = heapq.heappop(heap)
            ev_id = entry["event_id"]
            if ev_id not in self.definitions:
                continue
            defn = self.definitions[ev_id]

            # Check timed gate
            if entry["trigger_at"] is not None and parse_iso_timestamp(entry["trigger_at"]) > now_dt:
                deferred.append(entry)
                continue

            # One-shot guard
            if defn.one_shot and ev_id in self.one_shot_fired:
                self.blocked_log.append({
                    "event_id": ev_id,
                    "reason": "one_shot_guard",
                    "timestamp": now_iso,
                })
                continue

            # Prerequisite gate
            ok, reason = self.check_prerequisites(defn)
            if not ok:
                # Re-defer only if it's a future/condition event not yet satisfied
                self.blocked_log.append({
                    "event_id": ev_id,
                    "reason": f"prerequisite_unmet:{reason}",
                    "timestamp": now_iso,
                })
                deferred.append(entry)
                continue

            # Fire event
            lineage = list(entry.get("lineage", []))
            self.fired_counts[ev_id] = self.fired_counts.get(ev_id, 0) + 1
            if defn.one_shot:
                self.one_shot_fired.add(ev_id)

            prev_queue_len = len(self.queue)
            chained = self._apply_consequences(defn, lineage, now_iso)
            # Push newly enqueued immediate chained items onto heap so priority order holds
            newly_added = self.queue[prev_queue_len:]
            self.queue = self.queue[:prev_queue_len]
            for new_entry in newly_added:
                heapq.heappush(
                    heap,
                    (-int(new_entry["priority"]), new_entry["trigger_at"] or "", int(new_entry["seq"]), new_entry),
                )

            record = {
                "event_id": ev_id,
                "scope": defn.scope,
                "chain_id": defn.chain_id,
                "stage": defn.stage,
                "priority": int(entry["priority"]),
                "title_en": defn.title_en,
                "title_fa": defn.title_fa,
                "description_en": defn.description_en,
                "description_fa": defn.description_fa,
                "aria_live": defn.aria_live,
                "fired_at": now_iso,
                "chained_events": chained,
                "lineage": lineage,
            }
            self.archive.append(record)
            executed.append(record)
            tick_count += 1

        # Preserve any unprocessed items due to tick budget cap
        while heap:
            _, _, _, leftover = heapq.heappop(heap)
            deferred.append(leftover)
        self.queue = deferred
        if executed:
            self._bump()
        return executed

    def get_archive_view(self, *, locale: Optional[str] = None, scope: Optional[str] = None) -> Dict[str, Any]:
        loc = normalize_locale(locale or self.locale)
        items = self.archive if scope is None else [r for r in self.archive if r["scope"] == scope]
        rendered = [
            {
                "event_id": r["event_id"],
                "scope": r["scope"],
                "chain_id": r["chain_id"],
                "stage": r["stage"],
                "title": pick_text(loc, r["title_en"], r["title_fa"]),
                "description": pick_text(loc, r["description_en"], r["description_fa"]),
                "aria_live": r["aria_live"],
                "fired_at": r["fired_at"],
                "chained_events": list(r["chained_events"]),
            }
            for r in items
        ]
        highest_aria = "assertive" if any(r["aria_live"] == "assertive" for r in rendered) else "polite"
        return {
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": highest_aria,
            "count": len(rendered),
            "events": rendered,
        }

    # --- Persistence (schema_version=1 + Delta JSON) ---

    def to_state(self) -> Dict[str, Any]:
        return {
            "locale": self.locale,
            "max_chain_depth": self.max_chain_depth,
            "max_events_per_tick": self.max_events_per_tick,
            "seq": self._seq,
            "definitions": {k: v.to_dict() for k, v in self.definitions.items()},
            "queue": copy.deepcopy(self.queue),
            "fired_counts": copy.deepcopy(self.fired_counts),
            "one_shot_fired": sorted(self.one_shot_fired),
            "archive": copy.deepcopy(self.archive),
            "blocked_log": copy.deepcopy(self.blocked_log),
            "world_flags": sorted(self.world_flags),
            "world_values": copy.deepcopy(self.world_values),
        }

    def load_state(self, state: Dict[str, Any]) -> None:
        self.locale = normalize_locale(state.get("locale", DEFAULT_LOCALE))
        self.max_chain_depth = int(state.get("max_chain_depth", 12))
        self.max_events_per_tick = int(state.get("max_events_per_tick", 50))
        self._seq = int(state.get("seq", 0))
        self.definitions = {k: EventDefinition.from_dict(v) for k, v in state.get("definitions", {}).items()}
        self.queue = copy.deepcopy(state.get("queue", []))
        self.fired_counts = copy.deepcopy(state.get("fired_counts", {}))
        self.one_shot_fired = set(state.get("one_shot_fired", []))
        self.archive = copy.deepcopy(state.get("archive", []))
        self.blocked_log = copy.deepcopy(state.get("blocked_log", []))
        self.world_flags = set(state.get("world_flags", []))
        self.world_values = copy.deepcopy(state.get("world_values", {}))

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
