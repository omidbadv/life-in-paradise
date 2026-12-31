"""Section E: Live Performance — venues, concerts, ticketing, tours, and music festivals."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .instruments_bands import Band
from .models import LocalizedText, MusicCharacter, d_load, d_str, q_money


@dataclass
class Venue:
    """Concert or live performance venue."""

    venue_id: str
    name: LocalizedText
    city: str
    capacity: int
    booking_fee: Decimal
    acoustic_rating: int = 80

    def __post_init__(self) -> None:
        self.booking_fee = q_money(self.booking_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venue_id": self.venue_id,
            "name": self.name.to_dict(),
            "city": self.city,
            "capacity": self.capacity,
            "booking_fee": d_str(self.booking_fee),
            "acoustic_rating": self.acoustic_rating,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Venue":
        return cls(
            venue_id=str(data["venue_id"]),
            name=LocalizedText.from_dict(data["name"]),
            city=str(data["city"]),
            capacity=int(data["capacity"]),
            booking_fee=d_load(data["booking_fee"]),
            acoustic_rating=int(data.get("acoustic_rating", 80)),
        )


@dataclass
class LiveConcert:
    """A scheduled or executed live concert event."""

    concert_id: str
    title: str
    artist_id: str
    band_id: Optional[str]
    venue_id: str
    event_date: str
    setlist_track_ids: List[str]
    ticket_price: Decimal
    venue_fee: Decimal
    promotion_budget: Decimal = field(default_factory=lambda: Decimal("0.00"))
    crew_budget: Decimal = field(default_factory=lambda: Decimal("0.00"))
    tickets_sold: int = 0
    attendance: int = 0
    audience_mood: int = 70
    gross_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    net_profit: Decimal = field(default_factory=lambda: Decimal("0.00"))
    performance_quality: int = 0
    fame_gained: int = 0
    executed: bool = False

    def __post_init__(self) -> None:
        self.ticket_price = q_money(self.ticket_price)
        self.venue_fee = q_money(self.venue_fee)
        self.promotion_budget = q_money(self.promotion_budget)
        self.crew_budget = q_money(self.crew_budget)
        self.gross_revenue = q_money(self.gross_revenue)
        self.net_profit = q_money(self.net_profit)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "concert_id": self.concert_id,
            "title": self.title,
            "artist_id": self.artist_id,
            "band_id": self.band_id,
            "venue_id": self.venue_id,
            "event_date": self.event_date,
            "setlist_track_ids": list(self.setlist_track_ids),
            "ticket_price": d_str(self.ticket_price),
            "venue_fee": d_str(self.venue_fee),
            "promotion_budget": d_str(self.promotion_budget),
            "crew_budget": d_str(self.crew_budget),
            "tickets_sold": self.tickets_sold,
            "attendance": self.attendance,
            "audience_mood": self.audience_mood,
            "gross_revenue": d_str(self.gross_revenue),
            "net_profit": d_str(self.net_profit),
            "performance_quality": self.performance_quality,
            "fame_gained": self.fame_gained,
            "executed": self.executed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LiveConcert":
        return cls(
            concert_id=str(data["concert_id"]),
            title=str(data["title"]),
            artist_id=str(data["artist_id"]),
            band_id=data.get("band_id"),
            venue_id=str(data["venue_id"]),
            event_date=str(data["event_date"]),
            setlist_track_ids=[str(t) for t in data.get("setlist_track_ids", [])],
            ticket_price=d_load(data["ticket_price"]),
            venue_fee=d_load(data["venue_fee"]),
            promotion_budget=d_load(data.get("promotion_budget", "0.00")),
            crew_budget=d_load(data.get("crew_budget", "0.00")),
            tickets_sold=int(data.get("tickets_sold", 0)),
            attendance=int(data.get("attendance", 0)),
            audience_mood=int(data.get("audience_mood", 70)),
            gross_revenue=d_load(data.get("gross_revenue", "0.00")),
            net_profit=d_load(data.get("net_profit", "0.00")),
            performance_quality=int(data.get("performance_quality", 0)),
            fame_gained=int(data.get("fame_gained", 0)),
            executed=bool(data.get("executed", False)),
        )


@dataclass
class TourOrFestival:
    """City tour, intercity tour, or music festival with Decimal budget and revenue."""

    event_id: str
    name: str
    event_type: str  # "city_tour" | "intercity_tour" | "music_festival"
    artist_id: str
    cities: List[str]
    budget: Decimal
    concert_ids: List[str] = field(default_factory=list)
    total_gross_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    net_profit: Decimal = field(default_factory=lambda: Decimal("0.00"))
    status: str = "planned"

    def __post_init__(self) -> None:
        if self.event_type not in ("city_tour", "intercity_tour", "music_festival"):
            raise ValueError(f"Unsupported event_type: {self.event_type}")
        self.budget = q_money(self.budget)
        self.total_gross_revenue = q_money(self.total_gross_revenue)
        self.net_profit = q_money(self.net_profit)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "name": self.name,
            "event_type": self.event_type,
            "artist_id": self.artist_id,
            "cities": list(self.cities),
            "budget": d_str(self.budget),
            "concert_ids": list(self.concert_ids),
            "total_gross_revenue": d_str(self.total_gross_revenue),
            "net_profit": d_str(self.net_profit),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TourOrFestival":
        return cls(
            event_id=str(data["event_id"]),
            name=str(data["name"]),
            event_type=str(data["event_type"]),
            artist_id=str(data["artist_id"]),
            cities=[str(c) for c in data.get("cities", [])],
            budget=d_load(data["budget"]),
            concert_ids=[str(c) for c in data.get("concert_ids", [])],
            total_gross_revenue=d_load(data.get("total_gross_revenue", "0.00")),
            net_profit=d_load(data.get("net_profit", "0.00")),
            status=str(data.get("status", "planned")),
        )


def _default_venues() -> Dict[str, Venue]:
    return {
        "venue_cultural_hall": Venue(
            "venue_cultural_hall",
            LocalizedText("Paradise Cultural Hall", "تالار فرهنگی بهشت"),
            "Paradise City",
            capacity=200,
            booking_fee=Decimal("320.00"),
            acoustic_rating=84,
        ),
        "venue_grand_theater": Venue(
            "venue_grand_theater",
            LocalizedText("Grand Symphony Theater", "تئاتر بزرگ سمفونی"),
            "Paradise City",
            capacity=800,
            booking_fee=Decimal("950.00"),
            acoustic_rating=94,
        ),
        "venue_coastal_arena": Venue(
            "venue_coastal_arena",
            LocalizedText("Coastal Festival Arena", "مجموعه جشنواره ساحلی"),
            "Harbor Bay",
            capacity=2000,
            booking_fee=Decimal("1800.00"),
            acoustic_rating=88,
        ),
    }


@dataclass
class LivePerformanceSystem:
    """Manages venues, concert scheduling, promotion, ticketing, execution, tours, and festivals."""

    venues: Dict[str, Venue] = field(default_factory=_default_venues)
    concerts: Dict[str, LiveConcert] = field(default_factory=dict)
    tours_and_festivals: Dict[str, TourOrFestival] = field(default_factory=dict)

    def book_concert(
        self,
        character: MusicCharacter,
        title: str,
        venue_id: str,
        event_date: str,
        setlist_track_ids: List[str],
        ticket_price: Decimal,
        band_id: Optional[str] = None,
        promotion_budget: Decimal = Decimal("100.00"),
        crew_budget: Decimal = Decimal("150.00"),
    ) -> LiveConcert:
        if not setlist_track_ids:
            raise ValueError("Setlist must contain at least one licensed/fictional track.")
        venue = self.venues[venue_id]
        promo = q_money(promotion_budget)
        crew = q_money(crew_budget)
        total_upfront = q_money(venue.booking_fee + promo + crew)
        character.debit(total_upfront)

        concert_id = f"cnc_{len(self.concerts) + 1}"
        concert = LiveConcert(
            concert_id=concert_id,
            title=title,
            artist_id=character.character_id,
            band_id=band_id,
            venue_id=venue_id,
            event_date=event_date,
            setlist_track_ids=list(setlist_track_ids),
            ticket_price=q_money(ticket_price),
            venue_fee=venue.booking_fee,
            promotion_budget=promo,
            crew_budget=crew,
        )
        self.concerts[concert_id] = concert
        return concert

    def sell_tickets(self, concert_id: str, count: int) -> Decimal:
        concert = self.concerts[concert_id]
        venue = self.venues[concert.venue_id]
        if count <= 0:
            raise ValueError("Ticket count must be positive.")
        allowed = max(0, venue.capacity - concert.tickets_sold)
        sold = min(count, allowed)
        concert.tickets_sold += sold
        revenue = q_money(Decimal(sold) * concert.ticket_price)
        concert.gross_revenue = q_money(concert.gross_revenue + revenue)
        return revenue

    def rehearse_for_concert(self, band: Band, intensity: int = 12) -> int:
        return band.rehearse(intensity)

    def execute_concert(
        self,
        character: MusicCharacter,
        concert_id: str,
        band: Optional[Band] = None,
    ) -> LiveConcert:
        """Execute live show, compute performance quality, audience mood, fame, and net profit."""
        concert = self.concerts[concert_id]
        if concert.executed:
            raise ValueError(f"Concert {concert_id} was already executed.")
        venue = self.venues[concert.venue_id]

        if concert.tickets_sold == 0:
            auto_demand = min(
                venue.capacity,
                int(venue.capacity * 0.45) + int(concert.promotion_budget / Decimal("5")),
            )
            self.sell_tickets(concert_id, max(10, auto_demand))

        concert.attendance = concert.tickets_sold
        skill_base = max(
            character.get_skill("instrument_performance"),
            character.get_skill("vocal_performance"),
            character.get_skill("stage_presence"),
        )
        band_bonus = (band.cohesion // 5) if band else 5
        venue_bonus = venue.acoustic_rating // 10
        promo_bonus = min(10, int(concert.promotion_budget / Decimal("50")))
        quality = min(100, 35 + skill_base // 2 + band_bonus + venue_bonus + promo_bonus)
        concert.performance_quality = quality
        concert.audience_mood = min(100, 45 + quality // 2)

        costs = q_money(concert.venue_fee + concert.promotion_budget + concert.crew_budget)
        concert.net_profit = q_money(concert.gross_revenue - costs)
        if concert.gross_revenue > Decimal("0.00"):
            character.credit(concert.gross_revenue)

        fame_gain = max(3, quality // 8 + concert.attendance // 40)
        concert.fame_gained = fame_gain
        character.fame = min(1000, character.fame + fame_gain)
        if band:
            band.fame = min(1000, band.fame + fame_gain)
        concert.executed = True
        return concert

    def schedule_tour_or_festival(
        self,
        character: MusicCharacter,
        name: str,
        event_type: str,
        cities: List[str],
        budget: Decimal,
        concert_ids: Optional[List[str]] = None,
    ) -> TourOrFestival:
        amt = q_money(budget)
        character.debit(amt)
        event_id = f"ev_{event_type}_{len(self.tours_and_festivals) + 1}"
        event = TourOrFestival(
            event_id=event_id,
            name=name,
            event_type=event_type,
            artist_id=character.character_id,
            cities=list(cities),
            budget=amt,
            concert_ids=list(concert_ids or []),
        )
        self.tours_and_festivals[event_id] = event
        return event

    def complete_tour_or_festival(
        self,
        character: MusicCharacter,
        event_id: str,
        gross_revenue: Decimal,
    ) -> TourOrFestival:
        event = self.tours_and_festivals[event_id]
        rev = q_money(gross_revenue)
        event.total_gross_revenue = rev
        event.net_profit = q_money(rev - event.budget)
        event.status = "completed"
        character.credit(rev)
        fame_bonus = 10 if event.event_type == "city_tour" else (20 if event.event_type == "intercity_tour" else 30)
        character.fame = min(1000, character.fame + fame_bonus)
        return event

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venues": {k: v.to_dict() for k, v in self.venues.items()},
            "concerts": {k: v.to_dict() for k, v in self.concerts.items()},
            "tours_and_festivals": {
                k: v.to_dict() for k, v in self.tours_and_festivals.items()
            },
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LivePerformanceSystem":
        return cls(
            venues={k: Venue.from_dict(v) for k, v in data.get("venues", _default_venues()).items()},
            concerts={k: LiveConcert.from_dict(v) for k, v in data.get("concerts", {}).items()},
            tours_and_festivals={
                k: TourOrFestival.from_dict(v)
                for k, v in data.get("tours_and_festivals", {}).items()
            },
        )
