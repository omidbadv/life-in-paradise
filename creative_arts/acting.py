"""Acting, theater & cinema system (بازیگری) for Life in Paradise."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .accessibility import (
    AnnouncementBuffer,
    QualityTier,
    SkillProgress,
    clamp,
    localized,
    score_to_quality_tier,
)


class ActingGenre(str, Enum):
    DRAMA = "drama"
    COMEDY = "comedy"
    ACTION = "action"
    HISTORICAL = "historical"
    VOICE_ACTING = "voice_acting"

    def label(self, lang: str = "fa") -> str:
        mapping = {
            ActingGenre.DRAMA: ("درام", "Drama"),
            ActingGenre.COMEDY: ("کمدی", "Comedy"),
            ActingGenre.ACTION: ("اکشن", "Action"),
            ActingGenre.HISTORICAL: ("تاریخی", "Historical"),
            ActingGenre.VOICE_ACTING: ("صداپیشگی", "Voice Acting"),
        }
        fa, en = mapping[self]
        return localized(fa, en, lang)


@dataclass
class ActingRole:
    role_id: str
    title_fa: str
    title_en: str
    medium: str  # theater | tv | film
    genre: ActingGenre
    difficulty: int
    salary: float
    min_audition_score: float
    lines_memorized: float = 0.0
    booked: bool = False
    completed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "role_id": self.role_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "medium": self.medium,
            "genre": self.genre.value,
            "difficulty": self.difficulty,
            "salary": round(self.salary, 2),
            "min_audition_score": round(self.min_audition_score, 2),
            "lines_memorized": round(self.lines_memorized, 2),
            "booked": self.booked,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ActingRole":
        return cls(
            role_id=str(data["role_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            medium=str(data.get("medium", "theater")),
            genre=ActingGenre(data["genre"]),
            difficulty=int(data.get("difficulty", 30)),
            salary=float(data.get("salary", 120.0)),
            min_audition_score=float(data.get("min_audition_score", 45.0)),
            lines_memorized=float(data.get("lines_memorized", 0.0)),
            booked=bool(data.get("booked", False)),
            completed=bool(data.get("completed", False)),
        )


@dataclass
class AgentContract:
    tier: int = 0
    name_fa: str = "بدون مدیر برنامه"
    name_en: str = "Independent (No Agent)"
    commission_rate: float = 0.0
    salary_multiplier: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "tier": self.tier,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "commission_rate": round(self.commission_rate, 3),
            "salary_multiplier": round(self.salary_multiplier, 3),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentContract":
        return cls(
            tier=int(data.get("tier", 0)),
            name_fa=str(data.get("name_fa", "بدون مدیر برنامه")),
            name_en=str(data.get("name_en", "Independent (No Agent)")),
            commission_rate=float(data.get("commission_rate", 0.0)),
            salary_multiplier=float(data.get("salary_multiplier", 1.0)),
        )


@dataclass
class AuditionResult:
    role_id: str
    score: float
    passed: bool
    feedback_fa: str
    feedback_en: str


@dataclass
class ProductionRecord:
    role_id: str
    title_fa: str
    title_en: str
    medium: str
    critics_rating: float
    quality_tier: QualityTier
    net_salary: float
    fame_gain: float
    fanbase_gain: int
    award_won: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "role_id": self.role_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "medium": self.medium,
            "critics_rating": round(self.critics_rating, 2),
            "quality_tier": self.quality_tier.value,
            "net_salary": round(self.net_salary, 2),
            "fame_gain": round(self.fame_gain, 2),
            "fanbase_gain": self.fanbase_gain,
            "award_won": self.award_won,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProductionRecord":
        return cls(
            role_id=str(data["role_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            medium=str(data["medium"]),
            critics_rating=float(data["critics_rating"]),
            quality_tier=QualityTier(data["quality_tier"]),
            net_salary=float(data["net_salary"]),
            fame_gain=float(data["fame_gain"]),
            fanbase_gain=int(data["fanbase_gain"]),
            award_won=data.get("award_won"),
        )


AGENT_TIERS: list[AgentContract] = [
    AgentContract(0, "بدون مدیر برنامه", "Independent (No Agent)", 0.0, 1.0),
    AgentContract(1, "آژانس نوظهور پارادایس", "Paradise Emerging Talent", 0.08, 1.25),
    AgentContract(2, "آژانس سینمایی ستاره", "Setareh Film Agency", 0.12, 1.65),
    AgentContract(3, "آژانس بین‌المللی اوج", "Owj International Agency", 0.15, 2.2),
]


class ActingSystem:
    """Manages auditions, rehearsals, theater/TV/film shoots, critics, awards, fame, and agents."""

    def __init__(
        self,
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> None:
        self.rng = rng or random.Random(45)
        self.announcements = announcements or AnnouncementBuffer()
        self.skill = SkillProgress("acting", "بازیگری", "Acting")
        self.roles: list[ActingRole] = []
        self.productions: list[ProductionRecord] = []
        self.awards: list[str] = []
        self.fame: float = 0.0
        self.fanbase: int = 0
        self.total_earnings: float = 0.0
        self.agent: AgentContract = AgentContract()
        self._role_counter: int = 0

    def create_casting_call(
        self,
        title_fa: str,
        title_en: str,
        *,
        medium: str = "theater",
        genre: ActingGenre = ActingGenre.DRAMA,
        difficulty: int = 35,
    ) -> ActingRole:
        base_pay = {"theater": 140.0, "tv": 260.0, "film": 480.0}.get(medium, 140.0)
        salary = round(base_pay * (0.85 + difficulty / 100.0) * self.agent.salary_multiplier, 2)
        min_score = clamp(32.0 + difficulty * 0.55, 25.0, 88.0)
        self._role_counter += 1
        role = ActingRole(
            role_id=f"role_{self._role_counter}",
            title_fa=title_fa,
            title_en=title_en,
            medium=medium,
            genre=genre,
            difficulty=int(difficulty),
            salary=salary,
            min_audition_score=min_score,
        )
        self.roles.append(role)
        self.announcements.emit(
            f"فراخوان بازیگری برای «{title_fa}» ({genre.label('fa')}) منتشر شد.",
            f"Casting call posted for '{title_en}' ({genre.label('en')}).",
            politeness="polite",
            category="acting",
        )
        return role

    def audition(
        self,
        role_id: str,
        *,
        emotional_delivery: float = 60.0,
        improvisation: float = 55.0,
    ) -> AuditionResult:
        role = self._find_role(role_id)
        score = clamp(
            24.0
            + self.skill.level * 1.15
            + emotional_delivery * 0.28
            + improvisation * 0.22
            + self.fame * 0.15
            - role.difficulty * 0.2
            + self.rng.uniform(-5.0, 8.0)
        )
        passed = score >= role.min_audition_score
        if passed:
            role.booked = True
            fb_fa = f"آزمون بازیگری «{role.title_fa}» با امتیاز {score:.0f} پذیرفته شد!"
            fb_en = f"Passed audition for '{role.title_en}' with score {score:.0f}!"
        else:
            fb_fa = f"آزمون «{role.title_fa}» رد شد (امتیاز {score:.0f} از حداقل {role.min_audition_score:.0f})."
            fb_en = f"Did not pass audition for '{role.title_en}' ({score:.0f}/{role.min_audition_score:.0f})."
        self.skill.add_xp(14.0 if passed else 8.0)
        self.announcements.emit(
            fb_fa,
            fb_en,
            politeness="assertive" if passed else "polite",
            category="acting",
        )
        return AuditionResult(role_id=role.role_id, score=round(score, 2), passed=passed, feedback_fa=fb_fa, feedback_en=fb_en)

    def rehearse(self, role_id: str, *, minutes: int = 45) -> float:
        """Memorize script lines for a booked role."""
        role = self._find_role(role_id)
        gain = clamp(minutes * 0.85 + self.skill.level * 0.4, 8.0, 55.0)
        role.lines_memorized = clamp(role.lines_memorized + gain, 0.0, 100.0)
        self.skill.add_xp(10.0 + minutes * 0.25)
        self.announcements.emit(
            f"تمرین نقش «{role.title_fa}»؛ حفظ دیالوگ به {role.lines_memorized:.0f}% رسید.",
            f"Rehearsed '{role.title_en}'; lines memorized at {role.lines_memorized:.0f}%.",
            politeness="polite",
            category="acting",
        )
        return round(role.lines_memorized, 2)

    def perform_production(
        self,
        role_id: str,
        *,
        emotional_delivery: float = 68.0,
        improvisation: float = 60.0,
    ) -> ProductionRecord:
        """Complete a theater show, TV episode, or film shoot."""
        role = self._find_role(role_id)
        if not role.booked:
            raise ValueError(f"Role {role_id} is not booked yet.")
        if role.completed:
            raise ValueError(f"Role {role_id} is already completed.")
        rating = clamp(
            20.0
            + self.skill.level * 0.9
            + role.lines_memorized * 0.35
            + emotional_delivery * 0.2
            + improvisation * 0.15
            + self.rng.uniform(-4.0, 8.0)
        )
        tier = score_to_quality_tier(rating)
        gross = role.salary * (0.75 + rating / 120.0)
        net = round(gross * (1.0 - self.agent.commission_rate), 2)
        fame_gain = round(clamp((4.0 if role.medium == "theater" else 7.5 if role.medium == "tv" else 12.0) * (rating / 70.0), 1.0, 22.0), 2)
        fan_gain = int(max(10, fame_gain * (18 if role.medium == "film" else 9)))

        award: str | None = None
        if rating >= 88.0:
            award = f"Best Performance: {role.title_en}"
            self.awards.append(award)

        role.completed = True
        self.fame = clamp(self.fame + fame_gain, 0.0, 100.0)
        self.fanbase += fan_gain
        self.total_earnings = round(self.total_earnings + net, 2)
        self.skill.add_xp(30.0 + rating * 0.3)

        rec = ProductionRecord(
            role_id=role.role_id,
            title_fa=role.title_fa,
            title_en=role.title_en,
            medium=role.medium,
            critics_rating=round(rating, 2),
            quality_tier=tier,
            net_salary=net,
            fame_gain=fame_gain,
            fanbase_gain=fan_gain,
            award_won=award,
        )
        self.productions.append(rec)
        self.announcements.emit(
            f"اجرای «{role.title_fa}» پایان یافت. امتیاز منتقدان: {rating:.0f}، دستمزد خالص: {net:.0f}.",
            f"Wrapped '{role.title_en}'. Critics rating: {rating:.0f}, net salary: {net:.0f}.",
            politeness="assertive" if award else "polite",
            category="acting",
        )
        return rec

    def upgrade_agent(self) -> AgentContract:
        """Advance to the next talent agency tier if fame requirement is met."""
        thresholds = [0.0, 10.0, 35.0, 65.0]
        next_tier = self.agent.tier + 1
        if next_tier >= len(AGENT_TIERS):
            return self.agent
        if self.fame < thresholds[next_tier]:
            raise ValueError(f"Need fame >= {thresholds[next_tier]} for tier {next_tier} agent.")
        self.agent = AGENT_TIERS[next_tier]
        self.announcements.emit(
            f"قرارداد جدید با {self.agent.name_fa} بسته شد.",
            f"Signed new contract with {self.agent.name_en}.",
            politeness="assertive",
            category="acting",
        )
        return self.agent

    def _find_role(self, role_id: str) -> ActingRole:
        for role in self.roles:
            if role.role_id == role_id:
                return role
        raise KeyError(f"Role not found: {role_id}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill.to_dict(),
            "roles": [r.to_dict() for r in self.roles],
            "productions": [p.to_dict() for p in self.productions],
            "awards": list(self.awards),
            "fame": round(self.fame, 2),
            "fanbase": self.fanbase,
            "total_earnings": round(self.total_earnings, 2),
            "agent": self.agent.to_dict(),
            "role_counter": self._role_counter,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> "ActingSystem":
        sys = cls(rng=rng, announcements=announcements)
        if "skill" in data:
            sys.skill = SkillProgress.from_dict(data["skill"])
        sys.roles = [ActingRole.from_dict(r) for r in data.get("roles", [])]
        sys.productions = [ProductionRecord.from_dict(p) for p in data.get("productions", [])]
        sys.awards = [str(a) for a in data.get("awards", [])]
        sys.fame = float(data.get("fame", 0.0))
        sys.fanbase = int(data.get("fanbase", 0))
        sys.total_earnings = float(data.get("total_earnings", 0.0))
        if "agent" in data:
            sys.agent = AgentContract.from_dict(data["agent"])
        sys._role_counter = int(data.get("role_counter", len(sys.roles)))
        return sys
