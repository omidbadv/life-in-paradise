"""Section G: Sports Tourism — tournament tours, fan travel, hotel/ticket/transit hooks & revenue."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Callable, Mapping
import uuid

from .adapters import SportsIndividualOutdoorAdapter
from .ledger import AccountingLedger, money


class TourType(str, Enum):
    TOURNAMENT_TOUR = "tournament_tour"
    FAN_TRAVEL = "fan_travel"
    INTER_CITY_COMPETITION = "inter_city_competition"
    INTERNATIONAL_EVENT = "international_event"
    RECREATIONAL_SPORTS_TOUR = "recreational_sports_tour"


@dataclass
class TourismPackage:
    package_id: str
    business_id: str
    name: str
    tour_type: TourType
    destination: str
    base_price: Decimal
    hotel_component: Decimal
    ticket_component: Decimal
    transit_component: Decimal
    max_seats: int
    booked_seats: int = 0
    discipline: str = "general"

    def __post_init__(self) -> None:
        self.base_price = money(self.base_price)
        self.hotel_component = money(self.hotel_component)
        self.ticket_component = money(self.ticket_component)
        self.transit_component = money(self.transit_component)

    @property
    def total_package_price(self) -> Decimal:
        return money(self.base_price + self.hotel_component + self.ticket_component + self.transit_component)

    @property
    def remaining_seats(self) -> int:
        return max(0, self.max_seats - self.booked_seats)

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "business_id": self.business_id,
            "name": self.name,
            "tour_type": self.tour_type.value,
            "destination": self.destination,
            "base_price": str(self.base_price),
            "hotel_component": str(self.hotel_component),
            "ticket_component": str(self.ticket_component),
            "transit_component": str(self.transit_component),
            "max_seats": self.max_seats,
            "booked_seats": self.booked_seats,
            "discipline": self.discipline,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TourismPackage:
        return cls(
            package_id=str(data["package_id"]),
            business_id=str(data["business_id"]),
            name=str(data["name"]),
            tour_type=TourType(data["tour_type"]),
            destination=str(data["destination"]),
            base_price=money(data["base_price"]),
            hotel_component=money(data["hotel_component"]),
            ticket_component=money(data["ticket_component"]),
            transit_component=money(data["transit_component"]),
            max_seats=int(data["max_seats"]),
            booked_seats=int(data.get("booked_seats", 0)),
            discipline=str(data.get("discipline", "general")),
        )


@dataclass
class TourismBooking:
    booking_id: str
    package_id: str
    traveler_name: str
    seats: int
    total_paid: Decimal
    hotel_confirmation: str
    ticket_confirmation: str
    transit_confirmation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "package_id": self.package_id,
            "traveler_name": self.traveler_name,
            "seats": self.seats,
            "total_paid": str(self.total_paid),
            "hotel_confirmation": self.hotel_confirmation,
            "ticket_confirmation": self.ticket_confirmation,
            "transit_confirmation": self.transit_confirmation,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TourismBooking:
        return cls(
            booking_id=str(data["booking_id"]),
            package_id=str(data["package_id"]),
            traveler_name=str(data["traveler_name"]),
            seats=int(data["seats"]),
            total_paid=money(data["total_paid"]),
            hotel_confirmation=str(data["hotel_confirmation"]),
            ticket_confirmation=str(data["ticket_confirmation"]),
            transit_confirmation=str(data["transit_confirmation"]),
        )


class SportsTourismEngine:
    """Manages sports tourism bundles with pluggable hotel, ticket, and transit booking hooks."""

    def __init__(
        self,
        ledger: AccountingLedger,
        outdoor_adapter: SportsIndividualOutdoorAdapter | None = None,
        hotel_hook: Callable[[str, int], str] | None = None,
        ticket_hook: Callable[[str, int], str] | None = None,
        transit_hook: Callable[[str, int], str] | None = None,
    ) -> None:
        self.ledger = ledger
        self.outdoor_adapter = outdoor_adapter
        self.hotel_hook = hotel_hook or (lambda dest, seats: f"HTL-{dest[:3].upper()}-{seats}")
        self.ticket_hook = ticket_hook or (lambda dest, seats: f"TKT-{dest[:3].upper()}-{seats}")
        self.transit_hook = transit_hook or (lambda dest, seats: f"TRN-{dest[:3].upper()}-{seats}")
        self.packages: dict[str, TourismPackage] = {}
        self.bookings: dict[str, TourismBooking] = {}

    def create_package(
        self,
        *,
        business_id: str,
        name: str,
        tour_type: TourType,
        destination: str,
        base_price: Any,
        hotel_component: Any,
        ticket_component: Any,
        transit_component: Any,
        max_seats: int,
        discipline: str = "general",
        package_id: str | None = None,
    ) -> TourismPackage:
        if max_seats <= 0:
            raise ValueError("max_seats must be positive.")
        pid = package_id or f"TOR-{uuid.uuid4().hex[:8].upper()}"
        pkg = TourismPackage(
            package_id=pid,
            business_id=business_id,
            name=name,
            tour_type=tour_type,
            destination=destination,
            base_price=money(base_price),
            hotel_component=money(hotel_component),
            ticket_component=money(ticket_component),
            transit_component=money(transit_component),
            max_seats=max_seats,
            discipline=discipline,
        )
        self.packages[pid] = pkg
        return pkg

    def book_package(self, *, package_id: str, traveler_name: str, seats: int = 1) -> TourismBooking:
        if seats <= 0:
            raise ValueError("seats must be positive.")
        pkg = self.packages[package_id]
        if seats > pkg.remaining_seats:
            raise ValueError(f"Insufficient seats in {pkg.name}: {seats} > {pkg.remaining_seats}")
        pkg.booked_seats += seats
        total = money(pkg.total_package_price * seats)
        hotel_conf = self.hotel_hook(pkg.destination, seats)
        ticket_conf = self.ticket_hook(pkg.destination, seats)
        transit_conf = self.transit_hook(pkg.destination, seats)
        if pkg.tour_type == TourType.RECREATIONAL_SPORTS_TOUR and self.outdoor_adapter:
            self.outdoor_adapter.register_recreational_tour(package_id, pkg.discipline, seats)

        bid = f"TBK-{uuid.uuid4().hex[:8].upper()}"
        booking = TourismBooking(
            booking_id=bid,
            package_id=package_id,
            traveler_name=traveler_name,
            seats=seats,
            total_paid=total,
            hotel_confirmation=hotel_conf,
            ticket_confirmation=ticket_conf,
            transit_confirmation=transit_conf,
        )
        self.bookings[bid] = booking
        self.ledger.record_cash_revenue(
            entity_id=pkg.business_id,
            revenue_account=f"tourism_{pkg.tour_type.value}_revenue",
            amount=total,
            description=f"Tourism package {pkg.name} ({seats} seats) for {traveler_name}",
            reference_id=bid,
            category="sports_tourism",
        )
        return booking

    def to_dict(self) -> dict[str, Any]:
        return {
            "packages": {k: v.to_dict() for k, v in self.packages.items()},
            "bookings": {k: v.to_dict() for k, v in self.bookings.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.packages = {k: TourismPackage.from_dict(v) for k, v in data.get("packages", {}).items()}
        self.bookings = {k: TourismBooking.from_dict(v) for k, v in data.get("bookings", {}).items()}
