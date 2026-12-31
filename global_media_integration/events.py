"""Section C: International Events — 15 distinct event types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .models import (
    AuthoritativeEventLog,
    BilingualText,
    VerifiedSimulationEvent,
    money,
    utc_now_iso,
    validate_id,
    validate_non_negative,
)

INTERNATIONAL_EVENT_TYPES: tuple[str, ...] = (
    "world_tech_expo",
    "industrial_expo",
    "book_fair",
    "cultural_festival",
    "music_festival",
    "science_conference",
    "economic_summit",
    "tourism_expo",
    "international_sports_competition",
    "fictional_film_festival",
    "university_event",
    "business_summit",
    "transport_event",
    "environmental_conference",
    "corporate_product_expo",
)

_TYPE_TO_NEWS_TYPE = {
    "world_tech_expo": "tech_expo",
    "industrial_expo": "international_event",
    "book_fair": "cultural_event",
    "cultural_festival": "cultural_event",
    "music_festival": "cultural_event",
    "science_conference": "international_conference",
    "economic_summit": "international_conference",
    "tourism_expo": "tourism_event",
    "international_sports_competition": "sports_event",
    "fictional_film_festival": "cultural_event",
    "university_event": "university_opening",
    "business_summit": "international_conference",
    "transport_event": "international_event",
    "environmental_conference": "environmental_project",
    "corporate_product_expo": "foreign_company_entry",
}


@dataclass
class InternationalEvent:
    event_id: str
    event_type: str
    title: BilingualText
    host_country: str
    city: str
    venue: str
    start_tick: int
    end_tick: int
    capacity: int
    cost_usd: Decimal
    organizer: str
    participants: list[str] = field(default_factory=list)
    status: str = "scheduled"  # "scheduled", "active", "completed"

    def __post_init__(self) -> None:
        validate_id(self.event_id, field_name="event_id")
        if self.event_type not in INTERNATIONAL_EVENT_TYPES:
            raise ValueError(f"Unsupported international event_type: {self.event_type}")
        if self.capacity <= 0:
            raise ValueError("capacity must be > 0")
        if self.end_tick < self.start_tick:
            raise ValueError("end_tick must be >= start_tick")
        self.cost_usd = money(self.cost_usd, field_name="cost_usd")
        validate_non_negative(self.cost_usd, field_name="cost_usd")

    def add_participant(self, participant_id: str) -> None:
        validate_id(participant_id, field_name="participant_id")
        if participant_id in self.participants:
            return
        if len(self.participants) >= self.capacity:
            raise ValueError(f"Event {self.event_id} is at full capacity ({self.capacity})")
        self.participants.append(participant_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "title": self.title.to_dict(),
            "host_country": self.host_country,
            "city": self.city,
            "venue": self.venue,
            "start_tick": self.start_tick,
            "end_tick": self.end_tick,
            "capacity": self.capacity,
            "cost_usd": str(self.cost_usd),
            "organizer": self.organizer,
            "participants": list(self.participants),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InternationalEvent":
        return cls(
            event_id=str(data["event_id"]),
            event_type=str(data["event_type"]),
            title=BilingualText.from_dict(data["title"]),
            host_country=str(data["host_country"]),
            city=str(data["city"]),
            venue=str(data["venue"]),
            start_tick=int(data["start_tick"]),
            end_tick=int(data["end_tick"]),
            capacity=int(data["capacity"]),
            cost_usd=money(data["cost_usd"], field_name="cost_usd"),
            organizer=str(data["organizer"]),
            participants=list(data.get("participants", [])),
            status=str(data.get("status", "scheduled")),
        )


class InternationalEventRegistry:
    """Manages scheduling, participant registration, and authoritative event logging."""

    def __init__(self, event_log: AuthoritativeEventLog) -> None:
        self.event_log = event_log
        self.events: dict[str, InternationalEvent] = {}

    def schedule_event(self, event: InternationalEvent, *, record_to_log: bool = True) -> InternationalEvent:
        self.events[event.event_id] = event
        if record_to_log:
            self.event_log.record(
                VerifiedSimulationEvent(
                    event_id=f"LOG-{event.event_id}",
                    event_type=_TYPE_TO_NEWS_TYPE[event.event_type],
                    tick=event.start_tick,
                    timestamp=utc_now_iso(),
                    country_code=event.host_country,
                    city=event.city,
                    actor_ids=[event.organizer, *event.participants],
                    metrics={
                        "event_type": event.event_type,
                        "cost_usd": str(event.cost_usd),
                        "capacity": str(event.capacity),
                    },
                    summary=BilingualText(
                        en=f"{event.title.en} hosted at {event.venue} by {event.organizer}.",
                        fa=f"{event.title.fa} به میزبانی {event.venue} و سازماندهی {event.organizer}.",
                    ),
                    source_package="global_media_integration.events",
                )
            )
        return event

    def advance_tick(self, current_tick: int) -> list[InternationalEvent]:
        updated: list[InternationalEvent] = []
        for ev in self.events.values():
            prev = ev.status
            if current_tick < ev.start_tick:
                ev.status = "scheduled"
            elif ev.start_tick <= current_tick <= ev.end_tick:
                ev.status = "active"
            else:
                ev.status = "completed"
            if ev.status != prev:
                updated.append(ev)
        return updated

    def total_budget_usd(self) -> Decimal:
        return money(sum((e.cost_usd for e in self.events.values()), Decimal("0.00")))

    def to_dict(self) -> dict[str, Any]:
        return {"events": [e.to_dict() for e in self.events.values()]}

    @classmethod
    def from_dict(cls, data: dict[str, Any], event_log: AuthoritativeEventLog) -> "InternationalEventRegistry":
        reg = cls(event_log)
        for raw in data.get("events", []):
            reg.events[str(raw["event_id"])] = InternationalEvent.from_dict(raw)
        return reg
