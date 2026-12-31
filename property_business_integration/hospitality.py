"""Section D: Hospitality & Hotel Industry.

Supports 6 hospitality types:
- economy_hotel
- midscale_hotel
- luxury_hotel
- resort_lodge
- guesthouse
- rental_suite

Tracks rooms, guest capacity, bookings/reservations, check-in/reception,
housekeeping, guest services, staff, restaurant management, nightly rates
(Decimal), hotel revenue (Decimal), customer satisfaction, cancellations,
and peak-season dynamic pricing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal

HOTEL_TYPES = (
    "economy_hotel",
    "midscale_hotel",
    "luxury_hotel",
    "resort_lodge",
    "guesthouse",
    "rental_suite",
)


@dataclass
class HotelRoom:
    room_id: str
    category: str  # standard, deluxe, suite, villa
    capacity: int
    base_nightly_rate: Decimal
    status: str = "available"  # available, reserved, occupied, housekeeping, maintenance
    clean: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "room_id": self.room_id,
            "category": self.category,
            "capacity": self.capacity,
            "base_nightly_rate": self.base_nightly_rate,
            "status": self.status,
            "clean": self.clean,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HotelRoom":
        return cls(
            room_id=data["room_id"],
            category=data["category"],
            capacity=int(data["capacity"]),
            base_nightly_rate=quantize_money(data["base_nightly_rate"]),
            status=data.get("status", "available"),
            clean=bool(data.get("clean", True)),
        )


@dataclass
class Reservation:
    reservation_id: str
    room_id: str
    guest_name: str
    guests: int
    nights: int
    nightly_rate: Decimal
    total_amount: Decimal
    status: str = "reserved"  # reserved, checked_in, checked_out, cancelled

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reservation_id": self.reservation_id,
            "room_id": self.room_id,
            "guest_name": self.guest_name,
            "guests": self.guests,
            "nights": self.nights,
            "nightly_rate": self.nightly_rate,
            "total_amount": self.total_amount,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Reservation":
        return cls(
            reservation_id=data["reservation_id"],
            room_id=data["room_id"],
            guest_name=data["guest_name"],
            guests=int(data["guests"]),
            nights=int(data["nights"]),
            nightly_rate=quantize_money(data["nightly_rate"]),
            total_amount=quantize_money(data["total_amount"]),
            status=data.get("status", "reserved"),
        )


@dataclass
class HospitalityProperty:
    property_id: str
    name: str
    hotel_type: str
    district: str
    peak_season_multiplier: Decimal = Decimal("1.45")
    is_peak_season: bool = False
    rooms: Dict[str, HotelRoom] = field(default_factory=dict)
    reservations: Dict[str, Reservation] = field(default_factory=dict)
    staff_roles: Dict[str, int] = field(default_factory=lambda: {"reception": 2, "housekeeping": 3, "guest_services": 2})
    restaurant_revenue: Decimal = Decimal("0.00")
    room_revenue: Decimal = Decimal("0.00")
    operating_expenses: Decimal = Decimal("0.00")
    cancellation_count: int = 0
    satisfaction_scores: List[Decimal] = field(default_factory=list)
    _res_seq: int = 0

    def __post_init__(self) -> None:
        if self.hotel_type not in HOTEL_TYPES:
            raise ValueError(f"Unsupported hotel_type: {self.hotel_type}")
        self.peak_season_multiplier = to_decimal(self.peak_season_multiplier, "0.01")
        self.restaurant_revenue = quantize_money(self.restaurant_revenue)
        self.room_revenue = quantize_money(self.room_revenue)
        self.operating_expenses = quantize_money(self.operating_expenses)

    def add_room(self, room: HotelRoom) -> None:
        self.rooms[room.room_id] = room

    @property
    def guest_capacity(self) -> int:
        return sum(r.capacity for r in self.rooms.values())

    def get_effective_rate(self, room_id: str) -> Decimal:
        room = self.rooms[room_id]
        mult = self.peak_season_multiplier if self.is_peak_season else Decimal("1.00")
        return quantize_money(room.base_nightly_rate * mult)

    def book_room(self, room_id: str, guest_name: str, guests: int, nights: int) -> Reservation:
        room = self.rooms[room_id]
        if room.status != "available":
            raise ValueError(f"Room {room_id} is not available (status={room.status})")
        if guests > room.capacity:
            raise ValueError(f"Guest count {guests} exceeds room capacity {room.capacity}")
        rate = self.get_effective_rate(room_id)
        total = quantize_money(rate * to_decimal(nights))
        self._res_seq += 1
        res_id = f"RES-{self._res_seq:05d}"
        res = Reservation(
            reservation_id=res_id,
            room_id=room_id,
            guest_name=guest_name,
            guests=guests,
            nights=nights,
            nightly_rate=rate,
            total_amount=total,
            status="reserved",
        )
        room.status = "reserved"
        self.reservations[res_id] = res
        return res

    def check_in(self, reservation_id: str) -> Reservation:
        res = self.reservations[reservation_id]
        if res.status != "reserved":
            raise ValueError(f"Reservation {reservation_id} cannot check in from status {res.status}")
        room = self.rooms[res.room_id]
        if not room.clean:
            raise ValueError(f"Room {room.room_id} requires housekeeping before check-in")
        res.status = "checked_in"
        room.status = "occupied"
        return res

    def check_out(self, reservation_id: str, satisfaction_score: Optional[Decimal] = None) -> Reservation:
        res = self.reservations[reservation_id]
        if res.status != "checked_in":
            raise ValueError(f"Reservation {reservation_id} is not checked in")
        res.status = "checked_out"
        room = self.rooms[res.room_id]
        room.status = "housekeeping"
        room.clean = False
        self.room_revenue = quantize_money(self.room_revenue + res.total_amount)
        if satisfaction_score is not None:
            score = max(Decimal("1.00"), min(Decimal("5.00"), to_decimal(satisfaction_score, "0.01")))
            self.satisfaction_scores.append(score)
        return res

    def complete_housekeeping(self, room_id: str) -> None:
        room = self.rooms[room_id]
        room.clean = True
        if room.status == "housekeeping":
            room.status = "available"

    def cancel_reservation(self, reservation_id: str, fee_pct: Decimal = Decimal("10.00")) -> Decimal:
        res = self.reservations[reservation_id]
        if res.status not in ("reserved",):
            raise ValueError(f"Cannot cancel reservation in status {res.status}")
        res.status = "cancelled"
        fee = quantize_money(res.total_amount * to_decimal(fee_pct) / Decimal("100"))
        self.room_revenue = quantize_money(self.room_revenue + fee)
        self.cancellation_count += 1
        self.rooms[res.room_id].status = "available"
        return fee

    def record_restaurant_sale(self, amount: Decimal) -> None:
        self.restaurant_revenue = quantize_money(self.restaurant_revenue + quantize_money(amount))

    @property
    def total_revenue(self) -> Decimal:
        return quantize_money(self.room_revenue + self.restaurant_revenue)

    @property
    def average_satisfaction(self) -> Decimal:
        if not self.satisfaction_scores:
            return Decimal("0.00")
        return quantize_money(
            sum(self.satisfaction_scores, Decimal("0.00")) / to_decimal(len(self.satisfaction_scores))
        )

    def summary(self) -> Dict[str, Any]:
        return {
            "property_id": self.property_id,
            "name": self.name,
            "hotel_type": self.hotel_type,
            "rooms": len(self.rooms),
            "guest_capacity": self.guest_capacity,
            "is_peak_season": self.is_peak_season,
            "room_revenue": self.room_revenue,
            "restaurant_revenue": self.restaurant_revenue,
            "total_revenue": self.total_revenue,
            "operating_expenses": self.operating_expenses,
            "net_profit": quantize_money(self.total_revenue - self.operating_expenses),
            "cancellations": self.cancellation_count,
            "avg_satisfaction": self.average_satisfaction,
            "staff_total": sum(self.staff_roles.values()),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "property_id": self.property_id,
            "name": self.name,
            "hotel_type": self.hotel_type,
            "district": self.district,
            "peak_season_multiplier": self.peak_season_multiplier,
            "is_peak_season": self.is_peak_season,
            "rooms": {k: v.to_dict() for k, v in self.rooms.items()},
            "reservations": {k: v.to_dict() for k, v in self.reservations.items()},
            "staff_roles": dict(self.staff_roles),
            "restaurant_revenue": self.restaurant_revenue,
            "room_revenue": self.room_revenue,
            "operating_expenses": self.operating_expenses,
            "cancellation_count": self.cancellation_count,
            "satisfaction_scores": list(self.satisfaction_scores),
            "res_seq": self._res_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HospitalityProperty":
        hotel = cls(
            property_id=data["property_id"],
            name=data["name"],
            hotel_type=data["hotel_type"],
            district=data["district"],
            peak_season_multiplier=to_decimal(data.get("peak_season_multiplier", "1.45"), "0.01"),
            is_peak_season=bool(data.get("is_peak_season", False)),
            staff_roles=dict(data.get("staff_roles", {})),
            restaurant_revenue=quantize_money(data.get("restaurant_revenue", "0.00")),
            room_revenue=quantize_money(data.get("room_revenue", "0.00")),
            operating_expenses=quantize_money(data.get("operating_expenses", "0.00")),
            cancellation_count=int(data.get("cancellation_count", 0)),
            satisfaction_scores=[to_decimal(s, "0.01") for s in data.get("satisfaction_scores", [])],
            _res_seq=int(data.get("res_seq", 0)),
        )
        hotel.rooms = {k: HotelRoom.from_dict(v) for k, v in data.get("rooms", {}).items()}
        hotel.reservations = {k: Reservation.from_dict(v) for k, v in data.get("reservations", {}).items()}
        return hotel
