"""Section G: Environmental & Operations Layer — weather closures, capacity, bookings & maintenance."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .core import BilingualText, LiveAnnouncement, money, fmt_money


VALID_WEATHER = ("clear", "wind", "snow", "storm", "heat")


@dataclass
class VenueOpsPolicy:
    venue_id: str
    region_id: str
    capacity: int
    open_hour: int
    close_hour: int
    outdoor: bool
    blocked_weather: List[str]
    base_booking_fee: Decimal
    maintenance_interval_days: int
    min_age: int = 8
    min_stamina: int = 20
    current_occupancy: int = 0
    temporarily_closed: bool = False
    closure_reason: Optional[BilingualText] = None

    def __post_init__(self) -> None:
        self.base_booking_fee = money(self.base_booking_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venue_id": self.venue_id,
            "region_id": self.region_id,
            "capacity": self.capacity,
            "open_hour": self.open_hour,
            "close_hour": self.close_hour,
            "outdoor": self.outdoor,
            "blocked_weather": list(self.blocked_weather),
            "base_booking_fee": fmt_money(self.base_booking_fee),
            "maintenance_interval_days": self.maintenance_interval_days,
            "min_age": self.min_age,
            "min_stamina": self.min_stamina,
            "current_occupancy": self.current_occupancy,
            "temporarily_closed": self.temporarily_closed,
            "closure_reason": self.closure_reason.to_dict() if self.closure_reason else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "VenueOpsPolicy":
        return cls(
            venue_id=str(data["venue_id"]),
            region_id=str(data["region_id"]),
            capacity=int(data["capacity"]),
            open_hour=int(data["open_hour"]),
            close_hour=int(data["close_hour"]),
            outdoor=bool(data["outdoor"]),
            blocked_weather=[str(w) for w in data.get("blocked_weather", [])],
            base_booking_fee=money(data.get("base_booking_fee", "10.00")),
            maintenance_interval_days=int(data.get("maintenance_interval_days", 14)),
            min_age=int(data.get("min_age", 8)),
            min_stamina=int(data.get("min_stamina", 20)),
            current_occupancy=int(data.get("current_occupancy", 0)),
            temporarily_closed=bool(data.get("temporarily_closed", False)),
            closure_reason=(
                BilingualText.from_dict(data["closure_reason"])
                if data.get("closure_reason")
                else None
            ),
        )


@dataclass
class BookingRecord:
    booking_id: str
    venue_id: str
    character_id: str
    guests: int
    hour: int
    price: Decimal
    status: str = "confirmed"

    def __post_init__(self) -> None:
        self.price = money(self.price)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "venue_id": self.venue_id,
            "character_id": self.character_id,
            "guests": self.guests,
            "hour": self.hour,
            "price": fmt_money(self.price),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BookingRecord":
        return cls(
            booking_id=str(data["booking_id"]),
            venue_id=str(data["venue_id"]),
            character_id=str(data["character_id"]),
            guests=int(data["guests"]),
            hour=int(data["hour"]),
            price=money(data["price"]),
            status=str(data.get("status", "confirmed")),
        )


def _default_policies() -> Dict[str, VenueOpsPolicy]:
    policies = [
        VenueOpsPolicy("paradise_tennis_court", "paradise_central", 16, 7, 22, True, ["storm", "snow"], money("10.00"), 14, 8, 25),
        VenueOpsPolicy("emerald_bay_center", "emerald_coast", 45, 7, 19, True, ["storm", "wind"], money("15.00"), 7, 10, 30),
        VenueOpsPolicy("azure_lagoon_marina", "emerald_coast", 30, 8, 18, True, ["storm", "wind"], money("18.00"), 7, 12, 30),
        VenueOpsPolicy("silver_peaks_basecamp", "silver_peaks", 60, 6, 17, True, ["storm"], money("12.00"), 10, 12, 35),
        VenueOpsPolicy("whispering_forest_hub", "golden_valley", 50, 7, 18, True, ["storm"], money("8.00"), 14, 6, 20),
        VenueOpsPolicy("golden_valley_stables", "golden_valley", 24, 7, 19, True, ["storm", "heat"], money("14.00"), 7, 8, 25),
        VenueOpsPolicy("sunset_gp_circuit", "sunset_circuit", 12000, 8, 20, True, ["storm", "snow"], money("30.00"), 5, 16, 35),
        VenueOpsPolicy("paradise_kart_park", "sunset_circuit", 800, 9, 21, True, ["storm", "snow"], money("20.00"), 5, 12, 25),
        VenueOpsPolicy("paradise_bowl_lounge", "paradise_central", 40, 10, 23, False, [], money("10.00"), 21, 5, 10),
        VenueOpsPolicy("adventure_park_zone", "paradise_central", 60, 9, 20, True, ["storm"], money("12.00"), 7, 10, 25),
    ]
    return {p.venue_id: p for p in policies}


@dataclass
class EnvironmentOpsModule:
    """Controls weather closures, operating hours, capacity, bookings, pricing & maintenance."""

    policies: Dict[str, VenueOpsPolicy] = field(default_factory=_default_policies)
    bookings: Dict[str, BookingRecord] = field(default_factory=dict)
    maintenance_schedule: List[Dict[str, Any]] = field(default_factory=list)
    alerts: List[LiveAnnouncement] = field(default_factory=list)

    def get_policy(self, venue_id: str) -> VenueOpsPolicy:
        if venue_id not in self.policies:
            self.policies[venue_id] = VenueOpsPolicy(
                venue_id=venue_id,
                region_id="paradise_central",
                capacity=40,
                open_hour=8,
                close_hour=21,
                outdoor=False,
                blocked_weather=[],
                base_booking_fee=money("10.00"),
                maintenance_interval_days=14,
            )
        return self.policies[venue_id]

    def apply_weather_update(self, region_id: str, weather: str) -> List[LiveAnnouncement]:
        """Temporarily close/reopen outdoor venues in region with assertive aria-live alerts."""
        if weather not in VALID_WEATHER:
            raise ValueError(f"Unsupported weather condition: {weather}")
        emitted: List[LiveAnnouncement] = []
        for policy in self.policies.values():
            if policy.region_id != region_id:
                continue
            if policy.outdoor and weather in policy.blocked_weather:
                policy.temporarily_closed = True
                policy.closure_reason = BilingualText(
                    en=f"Temporary closure at {policy.venue_id} due to {weather} weather.",
                    fa=f"تعطیلی موقت {policy.venue_id} به دلیل شرایط جوی {weather}.",
                )
                alert = LiveAnnouncement(text=policy.closure_reason, politeness="assertive")
                emitted.append(alert)
                self.alerts.append(alert)
            elif policy.temporarily_closed:
                policy.temporarily_closed = False
                policy.closure_reason = None
                reopen_msg = BilingualText(
                    en=f"{policy.venue_id} has reopened as weather improved to {weather}.",
                    fa=f"{policy.venue_id} با بهبود هوا به وضعیت {weather} بازگشایی شد.",
                )
                alert = LiveAnnouncement(text=reopen_msg, politeness="polite")
                emitted.append(alert)
                self.alerts.append(alert)
        return emitted

    def check_participation_allowed(
        self,
        venue_id: str,
        hour: int,
        guests: int,
        participant_age: int,
        participant_stamina: int,
        weather: str,
    ) -> Tuple[bool, Optional[LiveAnnouncement]]:
        policy = self.get_policy(venue_id)
        if policy.temporarily_closed or (policy.outdoor and weather in policy.blocked_weather):
            return False, LiveAnnouncement(
                BilingualText(
                    f"Venue {venue_id} is temporarily closed due to weather ({weather}).",
                    f"مجموعه {venue_id} به دلیل شرایط جوی ({weather}) موقتاً تعطیل است.",
                ),
                politeness="assertive",
            )
        if not (policy.open_hour <= hour < policy.close_hour):
            return False, LiveAnnouncement(
                BilingualText(
                    f"Venue {venue_id} is outside operating hours ({policy.open_hour}:00-{policy.close_hour}:00).",
                    f"مجموعه {venue_id} خارج از ساعات کاری است ({policy.open_hour}:00 تا {policy.close_hour}:00).",
                ),
                politeness="polite",
            )
        if policy.current_occupancy + guests > policy.capacity:
            return False, LiveAnnouncement(
                BilingualText(
                    f"Venue {venue_id} is at capacity ({policy.current_occupancy}/{policy.capacity}).",
                    f"ظرفیت مجموعه {venue_id} تکمیل است ({policy.current_occupancy}/{policy.capacity}).",
                ),
                politeness="assertive",
            )
        if participant_age < policy.min_age:
            return False, LiveAnnouncement(
                BilingualText(
                    f"Minimum age for {venue_id} is {policy.min_age}.",
                    f"حداقل سن مجاز برای {venue_id} برابر {policy.min_age} سال است.",
                ),
                politeness="polite",
            )
        if participant_stamina < policy.min_stamina:
            return False, LiveAnnouncement(
                BilingualText(
                    f"Minimum stamina for {venue_id} is {policy.min_stamina}.",
                    f"حداقل استقامت لازم برای {venue_id} برابر {policy.min_stamina} است.",
                ),
                politeness="polite",
            )
        return True, None

    def create_booking(
        self,
        venue_id: str,
        character_id: str,
        guests: int,
        hour: int,
        participant_age: int,
        participant_stamina: int,
        weather: str = "clear",
    ) -> BookingRecord:
        allowed, alert = self.check_participation_allowed(
            venue_id, hour, guests, participant_age, participant_stamina, weather
        )
        if not allowed:
            if alert:
                self.alerts.append(alert)
                raise RuntimeError(alert.render("en"))
            raise RuntimeError(f"Booking rejected for {venue_id}.")
        policy = self.get_policy(venue_id)
        policy.current_occupancy += guests
        booking_id = f"bk_{len(self.bookings) + 1:04d}"
        price = money(policy.base_booking_fee * guests)
        rec = BookingRecord(
            booking_id=booking_id,
            venue_id=venue_id,
            character_id=character_id,
            guests=guests,
            hour=hour,
            price=price,
        )
        self.bookings[booking_id] = rec
        return rec

    def schedule_maintenance(self, venue_id: str, equipment_name: str, day_number: int, cost: Decimal) -> Dict[str, Any]:
        entry = {
            "venue_id": venue_id,
            "equipment": equipment_name,
            "scheduled_day": day_number,
            "cost": fmt_money(money(cost)),
            "status": "scheduled",
        }
        self.maintenance_schedule.append(entry)
        return entry

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policies": {k: v.to_dict() for k, v in self.policies.items()},
            "bookings": {k: v.to_dict() for k, v in self.bookings.items()},
            "maintenance_schedule": list(self.maintenance_schedule),
            "alerts": [a.to_dict() for a in self.alerts],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvironmentOpsModule":
        return cls(
            policies={k: VenueOpsPolicy.from_dict(v) for k, v in data.get("policies", {}).items()} or _default_policies(),
            bookings={k: BookingRecord.from_dict(v) for k, v in data.get("bookings", {}).items()},
            maintenance_schedule=list(data.get("maintenance_schedule", [])),
            alerts=[LiveAnnouncement.from_dict(a) for a in data.get("alerts", [])],
        )
