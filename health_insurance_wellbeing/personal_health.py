"""Section A: Character General Health Status & In-Game Health Dossier.

Strictly fictional simulation indices; NO real medical diagnosis or clinical advice.
Characters are sighted by default (is_blind=False).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .accessibility import ConfidentialityGuard
from .models import AccessContext, clamp_score


@dataclass
class HealthVisitRecord:
    """In-game history entry for a completed care center visit."""

    visit_id: str
    day: int
    facility_id: str
    service_type: str  # e.g. "general_visit", "diagnostic", "preventive_checkup", "sports_service"
    summary_en: str
    summary_fa: str
    related_event_id: Optional[str] = None
    follow_up_day: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "visit_id": self.visit_id,
            "day": self.day,
            "facility_id": self.facility_id,
            "service_type": self.service_type,
            "summary_en": self.summary_en,
            "summary_fa": self.summary_fa,
            "related_event_id": self.related_event_id,
            "follow_up_day": self.follow_up_day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthVisitRecord":
        return cls(
            visit_id=str(data["visit_id"]),
            day=int(data["day"]),
            facility_id=str(data["facility_id"]),
            service_type=str(data["service_type"]),
            summary_en=str(data["summary_en"]),
            summary_fa=str(data["summary_fa"]),
            related_event_id=data.get("related_event_id"),
            follow_up_day=data.get("follow_up_day"),
        )


@dataclass
class HealthDossier:
    """Private in-game health dossier for a single character."""

    character_id: str
    district_id: str = "central"
    age: int = 30
    is_blind: bool = False  # Characters are sighted by default
    preferred_lang: str = "en"
    authorized_guardians: List[str] = field(default_factory=list)

    # Core Section A indicators (0-100 scale, fictional game mechanics)
    general_health_index: float = 82.0
    daily_energy: float = 80.0
    fatigue: float = 20.0
    sleep_quality: float = 78.0
    nutrition: float = 75.0
    physical_activity: float = 65.0
    rest_need: float = 22.0

    # Modifiers
    age_modifier: float = 0.0
    environmental_impact: float = 0.0
    job_activity_impact: float = 0.0
    sports_impact: float = 0.0

    # Active fictional note tags (non-clinical)
    active_fictional_tags: List[str] = field(default_factory=list)
    visit_history: List[HealthVisitRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.age = max(0, min(120, int(self.age)))
        self.preferred_lang = "fa" if self.preferred_lang == "fa" else "en"
        self.age_modifier = self.compute_age_modifier(self.age)
        self._clamp_all()

    @staticmethod
    def compute_age_modifier(age: int) -> float:
        """Return bounded game-design age modifier (range -8.0 to +4.0)."""
        if age < 18:
            return 2.0
        if age <= 35:
            return 4.0
        if age <= 55:
            return 0.0
        if age <= 70:
            return -4.0
        return -8.0

    def _clamp_all(self) -> None:
        self.general_health_index = clamp_score(self.general_health_index)
        self.daily_energy = clamp_score(self.daily_energy)
        self.fatigue = clamp_score(self.fatigue)
        self.sleep_quality = clamp_score(self.sleep_quality)
        self.nutrition = clamp_score(self.nutrition)
        self.physical_activity = clamp_score(self.physical_activity)
        self.rest_need = clamp_score(self.rest_need)

    def update_daily_routine(
        self,
        *,
        sleep_quality: Optional[float] = None,
        nutrition: Optional[float] = None,
        physical_activity: Optional[float] = None,
        environment_score: float = 0.0,   # -15 to +15
        job_load_score: float = 0.0,      # -15 to +10 (negative = draining)
        sports_bonus: float = 0.0,        # -5 to +12
    ) -> float:
        """Update Section A health indices from daily fictional gameplay inputs."""
        if sleep_quality is not None:
            self.sleep_quality = clamp_score(sleep_quality)
        if nutrition is not None:
            self.nutrition = clamp_score(nutrition)
        if physical_activity is not None:
            self.physical_activity = clamp_score(physical_activity)

        self.age_modifier = self.compute_age_modifier(self.age)
        self.environmental_impact = max(-15.0, min(15.0, float(environment_score)))
        self.job_activity_impact = max(-15.0, min(10.0, float(job_load_score)))
        self.sports_impact = max(-5.0, min(12.0, float(sports_bonus)))

        # Compute updated energy, fatigue, and rest need
        energy_delta = (
            (self.sleep_quality - 50.0) * 0.25
            + (self.nutrition - 50.0) * 0.15
            + (self.physical_activity - 50.0) * 0.08
            + self.job_activity_impact
            + self.sports_impact * 0.5
        )
        self.daily_energy = clamp_score(self.daily_energy + energy_delta * 0.35)
        self.fatigue = clamp_score(100.0 - self.daily_energy - self.sleep_quality * 0.15 + max(0.0, -self.job_activity_impact))
        self.rest_need = clamp_score(self.fatigue * 0.85 + max(0.0, 50.0 - self.sleep_quality) * 0.3)

        # Recompute general health index as bounded weighted composite
        base_composite = (
            self.sleep_quality * 0.24
            + self.nutrition * 0.24
            + self.physical_activity * 0.18
            + self.daily_energy * 0.20
            + (100.0 - self.fatigue) * 0.14
        )
        self.general_health_index = clamp_score(
            base_composite
            + self.age_modifier * 0.5
            + self.environmental_impact * 0.4
            + self.job_activity_impact * 0.25
            + self.sports_impact * 0.4
        )
        self._clamp_all()
        return self.general_health_index

    def apply_temporary_dip(self, health_delta: float, energy_delta: float, fatigue_delta: float) -> None:
        """Apply a fictional temporary event modifier to general status."""
        self.general_health_index = clamp_score(self.general_health_index + health_delta)
        self.daily_energy = clamp_score(self.daily_energy + energy_delta)
        self.fatigue = clamp_score(self.fatigue + fatigue_delta)
        self.rest_need = clamp_score(self.fatigue * 0.9)

    def apply_recovery_step(self, health_gain: float, energy_gain: float, fatigue_relief: float) -> None:
        """Apply a recovery tick from rest or completed fictional care visit."""
        self.general_health_index = clamp_score(self.general_health_index + health_gain)
        self.daily_energy = clamp_score(self.daily_energy + energy_gain)
        self.fatigue = clamp_score(self.fatigue - fatigue_relief)
        self.rest_need = clamp_score(max(0.0, self.rest_need - fatigue_relief * 0.8))

    def record_visit(self, visit: HealthVisitRecord) -> None:
        self.visit_history.append(visit)

    def read_authorized(
        self,
        context: AccessContext,
        guard: ConfidentialityGuard,
        day: int = 1,
    ) -> Dict[str, Any]:
        """Return a copy of the dossier only after passing confidentiality checks."""
        guard.require_access(
            context=context,
            subject_id=self.character_id,
            record_type="health_dossier",
            day=day,
            authorized_guardians=self.authorized_guardians,
        )
        return self.to_dict()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "district_id": self.district_id,
            "age": self.age,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "authorized_guardians": list(self.authorized_guardians),
            "general_health_index": self.general_health_index,
            "daily_energy": self.daily_energy,
            "fatigue": self.fatigue,
            "sleep_quality": self.sleep_quality,
            "nutrition": self.nutrition,
            "physical_activity": self.physical_activity,
            "rest_need": self.rest_need,
            "age_modifier": self.age_modifier,
            "environmental_impact": self.environmental_impact,
            "job_activity_impact": self.job_activity_impact,
            "sports_impact": self.sports_impact,
            "active_fictional_tags": list(self.active_fictional_tags),
            "visit_history": [v.to_dict() for v in self.visit_history],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HealthDossier":
        d = cls(
            character_id=str(data["character_id"]),
            district_id=str(data.get("district_id", "central")),
            age=int(data.get("age", 30)),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            authorized_guardians=list(data.get("authorized_guardians", [])),
            general_health_index=float(data.get("general_health_index", 82.0)),
            daily_energy=float(data.get("daily_energy", 80.0)),
            fatigue=float(data.get("fatigue", 20.0)),
            sleep_quality=float(data.get("sleep_quality", 78.0)),
            nutrition=float(data.get("nutrition", 75.0)),
            physical_activity=float(data.get("physical_activity", 65.0)),
            rest_need=float(data.get("rest_need", 22.0)),
            environmental_impact=float(data.get("environmental_impact", 0.0)),
            job_activity_impact=float(data.get("job_activity_impact", 0.0)),
            sports_impact=float(data.get("sports_impact", 0.0)),
            active_fictional_tags=list(data.get("active_fictional_tags", [])),
            visit_history=[HealthVisitRecord.from_dict(v) for v in data.get("visit_history", [])],
        )
        d.age_modifier = float(data.get("age_modifier", d.compute_age_modifier(d.age)))
        return d
