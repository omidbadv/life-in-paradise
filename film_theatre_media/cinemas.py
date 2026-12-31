"""Section C: Cinema Network & Non-Visual Accessible Seat Reservation module.

Supports independent cinemas, multiplexes, screening halls, seating capacity,
showtimes, ticket pricing (Decimal), ticket sales, 100% non-visual
screen-reader-friendly seat reservation by row/number and center/aisle/accessible
tags, double-booking guard, concessions/snacks (Decimal), weekly schedule,
screening archive, audience survey, and cinema revenue calculation (Decimal).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import (
    AccessibilityEmitter,
    SCHEMA_VERSION,
    decimal_str,
    money,
    parse_decimal,
    t,
)


class CinemaType(str, Enum):
    INDEPENDENT = "independent"
    MULTIPLEX = "multiplex"


class SeatTag(str, Enum):
    CENTER = "center"
    AISLE = "aisle"
    ACCESSIBLE = "accessible"
    FRONT = "front"
    REAR = "rear"
    STANDARD = "standard"


@dataclass
class Seat:
    row: str
    number: int
    tags: List[str] = field(default_factory=list)
    reserved: bool = False
    ticket_id: Optional[str] = None
    patron_name: Optional[str] = None

    @property
    def label(self) -> str:
        return f"{self.row.upper()}-{self.number:02d}"

    def accessible_description(self, lang: str = "en") -> str:
        """Return a 100% non-visual text description suitable for NVDA/screen readers."""
        localized_tags = ", ".join(t(f"tag_{tg}", lang) for tg in self.tags) or t("tag_standard", lang)
        key = "seat_reserved" if self.reserved else "seat_available"
        return t(key, lang, row=self.row.upper(), num=self.number, label=self.label, tags=localized_tags)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row": self.row,
            "number": self.number,
            "tags": list(self.tags),
            "reserved": self.reserved,
            "ticket_id": self.ticket_id,
            "patron_name": self.patron_name,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Seat":
        return cls(
            row=data["row"],
            number=int(data["number"]),
            tags=list(data.get("tags", [])),
            reserved=bool(data.get("reserved", False)),
            ticket_id=data.get("ticket_id"),
            patron_name=data.get("patron_name"),
        )


def build_hall_seats(rows: int, seats_per_row: int) -> Dict[str, Seat]:
    """Generate a deterministic labeled seat layout with accessible/aisle/center tags."""
    seats: Dict[str, Seat] = {}
    mid_lo = max(1, seats_per_row // 2)
    mid_hi = min(seats_per_row, (seats_per_row // 2) + 1)
    for r_idx in range(rows):
        row_letter = chr(ord("A") + r_idx)
        for num in range(1, seats_per_row + 1):
            tags: List[str] = []
            if r_idx == 0:
                tags.append(SeatTag.FRONT.value)
                if num in (1, seats_per_row):
                    tags.append(SeatTag.ACCESSIBLE.value)
            elif r_idx == rows - 1:
                tags.append(SeatTag.REAR.value)
            if num in (1, seats_per_row):
                tags.append(SeatTag.AISLE.value)
            if mid_lo <= num <= mid_hi:
                tags.append(SeatTag.CENTER.value)
            if not tags:
                tags.append(SeatTag.STANDARD.value)
            seat = Seat(row=row_letter, number=num, tags=tags)
            seats[seat.label] = seat
    return seats


@dataclass
class ScreeningHall:
    hall_id: str
    name: str
    rows: int
    seats_per_row: int

    @property
    def capacity(self) -> int:
        return self.rows * self.seats_per_row

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hall_id": self.hall_id,
            "name": self.name,
            "rows": self.rows,
            "seats_per_row": self.seats_per_row,
            "capacity": self.capacity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScreeningHall":
        return cls(
            hall_id=data["hall_id"],
            name=data["name"],
            rows=int(data["rows"]),
            seats_per_row=int(data["seats_per_row"]),
        )


@dataclass
class Cinema:
    cinema_id: str
    name: str
    cinema_type: str
    city: str
    halls: Dict[str, ScreeningHall] = field(default_factory=dict)
    concession_menu: Dict[str, Decimal] = field(default_factory=dict)

    def total_capacity(self) -> int:
        return sum(h.capacity for h in self.halls.values())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cinema_id": self.cinema_id,
            "name": self.name,
            "cinema_type": self.cinema_type,
            "city": self.city,
            "halls": {k: v.to_dict() for k, v in self.halls.items()},
            "concession_menu": {k: decimal_str(v) for k, v in self.concession_menu.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Cinema":
        return cls(
            cinema_id=data["cinema_id"],
            name=data["name"],
            cinema_type=data["cinema_type"],
            city=data["city"],
            halls={k: ScreeningHall.from_dict(v) for k, v in data.get("halls", {}).items()},
            concession_menu={k: parse_decimal(v) for k, v in data.get("concession_menu", {}).items()},
        )


@dataclass
class Ticket:
    ticket_id: str
    showtime_id: str
    seat_label: str
    patron_name: str
    price: Decimal
    purchased_date: str = "2026-03-10"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "showtime_id": self.showtime_id,
            "seat_label": self.seat_label,
            "patron_name": self.patron_name,
            "price": decimal_str(self.price),
            "purchased_date": self.purchased_date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Ticket":
        return cls(
            ticket_id=data["ticket_id"],
            showtime_id=data["showtime_id"],
            seat_label=data["seat_label"],
            patron_name=data["patron_name"],
            price=parse_decimal(data["price"]),
            purchased_date=data.get("purchased_date", "2026-03-10"),
        )


@dataclass
class ConcessionOrder:
    order_id: str
    showtime_id: str
    items: Dict[str, int]
    total_amount: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "showtime_id": self.showtime_id,
            "items": dict(self.items),
            "total_amount": decimal_str(self.total_amount),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConcessionOrder":
        return cls(
            order_id=data["order_id"],
            showtime_id=data["showtime_id"],
            items={k: int(v) for k, v in data.get("items", {}).items()},
            total_amount=parse_decimal(data["total_amount"]),
        )


@dataclass
class AudienceSurvey:
    survey_id: str
    showtime_id: str
    rating: int  # 1..5
    comment: str
    accessibility_rating: int = 5  # 1..5

    def to_dict(self) -> Dict[str, Any]:
        return {
            "survey_id": self.survey_id,
            "showtime_id": self.showtime_id,
            "rating": self.rating,
            "comment": self.comment,
            "accessibility_rating": self.accessibility_rating,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudienceSurvey":
        return cls(
            survey_id=data["survey_id"],
            showtime_id=data["showtime_id"],
            rating=int(data["rating"]),
            comment=data["comment"],
            accessibility_rating=int(data.get("accessibility_rating", 5)),
        )


@dataclass
class Showtime:
    showtime_id: str
    cinema_id: str
    hall_id: str
    film_id: str
    film_title: str
    day_of_week: str
    start_time: str
    ticket_price: Decimal
    seats: Dict[str, Seat] = field(default_factory=dict)
    tickets: List[Ticket] = field(default_factory=list)
    concession_orders: List[ConcessionOrder] = field(default_factory=list)
    surveys: List[AudienceSurvey] = field(default_factory=list)
    archived: bool = False

    @property
    def ticket_revenue(self) -> Decimal:
        return money(sum((tk.price for tk in self.tickets), Decimal("0.00")))

    @property
    def concession_revenue(self) -> Decimal:
        return money(sum((co.total_amount for co in self.concession_orders), Decimal("0.00")))

    @property
    def total_revenue(self) -> Decimal:
        return money(self.ticket_revenue + self.concession_revenue)

    @property
    def average_rating(self) -> Decimal:
        if not self.surveys:
            return Decimal("0.00")
        total = sum((Decimal(str(s.rating)) for s in self.surveys), Decimal("0.00"))
        return money(total / Decimal(str(len(self.surveys))))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "showtime_id": self.showtime_id,
            "cinema_id": self.cinema_id,
            "hall_id": self.hall_id,
            "film_id": self.film_id,
            "film_title": self.film_title,
            "day_of_week": self.day_of_week,
            "start_time": self.start_time,
            "ticket_price": decimal_str(self.ticket_price),
            "seats": {k: v.to_dict() for k, v in self.seats.items()},
            "tickets": [tk.to_dict() for tk in self.tickets],
            "concession_orders": [co.to_dict() for co in self.concession_orders],
            "surveys": [sv.to_dict() for sv in self.surveys],
            "archived": self.archived,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Showtime":
        return cls(
            showtime_id=data["showtime_id"],
            cinema_id=data["cinema_id"],
            hall_id=data["hall_id"],
            film_id=data["film_id"],
            film_title=data["film_title"],
            day_of_week=data["day_of_week"],
            start_time=data["start_time"],
            ticket_price=parse_decimal(data["ticket_price"]),
            seats={k: Seat.from_dict(v) for k, v in data.get("seats", {}).items()},
            tickets=[Ticket.from_dict(tk) for tk in data.get("tickets", [])],
            concession_orders=[ConcessionOrder.from_dict(co) for co in data.get("concession_orders", [])],
            surveys=[AudienceSurvey.from_dict(sv) for sv in data.get("surveys", [])],
            archived=bool(data.get("archived", False)),
        )


class CinemaNetworkManager:
    """Manages Section C cinemas, showtimes, non-visual seat booking, and revenue."""

    def __init__(self, emitter: Optional[AccessibilityEmitter] = None) -> None:
        self.cinemas: Dict[str, Cinema] = {}
        self.showtimes: Dict[str, Showtime] = {}
        self.emitter = emitter or AccessibilityEmitter("en")

    def register_cinema(self, cinema: Cinema) -> Cinema:
        self.cinemas[cinema.cinema_id] = cinema
        return cinema

    def schedule_showtime(
        self,
        showtime_id: str,
        cinema_id: str,
        hall_id: str,
        film_id: str,
        film_title: str,
        day_of_week: str,
        start_time: str,
        ticket_price: Decimal | int | float | str,
    ) -> Showtime:
        cinema = self.cinemas[cinema_id]
        hall = cinema.halls[hall_id]
        seats = build_hall_seats(hall.rows, hall.seats_per_row)
        showtime = Showtime(
            showtime_id=showtime_id,
            cinema_id=cinema_id,
            hall_id=hall_id,
            film_id=film_id,
            film_title=film_title,
            day_of_week=day_of_week,
            start_time=start_time,
            ticket_price=money(ticket_price),
            seats=seats,
        )
        self.showtimes[showtime_id] = showtime
        return showtime

    def list_accessible_seats(
        self,
        showtime_id: str,
        required_tag: Optional[str] = None,
        only_available: bool = True,
        lang: Optional[str] = None,
    ) -> List[str]:
        """Return text-only, screen-reader-ready descriptions for every matching seat."""
        showtime = self.showtimes[showtime_id]
        lcode = lang or self.emitter.lang
        lines: List[str] = []
        for label in sorted(showtime.seats.keys()):
            seat = showtime.seats[label]
            if only_available and seat.reserved:
                continue
            if required_tag and required_tag not in seat.tags:
                continue
            lines.append(seat.accessible_description(lcode))
        return lines

    def reserve_seat(
        self,
        showtime_id: str,
        seat_label: str,
        patron_name: str,
        ticket_id: Optional[str] = None,
        purchased_date: str = "2026-03-10",
    ) -> Ticket:
        """Reserve a seat non-visually by row/number label (e.g. 'A-01').

        Enforces strict double-booking prevention and emits aria-live feedback.
        """
        showtime = self.showtimes[showtime_id]
        normalized = seat_label.strip().upper()
        if normalized not in showtime.seats:
            msg = t("seat_not_found", self.emitter.lang, label=normalized)
            self.emitter.emit(msg, aria_live="assertive")
            raise KeyError(msg)
        seat = showtime.seats[normalized]
        if seat.reserved:
            msg = t("seat_double_booked", self.emitter.lang, label=normalized)
            self.emitter.emit(msg, aria_live="assertive")
            raise ValueError(msg)
        tid = ticket_id or f"tkt_{showtime_id}_{normalized.replace('-', '')}"
        ticket = Ticket(
            ticket_id=tid,
            showtime_id=showtime_id,
            seat_label=normalized,
            patron_name=patron_name,
            price=showtime.ticket_price,
            purchased_date=purchased_date,
        )
        seat.reserved = True
        seat.ticket_id = tid
        seat.patron_name = patron_name
        showtime.tickets.append(ticket)
        self.emitter.emit_key(
            "seat_booked_ok",
            aria_live="polite",
            label=normalized,
            patron=patron_name,
            price=str(ticket.price),
        )
        return ticket

    def order_concessions(
        self,
        showtime_id: str,
        order_id: str,
        items: Dict[str, int],
    ) -> ConcessionOrder:
        showtime = self.showtimes[showtime_id]
        cinema = self.cinemas[showtime.cinema_id]
        total = Decimal("0.00")
        for item_name, qty in items.items():
            if item_name not in cinema.concession_menu:
                raise KeyError(f"Concession item not on menu: {item_name}")
            if qty <= 0:
                raise ValueError("Concession quantity must be positive")
            total += cinema.concession_menu[item_name] * Decimal(str(qty))
        order = ConcessionOrder(
            order_id=order_id,
            showtime_id=showtime_id,
            items=dict(items),
            total_amount=money(total),
        )
        showtime.concession_orders.append(order)
        return order

    def submit_survey(
        self,
        showtime_id: str,
        survey_id: str,
        rating: int,
        comment: str,
        accessibility_rating: int = 5,
    ) -> AudienceSurvey:
        if not (1 <= rating <= 5):
            raise ValueError("Rating must be between 1 and 5")
        if not (1 <= accessibility_rating <= 5):
            raise ValueError("Accessibility rating must be between 1 and 5")
        showtime = self.showtimes[showtime_id]
        survey = AudienceSurvey(
            survey_id=survey_id,
            showtime_id=showtime_id,
            rating=rating,
            comment=comment,
            accessibility_rating=accessibility_rating,
        )
        showtime.surveys.append(survey)
        return survey

    def weekly_schedule(self, cinema_id: str) -> Dict[str, List[Dict[str, Any]]]:
        schedule: Dict[str, List[Dict[str, Any]]] = {}
        for st in self.showtimes.values():
            if st.cinema_id == cinema_id and not st.archived:
                schedule.setdefault(st.day_of_week, []).append(
                    {
                        "showtime_id": st.showtime_id,
                        "film_title": st.film_title,
                        "hall_id": st.hall_id,
                        "start_time": st.start_time,
                        "ticket_price": decimal_str(st.ticket_price),
                    }
                )
        return schedule

    def archive_showtime(self, showtime_id: str) -> None:
        self.showtimes[showtime_id].archived = True

    def screening_archive(self) -> List[Dict[str, Any]]:
        return [
            {
                "showtime_id": st.showtime_id,
                "film_title": st.film_title,
                "tickets_sold": len(st.tickets),
                "total_revenue": decimal_str(st.total_revenue),
                "average_rating": decimal_str(st.average_rating),
            }
            for st in self.showtimes.values()
            if st.archived
        ]

    def cinema_revenue_summary(self, cinema_id: str) -> Dict[str, Decimal]:
        ticket_rev = Decimal("0.00")
        concession_rev = Decimal("0.00")
        for st in self.showtimes.values():
            if st.cinema_id == cinema_id:
                ticket_rev += st.ticket_revenue
                concession_rev += st.concession_revenue
        return {
            "ticket_revenue": money(ticket_rev),
            "concession_revenue": money(concession_rev),
            "total_revenue": money(ticket_rev + concession_rev),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "cinemas": {k: v.to_dict() for k, v in self.cinemas.items()},
            "showtimes": {k: v.to_dict() for k, v in self.showtimes.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        emitter: Optional[AccessibilityEmitter] = None,
    ) -> "CinemaNetworkManager":
        mgr = cls(emitter=emitter)
        mgr.cinemas = {k: Cinema.from_dict(v) for k, v in data.get("cinemas", {}).items()}
        mgr.showtimes = {k: Showtime.from_dict(v) for k, v in data.get("showtimes", {}).items()}
        return mgr
