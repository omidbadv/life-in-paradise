"""Section B: Museums & Galleries — 7 museum types, 5 gallery types, tours, tickets, archive."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import CulturalInfrastructureAdapter
from .models import ZERO, dec_str, require_positive, to_decimal
from .visual_arts import Artwork


class MuseumType(str, Enum):
    """The 7 museum categories."""

    HISTORY = "history"
    ART = "art"
    TECHNOLOGY = "technology"
    SCIENCE = "science"
    LOCAL_CULTURE = "local_culture"
    TRANSPORT = "transport"
    MUSIC = "music"


class GalleryType(str, Enum):
    """The 5 gallery / exhibition categories."""

    PAINTING = "painting"
    SCULPTURE = "sculpture"
    PHOTOGRAPHY = "photography"
    DIGITAL_ART = "digital_art"
    HANDICRAFTS = "handicrafts"


@dataclass
class GuidedTour:
    """Guided tour hosted by a museum or gallery."""

    tour_id: str
    venue_id: str
    guide_name: str
    title: str
    language: str
    ticket_price: Decimal
    capacity: int = 20
    booked_count: int = 0

    def __post_init__(self) -> None:
        self.ticket_price = require_positive(self.ticket_price, "tour ticket price")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tour_id": self.tour_id,
            "venue_id": self.venue_id,
            "guide_name": self.guide_name,
            "title": self.title,
            "language": self.language,
            "ticket_price": dec_str(self.ticket_price),
            "capacity": self.capacity,
            "booked_count": self.booked_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GuidedTour":
        return cls(
            tour_id=data["tour_id"],
            venue_id=data["venue_id"],
            guide_name=data["guide_name"],
            title=data["title"],
            language=data.get("language", "en"),
            ticket_price=to_decimal(data["ticket_price"]),
            capacity=int(data.get("capacity", 20)),
            booked_count=int(data.get("booked_count", 0)),
        )


@dataclass
class OpeningEvent:
    """Exhibition or museum opening event."""

    event_id: str
    venue_id: str
    title: str
    date_label: str
    ticket_price: Decimal
    attendees: int = 0
    revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))

    def __post_init__(self) -> None:
        self.ticket_price = to_decimal(self.ticket_price)
        self.revenue = to_decimal(self.revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "venue_id": self.venue_id,
            "title": self.title,
            "date_label": self.date_label,
            "ticket_price": dec_str(self.ticket_price),
            "attendees": self.attendees,
            "revenue": dec_str(self.revenue),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OpeningEvent":
        return cls(
            event_id=data["event_id"],
            venue_id=data["venue_id"],
            title=data["title"],
            date_label=data["date_label"],
            ticket_price=to_decimal(data["ticket_price"]),
            attendees=int(data.get("attendees", 0)),
            revenue=to_decimal(data.get("revenue", "0.00")),
        )


@dataclass
class MuseumOrGallery:
    """A museum (7 types) or gallery (5 types) with ticket sales and archive."""

    venue_id: str
    name: str
    is_museum: bool
    category: str  # MuseumType.value or GalleryType.value
    guide_text: str
    ticket_price: Decimal
    capacity: int = 120
    tickets_sold: int = 0
    ticket_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    exhibited_artwork_ids: List[str] = field(default_factory=list)
    archive_records: List[Dict[str, Any]] = field(default_factory=list)
    audio_guide_languages: List[str] = field(default_factory=lambda: ["en", "fa"])

    def __post_init__(self) -> None:
        self.ticket_price = require_positive(self.ticket_price, "venue ticket price")
        self.ticket_revenue = to_decimal(self.ticket_revenue)

    def sell_tickets(self, quantity: int = 1) -> Decimal:
        if quantity <= 0:
            raise ValueError("Ticket quantity must be positive")
        sale = to_decimal(self.ticket_price * quantity)
        self.tickets_sold += quantity
        self.ticket_revenue = to_decimal(self.ticket_revenue + sale)
        return sale

    def exhibit_artwork(self, artwork: Artwork) -> None:
        if artwork.artwork_id not in self.exhibited_artwork_ids:
            self.exhibited_artwork_ids.append(artwork.artwork_id)
        artwork.on_public_display = True
        artwork.display_venue_id = self.venue_id
        artwork.fame = min(100.0, artwork.fame + 6.0)
        self.archive_records.append(
            {
                "artwork_id": artwork.artwork_id,
                "title": artwork.title,
                "artist_id": artwork.artist_id,
                "style": artwork.style,
                "description": artwork.description,
                "status": "exhibited",
            }
        )

    def archive_artwork(self, artwork: Artwork, condition_note: str = "Stable") -> None:
        self.archive_records.append(
            {
                "artwork_id": artwork.artwork_id,
                "title": artwork.title,
                "artist_id": artwork.artist_id,
                "style": artwork.style,
                "description": artwork.description,
                "condition_note": condition_note,
                "status": "archived",
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venue_id": self.venue_id,
            "name": self.name,
            "is_museum": self.is_museum,
            "category": self.category,
            "guide_text": self.guide_text,
            "ticket_price": dec_str(self.ticket_price),
            "capacity": self.capacity,
            "tickets_sold": self.tickets_sold,
            "ticket_revenue": dec_str(self.ticket_revenue),
            "exhibited_artwork_ids": list(self.exhibited_artwork_ids),
            "archive_records": list(self.archive_records),
            "audio_guide_languages": list(self.audio_guide_languages),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MuseumOrGallery":
        return cls(
            venue_id=data["venue_id"],
            name=data["name"],
            is_museum=bool(data["is_museum"]),
            category=data["category"],
            guide_text=data.get("guide_text", ""),
            ticket_price=to_decimal(data["ticket_price"]),
            capacity=int(data.get("capacity", 120)),
            tickets_sold=int(data.get("tickets_sold", 0)),
            ticket_revenue=to_decimal(data.get("ticket_revenue", "0.00")),
            exhibited_artwork_ids=list(data.get("exhibited_artwork_ids", [])),
            archive_records=list(data.get("archive_records", [])),
            audio_guide_languages=list(data.get("audio_guide_languages", ["en", "fa"])),
        )


class MuseumsAndGalleriesSystem:
    """Manages museums, galleries, guided tours, ticket sales, and opening events."""

    def __init__(self, cultural_adapter: Optional[CulturalInfrastructureAdapter] = None) -> None:
        self.venues: Dict[str, MuseumOrGallery] = {}
        self.tours: Dict[str, GuidedTour] = {}
        self.opening_events: Dict[str, OpeningEvent] = {}
        self.cultural_adapter = cultural_adapter

    def register_museum(
        self,
        venue_id: str,
        name: str,
        museum_type: MuseumType,
        guide_text: str,
        ticket_price: Decimal,
        capacity: int = 200,
    ) -> MuseumOrGallery:
        venue = MuseumOrGallery(
            venue_id=venue_id,
            name=name,
            is_museum=True,
            category=museum_type.value,
            guide_text=guide_text,
            ticket_price=ticket_price,
            capacity=capacity,
        )
        self.venues[venue_id] = venue
        if self.cultural_adapter:
            self.cultural_adapter.register_venue(venue_id, name, f"museum:{museum_type.value}", capacity)
        return venue

    def register_gallery(
        self,
        venue_id: str,
        name: str,
        gallery_type: GalleryType,
        guide_text: str,
        ticket_price: Decimal,
        capacity: int = 80,
    ) -> MuseumOrGallery:
        venue = MuseumOrGallery(
            venue_id=venue_id,
            name=name,
            is_museum=False,
            category=gallery_type.value,
            guide_text=guide_text,
            ticket_price=ticket_price,
            capacity=capacity,
        )
        self.venues[venue_id] = venue
        if self.cultural_adapter:
            self.cultural_adapter.register_venue(venue_id, name, f"gallery:{gallery_type.value}", capacity)
        return venue

    def schedule_guided_tour(
        self,
        tour_id: str,
        venue_id: str,
        guide_name: str,
        title: str,
        language: str,
        ticket_price: Decimal,
        capacity: int = 20,
    ) -> GuidedTour:
        if venue_id not in self.venues:
            raise KeyError(f"Unknown venue: {venue_id}")
        tour = GuidedTour(
            tour_id=tour_id,
            venue_id=venue_id,
            guide_name=guide_name,
            title=title,
            language=language,
            ticket_price=ticket_price,
            capacity=capacity,
        )
        self.tours[tour_id] = tour
        return tour

    def book_tour(self, tour_id: str, guests: int = 1) -> Decimal:
        tour = self.tours[tour_id]
        if guests <= 0:
            raise ValueError("Guests must be positive")
        if tour.booked_count + guests > tour.capacity:
            raise ValueError(f"Tour {tour_id} lacks capacity")
        tour.booked_count += guests
        venue = self.venues[tour.venue_id]
        revenue = to_decimal(tour.ticket_price * guests)
        venue.ticket_revenue = to_decimal(venue.ticket_revenue + revenue)
        venue.tickets_sold += guests
        return revenue

    def host_opening_event(
        self,
        event_id: str,
        venue_id: str,
        title: str,
        date_label: str,
        ticket_price: Decimal,
        attendees: int,
    ) -> OpeningEvent:
        venue = self.venues[venue_id]
        price = to_decimal(ticket_price)
        revenue = to_decimal(price * max(0, attendees))
        event = OpeningEvent(
            event_id=event_id,
            venue_id=venue_id,
            title=title,
            date_label=date_label,
            ticket_price=price,
            attendees=attendees,
            revenue=revenue,
        )
        self.opening_events[event_id] = event
        venue.ticket_revenue = to_decimal(venue.ticket_revenue + revenue)
        venue.tickets_sold += max(0, attendees)
        if self.cultural_adapter:
            self.cultural_adapter.publish_event(event_id, venue_id, title, price)
        return event

    def total_ticket_revenue(self) -> Decimal:
        total = ZERO
        for venue in self.venues.values():
            total = to_decimal(total + venue.ticket_revenue)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venues": {k: v.to_dict() for k, v in self.venues.items()},
            "tours": {k: v.to_dict() for k, v in self.tours.items()},
            "opening_events": {k: v.to_dict() for k, v in self.opening_events.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MuseumsAndGalleriesSystem":
        sys = cls()
        for k, v in data.get("venues", {}).items():
            sys.venues[k] = MuseumOrGallery.from_dict(v)
        for k, v in data.get("tours", {}).items():
            sys.tours[k] = GuidedTour.from_dict(v)
        for k, v in data.get("opening_events", {}).items():
            sys.opening_events[k] = OpeningEvent.from_dict(v)
        return sys
