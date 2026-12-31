"""Section E: Digital Entertainment & Gaming Clubs.

Covers 7 game categories:
1. puzzle
2. digital_board_games
3. fictional_racing
4. sports
5. adventure
6. management
7. music_games

Plus digital competitions, gaming events, gaming clubs, friendly NPC matches,
rankings, and fictional awards.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from .core import Character

GAME_CATEGORIES: Tuple[str, ...] = (
    "puzzle",
    "digital_board_games",
    "fictional_racing",
    "sports",
    "adventure",
    "management",
    "music_games",
)

CATEGORY_LABELS: Dict[str, Dict[str, str]] = {
    "puzzle": {"en": "Puzzle", "fa": "معمایی"},
    "digital_board_games": {"en": "Digital Board Games", "fa": "بازی رومیزی دیجیتال"},
    "fictional_racing": {"en": "Fictional Racing", "fa": "مسابقه تخیلی"},
    "sports": {"en": "Sports", "fa": "ورزشی"},
    "adventure": {"en": "Adventure", "fa": "ماجراجویی"},
    "management": {"en": "Management", "fa": "مدیریتی"},
    "music_games": {"en": "Music Games", "fa": "بازی موسیقی"},
}


@dataclass
class ClubMember(Character):
    """Member of a gaming club (sighted by default: is_blind=False)."""

    points: int = 0
    wins: int = 0
    losses: int = 0
    favorite_category: str = "puzzle"

    def __post_init__(self) -> None:
        if self.favorite_category not in GAME_CATEGORIES:
            raise ValueError(f"Unknown game category: {self.favorite_category!r}")

    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update(
            {
                "points": self.points,
                "wins": self.wins,
                "losses": self.losses,
                "favorite_category": self.favorite_category,
            }
        )
        return base

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClubMember":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            accessibility_notes=data.get("accessibility_notes", ""),
            points=int(data.get("points", 0)),
            wins=int(data.get("wins", 0)),
            losses=int(data.get("losses", 0)),
            favorite_category=data.get("favorite_category", "puzzle"),
        )


@dataclass
class FriendlyMatch:
    """Record of a friendly NPC match inside a gaming club."""

    match_id: str
    category: str
    player_a_id: str
    player_b_id: str
    winner_id: str
    score_summary: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "match_id": self.match_id,
            "category": self.category,
            "player_a_id": self.player_a_id,
            "player_b_id": self.player_b_id,
            "winner_id": self.winner_id,
            "score_summary": self.score_summary,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FriendlyMatch":
        return cls(**data)


@dataclass
class GamingEvent:
    """Digital competition or community gaming event."""

    event_id: str
    name: str
    category: str
    event_type: str  # "competition" | "showcase" | "club_night"
    participants: List[str] = field(default_factory=list)
    winner_id: str = ""
    award_title: str = ""

    def __post_init__(self) -> None:
        if self.category not in GAME_CATEGORIES:
            raise ValueError(f"Unknown game category: {self.category!r}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "name": self.name,
            "category": self.category,
            "event_type": self.event_type,
            "participants": list(self.participants),
            "winner_id": self.winner_id,
            "award_title": self.award_title,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GamingEvent":
        return cls(
            event_id=data["event_id"],
            name=data["name"],
            category=data["category"],
            event_type=data["event_type"],
            participants=list(data.get("participants", [])),
            winner_id=data.get("winner_id", ""),
            award_title=data.get("award_title", ""),
        )


@dataclass
class GamingAward:
    """Fictional industry or club award."""

    award_id: str
    title: str
    category: str
    recipient_name: str
    year: int = 2026

    def to_dict(self) -> Dict[str, Any]:
        return {
            "award_id": self.award_id,
            "title": self.title,
            "category": self.category,
            "recipient_name": self.recipient_name,
            "year": self.year,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GamingAward":
        return cls(**data)


@dataclass
class GamingClub:
    """Community gaming club hosting friendly NPC matches, events, rankings, and awards."""

    club_id: str
    name: str
    city: str
    members: Dict[str, ClubMember] = field(default_factory=dict)
    matches: List[FriendlyMatch] = field(default_factory=list)
    events: List[GamingEvent] = field(default_factory=list)
    awards: List[GamingAward] = field(default_factory=list)

    def add_member(self, member: ClubMember) -> ClubMember:
        self.members[member.character_id] = member
        return member

    def record_friendly_match(
        self,
        match_id: str,
        category: str,
        player_a_id: str,
        player_b_id: str,
        winner_id: str,
        score_summary: str,
    ) -> FriendlyMatch:
        if category not in GAME_CATEGORIES:
            raise ValueError(f"Unknown game category: {category!r}")
        if winner_id not in (player_a_id, player_b_id):
            raise ValueError("Winner must be one of the two match participants.")
        loser_id = player_b_id if winner_id == player_a_id else player_a_id
        self.members[winner_id].wins += 1
        self.members[winner_id].points += 3
        self.members[loser_id].losses += 1
        self.members[loser_id].points += 1
        match = FriendlyMatch(
            match_id=match_id,
            category=category,
            player_a_id=player_a_id,
            player_b_id=player_b_id,
            winner_id=winner_id,
            score_summary=score_summary,
        )
        self.matches.append(match)
        return match

    def rankings(self) -> List[Dict[str, Any]]:
        ordered = sorted(
            self.members.values(),
            key=lambda m: (m.points, m.wins, -m.losses),
            reverse=True,
        )
        return [
            {
                "rank": idx,
                "character_id": m.character_id,
                "name": m.name,
                "points": m.points,
                "wins": m.wins,
                "losses": m.losses,
                "favorite_category": m.favorite_category,
            }
            for idx, m in enumerate(ordered, start=1)
        ]

    def host_event(self, event: GamingEvent) -> GamingEvent:
        self.events.append(event)
        if event.winner_id and event.winner_id in self.members:
            self.members[event.winner_id].points += 5
            if event.award_title:
                self.awards.append(
                    GamingAward(
                        award_id=f"awd_{len(self.awards) + 1:03d}",
                        title=event.award_title,
                        category=event.category,
                        recipient_name=self.members[event.winner_id].name,
                    )
                )
        return event

    def grant_award(self, award: GamingAward) -> GamingAward:
        self.awards.append(award)
        return award

    def to_dict(self) -> Dict[str, Any]:
        return {
            "club_id": self.club_id,
            "name": self.name,
            "city": self.city,
            "members": {cid: m.to_dict() for cid, m in self.members.items()},
            "matches": [m.to_dict() for m in self.matches],
            "events": [e.to_dict() for e in self.events],
            "awards": [a.to_dict() for a in self.awards],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GamingClub":
        return cls(
            club_id=data["club_id"],
            name=data["name"],
            city=data["city"],
            members={cid: ClubMember.from_dict(m) for cid, m in data.get("members", {}).items()},
            matches=[FriendlyMatch.from_dict(m) for m in data.get("matches", [])],
            events=[GamingEvent.from_dict(e) for e in data.get("events", [])],
            awards=[GamingAward.from_dict(a) for a in data.get("awards", [])],
        )
