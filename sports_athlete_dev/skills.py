"""Section B: Athletic Skills — 10 Core Skills (``skills.py``).

Includes progression levels, upgrade requirements, XP gain, and computed performance impact.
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
    unwrap_envelope,
    wrap_envelope,
)


class CoreSkillKey(str, Enum):
    STRENGTH = "strength"
    ENDURANCE = "endurance"
    SPEED = "speed"
    FLEXIBILITY = "flexibility"
    MOTOR_COORDINATION = "motor_coordination"
    BALANCE = "balance"
    FOCUS = "focus"
    DISCIPLINE_SPECIFIC = "discipline_specific"
    COMPETITIVE_EXPERIENCE = "competitive_experience"
    MATCH_READINESS = "match_readiness"


SKILL_METADATA: dict[CoreSkillKey, dict[str, Any]] = {
    CoreSkillKey.STRENGTH: {
        "label": BilingualLabel("Strength", "قدرت بدنی"),
        "weight": 0.11,
        "prereqs": {},
    },
    CoreSkillKey.ENDURANCE: {
        "label": BilingualLabel("Endurance", "استقامت"),
        "weight": 0.12,
        "prereqs": {},
    },
    CoreSkillKey.SPEED: {
        "label": BilingualLabel("Speed", "سرعت"),
        "weight": 0.11,
        "prereqs": {CoreSkillKey.STRENGTH.value: 1},
    },
    CoreSkillKey.FLEXIBILITY: {
        "label": BilingualLabel("Flexibility", "انعطاف‌پذیری"),
        "weight": 0.08,
        "prereqs": {},
    },
    CoreSkillKey.MOTOR_COORDINATION: {
        "label": BilingualLabel("Motor Coordination", "هماهنگی حرکتی"),
        "weight": 0.10,
        "prereqs": {CoreSkillKey.BALANCE.value: 1},
    },
    CoreSkillKey.BALANCE: {
        "label": BilingualLabel("Balance", "تعادل"),
        "weight": 0.08,
        "prereqs": {},
    },
    CoreSkillKey.FOCUS: {
        "label": BilingualLabel("Focus", "تمرکز"),
        "weight": 0.09,
        "prereqs": {},
    },
    CoreSkillKey.DISCIPLINE_SPECIFIC: {
        "label": BilingualLabel("Discipline-Specific Skill", "مهارت تخصصی رشته"),
        "weight": 0.13,
        "prereqs": {
            CoreSkillKey.MOTOR_COORDINATION.value: 2,
            CoreSkillKey.FOCUS.value: 2,
        },
    },
    CoreSkillKey.COMPETITIVE_EXPERIENCE: {
        "label": BilingualLabel("Competitive Experience", "تجربه رقابتی"),
        "weight": 0.09,
        "prereqs": {CoreSkillKey.DISCIPLINE_SPECIFIC.value: 2},
    },
    CoreSkillKey.MATCH_READINESS: {
        "label": BilingualLabel("Match Readiness", "آمادگی مسابقه"),
        "weight": 0.09,
        "prereqs": {
            CoreSkillKey.ENDURANCE.value: 2,
            CoreSkillKey.FOCUS.value: 2,
        },
    },
}


@dataclass
class SkillProgress:
    """Single athletic skill state with XP and upgrade checks."""

    key: str
    level: int = 1
    xp: float = 0.0
    max_level: int = 10

    def xp_required_for_next(self) -> float:
        return float(100 * self.level)

    def performance_impact(self) -> float:
        meta = SKILL_METADATA[CoreSkillKey(self.key)]
        normalized = (self.level / self.max_level) * 100.0
        return round(normalized * meta["weight"], 2)

    def label(self, lang: str | Language = Language.EN) -> str:
        return SKILL_METADATA[CoreSkillKey(self.key)]["label"].get(lang)

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "level": self.level,
            "xp": round(self.xp, 2),
            "max_level": self.max_level,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SkillProgress":
        return cls(
            key=str(data["key"]),
            level=int(data.get("level", 1)),
            xp=float(data.get("xp", 0.0)),
            max_level=int(data.get("max_level", 10)),
        )


@dataclass
class AthleticSkillSet:
    """Complete set of all 10 core athletic skills."""

    skills: dict[str, SkillProgress] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for skill_key in CoreSkillKey:
            if skill_key.value not in self.skills:
                self.skills[skill_key.value] = SkillProgress(key=skill_key.value)

    def get(self, key: str | CoreSkillKey) -> SkillProgress:
        name = key.value if isinstance(key, CoreSkillKey) else key
        if name not in self.skills:
            raise KeyError(f"Unknown core skill: {name}")
        return self.skills[name]

    def can_upgrade(self, key: str | CoreSkillKey) -> tuple[bool, list[str]]:
        skill = self.get(key)
        reasons: list[str] = []
        if skill.level >= skill.max_level:
            reasons.append("Already at maximum level.")
            return False, reasons
        meta = SKILL_METADATA[CoreSkillKey(skill.key)]
        for prereq_key, min_level in meta["prereqs"].items():
            # Scale prerequisite requirement mildly with target level
            scaled_req = min(skill.max_level, min_level + max(0, (skill.level - 2) // 2))
            if self.skills[prereq_key].level < scaled_req:
                reasons.append(f"Requires {prereq_key} >= level {scaled_req}.")
        if skill.xp < skill.xp_required_for_next():
            reasons.append(
                f"Requires {skill.xp_required_for_next():.0f} XP (current {skill.xp:.1f})."
            )
        return len(reasons) == 0, reasons

    def add_xp(self, key: str | CoreSkillKey, amount: float, auto_upgrade: bool = True) -> dict[str, Any]:
        if amount < 0:
            raise ValueError("XP amount cannot be negative.")
        skill = self.get(key)
        skill.xp = round(skill.xp + amount, 2)
        levels_gained = 0
        while auto_upgrade:
            eligible, _ = self.can_upgrade(skill.key)
            if not eligible:
                break
            req = skill.xp_required_for_next()
            skill.xp = round(skill.xp - req, 2)
            skill.level += 1
            levels_gained += 1
        return {
            "skill": skill.key,
            "level": skill.level,
            "xp": skill.xp,
            "levels_gained": levels_gained,
            "performance_impact": skill.performance_impact(),
        }

    def upgrade(self, key: str | CoreSkillKey) -> dict[str, Any]:
        eligible, reasons = self.can_upgrade(key)
        if not eligible:
            return {"upgraded": False, "skill": str(key), "reasons": reasons}
        skill = self.get(key)
        skill.xp = round(skill.xp - skill.xp_required_for_next(), 2)
        skill.level += 1
        return {
            "upgraded": True,
            "skill": skill.key,
            "new_level": skill.level,
            "remaining_xp": skill.xp,
            "performance_impact": skill.performance_impact(),
        }

    def overall_performance_score(self) -> float:
        """Weighted 0-100 performance score across all 10 core skills."""
        return round(sum(s.performance_impact() for s in self.skills.values()), 2)

    def average_level(self) -> float:
        return round(sum(s.level for s in self.skills.values()) / len(self.skills), 2)

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {"skills": {k: v.to_dict() for k, v in self.skills.items()}},
            entity_type="athletic_skills",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "AthleticSkillSet":
        data = unwrap_envelope(envelope, expected_type="athletic_skills")
        skills = {
            k: SkillProgress.from_dict(v) for k, v in data.get("skills", {}).items()
        }
        return cls(skills=skills)

    def diff_from(self, previous: "AthleticSkillSet") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(cls, base: "AthleticSkillSet", delta: Mapping[str, Any]) -> "AthleticSkillSet":
        return cls.from_dict(apply_delta(base.to_dict(), delta))
