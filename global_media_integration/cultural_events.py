"""Section D: Competitions & Cultural Exchanges.

Covers multi-country science/sports/art/music/handicrafts/tech competitions,
cultural exchanges, public visiting programs, Decimal ticket sales,
participant travel & accommodation, tourism boost effect, and results archive.
"""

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

CULTURAL_PROGRAM_TYPES = (
    "science_competition",
    "sports_competition",
    "art_festival",
    "fictional_music_competition",
    "handicrafts_expo",
    "tech_competition",
    "cultural_exchange",
    "public_visiting_program",
)


@dataclass
class ParticipantStay:
    participant_id: str
    country_code: str
    travel_cost_usd: Decimal
    accommodation_cost_usd: Decimal

    def __post_init__(self) -> None:
        validate_id(self.participant_id, field_name="participant_id")
        self.travel_cost_usd = money(self.travel_cost_usd, field_name="travel_cost_usd")
        self.accommodation_cost_usd = money(self.accommodation_cost_usd, field_name="accommodation_cost_usd")
        validate_non_negative(self.travel_cost_usd, field_name="travel_cost_usd")
        validate_non_negative(self.accommodation_cost_usd, field_name="accommodation_cost_usd")

    def to_dict(self) -> dict[str, str]:
        return {
            "participant_id": self.participant_id,
            "country_code": self.country_code,
            "travel_cost_usd": str(self.travel_cost_usd),
            "accommodation_cost_usd": str(self.accommodation_cost_usd),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ParticipantStay":
        return cls(
            participant_id=str(data["participant_id"]),
            country_code=str(data["country_code"]),
            travel_cost_usd=money(data["travel_cost_usd"]),
            accommodation_cost_usd=money(data["accommodation_cost_usd"]),
        )


@dataclass
class CompetitionResult:
    program_id: str
    winner_id: str
    winner_country: str
    runner_up_id: str
    runner_up_country: str
    tick: int
    notes: BilingualText

    def to_dict(self) -> dict[str, Any]:
        return {
            "program_id": self.program_id,
            "winner_id": self.winner_id,
            "winner_country": self.winner_country,
            "runner_up_id": self.runner_up_id,
            "runner_up_country": self.runner_up_country,
            "tick": self.tick,
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CompetitionResult":
        return cls(
            program_id=str(data["program_id"]),
            winner_id=str(data["winner_id"]),
            winner_country=str(data["winner_country"]),
            runner_up_id=str(data["runner_up_id"]),
            runner_up_country=str(data["runner_up_country"]),
            tick=int(data["tick"]),
            notes=BilingualText.from_dict(data["notes"]),
        )


@dataclass
class CulturalExchangeProgram:
    program_id: str
    program_type: str
    title: BilingualText
    host_country: str
    city: str
    participating_countries: list[str]
    tick: int
    ticket_price_usd: Decimal
    tickets_sold: int = 0
    ticket_revenue_usd: Decimal = Decimal("0.00")
    stays: list[ParticipantStay] = field(default_factory=list)
    tourism_boost_index: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        validate_id(self.program_id, field_name="program_id")
        if self.program_type not in CULTURAL_PROGRAM_TYPES:
            raise ValueError(f"Unsupported cultural program_type: {self.program_type}")
        self.ticket_price_usd = money(self.ticket_price_usd, field_name="ticket_price_usd")
        validate_non_negative(self.ticket_price_usd, field_name="ticket_price_usd")

    def sell_tickets(self, count: int) -> Decimal:
        if count < 0:
            raise ValueError("Ticket count cannot be negative")
        rev = money(self.ticket_price_usd * Decimal(count), field_name="ticket_revenue_usd")
        self.tickets_sold += count
        self.ticket_revenue_usd = money(self.ticket_revenue_usd + rev)
        self.tourism_boost_index = money(
            self.tourism_boost_index + (Decimal(count) * Decimal("0.05")) + Decimal(len(self.participating_countries)) * Decimal("0.50")
        )
        return rev

    def add_participant_stay(self, stay: ParticipantStay) -> None:
        self.stays.append(stay)
        if stay.country_code not in self.participating_countries:
            self.participating_countries.append(stay.country_code)

    def total_travel_and_accommodation_usd(self) -> Decimal:
        return money(sum((s.travel_cost_usd + s.accommodation_cost_usd for s in self.stays), Decimal("0.00")))

    def to_dict(self) -> dict[str, Any]:
        return {
            "program_id": self.program_id,
            "program_type": self.program_type,
            "title": self.title.to_dict(),
            "host_country": self.host_country,
            "city": self.city,
            "participating_countries": list(self.participating_countries),
            "tick": self.tick,
            "ticket_price_usd": str(self.ticket_price_usd),
            "tickets_sold": self.tickets_sold,
            "ticket_revenue_usd": str(self.ticket_revenue_usd),
            "stays": [s.to_dict() for s in self.stays],
            "tourism_boost_index": str(self.tourism_boost_index),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CulturalExchangeProgram":
        return cls(
            program_id=str(data["program_id"]),
            program_type=str(data["program_type"]),
            title=BilingualText.from_dict(data["title"]),
            host_country=str(data["host_country"]),
            city=str(data["city"]),
            participating_countries=list(data.get("participating_countries", [])),
            tick=int(data["tick"]),
            ticket_price_usd=money(data["ticket_price_usd"]),
            tickets_sold=int(data.get("tickets_sold", 0)),
            ticket_revenue_usd=money(data.get("ticket_revenue_usd", "0.00")),
            stays=[ParticipantStay.from_dict(s) for s in data.get("stays", [])],
            tourism_boost_index=money(data.get("tourism_boost_index", "0.00")),
        )


class CulturalEventsManager:
    """Tracks cultural exchanges, competitions, revenue, tourism boost, and results archive."""

    def __init__(self, event_log: AuthoritativeEventLog) -> None:
        self.event_log = event_log
        self.programs: dict[str, CulturalExchangeProgram] = {}
        self.results_archive: list[CompetitionResult] = []

    def register_program(self, program: CulturalExchangeProgram) -> CulturalExchangeProgram:
        self.programs[program.program_id] = program
        return program

    def record_result(self, result: CompetitionResult) -> CompetitionResult:
        prog = self.programs[result.program_id]
        self.results_archive.append(result)
        news_type = "sports_event" if prog.program_type == "sports_competition" else (
            "science_achievement" if prog.program_type in ("science_competition", "tech_competition") else "cultural_event"
        )
        self.event_log.record(
            VerifiedSimulationEvent(
                event_id=f"RES-{result.program_id}-{result.tick}",
                event_type=news_type,
                tick=result.tick,
                timestamp=utc_now_iso(),
                country_code=prog.host_country,
                city=prog.city,
                actor_ids=[result.winner_id, result.runner_up_id],
                metrics={
                    "winner_country": result.winner_country,
                    "ticket_revenue_usd": str(prog.ticket_revenue_usd),
                    "tourism_boost": str(prog.tourism_boost_index),
                },
                summary=result.notes,
                source_package="global_media_integration.cultural_events",
            )
        )
        return result

    def total_ticket_revenue_usd(self) -> Decimal:
        return money(sum((p.ticket_revenue_usd for p in self.programs.values()), Decimal("0.00")))

    def to_dict(self) -> dict[str, Any]:
        return {
            "programs": [p.to_dict() for p in self.programs.values()],
            "results_archive": [r.to_dict() for r in self.results_archive],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], event_log: AuthoritativeEventLog) -> "CulturalEventsManager":
        mgr = cls(event_log)
        for raw_p in data.get("programs", []):
            mgr.register_program(CulturalExchangeProgram.from_dict(raw_p))
        for raw_r in data.get("results_archive", []):
            mgr.results_archive.append(CompetitionResult.from_dict(raw_r))
        return mgr
