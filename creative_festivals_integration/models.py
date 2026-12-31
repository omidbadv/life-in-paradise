"""Shared data models, Decimal currency utilities, and bilingual accessibility primitives."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Literal

TWO_DP = Decimal("0.01")
ZERO = Decimal("0.00")

Language = Literal["en", "fa"]
AriaLivePoliteness = Literal["polite", "assertive"]


def safe_decimal(value: Decimal | int | str | None, default: Decimal = ZERO) -> Decimal:
    """Convert a value to Decimal strictly without binary float drift.

    Accepts Decimal, int, str, or None. Rejects raw float by converting via str
    only if unavoidable, preserving exact decimal representation.
    """
    if value is None:
        return default
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        return Decimal(cleaned) if cleaned else default
    return Decimal(str(value))


def money(value: Decimal | int | str | None) -> Decimal:
    """Quantize a monetary value to 2 decimal places using ROUND_HALF_UP."""
    return safe_decimal(value).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def d_to_str(value: Decimal) -> str:
    """Serialize Decimal as a canonical 2-decimal-place string."""
    return str(money(value))


@dataclass(frozen=True, slots=True)
class LocalizedText:
    """Bilingual English/Persian text container with RTL/LTR direction metadata."""

    en: str
    fa: str

    def get(self, lang: Language = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def direction(self, lang: Language = "en") -> str:
        return "rtl" if lang == "fa" else "ltr"

    def to_dict(self) -> dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | str) -> "LocalizedText":
        if isinstance(data, str):
            return cls(en=data, fa=data)
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", data.get("en", ""))))


@dataclass(frozen=True, slots=True)
class AriaLiveAnnouncement:
    """Screen-reader compatible structured announcement for keyboard/voice-ready CLI."""

    message: str
    lang: Language
    politeness: AriaLivePoliteness = "polite"
    direction: str = "ltr"
    category: str = "general"

    def format_cli(self) -> str:
        dir_attr = "rtl" if self.lang == "fa" else self.direction
        return f'[dir="{dir_attr}" aria-live="{self.politeness}" data-category="{self.category}"] {self.message}'

    def to_dict(self) -> dict[str, str]:
        return {
            "message": self.message,
            "lang": self.lang,
            "politeness": self.politeness,
            "direction": "rtl" if self.lang == "fa" else self.direction,
            "category": self.category,
        }


@dataclass(slots=True)
class HallReservation:
    """Venue hall reservation record linked to a festival or live event."""

    reservation_id: str
    venue_id: str
    hall_name: str
    capacity: int
    start_date: str
    end_date: str
    rent_cost: Decimal

    def __post_init__(self) -> None:
        self.rent_cost = money(self.rent_cost)

    def to_dict(self) -> dict[str, Any]:
        return {
            "reservation_id": self.reservation_id,
            "venue_id": self.venue_id,
            "hall_name": self.hall_name,
            "capacity": self.capacity,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "rent_cost": d_to_str(self.rent_cost),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HallReservation":
        return cls(
            reservation_id=data["reservation_id"],
            venue_id=data["venue_id"],
            hall_name=data["hall_name"],
            capacity=int(data["capacity"]),
            start_date=data["start_date"],
            end_date=data["end_date"],
            rent_cost=money(data.get("rent_cost", "0")),
        )


@dataclass(slots=True)
class ArtistContract:
    """Financial and schedule contract between a festival organizer and an artist."""

    contract_id: str
    artist_id: str
    artist_name: str
    festival_id: str
    fee: Decimal
    performance_slot: str
    signed: bool = True
    royalty_rate: Decimal = Decimal("0.05")

    def __post_init__(self) -> None:
        self.fee = money(self.fee)
        self.royalty_rate = safe_decimal(self.royalty_rate)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "artist_id": self.artist_id,
            "artist_name": self.artist_name,
            "festival_id": self.festival_id,
            "fee": d_to_str(self.fee),
            "performance_slot": self.performance_slot,
            "signed": self.signed,
            "royalty_rate": str(self.royalty_rate),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ArtistContract":
        return cls(
            contract_id=data["contract_id"],
            artist_id=data["artist_id"],
            artist_name=data["artist_name"],
            festival_id=data["festival_id"],
            fee=money(data.get("fee", "0")),
            performance_slot=data.get("performance_slot", ""),
            signed=bool(data.get("signed", True)),
            royalty_rate=safe_decimal(data.get("royalty_rate", "0.05")),
        )


@dataclass(slots=True)
class TicketRecord:
    """Record of an individual or batch ticket sale."""

    ticket_id: str
    event_id: str
    festival_id: str
    buyer_npc_id: str
    tier: str
    unit_price: Decimal
    quantity: int
    purchased_on: str
    bundle_id: str | None = None

    def __post_init__(self) -> None:
        self.unit_price = money(self.unit_price)

    @property
    def total_price(self) -> Decimal:
        return money(self.unit_price * self.quantity)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "event_id": self.event_id,
            "festival_id": self.festival_id,
            "buyer_npc_id": self.buyer_npc_id,
            "tier": self.tier,
            "unit_price": d_to_str(self.unit_price),
            "quantity": self.quantity,
            "purchased_on": self.purchased_on,
            "bundle_id": self.bundle_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TicketRecord":
        return cls(
            ticket_id=data["ticket_id"],
            event_id=data["event_id"],
            festival_id=data["festival_id"],
            buyer_npc_id=data["buyer_npc_id"],
            tier=data.get("tier", "standard"),
            unit_price=money(data.get("unit_price", "0")),
            quantity=int(data.get("quantity", 1)),
            purchased_on=data.get("purchased_on", ""),
            bundle_id=data.get("bundle_id"),
        )


@dataclass(slots=True)
class PerformanceSlot:
    """Scheduled performance or session inside a festival program."""

    slot_id: str
    event_id: str
    title: LocalizedText
    artist_ids: list[str]
    venue_hall: str
    start_time: str
    end_time: str
    audio_guide_text: LocalizedText | None = None
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "slot_id": self.slot_id,
            "event_id": self.event_id,
            "title": self.title.to_dict(),
            "artist_ids": list(self.artist_ids),
            "venue_hall": self.venue_hall,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "audio_guide_text": self.audio_guide_text.to_dict() if self.audio_guide_text else None,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PerformanceSlot":
        guide = data.get("audio_guide_text")
        return cls(
            slot_id=data["slot_id"],
            event_id=data["event_id"],
            title=LocalizedText.from_dict(data["title"]),
            artist_ids=list(data.get("artist_ids", [])),
            venue_hall=data.get("venue_hall", ""),
            start_time=data.get("start_time", ""),
            end_time=data.get("end_time", ""),
            audio_guide_text=LocalizedText.from_dict(guide) if guide else None,
            tags=list(data.get("tags", [])),
        )
