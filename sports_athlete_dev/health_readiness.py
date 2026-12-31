"""Section G: Sports Health & Readiness (``health_readiness.py``).

IMPORTANT: Strictly general, fictional in-game simulation mechanics ONLY.
Does NOT provide real medical diagnosis, clinical treatment, or dosing advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .adapters import AdapterRegistry
from .models import (
    apply_delta,
    compute_delta,
    new_id,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)

REST_NEED_THRESHOLD = 65.0
RESTRICTION_THRESHOLD = 80.0


@dataclass
class HealthReadinessState:
    """Fictional game readiness & fatigue tracker with health adapter hooks."""

    athlete_id: str
    fatigue: float = 10.0  # 0 (fresh) .. 100 (exhausted game meter)
    fitness_index: float = 55.0  # 0 .. 100
    rest_needed: bool = False
    training_restricted: bool = False
    coach_supervised: bool = False
    recovery_schedule: list[str] = field(
        default_factory=lambda: ["Day 1: Light cooldown", "Day 2: General rest day"]
    )
    clinic_visit_log: list[dict[str, Any]] = field(default_factory=list)
    activity_history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._recalculate_flags()

    def _recalculate_flags(self) -> None:
        self.fatigue = round(max(0.0, min(100.0, float(self.fatigue))), 2)
        self.fitness_index = round(max(0.0, min(100.0, float(self.fitness_index))), 2)
        self.rest_needed = self.fatigue >= REST_NEED_THRESHOLD
        self.training_restricted = self.fatigue >= RESTRICTION_THRESHOLD

    def apply_training_load(
        self,
        fatigue_delta: float,
        activity: str,
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        self.fatigue += fatigue_delta
        self.fitness_index += max(0.0, fatigue_delta * 0.1)
        self._recalculate_flags()
        self.activity_history.append(
            {
                "entry_id": new_id("act"),
                "date": today_iso(),
                "type": "training_load",
                "activity": activity,
                "fatigue": self.fatigue,
                "restricted": self.training_restricted,
            }
        )
        if self.training_restricted and adapters is not None:
            adapters.health_system.record_wellbeing_flag(
                self.athlete_id, "high_in_game_fatigue", "restricted"
            )
        return {
            "fatigue": self.fatigue,
            "rest_needed": self.rest_needed,
            "training_restricted": self.training_restricted,
        }

    def apply_general_rest(self, rest_points: float = 35.0, note: str = "General rest day") -> dict[str, Any]:
        """Apply fictional in-game rest to lower fatigue and lift restrictions."""
        self.fatigue -= max(0.0, rest_points)
        self._recalculate_flags()
        self.activity_history.append(
            {
                "entry_id": new_id("rest"),
                "date": today_iso(),
                "type": "generic_rest",
                "activity": note,
                "fatigue": self.fatigue,
                "restricted": self.training_restricted,
            }
        )
        return {
            "fatigue": self.fatigue,
            "rest_needed": self.rest_needed,
            "training_restricted": self.training_restricted,
        }

    def log_generic_clinic_visit(
        self,
        reason: str = "routine_sports_checkup",
        adapters: AdapterRegistry | None = None,
    ) -> dict[str, Any]:
        """Log a fictional, non-clinical checkup record via health adapter."""
        visit_date = today_iso()
        if adapters is not None:
            entry = adapters.health_system.log_generic_clinic_visit(
                self.athlete_id, reason, visit_date
            )
        else:
            entry = {
                "visit_id": new_id("hlth_vst"),
                "athlete_id": self.athlete_id,
                "reason": reason,
                "visit_date": visit_date,
                "note": "Generic in-game checkup log (non-clinical).",
            }
        self.clinic_visit_log.append(entry)
        self.activity_history.append(
            {
                "entry_id": new_id("visit"),
                "date": visit_date,
                "type": "generic_clinic_visit",
                "activity": reason,
                "fatigue": self.fatigue,
                "restricted": self.training_restricted,
            }
        )
        return entry

    def set_coach_supervision(self, supervised: bool) -> None:
        self.coach_supervised = bool(supervised)

    def check_insurance_coverage(self, adapters: AdapterRegistry) -> dict[str, Any]:
        return adapters.health_system.check_coverage_status(self.athlete_id)

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "athlete_id": self.athlete_id,
                "fatigue": self.fatigue,
                "fitness_index": self.fitness_index,
                "rest_needed": self.rest_needed,
                "training_restricted": self.training_restricted,
                "coach_supervised": self.coach_supervised,
                "recovery_schedule": list(self.recovery_schedule),
                "clinic_visit_log": list(self.clinic_visit_log),
                "activity_history": list(self.activity_history),
            },
            entity_type="health_readiness",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "HealthReadinessState":
        data = unwrap_envelope(envelope, expected_type="health_readiness")
        return cls(
            athlete_id=str(data["athlete_id"]),
            fatigue=float(data.get("fatigue", 10.0)),
            fitness_index=float(data.get("fitness_index", 55.0)),
            rest_needed=bool(data.get("rest_needed", False)),
            training_restricted=bool(data.get("training_restricted", False)),
            coach_supervised=bool(data.get("coach_supervised", False)),
            recovery_schedule=list(data.get("recovery_schedule", [])),
            clinic_visit_log=list(data.get("clinic_visit_log", [])),
            activity_history=list(data.get("activity_history", [])),
        )

    def diff_from(self, previous: "HealthReadinessState") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(
        cls, base: "HealthReadinessState", delta: Mapping[str, Any]
    ) -> "HealthReadinessState":
        return cls.from_dict(apply_delta(base.to_dict(), delta))
