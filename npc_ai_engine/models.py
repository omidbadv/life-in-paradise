"""Core data models, schema_version=1, and deterministic delta JSON save/load.

All NPCs are sighted by default (`is_blind: bool = False`, no auto-blindness).
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

SCHEMA_VERSION = 1


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if value < lo else hi if value > hi else value


@dataclass
class Vec2:
    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: "Vec2") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def to_dict(self) -> Dict[str, float]:
        return {"x": round(self.x, 4), "y": round(self.y, 4)}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Vec2":
        return cls(x=float(data.get("x", 0.0)), y=float(data.get("y", 0.0)))


@dataclass
class PersonalityTraits:
    """Five key personality dimensions normalized to [0.0, 1.0]."""

    extraversion: float = 0.5
    conscientiousness: float = 0.5
    risk: float = 0.5
    ambition: float = 0.5
    trust: float = 0.5

    def __post_init__(self) -> None:
        self.extraversion = clamp(self.extraversion)
        self.conscientiousness = clamp(self.conscientiousness)
        self.risk = clamp(self.risk)
        self.ambition = clamp(self.ambition)
        self.trust = clamp(self.trust)

    def to_dict(self) -> Dict[str, float]:
        return {
            "extraversion": round(self.extraversion, 4),
            "conscientiousness": round(self.conscientiousness, 4),
            "risk": round(self.risk, 4),
            "ambition": round(self.ambition, 4),
            "trust": round(self.trust, 4),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PersonalityTraits":
        return cls(
            extraversion=float(data.get("extraversion", 0.5)),
            conscientiousness=float(data.get("conscientiousness", 0.5)),
            risk=float(data.get("risk", 0.5)),
            ambition=float(data.get("ambition", 0.5)),
            trust=float(data.get("trust", 0.5)),
        )


@dataclass
class NeedsState:
    """Need satisfaction levels in [0.0, 1.0], where 0.0 is critical deficit."""

    hunger: float = 0.75
    energy: float = 0.75
    social: float = 0.7
    wealth: float = 0.5
    safety: float = 0.85
    health: float = 0.9
    knowledge: float = 0.5

    def __post_init__(self) -> None:
        for field_name in ("hunger", "energy", "social", "wealth", "safety", "health", "knowledge"):
            setattr(self, field_name, clamp(float(getattr(self, field_name))))

    def urgency(self, need_name: str) -> float:
        """Return deficit urgency in [0.0, 1.0] (1.0 = most urgent)."""
        return clamp(1.0 - float(getattr(self, need_name)))

    def to_dict(self) -> Dict[str, float]:
        return {
            "hunger": round(self.hunger, 4),
            "energy": round(self.energy, 4),
            "social": round(self.social, 4),
            "wealth": round(self.wealth, 4),
            "safety": round(self.safety, 4),
            "health": round(self.health, 4),
            "knowledge": round(self.knowledge, 4),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NeedsState":
        return cls(
            hunger=float(data.get("hunger", 0.75)),
            energy=float(data.get("energy", 0.75)),
            social=float(data.get("social", 0.7)),
            wealth=float(data.get("wealth", 0.5)),
            safety=float(data.get("safety", 0.85)),
            health=float(data.get("health", 0.9)),
            knowledge=float(data.get("knowledge", 0.5)),
        )


@dataclass
class Relationship:
    target_id: str
    affinity: float = 0.0  # [-1.0, 1.0]
    trust: float = 0.5  # [0.0, 1.0]
    role: str = "acquaintance"

    def __post_init__(self) -> None:
        self.affinity = clamp(self.affinity, -1.0, 1.0)
        self.trust = clamp(self.trust, 0.0, 1.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": self.target_id,
            "affinity": round(self.affinity, 4),
            "trust": round(self.trust, 4),
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Relationship":
        return cls(
            target_id=str(data["target_id"]),
            affinity=float(data.get("affinity", 0.0)),
            trust=float(data.get("trust", 0.5)),
            role=str(data.get("role", "acquaintance")),
        )


@dataclass
class MemoryEntry:
    tick: int
    action: str
    outcome: str  # "success", "failure", "positive", "negative", "conflict"
    valence: float  # [-1.0, 1.0]
    related_npc: Optional[str] = None
    note: str = ""

    def __post_init__(self) -> None:
        self.valence = clamp(self.valence, -1.0, 1.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": int(self.tick),
            "action": self.action,
            "outcome": self.outcome,
            "valence": round(self.valence, 4),
            "related_npc": self.related_npc,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MemoryEntry":
        return cls(
            tick=int(data.get("tick", 0)),
            action=str(data.get("action", "")),
            outcome=str(data.get("outcome", "neutral")),
            valence=float(data.get("valence", 0.0)),
            related_npc=data.get("related_npc"),
            note=str(data.get("note", "")),
        )


class GoalHorizon(str, Enum):
    SHORT = "short"
    LONG = "long"


@dataclass
class Goal:
    goal_id: str
    title: str
    horizon: GoalHorizon
    target_action: str
    priority: float = 0.5
    progress: float = 0.0
    active: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.horizon, str):
            self.horizon = GoalHorizon(self.horizon)
        self.priority = clamp(self.priority)
        self.progress = clamp(self.progress)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal_id": self.goal_id,
            "title": self.title,
            "horizon": self.horizon.value,
            "target_action": self.target_action,
            "priority": round(self.priority, 4),
            "progress": round(self.progress, 4),
            "active": bool(self.active),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Goal":
        return cls(
            goal_id=str(data["goal_id"]),
            title=str(data.get("title", "")),
            horizon=GoalHorizon(data.get("horizon", "short")),
            target_action=str(data.get("target_action", "work")),
            priority=float(data.get("priority", 0.5)),
            progress=float(data.get("progress", 0.0)),
            active=bool(data.get("active", True)),
        )


@dataclass
class WorldContext:
    """Economic, urban, and environmental signals fed into Utility AI."""

    tick: int = 0
    economy_index: float = 0.6  # 0.0 depression .. 1.0 boom
    job_demand: float = 0.6
    urban_safety: float = 0.8
    urban_crowding: float = 0.3
    market_opportunity: float = 0.5
    hour_of_day: int = 10  # 0..23
    weather_hazard: float = 0.0  # 0.0 clear .. 1.0 storm

    def __post_init__(self) -> None:
        self.economy_index = clamp(self.economy_index)
        self.job_demand = clamp(self.job_demand)
        self.urban_safety = clamp(self.urban_safety)
        self.urban_crowding = clamp(self.urban_crowding)
        self.market_opportunity = clamp(self.market_opportunity)
        self.weather_hazard = clamp(self.weather_hazard)
        self.hour_of_day = int(self.hour_of_day) % 24

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": int(self.tick),
            "economy_index": round(self.economy_index, 4),
            "job_demand": round(self.job_demand, 4),
            "urban_safety": round(self.urban_safety, 4),
            "urban_crowding": round(self.urban_crowding, 4),
            "market_opportunity": round(self.market_opportunity, 4),
            "hour_of_day": int(self.hour_of_day),
            "weather_hazard": round(self.weather_hazard, 4),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorldContext":
        return cls(
            tick=int(data.get("tick", 0)),
            economy_index=float(data.get("economy_index", 0.6)),
            job_demand=float(data.get("job_demand", 0.6)),
            urban_safety=float(data.get("urban_safety", 0.8)),
            urban_crowding=float(data.get("urban_crowding", 0.3)),
            market_opportunity=float(data.get("market_opportunity", 0.5)),
            hour_of_day=int(data.get("hour_of_day", 10)),
            weather_hazard=float(data.get("weather_hazard", 0.0)),
        )


@dataclass
class NPCState:
    """Single NPC state. Characters are sighted by default (`is_blind=False`)."""

    npc_id: str
    name: str
    position: Vec2 = field(default_factory=Vec2)
    needs: NeedsState = field(default_factory=NeedsState)
    traits: PersonalityTraits = field(default_factory=PersonalityTraits)
    relationships: Dict[str, Relationship] = field(default_factory=dict)
    goals: List[Goal] = field(default_factory=list)
    memories: List[MemoryEntry] = field(default_factory=list)
    skills: Dict[str, float] = field(default_factory=dict)
    cohort_id: str = "default"
    role: str = "citizen"
    current_action: str = "idle"
    active_tags: List[str] = field(default_factory=list)
    is_blind: bool = False  # Sighted by default — no auto-blindness.
    funds: float = 100.0
    last_decision_tick: int = -1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "position": self.position.to_dict(),
            "needs": self.needs.to_dict(),
            "traits": self.traits.to_dict(),
            "relationships": {k: v.to_dict() for k, v in sorted(self.relationships.items())},
            "goals": [g.to_dict() for g in self.goals],
            "memories": [m.to_dict() for m in self.memories],
            "skills": {k: round(float(v), 4) for k, v in sorted(self.skills.items())},
            "cohort_id": self.cohort_id,
            "role": self.role,
            "current_action": self.current_action,
            "active_tags": list(self.active_tags),
            "is_blind": bool(self.is_blind),
            "funds": round(float(self.funds), 2),
            "last_decision_tick": int(self.last_decision_tick),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NPCState":
        rels = {
            k: Relationship.from_dict(v)
            for k, v in dict(data.get("relationships", {})).items()
        }
        goals = [Goal.from_dict(g) for g in data.get("goals", [])]
        memories = [MemoryEntry.from_dict(m) for m in data.get("memories", [])]
        return cls(
            npc_id=str(data["npc_id"]),
            name=str(data.get("name", data["npc_id"])),
            position=Vec2.from_dict(data.get("position", {})),
            needs=NeedsState.from_dict(data.get("needs", {})),
            traits=PersonalityTraits.from_dict(data.get("traits", {})),
            relationships=rels,
            goals=goals,
            memories=memories,
            skills={str(k): float(v) for k, v in dict(data.get("skills", {})).items()},
            cohort_id=str(data.get("cohort_id", "default")),
            role=str(data.get("role", "citizen")),
            current_action=str(data.get("current_action", "idle")),
            active_tags=[str(x) for x in data.get("active_tags", [])],
            is_blind=bool(data.get("is_blind", False)),
            funds=float(data.get("funds", 100.0)),
            last_decision_tick=int(data.get("last_decision_tick", -1)),
        )


def _diff_dicts(base: Mapping[str, Any], current: Mapping[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Compute minimal recursive delta (updates, removed_keys)."""
    updates: Dict[str, Any] = {}
    removed: List[str] = []
    for k, v in current.items():
        if k not in base:
            updates[k] = copy.deepcopy(v)
        elif isinstance(v, Mapping) and isinstance(base[k], Mapping):
            sub_u, sub_r = _diff_dicts(base[k], v)
            if sub_u or sub_r:
                updates[k] = {"__delta__": True, "set": sub_u, "del": sub_r}
        elif v != base[k]:
            updates[k] = copy.deepcopy(v)
    for k in base:
        if k not in current:
            removed.append(k)
    return updates, removed


def _apply_diff_dicts(base: Mapping[str, Any], delta_set: Mapping[str, Any], delta_del: List[str]) -> Dict[str, Any]:
    out = copy.deepcopy(dict(base))
    for k in delta_del:
        out.pop(k, None)
    for k, v in delta_set.items():
        if isinstance(v, Mapping) and v.get("__delta__") is True and isinstance(out.get(k), Mapping):
            out[k] = _apply_diff_dicts(out[k], v.get("set", {}), v.get("del", []))
        else:
            out[k] = copy.deepcopy(v)
    return out


def compute_delta(base_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Produce a deterministic schema_version=1 delta JSON dict."""
    updates, removed = _diff_dicts(base_state, new_state)
    return {
        "schema_version": SCHEMA_VERSION,
        "format": "delta_v1",
        "set": updates,
        "del": sorted(removed),
    }


def apply_delta_json(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta JSON dict onto a base snapshot dictionary."""
    ver = int(delta.get("schema_version", -1))
    if ver != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {ver} (expected {SCHEMA_VERSION})")
    if delta.get("format") != "delta_v1":
        raise ValueError(f"Unsupported delta format: {delta.get('format')}")
    return _apply_diff_dicts(base_state, delta.get("set", {}), list(delta.get("del", [])))


def serialize_world_state(npcs: Mapping[str, NPCState], world: WorldContext, extra: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "format": "full_v1",
        "world": world.to_dict(),
        "npcs": {nid: npc.to_dict() for nid, npc in sorted(npcs.items())},
    }
    if extra:
        payload["extra"] = copy.deepcopy(dict(extra))
    return payload


def deserialize_world_state(data: Mapping[str, Any]) -> Tuple[Dict[str, NPCState], WorldContext, Dict[str, Any]]:
    ver = int(data.get("schema_version", -1))
    if ver != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version: {ver} (expected {SCHEMA_VERSION})")
    world = WorldContext.from_dict(data.get("world", {}))
    npcs = {
        nid: NPCState.from_dict(ndict)
        for nid, ndict in sorted(dict(data.get("npcs", {})).items())
    }
    extra = copy.deepcopy(dict(data.get("extra", {})))
    return npcs, world, extra


def save_state_json(
    path: str | Path,
    npcs: Mapping[str, NPCState],
    world: WorldContext,
    base_snapshot: Optional[Mapping[str, Any]] = None,
    extra: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Save full or delta JSON deterministically and return the full snapshot dict."""
    full_snapshot = serialize_world_state(npcs, world, extra=extra)
    payload = compute_delta(base_snapshot, full_snapshot) if base_snapshot is not None else full_snapshot
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    return full_snapshot


def load_state_json(
    path: str | Path,
    base_snapshot: Optional[Mapping[str, Any]] = None,
) -> Tuple[Dict[str, NPCState], WorldContext, Dict[str, Any]]:
    """Load full or delta JSON snapshot with schema_version verification."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("format") == "delta_v1":
        if base_snapshot is None:
            raise ValueError("base_snapshot is required to load a delta_v1 save file")
        merged = apply_delta_json(base_snapshot, raw)
        return deserialize_world_state(merged)
    return deserialize_world_state(raw)


class DeltaSaveManager:
    """Tracks baseline snapshot for incremental delta JSON saves."""

    def __init__(self) -> None:
        self._base_snapshot: Optional[Dict[str, Any]] = None

    @property
    def base_snapshot(self) -> Optional[Dict[str, Any]]:
        return copy.deepcopy(self._base_snapshot)

    def capture_base(self, npcs: Mapping[str, NPCState], world: WorldContext, extra: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        self._base_snapshot = serialize_world_state(npcs, world, extra=extra)
        return copy.deepcopy(self._base_snapshot)

    def export_delta(self, npcs: Mapping[str, NPCState], world: WorldContext, extra: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        current = serialize_world_state(npcs, world, extra=extra)
        if self._base_snapshot is None:
            self._base_snapshot = copy.deepcopy(current)
            return current
        return compute_delta(self._base_snapshot, current)

    def import_payload(self, payload: Mapping[str, Any]) -> Tuple[Dict[str, NPCState], WorldContext, Dict[str, Any]]:
        if payload.get("format") == "delta_v1":
            if self._base_snapshot is None:
                raise ValueError("No baseline snapshot captured for delta import")
            merged = apply_delta_json(self._base_snapshot, payload)
            return deserialize_world_state(merged)
        npcs, world, extra = deserialize_world_state(payload)
        self._base_snapshot = serialize_world_state(npcs, world, extra=extra)
        return npcs, world, extra
