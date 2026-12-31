"""Section A — City Events: 15 canonical city event types and registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from .models import LocalizedText, d_to_str, money


class EventType(str, Enum):
    """The 15 required city cultural and creative event types."""

    MUSIC_FESTIVAL = "music_festival"
    FILM_FESTIVAL = "film_festival"
    THEATRE_FESTIVAL = "theatre_festival"
    VISUAL_ARTS_FESTIVAL = "visual_arts_festival"
    BOOK_FAIR = "book_fair"
    HANDICRAFTS_EXPO = "handicrafts_expo"
    CREATIVE_TECH_EXPO = "creative_tech_expo"
    FOOD_FESTIVAL = "food_festival"
    FASHION_EXPO = "fashion_expo"
    ART_COMPETITION = "art_competition"
    LOCAL_CULTURAL_FESTIVAL = "local_cultural_festival"
    PHOTOGRAPHY_EXPO = "photography_expo"
    LEGAL_STREET_ART = "legal_street_art"
    SEASONAL_FESTIVAL = "seasonal_festival"
    OCCASION_EVENT = "occasion_event"


EVENT_TYPE_LABELS: dict[EventType, LocalizedText] = {
    EventType.MUSIC_FESTIVAL: LocalizedText("Music Festival", "جشنواره موسیقی"),
    EventType.FILM_FESTIVAL: LocalizedText("Film Festival", "جشنواره فیلم"),
    EventType.THEATRE_FESTIVAL: LocalizedText("Theatre Festival", "جشنواره تئاتر"),
    EventType.VISUAL_ARTS_FESTIVAL: LocalizedText("Visual Arts Festival", "جشنواره هنرهای تجسمی"),
    EventType.BOOK_FAIR: LocalizedText("Book Fair", "نمایشگاه کتاب"),
    EventType.HANDICRAFTS_EXPO: LocalizedText("Handicrafts Expo", "نمایشگاه صنایع دستی"),
    EventType.CREATIVE_TECH_EXPO: LocalizedText("Creative Tech Expo", "نمایشگاه فناوری خلاق"),
    EventType.FOOD_FESTIVAL: LocalizedText("Food Festival", "جشنواره غذا"),
    EventType.FASHION_EXPO: LocalizedText("Fashion Expo", "نمایشگاه مد و لباس"),
    EventType.ART_COMPETITION: LocalizedText("Art Competition", "مسابقه هنری"),
    EventType.LOCAL_CULTURAL_FESTIVAL: LocalizedText("Local Cultural Festival", "جشنواره فرهنگ بومی"),
    EventType.PHOTOGRAPHY_EXPO: LocalizedText("Photography Expo", "نمایشگاه عکاسی"),
    EventType.LEGAL_STREET_ART: LocalizedText("Legal Street Art Event", "رویداد مجاز هنر خیابانی"),
    EventType.SEASONAL_FESTIVAL: LocalizedText("Seasonal Festival", "جشنواره فصلی"),
    EventType.OCCASION_EVENT: LocalizedText("Occasion Event", "رویداد مناسبتی"),
}


@dataclass(slots=True)
class CityEvent:
    """Represents a single city-level cultural or creative event."""

    event_id: str
    event_type: EventType
    title: LocalizedText
    city: str
    venue_id: str
    start_date: str
    end_date: str
    ticket_price: Decimal
    capacity: int
    audio_guide_available: bool = True
    requires_permit: bool = False
    permit_approved: bool = True
    tags: list[str] = field(default_factory=list)
    active: bool = True

    def __post_init__(self) -> None:
        self.ticket_price = money(self.ticket_price)
        if self.event_type == EventType.LEGAL_STREET_ART:
            self.requires_permit = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "title": self.title.to_dict(),
            "city": self.city,
            "venue_id": self.venue_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "ticket_price": d_to_str(self.ticket_price),
            "capacity": self.capacity,
            "audio_guide_available": self.audio_guide_available,
            "requires_permit": self.requires_permit,
            "permit_approved": self.permit_approved,
            "tags": list(self.tags),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CityEvent":
        return cls(
            event_id=data["event_id"],
            event_type=EventType(data["event_type"]),
            title=LocalizedText.from_dict(data["title"]),
            city=data["city"],
            venue_id=data["venue_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            ticket_price=money(data.get("ticket_price", "0")),
            capacity=int(data.get("capacity", 100)),
            audio_guide_available=bool(data.get("audio_guide_available", True)),
            requires_permit=bool(data.get("requires_permit", False)),
            permit_approved=bool(data.get("permit_approved", True)),
            tags=list(data.get("tags", [])),
            active=bool(data.get("active", True)),
        )


class EventRegistry:
    """Registry managing city events and supporting voice-ready search."""

    def __init__(self) -> None:
        self._events: dict[str, CityEvent] = {}

    def register(self, event: CityEvent) -> None:
        self._events[event.event_id] = event

    def get(self, event_id: str) -> CityEvent | None:
        return self._events.get(event_id)

    def all_events(self) -> list[CityEvent]:
        return list(self._events.values())

    def active_events(self) -> list[CityEvent]:
        return [e for e in self._events.values() if e.active]

    def by_type(self, event_type: EventType) -> list[CityEvent]:
        return [e for e in self._events.values() if e.event_type == event_type]

    def covered_types(self) -> set[EventType]:
        return {e.event_type for e in self._events.values()}

    def search(self, query: str, city: str | None = None) -> list[CityEvent]:
        q = query.strip().lower()
        results: list[CityEvent] = []
        for event in self._events.values():
            if city and event.city.lower() != city.lower():
                continue
            haystack = " ".join(
                [
                    event.event_id,
                    event.event_type.value,
                    event.title.en,
                    event.title.fa,
                    event.city,
                    " ".join(event.tags),
                ]
            ).lower()
            if not q or q in haystack:
                results.append(event)
        return results

    def to_dict(self) -> dict[str, Any]:
        return {eid: ev.to_dict() for eid, ev in self._events.items()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EventRegistry":
        reg = cls()
        for ev_data in data.values():
            reg.register(CityEvent.from_dict(ev_data))
        return reg


def seed_all_15_city_events() -> EventRegistry:
    """Populate a registry containing one representative event for all 15 EventTypes."""
    reg = EventRegistry()
    seeds = [
        ("evt_music_01", EventType.MUSIC_FESTIVAL, "Paradise Sound Festival", "جشنواره صدای بهشت", "Tehran", "ctr_azadi_hall", "2026-11-10", "2026-11-13", "45.00", 1800, ["music", "concert", "live"]),
        ("evt_film_01", EventType.FILM_FESTIVAL, "Lantern International Film Fest", "جشنواره بین‌المللی فیلم فانوس", "Shiraz", "ctr_pars_museum", "2026-11-15", "2026-11-19", "28.00", 650, ["film", "cinema", "screening"]),
        ("evt_theatre_01", EventType.THEATRE_FESTIVAL, "Isfahan Stage Biennale", "دوسالانه تئاتر اصفهان", "Isfahan", "ctr_isfahan_theatre", "2026-11-20", "2026-11-24", "32.00", 900, ["theatre", "drama", "stage"]),
        ("evt_visual_01", EventType.VISUAL_ARTS_FESTIVAL, "Azure Brush Visual Arts Fest", "جشنواره هنرهای تجسمی لاجورد", "Shiraz", "ctr_pars_museum", "2026-12-01", "2026-12-05", "18.00", 650, ["art", "painting", "gallery"]),
        ("evt_book_01", EventType.BOOK_FAIR, "Paradise Book Fair", "نمایشگاه کتاب بهشت", "Tehran", "ctr_paradise_expo", "2026-12-02", "2026-12-08", "10.00", 4500, ["books", "literature", "publishing"]),
        ("evt_craft_01", EventType.HANDICRAFTS_EXPO, "Heritage Handicrafts Expo", "نمایشگاه صنایع دستی میراث", "Isfahan", "ctr_isfahan_theatre", "2026-12-04", "2026-12-07", "12.00", 850, ["handicrafts", "artisan", "heritage"]),
        ("evt_tech_01", EventType.CREATIVE_TECH_EXPO, "Simurgh Creative Tech Expo", "نمایشگاه فناوری خلاق سیمرغ", "Tehran", "ctr_paradise_expo", "2026-12-09", "2026-12-12", "55.00", 3200, ["tech", "gamedev", "xr"]),
        ("evt_food_01", EventType.FOOD_FESTIVAL, "Saffron & Table Food Fest", "جشنواره غذای زعفران و سفره", "Rasht", "ctr_paradise_expo", "2026-12-11", "2026-12-13", "22.00", 2000, ["food", "culinary", "local"]),
        ("evt_fashion_01", EventType.FASHION_EXPO, "Termeh Fashion & Textile Expo", "نمایشگاه مد و نساجی ترمه", "Isfahan", "ctr_isfahan_theatre", "2026-12-14", "2026-12-16", "40.00", 700, ["fashion", "apparel", "design"]),
        ("evt_comp_01", EventType.ART_COMPETITION, "National Young Artists Cup", "جام ملی هنرمندان جوان", "Tabriz", "ctr_tabriz_gallery", "2026-12-15", "2026-12-17", "15.00", 400, ["competition", "awards", "art"]),
        ("evt_local_01", EventType.LOCAL_CULTURAL_FESTIVAL, "Caspian Folk Heritage Days", "روزهای فرهنگ بومی خزر", "Rasht", "ctr_tabriz_gallery", "2026-12-18", "2026-12-20", "14.00", 500, ["local", "folk", "heritage"]),
        ("evt_photo_01", EventType.PHOTOGRAPHY_EXPO, "Light & Shadow Photography Expo", "نمایشگاه عکاسی نور و سایه", "Tabriz", "ctr_tabriz_gallery", "2026-12-19", "2026-12-22", "16.00", 400, ["photography", "expo", "visual"]),
        ("evt_street_01", EventType.LEGAL_STREET_ART, "Authorized Mural Walk", "پیاده‌روی مجاز نقاشی دیواری", "Tehran", "ctr_azadi_hall", "2026-12-21", "2026-12-21", "0.00", 1200, ["street_art", "mural", "permit"]),
        ("evt_season_01", EventType.SEASONAL_FESTIVAL, "Winter Solstice Lights Fest", "جشنواره نورهای چله زمستان", "Shiraz", "ctr_pars_museum", "2026-12-21", "2026-12-22", "20.00", 1500, ["seasonal", "winter", "lights"]),
        ("evt_occ_01", EventType.OCCASION_EVENT, "City Foundation Gala Night", "شب جشن سالگرد تأسیس شهر", "Tehran", "ctr_azadi_hall", "2026-12-28", "2026-12-28", "75.00", 1800, ["occasion", "gala", "anniversary"]),
    ]
    for eid, etype, en, fa, city, venue_id, start, end, price, cap, tags in seeds:
        reg.register(
            CityEvent(
                event_id=eid,
                event_type=etype,
                title=LocalizedText(en, fa),
                city=city,
                venue_id=venue_id,
                start_date=start,
                end_date=end,
                ticket_price=Decimal(price),
                capacity=cap,
                audio_guide_available=True,
                requires_permit=(etype == EventType.LEGAL_STREET_ART),
                permit_approved=True,
                tags=tags,
            )
        )
    return reg
