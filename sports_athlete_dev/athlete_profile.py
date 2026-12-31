"""Section A: Athlete Profile (``athlete_profile.py``).

Characters are sighted by default (``is_blind=False``).
Monetary income is tracked with :class:`decimal.Decimal`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .models import (
    D,
    Language,
    SCHEMA_VERSION,
    ZERO,
    apply_delta,
    compute_delta,
    from_decimal_str,
    new_id,
    to_decimal_str,
    today_iso,
    unwrap_envelope,
    wrap_envelope,
)


@dataclass
class PersonalRecord:
    event_name: str
    value: str
    recorded_on: str = field(default_factory=today_iso)

    def to_dict(self) -> dict[str, str]:
        return {
            "event_name": self.event_name,
            "value": self.value,
            "recorded_on": self.recorded_on,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PersonalRecord":
        return cls(
            event_name=str(data["event_name"]),
            value=str(data["value"]),
            recorded_on=str(data.get("recorded_on", today_iso())),
        )


@dataclass
class CareerEvent:
    date: str
    category: str
    description: str
    description_fa: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "date": self.date,
            "category": self.category,
            "description": self.description,
            "description_fa": self.description_fa,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CareerEvent":
        return cls(
            date=str(data["date"]),
            category=str(data["category"]),
            description=str(data["description"]),
            description_fa=str(data.get("description_fa", "")),
        )


@dataclass
class AthleteProfile:
    """Core profile record for an athlete in Life in Paradise."""

    name: str
    age: int
    discipline: str
    athlete_id: str = field(default_factory=lambda: new_id("ath"))
    is_blind: bool = False  # Characters are sighted by default
    skill_level: int = 1
    fitness: float = 50.0
    competition_experience: int = 0
    club_history: list[str] = field(default_factory=list)
    personal_records: list[PersonalRecord] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    short_term_goals: list[str] = field(default_factory=list)
    long_term_goals: list[str] = field(default_factory=list)
    reputation: float = 5.0
    total_income: Decimal = field(default_factory=lambda: ZERO)
    career_history: list[CareerEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.age < 5 or self.age > 100:
            raise ValueError(f"Athlete age must be between 5 and 100, got {self.age}.")
        self.total_income = D(self.total_income)
        self.fitness = max(0.0, min(100.0, float(self.fitness)))
        self.reputation = max(0.0, min(100.0, float(self.reputation)))

    def record_income(self, amount: Decimal | int | str, source: str, date_str: str | None = None) -> Decimal:
        delta = D(amount)
        self.total_income = D(self.total_income + delta)
        self.add_career_event(
            category="income",
            description=f"Earned {delta} from {source}",
            description_fa=f"درآمد {delta} از محل {source}",
            date_str=date_str,
        )
        return self.total_income

    def join_club(self, club_name: str, date_str: str | None = None) -> None:
        if not self.club_history or self.club_history[-1] != club_name:
            self.club_history.append(club_name)
        self.add_career_event(
            category="club",
            description=f"Joined club: {club_name}",
            description_fa=f"عضویت در باشگاه: {club_name}",
            date_str=date_str,
        )

    def add_personal_record(self, event_name: str, value: str, recorded_on: str | None = None) -> None:
        self.personal_records.append(
            PersonalRecord(event_name=event_name, value=value, recorded_on=recorded_on or today_iso())
        )

    def add_career_event(
        self,
        category: str,
        description: str,
        description_fa: str = "",
        date_str: str | None = None,
    ) -> None:
        self.career_history.append(
            CareerEvent(
                date=date_str or today_iso(),
                category=category,
                description=description,
                description_fa=description_fa or description,
            )
        )

    def update_reputation(self, delta: float) -> float:
        self.reputation = round(max(0.0, min(100.0, self.reputation + delta)), 2)
        return self.reputation

    def update_fitness(self, delta: float) -> float:
        self.fitness = round(max(0.0, min(100.0, self.fitness + delta)), 2)
        return self.fitness

    def summary_text(self, lang: str | Language = Language.EN) -> str:
        code = lang.value if isinstance(lang, Language) else str(lang).lower()
        if code == "fa":
            return (
                f"ورزشکار: {self.name} ({self.athlete_id}) | سن: {self.age} | "
                f"رشته: {self.discipline} | سطح مهارت: {self.skill_level} | "
                f"آمادگی جسمانی: {self.fitness:.1f} | شهرت: {self.reputation:.1f} | "
                f"درآمد کل: {self.total_income} | بینا: {not self.is_blind}"
            )
        return (
            f"Athlete: {self.name} ({self.athlete_id}) | Age: {self.age} | "
            f"Discipline: {self.discipline} | Skill Level: {self.skill_level} | "
            f"Fitness: {self.fitness:.1f} | Reputation: {self.reputation:.1f} | "
            f"Total Income: {self.total_income} | is_blind={self.is_blind}"
        )

    def to_dict(self) -> dict[str, Any]:
        return wrap_envelope(
            {
                "athlete_id": self.athlete_id,
                "name": self.name,
                "age": self.age,
                "discipline": self.discipline,
                "is_blind": self.is_blind,
                "skill_level": self.skill_level,
                "fitness": self.fitness,
                "competition_experience": self.competition_experience,
                "club_history": list(self.club_history),
                "personal_records": [r.to_dict() for r in self.personal_records],
                "strengths": list(self.strengths),
                "weaknesses": list(self.weaknesses),
                "short_term_goals": list(self.short_term_goals),
                "long_term_goals": list(self.long_term_goals),
                "reputation": self.reputation,
                "total_income": to_decimal_str(self.total_income),
                "career_history": [e.to_dict() for e in self.career_history],
            },
            entity_type="athlete_profile",
        )

    @classmethod
    def from_dict(cls, envelope: Mapping[str, Any]) -> "AthleteProfile":
        data = unwrap_envelope(envelope, expected_type="athlete_profile")
        return cls(
            athlete_id=str(data["athlete_id"]),
            name=str(data["name"]),
            age=int(data["age"]),
            discipline=str(data["discipline"]),
            is_blind=bool(data.get("is_blind", False)),
            skill_level=int(data.get("skill_level", 1)),
            fitness=float(data.get("fitness", 50.0)),
            competition_experience=int(data.get("competition_experience", 0)),
            club_history=list(data.get("club_history", [])),
            personal_records=[PersonalRecord.from_dict(r) for r in data.get("personal_records", [])],
            strengths=list(data.get("strengths", [])),
            weaknesses=list(data.get("weaknesses", [])),
            short_term_goals=list(data.get("short_term_goals", [])),
            long_term_goals=list(data.get("long_term_goals", [])),
            reputation=float(data.get("reputation", 5.0)),
            total_income=from_decimal_str(data.get("total_income", "0.00")),
            career_history=[CareerEvent.from_dict(e) for e in data.get("career_history", [])],
        )

    def diff_from(self, previous: "AthleteProfile") -> dict[str, Any]:
        return compute_delta(previous.to_dict(), self.to_dict())

    @classmethod
    def apply_delta(cls, base: "AthleteProfile", delta: Mapping[str, Any]) -> "AthleteProfile":
        merged = apply_delta(base.to_dict(), delta)
        assert merged.get("schema_version") == SCHEMA_VERSION
        return cls.from_dict(merged)
