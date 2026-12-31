"""Section 39: Group Collaboration, Work Teams, Partnerships & Negotiation.

Supports:
- Multi-NPC cooperation and work teams
- Skill-aware task division
- Weighted group decision-making
- Commercial and social partnerships
- Conflict of interest detection
- Negotiation -> agreement / failed cooperation
- Goal-based group behavior with shared progress tracking
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .models import MemoryEntry, NPCState, WorldContext, clamp


class CooperationStatus(str, Enum):
    PROPOSED = "proposed"
    AGREED = "agreed"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ConflictOfInterest:
    npc_a: str
    npc_b: str
    reason: str
    severity: float  # [0.0, 1.0]

    def __post_init__(self) -> None:
        self.severity = clamp(self.severity)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_a": self.npc_a,
            "npc_b": self.npc_b,
            "reason": self.reason,
            "severity": round(self.severity, 4),
        }


@dataclass
class TaskAssignment:
    task_id: str
    description: str
    required_skill: str
    assigned_npc_id: str
    effort: float = 1.0
    completed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "description": self.description,
            "required_skill": self.required_skill,
            "assigned_npc_id": self.assigned_npc_id,
            "effort": round(self.effort, 3),
            "completed": self.completed,
        }


@dataclass
class GroupGoal:
    goal_id: str
    title: str
    target_effort: float = 10.0
    progress: float = 0.0
    completed: bool = False

    def advance(self, amount: float) -> None:
        self.progress = min(self.target_effort, self.progress + max(0.0, amount))
        if self.progress >= self.target_effort:
            self.completed = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal_id": self.goal_id,
            "title": self.title,
            "target_effort": round(self.target_effort, 3),
            "progress": round(self.progress, 3),
            "completed": self.completed,
        }


@dataclass
class GroupDecision:
    topic: str
    chosen_option: str
    vote_totals: Dict[str, float]
    consensus_ratio: float
    agreed: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "chosen_option": self.chosen_option,
            "vote_totals": {k: round(v, 4) for k, v in sorted(self.vote_totals.items())},
            "consensus_ratio": round(self.consensus_ratio, 4),
            "agreed": self.agreed,
        }


@dataclass
class NegotiationOutcome:
    team_id: str
    status: CooperationStatus
    agreement_score: float
    profit_split: Dict[str, float]
    conflicts: List[ConflictOfInterest] = field(default_factory=list)
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "status": self.status.value,
            "agreement_score": round(self.agreement_score, 4),
            "profit_split": {k: round(v, 4) for k, v in sorted(self.profit_split.items())},
            "conflicts": [c.to_dict() for c in self.conflicts],
            "reason": self.reason,
        }


@dataclass
class Partnership:
    partnership_id: str
    kind: str  # "commercial" or "social"
    members: Tuple[str, str]
    synergy: float
    status: CooperationStatus = CooperationStatus.ACTIVE
    shared_capital: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "partnership_id": self.partnership_id,
            "kind": self.kind,
            "members": list(self.members),
            "synergy": round(self.synergy, 4),
            "status": self.status.value,
            "shared_capital": round(self.shared_capital, 2),
        }


@dataclass
class WorkTeam:
    team_id: str
    name: str
    member_ids: List[str]
    goal: Optional[GroupGoal] = None
    tasks: List[TaskAssignment] = field(default_factory=list)
    status: CooperationStatus = CooperationStatus.PROPOSED
    profit_split: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "name": self.name,
            "member_ids": list(self.member_ids),
            "goal": self.goal.to_dict() if self.goal else None,
            "tasks": [t.to_dict() for t in self.tasks],
            "status": self.status.value,
            "profit_split": {k: round(v, 4) for k, v in sorted(self.profit_split.items())},
        }


class GroupManager:
    """Orchestrates teams, task division, partnerships, conflicts, and negotiations."""

    def __init__(self) -> None:
        self.teams: Dict[str, WorkTeam] = {}
        self.partnerships: Dict[str, Partnership] = {}
        self.decision_history: List[GroupDecision] = []

    def detect_conflicts(self, members: Sequence[NPCState]) -> List[ConflictOfInterest]:
        """Detect interpersonal hostility, distrust, or competing ambition conflicts."""
        conflicts: List[ConflictOfInterest] = []
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                a, b = members[i], members[j]
                rel_ab = a.relationships.get(b.npc_id)
                rel_ba = b.relationships.get(a.npc_id)

                if rel_ab and rel_ab.affinity < -0.25:
                    conflicts.append(
                        ConflictOfInterest(
                            npc_a=a.npc_id,
                            npc_b=b.npc_id,
                            reason="hostility",
                            severity=min(1.0, abs(rel_ab.affinity)),
                        )
                    )
                elif rel_ba and rel_ba.affinity < -0.25:
                    conflicts.append(
                        ConflictOfInterest(
                            npc_a=a.npc_id,
                            npc_b=b.npc_id,
                            reason="hostility",
                            severity=min(1.0, abs(rel_ba.affinity)),
                        )
                    )

                trust_ab = rel_ab.trust if rel_ab else a.traits.trust
                trust_ba = rel_ba.trust if rel_ba else b.traits.trust
                if min(trust_ab, trust_ba) < 0.25:
                    conflicts.append(
                        ConflictOfInterest(
                            npc_a=a.npc_id,
                            npc_b=b.npc_id,
                            reason="low_trust",
                            severity=clamp(1.0 - min(trust_ab, trust_ba)),
                        )
                    )

                if a.traits.ambition > 0.85 and b.traits.ambition > 0.85 and a.role == b.role:
                    conflicts.append(
                        ConflictOfInterest(
                            npc_a=a.npc_id,
                            npc_b=b.npc_id,
                            reason="competing_ambition",
                            severity=clamp((a.traits.ambition + b.traits.ambition) * 0.4),
                        )
                    )
        return conflicts

    def negotiate(
        self,
        team: WorkTeam,
        members: Sequence[NPCState],
        world: WorldContext,
        proposed_split: Optional[Mapping[str, float]] = None,
        agreement_threshold: float = 0.52,
    ) -> NegotiationOutcome:
        """Negotiate cooperation terms, recording memories on success or failure."""
        if len(members) < 2:
            outcome = NegotiationOutcome(
                team_id=team.team_id,
                status=CooperationStatus.FAILED,
                agreement_score=0.0,
                profit_split={},
                reason="insufficient_members",
            )
            team.status = CooperationStatus.FAILED
            return outcome

        conflicts = self.detect_conflicts(members)
        avg_trust = sum(m.traits.trust for m in members) / len(members)
        avg_extraversion = sum(m.traits.extraversion for m in members) / len(members)
        avg_conscientiousness = sum(m.traits.conscientiousness for m in members) / len(members)

        # Fairness penalty if proposed split deviates sharply from equal share
        equal_share = 1.0 / len(members)
        if proposed_split:
            total = sum(max(0.0, float(proposed_split.get(m.npc_id, 0.0))) for m in members)
            if total <= 0:
                split = {m.npc_id: equal_share for m in members}
            else:
                split = {m.npc_id: max(0.0, float(proposed_split.get(m.npc_id, 0.0))) / total for m in members}
        else:
            split = {m.npc_id: equal_share for m in members}

        max_skew = max(abs(share - equal_share) for share in split.values())
        fairness_penalty = clamp(max_skew * 0.9, 0.0, 0.5)
        conflict_penalty = clamp(sum(c.severity for c in conflicts) * 0.25, 0.0, 0.75)

        score = clamp(
            0.35 * avg_trust
            + 0.2 * avg_extraversion
            + 0.25 * avg_conscientiousness
            + 0.2 * world.economy_index
            - fairness_penalty
            - conflict_penalty
        )

        agreed = score >= agreement_threshold
        status = CooperationStatus.AGREED if agreed else CooperationStatus.FAILED
        team.status = status
        team.profit_split = split if agreed else {}
        reason = "consensus_reached" if agreed else (
            "severe_conflict" if conflict_penalty >= 0.35 else (
                "unfair_terms" if fairness_penalty >= 0.2 else "low_trust_or_alignment"
            )
        )

        for m in members:
            m.memories.append(
                MemoryEntry(
                    tick=world.tick,
                    action="negotiate",
                    outcome="success" if agreed else "failure",
                    valence=0.3 if agreed else -0.35,
                    note=f"team:{team.team_id}:{reason}",
                )
            )
            if len(m.memories) > 50:
                m.memories = m.memories[-50:]

        return NegotiationOutcome(
            team_id=team.team_id,
            status=status,
            agreement_score=score,
            profit_split=dict(split) if agreed else {},
            conflicts=conflicts,
            reason=reason,
        )

    def create_team(
        self,
        team_id: str,
        name: str,
        members: Sequence[NPCState],
        goal: Optional[GroupGoal] = None,
    ) -> WorkTeam:
        team = WorkTeam(
            team_id=team_id,
            name=name,
            member_ids=[m.npc_id for m in members],
            goal=goal,
        )
        self.teams[team_id] = team
        return team

    def divide_tasks(
        self,
        team: WorkTeam,
        members: Sequence[NPCState],
        task_specs: Sequence[Tuple[str, str, str, float]],
    ) -> List[TaskAssignment]:
        """Assign (task_id, description, required_skill, effort) by best skill minus load."""
        if not members:
            return []
        load: Dict[str, float] = {m.npc_id: 0.0 for m in members}
        assignments: List[TaskAssignment] = []
        for task_id, desc, req_skill, effort in task_specs:
            best = max(
                members,
                key=lambda m: (
                    m.skills.get(req_skill, 0.25) - 0.15 * load[m.npc_id],
                    m.traits.conscientiousness,
                    m.npc_id,
                ),
            )
            load[best.npc_id] += effort
            assignments.append(
                TaskAssignment(
                    task_id=task_id,
                    description=desc,
                    required_skill=req_skill,
                    assigned_npc_id=best.npc_id,
                    effort=effort,
                )
            )
        team.tasks = assignments
        return assignments

    def group_decide(
        self,
        topic: str,
        members: Sequence[NPCState],
        option_scores: Mapping[str, CallableScore | Mapping[str, float]],
        consensus_threshold: float = 0.5,
    ) -> GroupDecision:
        """Weighted voting across group members for collective decision-making."""
        totals: Dict[str, float] = {}
        total_weight = 0.0
        for member in members:
            weight = 0.6 + 0.4 * member.traits.conscientiousness + 0.25 * member.traits.ambition
            total_weight += weight
            prefs = option_scores.get(member.npc_id, {})
            if not prefs:
                continue
            for opt, val in prefs.items():
                totals[opt] = totals.get(opt, 0.0) + float(val) * weight

        if not totals:
            dec = GroupDecision(topic=topic, chosen_option="none", vote_totals={}, consensus_ratio=0.0, agreed=False)
            self.decision_history.append(dec)
            return dec

        chosen, top_score = max(totals.items(), key=lambda kv: (round(kv[1], 6), kv[0]))
        sum_all = sum(max(0.0, v) for v in totals.values())
        consensus = (max(0.0, top_score) / sum_all) if sum_all > 0 else 0.0
        agreed = consensus >= consensus_threshold
        dec = GroupDecision(
            topic=topic,
            chosen_option=chosen,
            vote_totals=totals,
            consensus_ratio=consensus,
            agreed=agreed,
        )
        self.decision_history.append(dec)
        return dec

    def form_partnership(
        self,
        partnership_id: str,
        kind: str,
        npc_a: NPCState,
        npc_b: NPCState,
        shared_capital: float = 0.0,
    ) -> Partnership:
        """Form a commercial or social partnership and compute synergy."""
        norm_kind = "commercial" if kind == "commercial" else "social"
        rel_ab = npc_a.relationships.get(npc_b.npc_id)
        rel_ba = npc_b.relationships.get(npc_a.npc_id)
        trust = 0.5 * (
            (rel_ab.trust if rel_ab else npc_a.traits.trust)
            + (rel_ba.trust if rel_ba else npc_b.traits.trust)
        )
        if norm_kind == "commercial":
            synergy = clamp(
                0.4 * trust
                + 0.3 * (0.5 * (npc_a.traits.conscientiousness + npc_b.traits.conscientiousness))
                + 0.3 * (0.5 * (npc_a.traits.ambition + npc_b.traits.ambition))
            )
        else:
            synergy = clamp(
                0.45 * trust
                + 0.55 * (0.5 * (npc_a.traits.extraversion + npc_b.traits.extraversion))
            )
        partnership = Partnership(
            partnership_id=partnership_id,
            kind=norm_kind,
            members=(npc_a.npc_id, npc_b.npc_id),
            synergy=synergy,
            status=CooperationStatus.ACTIVE if synergy >= 0.35 else CooperationStatus.FAILED,
            shared_capital=shared_capital,
        )
        self.partnerships[partnership_id] = partnership
        return partnership

    def step_team_goal(self, team: WorkTeam, members: Mapping[str, NPCState]) -> float:
        """Advance team's goal based on assigned tasks and member conscientiousness."""
        if team.status not in (CooperationStatus.AGREED, CooperationStatus.ACTIVE):
            return 0.0
        if team.goal is None or team.goal.completed:
            return 0.0
        team.status = CooperationStatus.ACTIVE
        gained = 0.0
        for task in team.tasks:
            if task.completed:
                continue
            member = members.get(task.assigned_npc_id)
            if member is None:
                continue
            skill = member.skills.get(task.required_skill, 0.3)
            delta = (0.6 + skill) * (0.7 + 0.6 * member.traits.conscientiousness)
            gained += delta
            if delta >= task.effort:
                task.completed = True
        team.goal.advance(gained)
        if team.goal.completed:
            team.status = CooperationStatus.COMPLETED
        return gained


# Type alias used in group_decide
CallableScore = Dict[str, float]
