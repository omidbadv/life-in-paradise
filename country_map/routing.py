"""Nationwide multimodal Dijkstra routing engine for Paradise.

Supports road/private modes (car, motorcycle, bicycle, walk), transit modes
(metrobus, metro, rail, intercity_bus, ferry), air travel, and multimodal
transfers with screen-reader-ready Persian (``fa``) and English (``en``)
step-by-step turn-by-turn navigation cues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

from .models import CountryMap, LocalizedText, RoadClass, RouteSegment, TransportMode


_MODE_MAX_SPEED_KMH: Dict[TransportMode, float] = {
    TransportMode.CAR: 130.0,
    TransportMode.MOTORCYCLE: 120.0,
    TransportMode.BICYCLE: 22.0,
    TransportMode.WALK: 5.0,
    TransportMode.METROBUS: 48.0,
    TransportMode.METRO: 65.0,
    TransportMode.RAIL: 150.0,
    TransportMode.INTERCITY_BUS: 95.0,
    TransportMode.AIR: 700.0,
    TransportMode.FERRY: 48.0,
}

_MODE_COST_PER_KM: Dict[TransportMode, float] = {
    TransportMode.CAR: 0.22,
    TransportMode.MOTORCYCLE: 0.11,
    TransportMode.BICYCLE: 0.0,
    TransportMode.WALK: 0.0,
    TransportMode.METROBUS: 0.05,
    TransportMode.METRO: 0.06,
    TransportMode.RAIL: 0.14,
    TransportMode.INTERCITY_BUS: 0.09,
    TransportMode.AIR: 0.35,
    TransportMode.FERRY: 0.12,
}

_MODE_LABELS: Dict[TransportMode, Tuple[str, str]] = {
    TransportMode.CAR: ("خودرو", "car"),
    TransportMode.MOTORCYCLE: ("موتورسیکلت", "motorcycle"),
    TransportMode.BICYCLE: ("دوچرخه", "bicycle"),
    TransportMode.WALK: ("پیاده", "walk"),
    TransportMode.METROBUS: ("متروباس", "metrobus"),
    TransportMode.METRO: ("مترو", "metro"),
    TransportMode.RAIL: ("قطار", "rail"),
    TransportMode.INTERCITY_BUS: ("اتوبوس بین‌شهری", "intercity bus"),
    TransportMode.AIR: ("هواپیما", "air"),
    TransportMode.FERRY: ("شناور دریایی", "ferry"),
}

_TRANSFER_PENALTY_MINUTES: Dict[TransportMode, float] = {
    TransportMode.AIR: 45.0,
    TransportMode.RAIL: 10.0,
    TransportMode.FERRY: 15.0,
    TransportMode.INTERCITY_BUS: 8.0,
    TransportMode.METROBUS: 4.0,
    TransportMode.METRO: 4.0,
    TransportMode.CAR: 2.0,
    TransportMode.MOTORCYCLE: 2.0,
    TransportMode.BICYCLE: 1.0,
    TransportMode.WALK: 0.5,
}


@dataclass
class RouteStep:
    """Single leg/step inside a calculated :class:`RoutePlan`."""

    segment_id: str
    from_node: str
    to_node: str
    mode: TransportMode
    road_class: RoadClass
    line_code: Optional[str]
    distance_km: float
    estimated_minutes: float
    cost: float
    is_transfer: bool
    instruction: LocalizedText
    accessible_note: LocalizedText

    def to_dict(self) -> Dict[str, object]:
        return {
            "segment_id": self.segment_id,
            "from_node": self.from_node,
            "to_node": self.to_node,
            "mode": self.mode.value,
            "road_class": self.road_class.value,
            "line_code": self.line_code,
            "distance_km": round(self.distance_km, 2),
            "estimated_minutes": round(self.estimated_minutes, 1),
            "cost": round(self.cost, 2),
            "is_transfer": self.is_transfer,
            "instruction": self.instruction.to_dict(),
            "accessible_note": self.accessible_note.to_dict(),
        }


@dataclass
class RoutePlan:
    """Complete shortest-path route returned by :class:`CountryRouter`."""

    origin_node: str
    destination_node: str
    optimize: str
    total_distance_km: float
    estimated_minutes: float
    total_cost: float
    transfers: int
    modes_used: List[TransportMode] = field(default_factory=list)
    steps: List[RouteStep] = field(default_factory=list)
    warnings: List[LocalizedText] = field(default_factory=list)

    def accessible_instructions(self, lang: str = "fa") -> List[str]:
        """Return screen-reader-ready step-by-step navigation instructions."""
        lines: List[str] = []
        if lang.lower().startswith("fa"):
            header = (
                f"مسیر محاسبه شد: مسافت کل {self.total_distance_km:.1f} کیلومتر، "
                f"زمان تقریبی {self.estimated_minutes:.0f} دقیقه، "
                f"تعداد تعویض وسیله {self.transfers}."
            )
        else:
            header = (
                f"Route calculated: total distance {self.total_distance_km:.1f} km, "
                f"estimated time {self.estimated_minutes:.0f} min, "
                f"transfers {self.transfers}."
            )
        lines.append(header)
        for idx, step in enumerate(self.steps, start=1):
            lines.append(f"{idx}. {step.instruction.get(lang)}")
        for warn in self.warnings:
            prefix = "هشدار" if lang.lower().startswith("fa") else "Warning"
            lines.append(f"{prefix}: {warn.get(lang)}")
        return lines

    def to_dict(self) -> Dict[str, object]:
        return {
            "origin_node": self.origin_node,
            "destination_node": self.destination_node,
            "optimize": self.optimize,
            "total_distance_km": round(self.total_distance_km, 2),
            "estimated_minutes": round(self.estimated_minutes, 1),
            "total_cost": round(self.total_cost, 2),
            "transfers": self.transfers,
            "modes_used": [m.value for m in self.modes_used],
            "steps": [s.to_dict() for s in self.steps],
            "warnings": [w.to_dict() for w in self.warnings],
        }


class CountryRouter:
    """Graph-based multimodal shortest-path router over a :class:`CountryMap`."""

    def __init__(self, country_map: CountryMap) -> None:
        self.country_map = country_map
        self._adjacency: Dict[str, List[Tuple[str, RouteSegment]]] = {}
        self.rebuild_graph()

    def rebuild_graph(self) -> None:
        """Rebuild directed adjacency list from ``country_map.route_segments``."""
        adj: Dict[str, List[Tuple[str, RouteSegment]]] = {}
        for seg in self.country_map.route_segments:
            adj.setdefault(seg.from_node, []).append((seg.to_node, seg))
            if seg.bidirectional:
                adj.setdefault(seg.to_node, []).append((seg.from_node, seg))
        self._adjacency = adj

    def find_route(
        self,
        origin_node: str,
        destination_node: str,
        modes: Optional[Iterable[TransportMode]] = None,
        optimize: str = "time",
        speed_multiplier_fn: Optional[Callable[[RouteSegment, TransportMode], float]] = None,
        closed_segments: Optional[Set[str]] = None,
        allow_walk_connectors: bool = True,
    ) -> Optional[RoutePlan]:
        """Compute optimal route using Dijkstra over ``(node_id, last_mode)`` state space.

        Args:
            origin_node: Starting node ID (settlement, district, neighborhood, or facility).
            destination_node: Target node ID.
            modes: Allowed modes. ``None`` enables full multimodal routing.
            optimize: One of ``"time"`` (default), ``"distance"``, or ``"cost"``.
            speed_multiplier_fn: Optional callback returning effective speed factor (>0).
            closed_segments: Optional set of segment IDs currently closed.
            allow_walk_connectors: Allow walking on local connectors to reach transit hubs.

        Returns:
            :class:`RoutePlan` if reachable, otherwise ``None``.
        """
        if not self.country_map.has_node(origin_node) or not self.country_map.has_node(destination_node):
            return None
        if optimize not in ("time", "distance", "cost"):
            raise ValueError(f"Unsupported optimize criterion: {optimize}")

        if origin_node == destination_node:
            info = self.country_map.get_node(origin_node)
            return RoutePlan(
                origin_node=origin_node,
                destination_node=destination_node,
                optimize=optimize,
                total_distance_km=0.0,
                estimated_minutes=0.0,
                total_cost=0.0,
                transfers=0,
                modes_used=[],
                steps=[],
                warnings=[
                    LocalizedText(
                        fa=f"شما هم‌اکنون در {info.name.fa} هستید.",
                        en=f"You are already at {info.name.en}.",
                    )
                ],
            )

        allowed: Set[TransportMode] = set(modes) if modes is not None else set(TransportMode)
        if allow_walk_connectors and TransportMode.WALK not in allowed and modes is not None:
            # Allow short local walk access when user picks transit/air/rail/ferry only
            if allowed.intersection(
                {
                    TransportMode.METROBUS,
                    TransportMode.METRO,
                    TransportMode.RAIL,
                    TransportMode.INTERCITY_BUS,
                    TransportMode.AIR,
                    TransportMode.FERRY,
                }
            ):
                allowed.add(TransportMode.WALK)

        closed = closed_segments or set()

        # Priority queue items: (objective_cost, tie_breaker, current_node, last_mode_value)
        pq: List[Tuple[float, int, str, str]] = [(0.0, 0, origin_node, "")]
        best_cost: Dict[Tuple[str, str], float] = {(origin_node, ""): 0.0}
        prev_state: Dict[Tuple[str, str], Tuple[Tuple[str, str], RouteSegment, TransportMode, float, float, float, bool]] = {}
        counter = 0

        goal_state: Optional[Tuple[str, str]] = None

        while pq:
            cur_obj, _, cur_node, last_mode_val = heapq.heappop(pq)
            state = (cur_node, last_mode_val)
            if cur_obj > best_cost.get(state, float("inf")):
                continue
            if cur_node == destination_node:
                goal_state = state
                break

            for next_node, seg in self._adjacency.get(cur_node, []):
                if seg.segment_id in closed:
                    continue
                for mode in seg.allowed_modes:
                    if mode not in allowed:
                        continue

                    base_speed = min(seg.speed_limit_kmh, _MODE_MAX_SPEED_KMH[mode])
                    mult = speed_multiplier_fn(seg, mode) if speed_multiplier_fn else 1.0
                    if mult <= 0:
                        continue
                    eff_speed = max(2.0, base_speed * mult)
                    seg_minutes = (seg.distance_km / eff_speed) * 60.0

                    is_transfer = bool(last_mode_val) and (last_mode_val != mode.value)
                    transfer_min = _TRANSFER_PENALTY_MINUTES[mode] if is_transfer else 0.0
                    total_step_min = seg_minutes + transfer_min

                    seg_cost = seg.distance_km * _MODE_COST_PER_KM[mode]
                    if mode in (
                        TransportMode.CAR,
                        TransportMode.MOTORCYCLE,
                        TransportMode.RAIL,
                        TransportMode.AIR,
                        TransportMode.FERRY,
                    ):
                        seg_cost += seg.toll

                    if optimize == "time":
                        delta = total_step_min
                    elif optimize == "distance":
                        delta = seg.distance_km + (0.05 if is_transfer else 0.0)
                    else:  # cost
                        delta = seg_cost + (0.01 * total_step_min)

                    next_state = (next_node, mode.value)
                    cand_obj = cur_obj + delta
                    if cand_obj < best_cost.get(next_state, float("inf")):
                        best_cost[next_state] = cand_obj
                        prev_state[next_state] = (
                            state,
                            seg,
                            mode,
                            seg.distance_km,
                            total_step_min,
                            seg_cost,
                            is_transfer,
                        )
                        counter += 1
                        heapq.heappush(pq, (cand_obj, counter, next_node, mode.value))

        if goal_state is None:
            return None

        # Reconstruct path
        raw_steps: List[Tuple[str, str, RouteSegment, TransportMode, float, float, float, bool]] = []
        cursor = goal_state
        while cursor in prev_state:
            parent, seg, mode, dist_km, step_min, step_cost, is_transfer = prev_state[cursor]
            raw_steps.append((parent[0], cursor[0], seg, mode, dist_km, step_min, step_cost, is_transfer))
            cursor = parent
        raw_steps.reverse()

        steps: List[RouteStep] = []
        total_dist = 0.0
        total_min = 0.0
        total_cost = 0.0
        transfers = 0
        modes_used: List[TransportMode] = []

        for u, v, seg, mode, dist_km, step_min, step_cost, is_transfer in raw_steps:
            u_info = self.country_map.get_node(u)
            v_info = self.country_map.get_node(v)
            m_fa, m_en = _MODE_LABELS[mode]
            line_fa = f" ({seg.line_code})" if seg.line_code else ""
            line_en = f" ({seg.line_code})" if seg.line_code else ""
            xfer_fa = "تعویض وسیله به " if is_transfer else "حرکت با "
            xfer_en = "Transfer to " if is_transfer else "Travel by "

            inst_fa = (
                f"{xfer_fa}{m_fa}{line_fa} از {u_info.name.fa} به {v_info.name.fa} "
                f"در مسیر {seg.name.fa} ({dist_km:.1f} کیلومتر، حدود {step_min:.0f} دقیقه)."
            )
            inst_en = (
                f"{xfer_en}{m_en}{line_en} from {u_info.name.en} to {v_info.name.en} "
                f"via {seg.name.en} ({dist_km:.1f} km, about {step_min:.0f} min)."
            )
            steps.append(
                RouteStep(
                    segment_id=seg.segment_id,
                    from_node=u,
                    to_node=v,
                    mode=mode,
                    road_class=seg.road_class,
                    line_code=seg.line_code,
                    distance_km=dist_km,
                    estimated_minutes=step_min,
                    cost=step_cost,
                    is_transfer=is_transfer,
                    instruction=LocalizedText(fa=inst_fa, en=inst_en),
                    accessible_note=seg.accessibility_note,
                )
            )
            total_dist += dist_km
            total_min += step_min
            total_cost += step_cost
            if is_transfer:
                transfers += 1
            if mode not in modes_used:
                modes_used.append(mode)

        return RoutePlan(
            origin_node=origin_node,
            destination_node=destination_node,
            optimize=optimize,
            total_distance_km=round(total_dist, 2),
            estimated_minutes=round(total_min, 1),
            total_cost=round(total_cost, 2),
            transfers=transfers,
            modes_used=modes_used,
            steps=steps,
        )

    def reachable_nodes_from(self, origin_node: str) -> Set[str]:
        """Return all nodes reachable from ``origin_node`` using any mode."""
        if not self.country_map.has_node(origin_node):
            return set()
        visited: Set[str] = {origin_node}
        stack: List[str] = [origin_node]
        while stack:
            cur = stack.pop()
            for nxt, _ in self._adjacency.get(cur, []):
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        return visited
