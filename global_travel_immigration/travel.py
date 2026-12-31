"""Section A: International Travel System (strictly fictional in-world)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .models import CitizenProfile, dec_str, to_decimal

TRANSPORT_MODES: Dict[str, Dict[str, Decimal]] = {
    "air": {"speed_kmh": Decimal("820.00"), "cost_per_km": Decimal("0.22"), "base_fee": Decimal("65.00")},
    "sea": {"speed_kmh": Decimal("42.00"), "cost_per_km": Decimal("0.11"), "base_fee": Decimal("40.00")},
    "rail": {"speed_kmh": Decimal("180.00"), "cost_per_km": Decimal("0.14"), "base_fee": Decimal("25.00")},
    "road": {"speed_kmh": Decimal("85.00"), "cost_per_km": Decimal("0.09"), "base_fee": Decimal("15.00")},
}


def _estimate_distance_km(a: tuple[float, float], b: tuple[float, float]) -> Decimal:
    lat1, lon1 = a
    lat2, lon2 = b
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    dist = 2 * r * math.asin(min(1.0, math.sqrt(h)))
    return to_decimal(max(dist, 120.0))


@dataclass
class TravelTicket:
    ticket_id: str
    citizen_id: str
    origin_city_id: str
    destination_city_id: str
    mode: str
    cost: Decimal
    currency: str
    travel_hours: Decimal
    departure_day: int
    arrival_day: int
    purpose: str = "tourism"
    status: str = "booked"

    def __post_init__(self) -> None:
        self.cost = to_decimal(self.cost)
        self.travel_hours = to_decimal(self.travel_hours)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "citizen_id": self.citizen_id,
            "origin_city_id": self.origin_city_id,
            "destination_city_id": self.destination_city_id,
            "mode": self.mode,
            "cost": dec_str(self.cost),
            "currency": self.currency,
            "travel_hours": dec_str(self.travel_hours),
            "departure_day": self.departure_day,
            "arrival_day": self.arrival_day,
            "purpose": self.purpose,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TravelTicket":
        return cls(
            ticket_id=str(data["ticket_id"]),
            citizen_id=str(data["citizen_id"]),
            origin_city_id=str(data["origin_city_id"]),
            destination_city_id=str(data["destination_city_id"]),
            mode=str(data["mode"]),
            cost=to_decimal(data["cost"]),
            currency=str(data["currency"]),
            travel_hours=to_decimal(data["travel_hours"]),
            departure_day=int(data["departure_day"]),
            arrival_day=int(data["arrival_day"]),
            purpose=str(data.get("purpose", "tourism")),
            status=str(data.get("status", "booked")),
        )


@dataclass
class AccommodationBooking:
    booking_id: str
    citizen_id: str
    city_id: str
    property_name: str
    nights: int
    nightly_rate: Decimal
    total_cost: Decimal
    currency: str
    check_in_day: int

    def __post_init__(self) -> None:
        self.nightly_rate = to_decimal(self.nightly_rate)
        self.total_cost = to_decimal(self.total_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "citizen_id": self.citizen_id,
            "city_id": self.city_id,
            "property_name": self.property_name,
            "nights": self.nights,
            "nightly_rate": dec_str(self.nightly_rate),
            "total_cost": dec_str(self.total_cost),
            "currency": self.currency,
            "check_in_day": self.check_in_day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AccommodationBooking":
        return cls(
            booking_id=str(data["booking_id"]),
            citizen_id=str(data["citizen_id"]),
            city_id=str(data["city_id"]),
            property_name=str(data["property_name"]),
            nights=int(data["nights"]),
            nightly_rate=to_decimal(data["nightly_rate"]),
            total_cost=to_decimal(data["total_cost"]),
            currency=str(data["currency"]),
            check_in_day=int(data["check_in_day"]),
        )


@dataclass
class Itinerary:
    itinerary_id: str
    citizen_id: str
    destination_city_id: str
    purpose: str
    ticket_id: Optional[str] = None
    booking_id: Optional[str] = None
    activities: List[str] = field(default_factory=list)
    linked_job_id: Optional[str] = None
    tourism_score: Decimal = field(default_factory=lambda: Decimal("0.00"))
    saved_day: int = 0

    def __post_init__(self) -> None:
        self.tourism_score = to_decimal(self.tourism_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "itinerary_id": self.itinerary_id,
            "citizen_id": self.citizen_id,
            "destination_city_id": self.destination_city_id,
            "purpose": self.purpose,
            "ticket_id": self.ticket_id,
            "booking_id": self.booking_id,
            "activities": list(self.activities),
            "linked_job_id": self.linked_job_id,
            "tourism_score": dec_str(self.tourism_score),
            "saved_day": self.saved_day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Itinerary":
        return cls(
            itinerary_id=str(data["itinerary_id"]),
            citizen_id=str(data["citizen_id"]),
            destination_city_id=str(data["destination_city_id"]),
            purpose=str(data["purpose"]),
            ticket_id=data.get("ticket_id"),
            booking_id=data.get("booking_id"),
            activities=list(data.get("activities", [])),
            linked_job_id=data.get("linked_job_id"),
            tourism_score=to_decimal(data.get("tourism_score", "0.00")),
            saved_day=int(data.get("saved_day", 0)),
        )


@dataclass
class EntryExitStamp:
    stamp_id: str
    citizen_id: str
    country_id: str
    city_id: str
    direction: str  # "entry" or "exit"
    day: int
    local_time_iso: str
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stamp_id": self.stamp_id,
            "citizen_id": self.citizen_id,
            "country_id": self.country_id,
            "city_id": self.city_id,
            "direction": self.direction,
            "day": self.day,
            "local_time_iso": self.local_time_iso,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EntryExitStamp":
        return cls(
            stamp_id=str(data["stamp_id"]),
            citizen_id=str(data["citizen_id"]),
            country_id=str(data["country_id"]),
            city_id=str(data["city_id"]),
            direction=str(data["direction"]),
            day=int(data["day"]),
            local_time_iso=str(data["local_time_iso"]),
            note=str(data.get("note", "")),
        )


@dataclass
class TravelMemory:
    memory_id: str
    citizen_id: str
    city_id: str
    title: str
    description: str
    day: int
    mood_bonus: int = 5

    def to_dict(self) -> Dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "citizen_id": self.citizen_id,
            "city_id": self.city_id,
            "title": self.title,
            "description": self.description,
            "day": self.day,
            "mood_bonus": self.mood_bonus,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TravelMemory":
        return cls(
            memory_id=str(data["memory_id"]),
            citizen_id=str(data["citizen_id"]),
            city_id=str(data["city_id"]),
            title=str(data["title"]),
            description=str(data["description"]),
            day=int(data["day"]),
            mood_bonus=int(data.get("mood_bonus", 5)),
        )


class TravelSystem:
    """Manages trip planning, quotes, bookings, stamps, history, and memories."""

    def __init__(
        self,
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> None:
        self.world = world
        self.diplomacy = diplomacy
        self.tickets: List[TravelTicket] = []
        self.bookings: List[AccommodationBooking] = []
        self.itineraries: List[Itinerary] = []
        self.stamps: List[EntryExitStamp] = []
        self.memories: List[TravelMemory] = []
        self.tourism_revenue_by_city: Dict[str, Decimal] = {}
        self._seq = 1

    def _next_id(self, prefix: str) -> str:
        val = f"{prefix}-{self._seq:04d}"
        self._seq += 1
        return val

    def search_destinations(self, query: str, locale: str = "en") -> List[Dict[str, Any]]:
        return self.world.search_destinations(query, locale=locale)

    def get_local_time(self, city_id: str, utc_dt: Optional[datetime] = None) -> Dict[str, Any]:
        return self.world.local_time_for_city(city_id, utc_dt=utc_dt)

    def compare_transport_modes(
        self,
        origin_city_id: str,
        destination_city_id: str,
    ) -> List[Dict[str, Any]]:
        orig = self.world.get_city(origin_city_id)
        dest = self.world.get_city(destination_city_id)
        dist_km = _estimate_distance_km(orig.coordinates, dest.coordinates)
        ease = self.diplomacy.travel_ease_modifier(orig.country_id, dest.country_id)
        discount = Decimal("1.00") - to_decimal(max(0.0, min(0.30, ease * 0.4)))

        quotes: List[Dict[str, Any]] = []
        for mode, spec in TRANSPORT_MODES.items():
            hours = to_decimal(dist_km / spec["speed_kmh"])
            raw_cost = spec["base_fee"] + (dist_km * spec["cost_per_km"])
            cost = to_decimal(raw_cost * discount)
            quotes.append({
                "mode": mode,
                "distance_km": dec_str(dist_km),
                "travel_hours": dec_str(hours),
                "cost": dec_str(cost),
                "currency": orig.currency,
                "estimated_days": max(1, int(math.ceil(float(hours) / 14.0))),
            })
        quotes.sort(key=lambda q: Decimal(q["cost"]))
        return quotes

    def book_ticket(
        self,
        citizen: CitizenProfile,
        destination_city_id: str,
        mode: str = "air",
        departure_day: int = 1,
        purpose: str = "tourism",
    ) -> TravelTicket:
        mode = mode.lower()
        if mode not in TRANSPORT_MODES:
            raise ValueError(f"Unsupported transport mode: {mode}")
        quotes = self.compare_transport_modes(citizen.current_city_id, destination_city_id)
        quote = next(q for q in quotes if q["mode"] == mode)
        cost = to_decimal(quote["cost"])
        if citizen.funds < cost:
            raise ValueError(f"Insufficient funds for ticket ({cost} > {citizen.funds})")
        citizen.funds = to_decimal(citizen.funds - cost)
        ticket = TravelTicket(
            ticket_id=self._next_id("TKT"),
            citizen_id=citizen.citizen_id,
            origin_city_id=citizen.current_city_id,
            destination_city_id=destination_city_id,
            mode=mode,
            cost=cost,
            currency=citizen.currency,
            travel_hours=to_decimal(quote["travel_hours"]),
            departure_day=departure_day,
            arrival_day=departure_day + int(quote["estimated_days"]) - 1,
            purpose=purpose,
            status="booked",
        )
        self.tickets.append(ticket)
        self.tourism_revenue_by_city[destination_city_id] = to_decimal(
            self.tourism_revenue_by_city.get(destination_city_id, Decimal("0.00")) + cost * Decimal("0.35")
        )
        return ticket

    def book_accommodation(
        self,
        citizen: CitizenProfile,
        city_id: str,
        nights: int,
        check_in_day: int = 1,
        property_name: str = "Horizon Grand Hotel",
        rate_multiplier: Decimal = Decimal("1.00"),
    ) -> AccommodationBooking:
        if nights < 1:
            raise ValueError("Nights must be >= 1")
        city = self.world.get_city(city_id)
        nightly = to_decimal(city.avg_hotel_night * to_decimal(rate_multiplier))
        total = to_decimal(nightly * Decimal(nights))
        if citizen.funds < total:
            raise ValueError(f"Insufficient funds for accommodation ({total} > {citizen.funds})")
        citizen.funds = to_decimal(citizen.funds - total)
        booking = AccommodationBooking(
            booking_id=self._next_id("HTL"),
            citizen_id=citizen.citizen_id,
            city_id=city_id,
            property_name=property_name,
            nights=nights,
            nightly_rate=nightly,
            total_cost=total,
            currency=city.currency,
            check_in_day=check_in_day,
        )
        self.bookings.append(booking)
        self.tourism_revenue_by_city[city_id] = to_decimal(
            self.tourism_revenue_by_city.get(city_id, Decimal("0.00")) + total
        )
        return booking

    def save_itinerary(
        self,
        citizen: CitizenProfile,
        destination_city_id: str,
        purpose: str,
        activities: List[str],
        ticket_id: Optional[str] = None,
        booking_id: Optional[str] = None,
        linked_job_id: Optional[str] = None,
        saved_day: int = 1,
    ) -> Itinerary:
        city = self.world.get_city(destination_city_id)
        score = to_decimal(Decimal(str(city.tourism_rating)) * Decimal(max(1, len(activities))) * Decimal("10.00"))
        itinerary = Itinerary(
            itinerary_id=self._next_id("ITN"),
            citizen_id=citizen.citizen_id,
            destination_city_id=destination_city_id,
            purpose=purpose,
            ticket_id=ticket_id,
            booking_id=booking_id,
            activities=list(activities),
            linked_job_id=linked_job_id,
            tourism_score=score,
            saved_day=saved_day,
        )
        self.itineraries.append(itinerary)
        return itinerary

    def execute_trip(
        self,
        citizen: CitizenProfile,
        ticket_id: str,
        day: int,
        create_memory: bool = True,
    ) -> Dict[str, Any]:
        ticket = next((t for t in self.tickets if t.ticket_id == ticket_id), None)
        if ticket is None:
            raise KeyError(f"Unknown ticket_id: {ticket_id}")
        orig_city = self.world.get_city(ticket.origin_city_id)
        dest_city = self.world.get_city(ticket.destination_city_id)

        exit_stamp = EntryExitStamp(
            stamp_id=self._next_id("STP"),
            citizen_id=citizen.citizen_id,
            country_id=orig_city.country_id,
            city_id=orig_city.city_id,
            direction="exit",
            day=day,
            local_time_iso=self.get_local_time(orig_city.city_id)["local_iso"],
            note=f"Departed via {ticket.mode} ({ticket.ticket_id})",
        )
        entry_stamp = EntryExitStamp(
            stamp_id=self._next_id("STP"),
            citizen_id=citizen.citizen_id,
            country_id=dest_city.country_id,
            city_id=dest_city.city_id,
            direction="entry",
            day=max(day, ticket.arrival_day),
            local_time_iso=self.get_local_time(dest_city.city_id)["local_iso"],
            note=f"Arrived for {ticket.purpose} ({ticket.ticket_id})",
        )
        self.stamps.extend([exit_stamp, entry_stamp])
        ticket.status = "completed"
        citizen.current_country_id = dest_city.country_id
        citizen.current_city_id = dest_city.city_id

        memory = None
        if create_memory:
            memory = TravelMemory(
                memory_id=self._next_id("MEM"),
                citizen_id=citizen.citizen_id,
                city_id=dest_city.city_id,
                title=f"Journey to {dest_city.name_en}",
                description=f"Traveled by {ticket.mode} from {orig_city.name_en} for {ticket.purpose}.",
                day=entry_stamp.day,
                mood_bonus=8 if ticket.purpose == "tourism" else 5,
            )
            self.memories.append(memory)
        return {"exit_stamp": exit_stamp, "entry_stamp": entry_stamp, "memory": memory}

    def get_travel_history(self, citizen_id: str) -> Dict[str, Any]:
        return {
            "tickets": [t.to_dict() for t in self.tickets if t.citizen_id == citizen_id],
            "bookings": [b.to_dict() for b in self.bookings if b.citizen_id == citizen_id],
            "stamps": [s.to_dict() for s in self.stamps if s.citizen_id == citizen_id],
            "memories": [m.to_dict() for m in self.memories if m.citizen_id == citizen_id],
            "itineraries": [i.to_dict() for i in self.itineraries if i.citizen_id == citizen_id],
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "tickets": [t.to_dict() for t in self.tickets],
            "bookings": [b.to_dict() for b in self.bookings],
            "itineraries": [i.to_dict() for i in self.itineraries],
            "stamps": [s.to_dict() for s in self.stamps],
            "memories": [m.to_dict() for m in self.memories],
            "tourism_revenue_by_city": {k: dec_str(v) for k, v in self.tourism_revenue_by_city.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        world: WorldCountriesAdapter,
        diplomacy: DiplomacyAdapter,
    ) -> "TravelSystem":
        sys = cls(world, diplomacy)
        sys._seq = int(data.get("seq", 1))
        sys.tickets = [TravelTicket.from_dict(x) for x in data.get("tickets", [])]
        sys.bookings = [AccommodationBooking.from_dict(x) for x in data.get("bookings", [])]
        sys.itineraries = [Itinerary.from_dict(x) for x in data.get("itineraries", [])]
        sys.stamps = [EntryExitStamp.from_dict(x) for x in data.get("stamps", [])]
        sys.memories = [TravelMemory.from_dict(x) for x in data.get("memories", [])]
        sys.tourism_revenue_by_city = {
            k: to_decimal(v) for k, v in data.get("tourism_revenue_by_city", {}).items()
        }
        return sys
