"""Section D: Cultural Characters / NPC Artists.

All characters are sighted by default (`is_blind=False`). Strictly fictional
in-world artists, works, collaborations, rivalries, schedules, and careers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .i18n import LocalizedText
from .serialization import SCHEMA_VERSION, decimal_to_str, money, to_decimal


class ArtisticDiscipline(str, Enum):
    """Artistic disciplines for NPC artists."""

    MUSIC = "music"
    THEATER = "theater"
    VISUAL_ARTS = "visual_arts"
    CINEMA = "cinema"
    HANDICRAFTS = "handicrafts"
    LITERATURE = "literature"
    AUDIO_PRODUCTION = "audio_production"
    STREET_ART = "street_art"


CAREER_TIERS = (
    (0, "emerging", LocalizedText(en="Emerging Artist", fa="هنرمند نوظهور")),
    (100, "established", LocalizedText(en="Established Artist", fa="هنرمند شناخته‌شده")),
    (300, "acclaimed", LocalizedText(en="Acclaimed Master", fa="استاد تحسین‌شده")),
    (600, "legendary", LocalizedText(en="Cultural Laureate", fa="چهره ماندگار فرهنگی")),
)


@dataclass
class WorkScheduleSlot:
    """Weekly or dated schedule slot for an NPC artist."""

    day_or_date: str
    start_time: str
    end_time: str
    venue_id: str
    activity: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "day_or_date": self.day_or_date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "venue_id": self.venue_id,
            "activity": self.activity.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkScheduleSlot":
        return cls(
            day_or_date=data["day_or_date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            venue_id=data["venue_id"],
            activity=LocalizedText.from_dict(data["activity"]),
        )


@dataclass
class ArtisticRelationship:
    """Directional or mutual artistic relationship, collaboration, or rivalry."""

    target_artist_id: str
    kind: str  # "collaborator" | "rival" | "mentor" | "student" | "peer"
    strength: int = 50  # 0-100
    notes: LocalizedText = field(default_factory=lambda: LocalizedText(en="", fa=""))

    def __post_init__(self) -> None:
        self.strength = max(0, min(100, int(self.strength)))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_artist_id": self.target_artist_id,
            "kind": self.kind,
            "strength": self.strength,
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtisticRelationship":
        return cls(
            target_artist_id=data["target_artist_id"],
            kind=data["kind"],
            strength=int(data.get("strength", 50)),
            notes=LocalizedText.from_dict(data.get("notes", "")),
        )


@dataclass
class CollaborationProject:
    """Joint fictional work created by two or more NPC artists."""

    project_id: str
    work_title: LocalizedText
    artist_ids: List[str]
    venue_id: str
    discipline: ArtisticDiscipline
    status: str = "in_production"  # "in_production" | "premiered" | "completed"
    payout_per_artist: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.payout_per_artist = money(self.payout_per_artist)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "project_id": self.project_id,
            "work_title": self.work_title.to_dict(),
            "artist_ids": list(self.artist_ids),
            "venue_id": self.venue_id,
            "discipline": self.discipline.value,
            "status": self.status,
            "payout_per_artist": decimal_to_str(self.payout_per_artist),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CollaborationProject":
        return cls(
            project_id=data["project_id"],
            work_title=LocalizedText.from_dict(data["work_title"]),
            artist_ids=list(data["artist_ids"]),
            venue_id=data["venue_id"],
            discipline=ArtisticDiscipline(data["discipline"]),
            status=data.get("status", "in_production"),
            payout_per_artist=to_decimal(data.get("payout_per_artist", "0.00")),
        )


@dataclass
class NPCArtist:
    """Fictional NPC artist (sighted by default: `is_blind=False`)."""

    artist_id: str
    name: LocalizedText
    discipline: ArtisticDiscipline
    skill: int  # 1-100
    experience_points: int
    fame: int  # 0-100
    income: Decimal  # Cumulative Decimal income earned
    interests: List[str] = field(default_factory=list)
    relationships: List[ArtisticRelationship] = field(default_factory=list)
    work_schedule: List[WorkScheduleSlot] = field(default_factory=list)
    portfolio_works: List[LocalizedText] = field(default_factory=list)
    career_stage: str = "emerging"
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.skill = max(1, min(100, int(self.skill)))
        self.fame = max(0, min(100, int(self.fame)))
        self.experience_points = max(0, int(self.experience_points))
        self.income = money(self.income)
        self._update_career_stage()

    def _update_career_stage(self) -> None:
        stage = "emerging"
        for threshold, key, _label in CAREER_TIERS:
            if self.experience_points >= threshold:
                stage = key
        self.career_stage = stage

    def career_label(self, lang: str = "en") -> str:
        for _threshold, key, label in CAREER_TIERS:
            if key == self.career_stage:
                return label.get(lang)
        return self.career_stage

    def earn_income(self, amount: Decimal | int | str) -> Decimal:
        """Add Decimal earnings to the artist's cumulative income."""
        payment = money(amount)
        if payment < Decimal("0.00"):
            raise ValueError("Income amount cannot be negative.")
        self.income = money(self.income + payment)
        return self.income

    def gain_experience(self, xp: int, skill_boost: int = 0, fame_boost: int = 0) -> str:
        """Advance experience, skill, fame, and career stage."""
        if xp < 0:
            raise ValueError("Experience gain must be non-negative.")
        self.experience_points += xp
        self.skill = max(1, min(100, self.skill + skill_boost))
        self.fame = max(0, min(100, self.fame + fame_boost))
        self._update_career_stage()
        return self.career_stage

    def add_relationship(self, rel: ArtisticRelationship) -> None:
        for existing in self.relationships:
            if existing.target_artist_id == rel.target_artist_id and existing.kind == rel.kind:
                existing.strength = rel.strength
                existing.notes = rel.notes
                return
        self.relationships.append(rel)

    @property
    def collaborators(self) -> List[str]:
        return [r.target_artist_id for r in self.relationships if r.kind == "collaborator"]

    @property
    def rivals(self) -> List[str]:
        return [r.target_artist_id for r in self.relationships if r.kind == "rival"]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "artist_id": self.artist_id,
            "name": self.name.to_dict(),
            "discipline": self.discipline.value,
            "skill": self.skill,
            "experience_points": self.experience_points,
            "fame": self.fame,
            "income": decimal_to_str(self.income),
            "interests": list(self.interests),
            "relationships": [r.to_dict() for r in self.relationships],
            "work_schedule": [s.to_dict() for s in self.work_schedule],
            "portfolio_works": [w.to_dict() for w in self.portfolio_works],
            "career_stage": self.career_stage,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCArtist":
        artist = cls(
            artist_id=data["artist_id"],
            name=LocalizedText.from_dict(data["name"]),
            discipline=ArtisticDiscipline(data["discipline"]),
            skill=int(data["skill"]),
            experience_points=int(data["experience_points"]),
            fame=int(data["fame"]),
            income=to_decimal(data["income"]),
            interests=list(data.get("interests", [])),
            relationships=[ArtisticRelationship.from_dict(r) for r in data.get("relationships", [])],
            work_schedule=[WorkScheduleSlot.from_dict(s) for s in data.get("work_schedule", [])],
            portfolio_works=[LocalizedText.from_dict(w) for w in data.get("portfolio_works", [])],
            career_stage=data.get("career_stage", "emerging"),
            is_blind=bool(data.get("is_blind", False)),
        )
        return artist


def collaborate(
    artist_a: NPCArtist,
    artist_b: NPCArtist,
    project_id: str,
    work_title: LocalizedText,
    venue_id: str,
    discipline: ArtisticDiscipline,
    total_fee: Decimal | int | str,
    xp_reward: int = 45,
) -> CollaborationProject:
    """Execute a mutual collaboration linking two artists, splitting Decimal fees,
    adding the fictional work to both portfolios, and advancing both careers.
    """
    payout = money(to_decimal(total_fee) / Decimal("2"))
    note = LocalizedText(
        en=f"Collaborated on '{work_title.en}'",
        fa=f"همکاری در اثر «{work_title.fa}»",
    )
    artist_a.add_relationship(ArtisticRelationship(artist_b.artist_id, "collaborator", strength=75, notes=note))
    artist_b.add_relationship(ArtisticRelationship(artist_a.artist_id, "collaborator", strength=75, notes=note))
    for artist in (artist_a, artist_b):
        artist.earn_income(payout)
        artist.gain_experience(xp_reward, skill_boost=2, fame_boost=4)
        artist.portfolio_works.append(work_title)
    return CollaborationProject(
        project_id=project_id,
        work_title=work_title,
        artist_ids=[artist_a.artist_id, artist_b.artist_id],
        venue_id=venue_id,
        discipline=discipline,
        status="premiered",
        payout_per_artist=payout,
    )


def register_rivalry(
    artist_a: NPCArtist,
    artist_b: NPCArtist,
    reason: LocalizedText,
    intensity: int = 60,
) -> None:
    """Record a creative rivalry between two NPC artists."""
    artist_a.add_relationship(ArtisticRelationship(artist_b.artist_id, "rival", strength=intensity, notes=reason))
    artist_b.add_relationship(ArtisticRelationship(artist_a.artist_id, "rival", strength=intensity, notes=reason))
