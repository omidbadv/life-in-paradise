"""Section G: Project Management, Risks, Delays, Disputes, Change Orders, Pause/Resume & Penalties."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .core import dec_to_str, money, str_to_dec


@dataclass
class RiskEvent:
    event_id: str
    category: str  # material_shortage, labor_shortage, price_change, dispute, change_order, quality_check, pause, resume, penalty
    description: str
    delay_days: int = 0
    cost_impact: Decimal = Decimal("0.00")
    resolved: bool = False
    stage_code: str = ""

    def __post_init__(self) -> None:
        self.cost_impact = money(self.cost_impact)

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "category": self.category,
            "description": self.description,
            "delay_days": self.delay_days,
            "cost_impact": dec_to_str(self.cost_impact),
            "resolved": self.resolved,
            "stage_code": self.stage_code,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RiskEvent":
        return cls(
            event_id=data["event_id"],
            category=data["category"],
            description=data["description"],
            delay_days=int(data.get("delay_days", 0)),
            cost_impact=str_to_dec(data.get("cost_impact", "0.00")),
            resolved=bool(data.get("resolved", False)),
            stage_code=data.get("stage_code", ""),
        )


@dataclass
class QualityCheckRecord:
    check_id: str
    stage_code: str
    inspector_name: str
    score: Decimal  # 0.00 - 5.00
    passed: bool
    notes: str = ""

    def __post_init__(self) -> None:
        self.score = money(self.score)

    def to_dict(self) -> dict:
        return {
            "check_id": self.check_id,
            "stage_code": self.stage_code,
            "inspector_name": self.inspector_name,
            "score": dec_to_str(self.score),
            "passed": self.passed,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "QualityCheckRecord":
        return cls(
            check_id=data["check_id"],
            stage_code=data["stage_code"],
            inspector_name=data["inspector_name"],
            score=str_to_dec(data["score"]),
            passed=bool(data["passed"]),
            notes=data.get("notes", ""),
        )


@dataclass
class ProjectRiskLedger:
    """Tracks budget vs actuals, delays, disputes, change orders, pause/resume, quality, and penalties."""

    initial_budget: Decimal
    actual_cost: Decimal = Decimal("0.00")
    baseline_duration_days: int = 0
    total_delay_days: int = 0
    penalty_rate_per_day: Decimal = Decimal("1250.00")
    total_penalties: Decimal = Decimal("0.00")
    is_paused: bool = False
    pause_reason: str = ""
    events: list[RiskEvent] = field(default_factory=list)
    quality_checks: list[QualityCheckRecord] = field(default_factory=list)
    progress_reports: list[str] = field(default_factory=list)
    _event_seq: int = 1
    _qc_seq: int = 1

    def __post_init__(self) -> None:
        self.initial_budget = money(self.initial_budget)
        self.actual_cost = money(self.actual_cost)
        self.penalty_rate_per_day = money(self.penalty_rate_per_day)
        self.total_penalties = money(self.total_penalties)

    def _add_event(
        self,
        category: str,
        description: str,
        delay_days: int = 0,
        cost_impact: Decimal = Decimal("0.00"),
        resolved: bool = False,
        stage_code: str = "",
    ) -> RiskEvent:
        ev = RiskEvent(
            event_id=f"RSK-{self._event_seq:04d}",
            category=category,
            description=description,
            delay_days=delay_days,
            cost_impact=money(cost_impact),
            resolved=resolved,
            stage_code=stage_code,
        )
        self._event_seq += 1
        self.events.append(ev)
        self.total_delay_days += max(0, int(delay_days))
        self.actual_cost = money(self.actual_cost + ev.cost_impact)
        return ev

    @property
    def cost_overrun(self) -> Decimal:
        diff = self.actual_cost - self.initial_budget
        return money(diff if diff > Decimal("0.00") else Decimal("0.00"))

    @property
    def budget_variance(self) -> Decimal:
        """Positive = over budget, negative = under budget."""
        return money(self.actual_cost - self.initial_budget)

    @property
    def had_dispute(self) -> bool:
        return any(e.category == "dispute" for e in self.events)

    def record_material_shortage(
        self, material_name: str, shortage_qty: int, delay_days: int, extra_cost: Decimal, stage_code: str = ""
    ) -> RiskEvent:
        return self._add_event(
            "material_shortage",
            f"Material shortage: {material_name} (-{shortage_qty} units)",
            delay_days=delay_days,
            cost_impact=extra_cost,
            stage_code=stage_code,
        )

    def record_labor_shortage(
        self, role_summary: str, delay_days: int, extra_cost: Decimal = Decimal("0.00"), stage_code: str = ""
    ) -> RiskEvent:
        return self._add_event(
            "labor_shortage",
            f"Labor shortage: {role_summary}",
            delay_days=delay_days,
            cost_impact=extra_cost,
            stage_code=stage_code,
        )

    def record_price_change(
        self, material_name: str, pct_change: Decimal, cost_impact: Decimal, stage_code: str = ""
    ) -> RiskEvent:
        return self._add_event(
            "price_change",
            f"Market price change on {material_name}: {pct_change}%",
            delay_days=0,
            cost_impact=cost_impact,
            resolved=True,
            stage_code=stage_code,
        )

    def record_dispute(self, description: str, delay_days: int = 3, legal_cost: Decimal = Decimal("2500.00"), stage_code: str = "") -> RiskEvent:
        return self._add_event(
            "dispute",
            description,
            delay_days=delay_days,
            cost_impact=legal_cost,
            resolved=False,
            stage_code=stage_code,
        )

    def resolve_dispute(self, event_id: str, resolution_note: str = "") -> bool:
        for ev in self.events:
            if ev.event_id == event_id and ev.category == "dispute":
                ev.resolved = True
                if resolution_note:
                    ev.description = f"{ev.description} | Resolved: {resolution_note}"
                return True
        return False

    def record_change_order(
        self, description: str, cost_delta: Decimal, schedule_delta_days: int = 0, stage_code: str = ""
    ) -> RiskEvent:
        return self._add_event(
            "change_order",
            description,
            delay_days=schedule_delta_days,
            cost_impact=cost_delta,
            resolved=True,
            stage_code=stage_code,
        )

    def pause_project(self, reason: str, stage_code: str = "") -> RiskEvent:
        self.is_paused = True
        self.pause_reason = reason
        return self._add_event("pause", f"Project paused: {reason}", delay_days=0, stage_code=stage_code)

    def resume_project(self, recovery_note: str, downtime_days: int = 0, stage_code: str = "") -> RiskEvent:
        self.is_paused = False
        self.pause_reason = ""
        return self._add_event(
            "resume",
            f"Project resumed: {recovery_note}",
            delay_days=downtime_days,
            resolved=True,
            stage_code=stage_code,
        )

    def apply_contractual_penalty(self, billable_delay_days: int | None = None, reason: str = "Schedule delay penalty") -> Decimal:
        days = self.total_delay_days if billable_delay_days is None else max(0, int(billable_delay_days))
        penalty = money(Decimal(days) * self.penalty_rate_per_day)
        self.total_penalties = money(self.total_penalties + penalty)
        if penalty > Decimal("0.00"):
            self._add_event("penalty", f"{reason} ({days} days)", delay_days=0, cost_impact=penalty, resolved=True)
        return penalty

    def record_quality_check(
        self, stage_code: str, inspector_name: str, score: Decimal, notes: str = ""
    ) -> QualityCheckRecord:
        q = money(max(Decimal("0.00"), min(Decimal("5.00"), money(score))))
        passed = q >= Decimal("3.50")
        rec = QualityCheckRecord(
            check_id=f"QC-{self._qc_seq:04d}",
            stage_code=stage_code,
            inspector_name=inspector_name,
            score=q,
            passed=passed,
            notes=notes,
        )
        self._qc_seq += 1
        self.quality_checks.append(rec)
        return rec

    def add_progress_report(self, text: str) -> None:
        self.progress_reports.append(text)

    def average_quality_score(self) -> Decimal:
        if not self.quality_checks:
            return Decimal("4.00")
        total = sum((c.score for c in self.quality_checks), Decimal("0.00"))
        return money(total / Decimal(len(self.quality_checks)))

    def to_dict(self) -> dict:
        return {
            "initial_budget": dec_to_str(self.initial_budget),
            "actual_cost": dec_to_str(self.actual_cost),
            "baseline_duration_days": self.baseline_duration_days,
            "total_delay_days": self.total_delay_days,
            "penalty_rate_per_day": dec_to_str(self.penalty_rate_per_day),
            "total_penalties": dec_to_str(self.total_penalties),
            "is_paused": self.is_paused,
            "pause_reason": self.pause_reason,
            "events": [e.to_dict() for e in self.events],
            "quality_checks": [q.to_dict() for q in self.quality_checks],
            "progress_reports": list(self.progress_reports),
            "event_seq": self._event_seq,
            "qc_seq": self._qc_seq,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectRiskLedger":
        ledger = cls(
            initial_budget=str_to_dec(data["initial_budget"]),
            actual_cost=str_to_dec(data.get("actual_cost", "0.00")),
            baseline_duration_days=int(data.get("baseline_duration_days", 0)),
            total_delay_days=int(data.get("total_delay_days", 0)),
            penalty_rate_per_day=str_to_dec(data.get("penalty_rate_per_day", "1250.00")),
            total_penalties=str_to_dec(data.get("total_penalties", "0.00")),
            is_paused=bool(data.get("is_paused", False)),
            pause_reason=data.get("pause_reason", ""),
            events=[RiskEvent.from_dict(e) for e in data.get("events", [])],
            quality_checks=[QualityCheckRecord.from_dict(q) for q in data.get("quality_checks", [])],
            progress_reports=list(data.get("progress_reports", [])),
        )
        ledger._event_seq = int(data.get("event_seq", len(ledger.events) + 1))
        ledger._qc_seq = int(data.get("qc_seq", len(ledger.quality_checks) + 1))
        return ledger
