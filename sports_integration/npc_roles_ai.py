"""Section G: Role-Based NPC AI Scheduler with memory, distant cohorts, and anti-contradiction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal

NPCRole = Literal[
    "student",
    "university_student",
    "professor",
    "doctor",
    "healthcare_staff",
    "researcher",
    "athlete",
    "facility_manager",
]

ROLE_SCHEDULES: Dict[NPCRole, Dict[int, str]] = {
    "student": {8: "attend_school", 14: "school_sports_program", 17: "homework", 21: "rest"},
    "university_student": {9: "lecture", 13: "library_study", 17: "university_sports_program", 22: "rest"},
    "professor": {8: "office_hours", 10: "teach_lecture", 14: "research_review", 20: "rest"},
    "doctor": {7: "hospital_shift_start", 12: "patient_rounds", 16: "shift_handover", 22: "rest"},
    "healthcare_staff": {7: "clinic_prep", 11: "patient_support", 15: "inventory_check", 21: "rest"},
    "researcher": {9: "lab_experiment", 13: "data_analysis", 16: "paper_writing", 21: "rest"},
    "athlete": {6: "morning_conditioning", 10: "team_training", 16: "match_prep", 21: "recovery_sleep"},
    "facility_manager": {8: "facility_inspection", 11: "maintenance_dispatch", 15: "equipment_audit", 20: "rest"},
}

CONTRADICTORY_PAIRS = {
    frozenset({"rest", "team_training"}),
    frozenset({"hospital_shift_start", "attend_school"}),
    frozenset({"recovery_sleep", "match_prep"}),
}


@dataclass
class RoleNPC:
    npc_id: str
    name: str
    role: NPCRole
    is_blind: bool = False
    energy: int = 80
    stress: int = 20
    near_player: bool = True
    current_action: str = "idle"
    previous_action: str | None = None
    event_memory: List[str] = field(default_factory=list)
    last_group_interaction: str | None = None

    def remember(self, event: str) -> None:
        if event not in self.event_memory:
            self.event_memory.append(event)
        if len(self.event_memory) > 20:
            self.event_memory = self.event_memory[-20:]


@dataclass
class DistantCohortSummary:
    role: NPCRole
    headcount: int
    avg_energy: int = 75
    active_goal: str = "routine_work"
    ticks_processed: int = 0


class RoleBasedNPCScheduler:
    """Autonomous scheduler for all 8 institutional roles + lightweight distant-NPC cohorts."""

    def __init__(self) -> None:
        self.npcs: Dict[str, RoleNPC] = {}
        self.distant_cohorts: Dict[NPCRole, DistantCohortSummary] = {}

    def register_npc(self, npc: RoleNPC) -> None:
        self.npcs[npc.npc_id] = npc

    def register_distant_cohort(self, role: NPCRole, headcount: int) -> None:
        self.distant_cohorts[role] = DistantCohortSummary(role=role, headcount=headcount)

    def _select_action(self, npc: RoleNPC, hour: int) -> str:
        # Needs-based override
        if npc.energy < 25 or npc.stress > 85:
            return "rest"
        schedule = ROLE_SCHEDULES[npc.role]
        selected = "idle"
        for start_hour in sorted(schedule):
            if hour >= start_hour:
                selected = schedule[start_hour]
        # Anti-repetition: avoid repeating exact same active task back-to-back during work hours
        if selected == npc.current_action and selected != "rest":
            return f"{selected}_continued"
        # Anti-contradiction guard
        if frozenset({npc.current_action, selected}) in CONTRADICTORY_PAIRS and npc.energy < 50:
            return "recovery_break"
        return selected

    def tick_hour(self, hour: int) -> dict:
        updated_active = 0
        for npc in self.npcs.values():
            if not npc.near_player:
                continue
            action = self._select_action(npc, hour)
            npc.previous_action = npc.current_action
            npc.current_action = action
            if action in {"rest", "recovery_sleep", "recovery_break"}:
                npc.energy = min(100, npc.energy + 12)
                npc.stress = max(0, npc.stress - 8)
            else:
                npc.energy = max(0, npc.energy - 5)
                npc.stress = min(100, npc.stress + 3)
            npc.remember(f"h{hour:02d}:{action}")
            updated_active += 1

        # Lightweight distant-NPC cohort simulation (O(roles), not O(population))
        cohort_updates = 0
        for cohort in self.distant_cohorts.values():
            cohort.ticks_processed += 1
            cohort.active_goal = "rest" if hour >= 22 or hour < 6 else "role_routine"
            cohort.avg_energy = min(100, cohort.avg_energy + 4) if cohort.active_goal == "rest" else max(40, cohort.avg_energy - 2)
            cohort_updates += 1

        return {
            "hour": hour,
            "active_npcs_updated": updated_active,
            "distant_cohorts_updated": cohort_updates,
            "simulated_distant_population": sum(c.headcount for c in self.distant_cohorts.values()),
        }

    def record_group_interaction(self, npc_id_a: str, npc_id_b: str, topic: str) -> None:
        a = self.npcs[npc_id_a]
        b = self.npcs[npc_id_b]
        a.last_group_interaction = f"{b.name}:{topic}"
        b.last_group_interaction = f"{a.name}:{topic}"
        a.remember(f"met:{b.npc_id}:{topic}")
        b.remember(f"met:{a.npc_id}:{topic}")
