"""Section H: Player Progression Pathway (``pathway.py``).

State-machine progression:
beginner -> academy_enrolled -> discipline_selected -> regular_training
-> local_competition -> club_scouting -> contract_signed -> pro_league
-> fame -> international_offer -> coaching_role -> personal_academy_founded
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from .models import (
    BilingualLabel,
    Language,
    apply_delta,
    compute_delta,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)


class PathwayStage(str, Enum):
    BEGINNER = "beginner"
    ACADEMY_ENROLLED = "academy_enrolled"
    DISCIPLINE_SELECTED = "discipline_selected"
    REGULAR_TRAINING = "regular_training"
    LOCAL_COMPETITION = "local_competition"
    CLUB_SCOUTING = "club_scouting"
    CONTRACT_SIGNED = "contract_signed"
    PRO_LEAGUE = "pro_league"
    FAME = "fame"
    INTERNATIONAL_OFFER = "international_offer"
    COACHING_ROLE = "coaching_role"
    PERSONAL_ACADEMY_FOUNDED = "personal_academy_founded"


ORDERED_STAGES: list[PathwayStage] = list(PathwayStage)

STAGE_LABELS: dict[PathwayStage, BilingualLabel] = {
    PathwayStage.BEGINNER: BilingualLabel("Beginner", "تازه‌کار"),
    PathwayStage.ACADEMY_ENROLLED: BilingualLabel("Academy Enrolled", "ثبت‌نام در آکادمی"),
    PathwayStage.DISCIPLINE_SELECTED: BilingualLabel("Discipline Selected", "انتخاب رشته ورزشی"),
    PathwayStage.REGULAR_TRAINING: BilingualLabel("Regular Training", "تمرین منظم"),
    PathwayStage.LOCAL_COMPETITION: BilingualLabel("Local Competition", "مسابقه محلی"),
    PathwayStage.CLUB_SCOUTING: BilingualLabel("Club Scouting / Signing", "استعدادیابی / جذب باشگاهی"),
    PathwayStage.CONTRACT_SIGNED: BilingualLabel("Contract Signed", "امضای قرارداد"),
    PathwayStage.PRO_LEAGUE: BilingualLabel("Pro League", "لیگ حرفه‌ای"),
    PathwayStage.FAME: BilingualLabel("Fame & Recognition", "شهرت و شناخته شدن"),
    PathwayStage.INTERNATIONAL_OFFER: BilingualLabel("International Offer", "پیشنهاد بین‌المللی"),
    PathwayStage.COACHING_ROLE: BilingualLabel("Coaching Role", "نقش مربیگری"),
    PathwayStage.PERSONAL_ACADEMY_FOUNDED: BilingualLabel("Personal Academy Founded", "تأسیس آکادمی شخصی"),
}


@dataclass
class ProgressionPathway:
    """Enforces sequential progression along the 12-stage athlete career pathway."""

    athlete_id: str
    current_stage: PathwayStage = PathwayStage.BEGINNER
    history: list[dict[str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append(
                {
                    "date": today_iso(),
                    "stage": self.current_stage.value,
                    "note": "Pathway initialized",
                }
            )

    def next_stage(self) -> PathwayStage | None:
        idx = ORDERED_STAGES.index(self.current_stage)
        if idx >= len(ORDERED_STAGES) - 1:
            return None
        return ORDERED_STAGES[idx + 1]

    def can_advance_to(self, target: PathwayStage) -> bool:
        expected = self.next_stage()
        return expected is not None and target == expected

    def advance_to(self, target: PathwayStage, note: str = "") -> PathwayStage:
        if not self.can_advance_to(target):
            expected = self.next_stage()
            raise ValueError(
                f"Invalid pathway transition from {self.current_stage.value} to {target.value} "
                f"(expected {expected.value if expected else 'none'})."
            )
        self.current_stage = target
        self.history.append(
            {"date": today_iso(), "stage": target.value, "note": note or f"Reached {target.value}"}
        )
        return self.current_stage

    def progress_percent(self) -> float:
        idx = ORDERED_STAGES.index(self.current_stage)
        return round((idx / (len(ORDERED_STAGES) - 1)) * 100.0, 2)

    def stage_label(self, lang: str | Language = Language.EN) -> str:
        return STAGE_LABELS[self.current_stage].get(lang)

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "athlete_id": self.athlete_id,
                "current_stage": self.current_stage.value,
                "history": list(self.history),
            },
            entity_type="progression_pathway",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "ProgressionPathway":
        data = unwrap_envelope(envelope, expected_type="progression_pathway")
        return cls(
            athlete_id=str(data["athlete_id"]),
            current_stage=PathwayStage(data.get("current_stage", PathwayStage.BEGINNER.value)),
            history=list(data.get("history", [])),
        )

    def diff_from(self, previous: "ProgressionPathway") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(
        cls, base: "ProgressionPathway", delta: Mapping[str, Any]
    ) -> "ProgressionPathway":
        return cls.from_dict(apply_delta(base.to_dict(), delta))
