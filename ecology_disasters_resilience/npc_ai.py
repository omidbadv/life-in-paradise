"""Section F: NPC Crisis AI with deduplication guard and is_blind=False default."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

from .crisis_management import PublicAlert


@dataclass
class CrisisNPC:
    """In-world character participating in fictional crisis response."""

    npc_id: str
    name: str
    role: str  # citizen, public_worker, medic, engineer
    home_district: str
    current_district: str
    is_blind: bool = False  # Sighted by default per project specification
    schedule_mode: str = "normal"  # normal, alert_ready, relief_center, dispatched, relocated
    relief_center_active: bool = False
    aid_points_contributed: int = 0
    crisis_memory: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "role": self.role,
            "home_district": self.home_district,
            "current_district": self.current_district,
            "is_blind": self.is_blind,
            "schedule_mode": self.schedule_mode,
            "relief_center_active": self.relief_center_active,
            "aid_points_contributed": self.aid_points_contributed,
            "crisis_memory": list(self.crisis_memory),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CrisisNPC":
        return cls(
            npc_id=str(data["npc_id"]),
            name=str(data["name"]),
            role=str(data["role"]),
            home_district=str(data["home_district"]),
            current_district=str(data["current_district"]),
            is_blind=bool(data.get("is_blind", False)),
            schedule_mode=str(data.get("schedule_mode", "normal")),
            relief_center_active=bool(data.get("relief_center_active", False)),
            aid_points_contributed=int(data.get("aid_points_contributed", 0)),
            crisis_memory=list(data.get("crisis_memory", [])),
        )


class NPCCrisisAI:
    """Coordinates NPC alert readiness, aid, relocation, dispatch, and learning."""

    def __init__(self, npcs: List[CrisisNPC] | None = None) -> None:
        self.npcs: List[CrisisNPC] = npcs if npcs is not None else [
            CrisisNPC("npc_1", "Nadia Karim", "citizen", "dist_harbor", "dist_harbor", is_blind=False),
            CrisisNPC("npc_2", "Reza Mohammadi", "public_worker", "dist_central", "dist_central", is_blind=False),
            CrisisNPC("npc_3", "Sara Alavi", "medic", "dist_central", "dist_central", is_blind=False),
            CrisisNPC("npc_4", "Tom Parker", "engineer", "dist_north", "dist_north", is_blind=False),
            CrisisNPC("npc_5", "Lina Haddad", "citizen", "dist_north", "dist_north", is_blind=False),
            CrisisNPC("npc_6", "Omid Razi", "public_worker", "dist_harbor", "dist_harbor", is_blind=False),
        ]
        # Deduplication guard prevents repetitive/illogical reactions per (event_id, npc_id, reaction_type)
        self._reaction_guard: Set[Tuple[str, str, str]] = set()
        self.organizational_learning_score: float = 50.0
        self.community_cooperation_events: int = 0
        self.reaction_log: List[Dict[str, Any]] = []

    def process_alert(
        self,
        alert: PublicAlert,
        safe_district_id: str = "dist_central",
    ) -> List[Dict[str, Any]]:
        actions: List[Dict[str, Any]] = []
        for npc in self.npcs:
            if npc.role in ("public_worker", "medic", "engineer"):
                reaction_type = "worker_dispatch"
            elif npc.home_district in alert.affected_zones:
                reaction_type = "relocate_to_relief"
            else:
                reaction_type = "community_aid"

            guard_key = (alert.event_id, npc.npc_id, reaction_type)
            if guard_key in self._reaction_guard:
                continue  # Prevent duplicate reaction

            self._reaction_guard.add(guard_key)

            if reaction_type == "worker_dispatch":
                npc.schedule_mode = "dispatched"
                npc.current_district = alert.affected_zones[0] if alert.affected_zones else safe_district_id
                npc.aid_points_contributed += 5
            elif reaction_type == "relocate_to_relief":
                npc.schedule_mode = "relocated"
                npc.current_district = safe_district_id
                npc.relief_center_active = True
            else:
                npc.schedule_mode = "alert_ready"
                npc.aid_points_contributed += 3
                self.community_cooperation_events += 1

            memory_entry = f"Responded to {alert.event_id} with {reaction_type}"
            npc.crisis_memory.append(memory_entry)

            record = {
                "event_id": alert.event_id,
                "npc_id": npc.npc_id,
                "role": npc.role,
                "reaction_type": reaction_type,
                "current_district": npc.current_district,
                "is_blind": npc.is_blind,
            }
            actions.append(record)
            self.reaction_log.append(record)

        if actions:
            self.organizational_learning_score = min(100.0, self.organizational_learning_score + 2.5)
        return actions

    def return_to_normal(self) -> None:
        for npc in self.npcs:
            npc.schedule_mode = "normal"
            npc.current_district = npc.home_district
            npc.relief_center_active = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npcs": [n.to_dict() for n in self.npcs],
            "reaction_guard": [list(k) for k in sorted(self._reaction_guard)],
            "organizational_learning_score": round(self.organizational_learning_score, 2),
            "community_cooperation_events": self.community_cooperation_events,
            "reaction_log": list(self.reaction_log),
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        if "npcs" in data:
            self.npcs = [CrisisNPC.from_dict(x) for x in data["npcs"]]
        self._reaction_guard = {tuple(x) for x in data.get("reaction_guard", [])}  # type: ignore[misc]
        self.organizational_learning_score = float(data.get("organizational_learning_score", 50.0))
        self.community_cooperation_events = int(data.get("community_cooperation_events", 0))
        self.reaction_log = list(data.get("reaction_log", []))
