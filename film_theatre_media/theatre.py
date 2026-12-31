"""Section D: Theatre & Performing Arts module.

Covers theatre troupes, performance halls, fictional plays, director, cast,
rehearsals, set design, costume design, live shows, ticket sales (Decimal),
reviews/critics, theatre festival, puppet shows, opera, and comedy/satire shows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import SCHEMA_VERSION, decimal_str, money, parse_decimal


class PerformanceType(str, Enum):
    PLAY = "play"
    PUPPET_SHOW = "puppet_show"
    OPERA = "opera"
    COMEDY_SATIRE = "comedy_satire"


@dataclass
class TheatreTroupe:
    troupe_id: str
    name: str
    city: str
    director_name: str
    cast_names: List[str] = field(default_factory=list)
    specialty: str = PerformanceType.PLAY.value
    reputation: Decimal = field(default_factory=lambda: Decimal("50.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "troupe_id": self.troupe_id,
            "name": self.name,
            "city": self.city,
            "director_name": self.director_name,
            "cast_names": list(self.cast_names),
            "specialty": self.specialty,
            "reputation": decimal_str(self.reputation),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TheatreTroupe":
        return cls(
            troupe_id=data["troupe_id"],
            name=data["name"],
            city=data["city"],
            director_name=data["director_name"],
            cast_names=list(data.get("cast_names", [])),
            specialty=data.get("specialty", PerformanceType.PLAY.value),
            reputation=parse_decimal(data.get("reputation", "50.00")),
        )


@dataclass
class PerformanceHall:
    hall_id: str
    name: str
    capacity: int
    city: str
    has_orchestra_pit: bool = False
    accessible_seats: int = 8

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hall_id": self.hall_id,
            "name": self.name,
            "capacity": self.capacity,
            "city": self.city,
            "has_orchestra_pit": self.has_orchestra_pit,
            "accessible_seats": self.accessible_seats,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PerformanceHall":
        return cls(
            hall_id=data["hall_id"],
            name=data["name"],
            capacity=int(data["capacity"]),
            city=data["city"],
            has_orchestra_pit=bool(data.get("has_orchestra_pit", False)),
            accessible_seats=int(data.get("accessible_seats", 8)),
        )


@dataclass
class CriticReview:
    review_id: str
    critic_name: str
    score: Decimal  # 0.00 to 10.00
    summary: str
    published_date: str = "2026-03-15"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "review_id": self.review_id,
            "critic_name": self.critic_name,
            "score": decimal_str(self.score),
            "summary": self.summary,
            "published_date": self.published_date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CriticReview":
        return cls(
            review_id=data["review_id"],
            critic_name=data["critic_name"],
            score=parse_decimal(data["score"]),
            summary=data["summary"],
            published_date=data.get("published_date", "2026-03-15"),
        )


@dataclass
class LivePerformance:
    show_id: str
    production_id: str
    hall_id: str
    show_date: str
    tickets_sold: int
    revenue: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "show_id": self.show_id,
            "production_id": self.production_id,
            "hall_id": self.hall_id,
            "show_date": self.show_date,
            "tickets_sold": self.tickets_sold,
            "revenue": decimal_str(self.revenue),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LivePerformance":
        return cls(
            show_id=data["show_id"],
            production_id=data["production_id"],
            hall_id=data["hall_id"],
            show_date=data["show_date"],
            tickets_sold=int(data["tickets_sold"]),
            revenue=parse_decimal(data["revenue"]),
        )


@dataclass
class StageProduction:
    """Strictly fictional play, puppet show, opera, or comedy/satire production."""

    production_id: str
    title: str
    performance_type: str
    troupe_id: str
    director_name: str
    cast_names: List[str]
    ticket_price: Decimal
    set_design: str = "Minimalist rotating stage"
    costume_design: str = "Contemporary woven attire"
    rehearsals_completed: int = 0
    is_fictional: bool = True
    performances: List[LivePerformance] = field(default_factory=list)
    reviews: List[CriticReview] = field(default_factory=list)

    @property
    def total_tickets_sold(self) -> int:
        return sum(p.tickets_sold for p in self.performances)

    @property
    def total_revenue(self) -> Decimal:
        return money(sum((p.revenue for p in self.performances), Decimal("0.00")))

    @property
    def average_critic_score(self) -> Decimal:
        if not self.reviews:
            return Decimal("0.00")
        return money(sum((r.score for r in self.reviews), Decimal("0.00")) / Decimal(str(len(self.reviews))))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "production_id": self.production_id,
            "title": self.title,
            "performance_type": self.performance_type,
            "troupe_id": self.troupe_id,
            "director_name": self.director_name,
            "cast_names": list(self.cast_names),
            "ticket_price": decimal_str(self.ticket_price),
            "set_design": self.set_design,
            "costume_design": self.costume_design,
            "rehearsals_completed": self.rehearsals_completed,
            "is_fictional": self.is_fictional,
            "performances": [p.to_dict() for p in self.performances],
            "reviews": [r.to_dict() for r in self.reviews],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StageProduction":
        return cls(
            production_id=data["production_id"],
            title=data["title"],
            performance_type=data["performance_type"],
            troupe_id=data["troupe_id"],
            director_name=data["director_name"],
            cast_names=list(data.get("cast_names", [])),
            ticket_price=parse_decimal(data["ticket_price"]),
            set_design=data.get("set_design", "Minimalist rotating stage"),
            costume_design=data.get("costume_design", "Contemporary woven attire"),
            rehearsals_completed=int(data.get("rehearsals_completed", 0)),
            is_fictional=bool(data.get("is_fictional", True)),
            performances=[LivePerformance.from_dict(p) for p in data.get("performances", [])],
            reviews=[CriticReview.from_dict(r) for r in data.get("reviews", [])],
        )


@dataclass
class TheatreFestival:
    festival_id: str
    name: str
    season: str
    hall_id: str
    production_ids: List[str] = field(default_factory=list)
    awards: Dict[str, str] = field(default_factory=dict)  # award_name -> production_id
    pass_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "festival_id": self.festival_id,
            "name": self.name,
            "season": self.season,
            "hall_id": self.hall_id,
            "production_ids": list(self.production_ids),
            "awards": dict(self.awards),
            "pass_revenue": decimal_str(self.pass_revenue),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TheatreFestival":
        return cls(
            festival_id=data["festival_id"],
            name=data["name"],
            season=data["season"],
            hall_id=data["hall_id"],
            production_ids=list(data.get("production_ids", [])),
            awards=dict(data.get("awards", {})),
            pass_revenue=parse_decimal(data.get("pass_revenue", "0.00")),
        )


class TheatreManager:
    """Manages Section D theatre troupes, halls, stage productions, and festivals."""

    def __init__(self) -> None:
        self.troupes: Dict[str, TheatreTroupe] = {}
        self.halls: Dict[str, PerformanceHall] = {}
        self.productions: Dict[str, StageProduction] = {}
        self.festivals: Dict[str, TheatreFestival] = {}

    def register_troupe(self, troupe: TheatreTroupe) -> TheatreTroupe:
        self.troupes[troupe.troupe_id] = troupe
        return troupe

    def register_hall(self, hall: PerformanceHall) -> PerformanceHall:
        self.halls[hall.hall_id] = hall
        return hall

    def create_production(
        self,
        production_id: str,
        title: str,
        performance_type: PerformanceType | str,
        troupe_id: str,
        ticket_price: Decimal | int | float | str,
        set_design: str = "Modular painted backdrop",
        costume_design: str = "Hand-tailored stage ensemble",
        director_name: Optional[str] = None,
        cast_names: Optional[List[str]] = None,
    ) -> StageProduction:
        troupe = self.troupes[troupe_id]
        ptype = performance_type.value if isinstance(performance_type, PerformanceType) else str(performance_type)
        valid = {p.value for p in PerformanceType}
        if ptype not in valid:
            raise ValueError(f"Unsupported performance type: {ptype}")
        prod = StageProduction(
            production_id=production_id,
            title=title,
            performance_type=ptype,
            troupe_id=troupe_id,
            director_name=director_name or troupe.director_name,
            cast_names=list(cast_names if cast_names is not None else troupe.cast_names),
            ticket_price=money(ticket_price),
            set_design=set_design,
            costume_design=costume_design,
        )
        self.productions[production_id] = prod
        return prod

    def log_rehearsal(self, production_id: str, sessions: int = 1) -> int:
        prod = self.productions[production_id]
        prod.rehearsals_completed += max(1, sessions)
        return prod.rehearsals_completed

    def stage_live_show(
        self,
        show_id: str,
        production_id: str,
        hall_id: str,
        show_date: str,
        tickets_sold: int,
    ) -> LivePerformance:
        prod = self.productions[production_id]
        hall = self.halls[hall_id]
        if tickets_sold > hall.capacity:
            raise ValueError(f"Tickets sold ({tickets_sold}) exceeds hall capacity ({hall.capacity})")
        revenue = money(prod.ticket_price * Decimal(str(tickets_sold)))
        perf = LivePerformance(
            show_id=show_id,
            production_id=production_id,
            hall_id=hall_id,
            show_date=show_date,
            tickets_sold=tickets_sold,
            revenue=revenue,
        )
        prod.performances.append(perf)
        return perf

    def add_critic_review(
        self,
        production_id: str,
        review_id: str,
        critic_name: str,
        score: Decimal | int | float | str,
        summary: str,
        published_date: str = "2026-03-15",
    ) -> CriticReview:
        s_dec = money(score)
        if not (Decimal("0.00") <= s_dec <= Decimal("10.00")):
            raise ValueError("Critic score must be between 0 and 10")
        review = CriticReview(
            review_id=review_id,
            critic_name=critic_name,
            score=s_dec,
            summary=summary,
            published_date=published_date,
        )
        self.productions[production_id].reviews.append(review)
        return review

    def create_festival(
        self,
        festival_id: str,
        name: str,
        season: str,
        hall_id: str,
        production_ids: List[str],
        pass_revenue: Decimal | int | float | str = "0.00",
    ) -> TheatreFestival:
        fest = TheatreFestival(
            festival_id=festival_id,
            name=name,
            season=season,
            hall_id=hall_id,
            production_ids=list(production_ids),
            pass_revenue=money(pass_revenue),
        )
        self.festivals[festival_id] = fest
        return fest

    def grant_festival_award(self, festival_id: str, award_name: str, production_id: str) -> None:
        fest = self.festivals[festival_id]
        if production_id not in fest.production_ids:
            raise ValueError("Awarded production must be participating in the festival")
        fest.awards[award_name] = production_id

    def total_theatre_revenue(self) -> Decimal:
        show_rev = sum((p.total_revenue for p in self.productions.values()), Decimal("0.00"))
        fest_rev = sum((f.pass_revenue for f in self.festivals.values()), Decimal("0.00"))
        return money(show_rev + fest_rev)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "troupes": {k: v.to_dict() for k, v in self.troupes.items()},
            "halls": {k: v.to_dict() for k, v in self.halls.items()},
            "productions": {k: v.to_dict() for k, v in self.productions.items()},
            "festivals": {k: v.to_dict() for k, v in self.festivals.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TheatreManager":
        mgr = cls()
        mgr.troupes = {k: TheatreTroupe.from_dict(v) for k, v in data.get("troupes", {}).items()}
        mgr.halls = {k: PerformanceHall.from_dict(v) for k, v in data.get("halls", {}).items()}
        mgr.productions = {k: StageProduction.from_dict(v) for k, v in data.get("productions", {}).items()}
        mgr.festivals = {k: TheatreFestival.from_dict(v) for k, v in data.get("festivals", {}).items()}
        return mgr
