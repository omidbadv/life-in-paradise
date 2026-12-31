"""Section 38: Advanced Utility AI, Behavior Trees & Anti-Contradiction Guard.

Combines:
- Needs priority scoring
- Personality traits (extraversion, conscientiousness, risk, ambition, trust)
- Economic, urban, and relationship context
- Short- and long-term goal alignment
- Memory-influenced decision logs
- Behavior trees for multi-step tasks
- Plan failure + fallback recovery
- Anti-contradiction guard (prevents absurd or mutually exclusive actions)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from .models import GoalHorizon, MemoryEntry, NPCState, WorldContext, clamp


class BehaviorStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    RUNNING = "running"


class BehaviorNode:
    """Base node for lightweight behavior trees."""

    def __init__(self, name: str) -> None:
        self.name = name

    def tick(self, blackboard: Dict[str, Any]) -> BehaviorStatus:
        raise NotImplementedError


class ActionLeafNode(BehaviorNode):
    """Executes a callable step returning a BehaviorStatus."""

    def __init__(self, name: str, fn: Callable[[Dict[str, Any]], BehaviorStatus]) -> None:
        super().__init__(name)
        self._fn = fn

    def tick(self, blackboard: Dict[str, Any]) -> BehaviorStatus:
        status = self._fn(blackboard)
        blackboard.setdefault("bt_trace", []).append((self.name, status.value))
        return status


class SequenceNode(BehaviorNode):
    """Runs children in order until one fails or is running."""

    def __init__(self, name: str, children: Sequence[BehaviorNode]) -> None:
        super().__init__(name)
        self.children = list(children)

    def tick(self, blackboard: Dict[str, Any]) -> BehaviorStatus:
        for child in self.children:
            status = child.tick(blackboard)
            if status != BehaviorStatus.SUCCESS:
                blackboard.setdefault("bt_trace", []).append((self.name, status.value))
                return status
        blackboard.setdefault("bt_trace", []).append((self.name, BehaviorStatus.SUCCESS.value))
        return BehaviorStatus.SUCCESS


class SelectorNode(BehaviorNode):
    """Runs children in order until one succeeds or is running."""

    def __init__(self, name: str, children: Sequence[BehaviorNode]) -> None:
        super().__init__(name)
        self.children = list(children)

    def tick(self, blackboard: Dict[str, Any]) -> BehaviorStatus:
        for child in self.children:
            status = child.tick(blackboard)
            if status != BehaviorStatus.FAILURE:
                blackboard.setdefault("bt_trace", []).append((self.name, status.value))
                return status
        blackboard.setdefault("bt_trace", []).append((self.name, BehaviorStatus.FAILURE.value))
        return BehaviorStatus.FAILURE


class FallbackNode(SelectorNode):
    """Explicit primary -> recovery fallback node that logs recovery metadata."""

    def __init__(self, name: str, primary: BehaviorNode, fallback: BehaviorNode) -> None:
        super().__init__(name, [primary, fallback])
        self.primary = primary
        self.fallback = fallback

    def tick(self, blackboard: Dict[str, Any]) -> BehaviorStatus:
        status = self.primary.tick(blackboard)
        if status != BehaviorStatus.FAILURE:
            return status
        blackboard["fallback_used"] = {
            "node": self.name,
            "primary": self.primary.name,
            "fallback": self.fallback.name,
        }
        return self.fallback.tick(blackboard)


class BehaviorTree:
    """Wrapper executing a root BehaviorNode against a blackboard dict."""

    def __init__(self, name: str, root: BehaviorNode) -> None:
        self.name = name
        self.root = root

    def run(self, blackboard: Optional[Dict[str, Any]] = None) -> Tuple[BehaviorStatus, Dict[str, Any]]:
        bb: Dict[str, Any] = blackboard if blackboard is not None else {}
        bb.setdefault("bt_trace", [])
        status = self.root.tick(bb)
        return status, bb


@dataclass
class ActionCandidate:
    """Describes an action scored by the Utility AI."""

    name: str
    need_weights: Dict[str, float] = field(default_factory=dict)
    trait_weights: Dict[str, float] = field(default_factory=dict)
    economy_weight: float = 0.0
    job_demand_weight: float = 0.0
    safety_sensitivity: float = 0.0  # >0 prefers safer context; <0 seeks shelter on low safety
    weather_sensitivity: float = 0.0  # >0 boosted by storm/hazard
    relationship_weight: float = 0.0
    base_score: float = 0.1
    fallback_action: str = "rest"
    conflicts_with: Tuple[str, ...] = ()
    requires_funds: float = 0.0
    forbidden_if_critical: Tuple[str, ...] = ()


def default_action_catalog() -> Dict[str, ActionCandidate]:
    """Curated set of grounded life-simulation actions."""
    actions = [
        ActionCandidate(
            name="eat",
            need_weights={"hunger": 1.35},
            trait_weights={"conscientiousness": 0.1},
            base_score=0.12,
            fallback_action="rest",
            conflicts_with=("sleep", "sprinting"),
        ),
        ActionCandidate(
            name="sleep",
            need_weights={"energy": 1.45},
            trait_weights={"conscientiousness": 0.08},
            base_score=0.1,
            fallback_action="rest",
            conflicts_with=("eat", "work", "socialize", "trade", "invest", "explore"),
        ),
        ActionCandidate(
            name="work",
            need_weights={"wealth": 0.95},
            trait_weights={"conscientiousness": 0.35, "ambition": 0.3},
            economy_weight=0.2,
            job_demand_weight=0.35,
            safety_sensitivity=0.1,
            base_score=0.18,
            fallback_action="study",
            conflicts_with=("sleep",),
            forbidden_if_critical=("energy", "hunger"),
        ),
        ActionCandidate(
            name="socialize",
            need_weights={"social": 1.1},
            trait_weights={"extraversion": 0.45, "trust": 0.2},
            relationship_weight=0.35,
            safety_sensitivity=0.12,
            base_score=0.14,
            fallback_action="rest",
            conflicts_with=("sleep",),
            forbidden_if_critical=("hunger", "energy"),
        ),
        ActionCandidate(
            name="rest",
            need_weights={"energy": 0.65, "health": 0.4},
            base_score=0.12,
            fallback_action="idle",
            conflicts_with=("work", "explore"),
        ),
        ActionCandidate(
            name="trade",
            need_weights={"wealth": 0.85},
            trait_weights={"extraversion": 0.2, "risk": 0.25, "trust": 0.15, "ambition": 0.25},
            economy_weight=0.35,
            relationship_weight=0.2,
            base_score=0.1,
            fallback_action="work",
            conflicts_with=("sleep",),
            requires_funds=10.0,
            forbidden_if_critical=("hunger", "energy"),
        ),
        ActionCandidate(
            name="invest",
            need_weights={"wealth": 0.75},
            trait_weights={"risk": 0.45, "ambition": 0.4, "conscientiousness": 0.15},
            economy_weight=0.45,
            base_score=0.06,
            fallback_action="work",
            conflicts_with=("sleep",),
            requires_funds=50.0,
            forbidden_if_critical=("hunger", "energy", "safety"),
        ),
        ActionCandidate(
            name="seek_shelter",
            need_weights={"safety": 1.5, "health": 0.5},
            safety_sensitivity=-0.8,
            weather_sensitivity=0.95,
            base_score=0.08,
            fallback_action="rest",
            conflicts_with=("explore", "trade"),
        ),
        ActionCandidate(
            name="explore",
            need_weights={"knowledge": 0.65, "social": 0.2},
            trait_weights={"risk": 0.35, "extraversion": 0.2},
            safety_sensitivity=0.25,
            base_score=0.09,
            fallback_action="study",
            conflicts_with=("sleep", "seek_shelter"),
            forbidden_if_critical=("hunger", "energy", "safety", "health"),
        ),
        ActionCandidate(
            name="study",
            need_weights={"knowledge": 0.9},
            trait_weights={"conscientiousness": 0.35, "ambition": 0.25},
            base_score=0.1,
            fallback_action="rest",
            conflicts_with=("sleep",),
            forbidden_if_critical=("hunger", "energy"),
        ),
        ActionCandidate(
            name="negotiate",
            need_weights={"wealth": 0.55, "social": 0.45},
            trait_weights={"extraversion": 0.25, "trust": 0.25, "ambition": 0.25},
            relationship_weight=0.4,
            economy_weight=0.2,
            base_score=0.08,
            fallback_action="socialize",
            conflicts_with=("sleep",),
            forbidden_if_critical=("hunger", "energy"),
        ),
        ActionCandidate(
            name="heal",
            need_weights={"health": 1.6},
            base_score=0.05,
            fallback_action="rest",
            conflicts_with=("work", "explore"),
        ),
    ]
    return {a.name: a for a in actions}


class AntiContradictionGuard:
    """Blocks absurd or mutually exclusive actions for an NPC state."""

    CRITICAL_THRESHOLD = 0.18

    def check(self, npc: NPCState, candidate: ActionCandidate, world: WorldContext) -> Tuple[bool, str]:
        # Cannot execute action while conflicting active tag is locked
        for conflict in candidate.conflicts_with:
            if conflict in npc.active_tags:
                return False, f"conflicts_with:{conflict}"

        # Prevent absurd high-effort / risky actions during critical survival deficits
        for need_name in candidate.forbidden_if_critical:
            level = float(getattr(npc.needs, need_name, 1.0))
            if level < self.CRITICAL_THRESHOLD:
                return False, f"critical_need:{need_name}"

        # Prevent investing/trading without sufficient funds
        if candidate.requires_funds > 0.0 and npc.funds < candidate.requires_funds:
            return False, f"insufficient_funds:{candidate.requires_funds:.0f}"

        # Prevent exploring outdoors during severe weather hazards
        if candidate.name == "explore" and world.weather_hazard >= 0.75:
            return False, "severe_weather_hazard"

        # Prevent eating/sleeping redundancy when completely satiated and rested
        if candidate.name == "eat" and npc.needs.hunger >= 0.98:
            return False, "not_hungry"
        if candidate.name == "sleep" and npc.needs.energy >= 0.98:
            return False, "not_tired"

        return True, "ok"


@dataclass
class UtilityScoreBreakdown:
    action: str
    total: float
    base: float
    needs: float
    traits: float
    context: float
    relationships: float
    goals: float
    memory: float
    blocked: bool = False
    block_reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action,
            "total": round(self.total, 4),
            "base": round(self.base, 4),
            "needs": round(self.needs, 4),
            "traits": round(self.traits, 4),
            "context": round(self.context, 4),
            "relationships": round(self.relationships, 4),
            "goals": round(self.goals, 4),
            "memory": round(self.memory, 4),
            "blocked": self.blocked,
            "block_reason": self.block_reason,
        }


@dataclass
class DecisionLogEntry:
    tick: int
    npc_id: str
    chosen_action: str
    score: float
    reason: str
    fallback_from: Optional[str] = None
    blocked_actions: List[str] = field(default_factory=list)
    memory_influence: float = 0.0
    bt_status: str = "success"
    bt_trace: List[Tuple[str, str]] = field(default_factory=list)
    breakdown: Optional[UtilityScoreBreakdown] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "npc_id": self.npc_id,
            "chosen_action": self.chosen_action,
            "score": round(self.score, 4),
            "reason": self.reason,
            "fallback_from": self.fallback_from,
            "blocked_actions": list(self.blocked_actions),
            "memory_influence": round(self.memory_influence, 4),
            "bt_status": self.bt_status,
            "bt_trace": [[n, s] for n, s in self.bt_trace],
            "breakdown": self.breakdown.to_dict() if self.breakdown else None,
        }


class UtilityAIEngine:
    """Scores candidate actions, guards contradictions, and executes multi-step BTs."""

    def __init__(
        self,
        catalog: Optional[Mapping[str, ActionCandidate]] = None,
        guard: Optional[AntiContradictionGuard] = None,
        max_decision_log: int = 200,
    ) -> None:
        self.catalog: Dict[str, ActionCandidate] = (
            dict(catalog) if catalog is not None else default_action_catalog()
        )
        self.guard = guard if guard is not None else AntiContradictionGuard()
        self.max_decision_log = max_decision_log
        self.decision_log: List[DecisionLogEntry] = []

    def _memory_modifier(self, npc: NPCState, action_name: str, current_tick: int) -> float:
        """Compute recency-weighted memory modifier for an action in [-0.4, 0.4]."""
        total = 0.0
        for mem in npc.memories[-25:]:
            if mem.action != action_name:
                continue
            age = max(0, current_tick - mem.tick)
            decay = 1.0 / (1.0 + 0.05 * age)
            total += mem.valence * 0.25 * decay
            if mem.outcome == "failure":
                total -= 0.12 * decay
            elif mem.outcome == "success":
                total += 0.08 * decay
        return clamp(total, -0.4, 0.4)

    def _relationship_modifier(self, npc: NPCState, candidate: ActionCandidate) -> float:
        if candidate.relationship_weight == 0.0 or not npc.relationships:
            return 0.0
        avg_aff = sum(r.affinity for r in npc.relationships.values()) / len(npc.relationships)
        avg_trust = sum(r.trust for r in npc.relationships.values()) / len(npc.relationships)
        social_signal = 0.5 * ((avg_aff + 1.0) * 0.5) + 0.5 * avg_trust
        return candidate.relationship_weight * social_signal

    def _goal_modifier(self, npc: NPCState, action_name: str) -> float:
        boost = 0.0
        for goal in npc.goals:
            if not goal.active or goal.target_action != action_name:
                continue
            horizon_mult = 1.25 if goal.horizon == GoalHorizon.SHORT else 0.85
            remaining = 1.0 - goal.progress
            boost += goal.priority * horizon_mult * (0.2 + 0.35 * remaining)
        return clamp(boost, 0.0, 0.8)

    def score_action(self, npc: NPCState, candidate: ActionCandidate, world: WorldContext) -> UtilityScoreBreakdown:
        allowed, reason = self.guard.check(npc, candidate, world)
        if not allowed:
            return UtilityScoreBreakdown(
                action=candidate.name,
                total=-1.0,
                base=candidate.base_score,
                needs=0.0,
                traits=0.0,
                context=0.0,
                relationships=0.0,
                goals=0.0,
                memory=0.0,
                blocked=True,
                block_reason=reason,
            )

        need_score = sum(
            weight * npc.needs.urgency(need_name)
            for need_name, weight in candidate.need_weights.items()
        )
        trait_score = sum(
            weight * float(getattr(npc.traits, trait_name, 0.5))
            for trait_name, weight in candidate.trait_weights.items()
        )
        context_score = (
            candidate.economy_weight * world.economy_index
            + candidate.job_demand_weight * world.job_demand
            + candidate.weather_sensitivity * world.weather_hazard
        )
        if candidate.safety_sensitivity >= 0:
            context_score += candidate.safety_sensitivity * world.urban_safety
        else:
            context_score += abs(candidate.safety_sensitivity) * (1.0 - world.urban_safety)

        # Circadian rhythm adjustment
        if candidate.name == "sleep" and (world.hour_of_day >= 22 or world.hour_of_day <= 5):
            context_score += 0.35
        elif candidate.name == "work" and 8 <= world.hour_of_day <= 17:
            context_score += 0.15

        rel_score = self._relationship_modifier(npc, candidate)
        goal_score = self._goal_modifier(npc, candidate.name)
        mem_score = self._memory_modifier(npc, candidate.name, world.tick)

        total = (
            candidate.base_score
            + need_score
            + trait_score
            + context_score
            + rel_score
            + goal_score
            + mem_score
        )
        return UtilityScoreBreakdown(
            action=candidate.name,
            total=max(0.0, total),
            base=candidate.base_score,
            needs=need_score,
            traits=trait_score,
            context=context_score,
            relationships=rel_score,
            goals=goal_score,
            memory=mem_score,
        )

    def rank_actions(self, npc: NPCState, world: WorldContext) -> List[UtilityScoreBreakdown]:
        breakdowns = [
            self.score_action(npc, candidate, world)
            for candidate in self.catalog.values()
        ]
        # Deterministic tie-breaking by action name
        breakdowns.sort(key=lambda b: (b.blocked, -round(b.total, 6), b.action))
        return breakdowns

    def build_task_tree(self, action_name: str, fallback_action: str, simulated_failure: bool = False) -> BehaviorTree:
        """Build a multi-step behavior tree with explicit fallback recovery."""
        def prepare_step(bb: Dict[str, Any]) -> BehaviorStatus:
            bb["prepared"] = True
            return BehaviorStatus.SUCCESS

        def execute_primary(bb: Dict[str, Any]) -> BehaviorStatus:
            if simulated_failure:
                bb["failure_reason"] = f"execution_failed:{action_name}"
                return BehaviorStatus.FAILURE
            bb["executed_action"] = action_name
            return BehaviorStatus.SUCCESS

        def execute_fallback(bb: Dict[str, Any]) -> BehaviorStatus:
            bb["executed_action"] = fallback_action
            return BehaviorStatus.SUCCESS

        primary_seq = SequenceNode(
            f"seq_{action_name}",
            [
                ActionLeafNode(f"prepare_{action_name}", prepare_step),
                ActionLeafNode(f"execute_{action_name}", execute_primary),
            ],
        )
        fallback_leaf = ActionLeafNode(f"fallback_{fallback_action}", execute_fallback)
        root = FallbackNode(f"plan_{action_name}", primary_seq, fallback_leaf)
        return BehaviorTree(f"bt_{action_name}", root)

    def decide(
        self,
        npc: NPCState,
        world: WorldContext,
        fail_actions: Optional[Sequence[str]] = None,
        record_memory: bool = False,
    ) -> DecisionLogEntry:
        """Pick the highest-utility valid action and execute its BT with fallback."""
        ranked = self.rank_actions(npc, world)
        blocked = [f"{b.action}:{b.block_reason}" for b in ranked if b.blocked]
        viable = [b for b in ranked if not b.blocked]

        if not viable:
            chosen_name = "idle"
            chosen_breakdown = UtilityScoreBreakdown(
                action="idle",
                total=0.0,
                base=0.0,
                needs=0.0,
                traits=0.0,
                context=0.0,
                relationships=0.0,
                goals=0.0,
                memory=0.0,
            )
            reason = "all_actions_blocked"
        else:
            chosen_breakdown = viable[0]
            chosen_name = chosen_breakdown.action
            reason = self._summarize_reason(chosen_breakdown)

        candidate = self.catalog.get(chosen_name)
        fallback_action = candidate.fallback_action if candidate else "rest"
        # Ensure fallback itself passes anti-contradiction guard
        fb_candidate = self.catalog.get(fallback_action)
        if fb_candidate is not None:
            ok_fb, _ = self.guard.check(npc, fb_candidate, world)
            if not ok_fb:
                fallback_action = "idle"

        should_fail = bool(fail_actions and chosen_name in fail_actions)
        bt = self.build_task_tree(chosen_name, fallback_action, simulated_failure=should_fail)
        status, bb = bt.run({"npc_id": npc.npc_id, "tick": world.tick})

        executed = str(bb.get("executed_action", chosen_name))
        fallback_from: Optional[str] = None
        if "fallback_used" in bb:
            fallback_from = chosen_name
            reason = f"fallback_from:{chosen_name}"

        npc.current_action = executed
        npc.last_decision_tick = world.tick

        if record_memory:
            npc.memories.append(
                MemoryEntry(
                    tick=world.tick,
                    action=chosen_name,
                    outcome="failure" if fallback_from else "success",
                    valence=-0.35 if fallback_from else 0.25,
                    note=reason,
                )
            )
            if len(npc.memories) > 50:
                npc.memories = npc.memories[-50:]

        entry = DecisionLogEntry(
            tick=world.tick,
            npc_id=npc.npc_id,
            chosen_action=executed,
            score=chosen_breakdown.total,
            reason=reason,
            fallback_from=fallback_from,
            blocked_actions=blocked,
            memory_influence=chosen_breakdown.memory,
            bt_status=status.value,
            bt_trace=list(bb.get("bt_trace", [])),
            breakdown=chosen_breakdown,
        )
        self.decision_log.append(entry)
        if len(self.decision_log) > self.max_decision_log:
            self.decision_log = self.decision_log[-self.max_decision_log:]
        return entry

    @staticmethod
    def _summarize_reason(b: UtilityScoreBreakdown) -> str:
        components = [
            ("needs", b.needs),
            ("traits", b.traits),
            ("context", b.context),
            ("relationships", b.relationships),
            ("goals", b.goals),
            ("memory", b.memory),
        ]
        top_name, top_val = max(components, key=lambda kv: kv[1])
        return f"{top_name}:{top_val:.2f}"
