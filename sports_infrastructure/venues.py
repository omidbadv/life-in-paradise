"""Sections B & C: 21 Sports Venue Types and Full 14-Field Venue Specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .adapters import SportsAdapters
from .models import (
    ActiveEvent,
    AmbientAudioProfile,
    BookingRecord,
    Coordinates,
    EquipmentItem,
    MaintenanceStatus,
    OperatingHours,
    StaffMember,
    VenueType,
    money,
    parse_decimal,
)


def default_audio_profile(venue_type: VenueType) -> AmbientAudioProfile:
    """Provide a realistic fictional ambient audio profile descriptor per venue type."""
    profiles: Dict[VenueType, Tuple[str, str, str, str, List[str]]] = {
        VenueType.FOOTBALL_STADIUM: (
            "Open-air stadium buzz, distant crowd cheers, referee whistles, and turf footsteps.",
            "همهمه ورزشگاه روباز، تشویق دوردست تماشاگران، سوت داور و صدای قدم‌ها روی چمن.",
            "high",
            "open_air_bowl",
            ["crowd", "whistle", "turf"],
        ),
        VenueType.PUBLIC_SWIMMING_POOL: (
            "Echoing water splashes, gentle lane ripples, and soft ventilation hum.",
            "پژواک شلپ‌شلپ آب، موج ملایم لاین‌ها و صدای آرام تهویه.",
            "moderate",
            "tiled_wet_echo",
            ["water", "splash", "ventilation"],
        ),
        VenueType.COMPETITION_POOL: (
            "Crisp starting buzzers, rhythmic freestyle strokes, and echoing announcer chimes.",
            "صدای واضح بوق استارت، ضربات منظم شنا و پژواک اعلام گوینده.",
            "high",
            "large_tiled_hall",
            ["buzzer", "water", "announcer"],
        ),
        VenueType.BOWLING_ALLEY: (
            "Rolling bowling balls, crisp pin crashes, and upbeat lounge hum.",
            "غلتش توپ‌های بولینگ، برخورد پین‌ها و همهمه ملایم سالن.",
            "moderate",
            "long_lane_hall",
            ["rolling_ball", "pins", "chatter"],
        ),
        VenueType.EQUESTRIAN_CENTER: (
            "Rhythmic hooves on sand arena, gentle horse snorts, and open breeze.",
            "ضرباهنگ سم اسب‌ها روی مانژ شنی، نفس‌کشیدن اسب و نسیم فضای باز.",
            "low",
            "open_arena",
            ["hooves", "breeze", "sand"],
        ),
        VenueType.WATER_SPORTS_COMPLEX: (
            "Lapping shoreline waves, paddling splashes, and coastal wind.",
            "برخورد موج‌ها به ساحل، صدای پاروزنی و باد ساحلی.",
            "moderate",
            "open_waterfront",
            ["waves", "paddle", "wind"],
        ),
    }
    if venue_type in profiles:
        en, fa, intensity, acoustics, tags = profiles[venue_type]
    else:
        label = venue_type.value.replace("_", " ")
        en = f"Focused {label} acoustics with athletic footsteps, equipment cues, and balanced hall ambience."
        fa = f"آکوستیک متعادل {label} همراه با صدای قدم ورزشکاران، تجهیزات ورزشی و فضای سالن."
        intensity, acoustics, tags = "moderate", "indoor_hall", [venue_type.value, "ambience"]
    return AmbientAudioProfile(
        profile_id=f"AUD-{venue_type.value.upper()}",
        description_en=en,
        description_fa=fa,
        intensity=intensity,
        acoustics=acoustics,
        sound_tags=tags,
    )


@dataclass
class Venue:
    """Complete venue model implementing all 14 required specifications (Section C)."""

    venue_id: str  # 1. Unique ID
    name: str  # 2a. Name
    coordinates: Coordinates  # 2b. Location coordinates
    city: str  # 3a. City
    district: str  # 3b. District
    venue_type: VenueType  # B. One of 21 venue types
    sport_type: str  # 4. Sport type
    spectator_capacity: int  # 5. Spectator capacity
    athlete_capacity: int  # 6. Athlete capacity
    equipment_inventory: List[EquipmentItem] = field(default_factory=list)  # 7. Equipment inventory
    assigned_staff: List[StaffMember] = field(default_factory=list)  # 8. Assigned staff
    operating_hours: OperatingHours = field(default_factory=lambda: OperatingHours(6, 22))  # 9. Operating hours
    usage_fee: Decimal = field(default_factory=lambda: money("25.00"))  # 10. Usage fee (Decimal)
    maintenance_status: MaintenanceStatus = MaintenanceStatus.OPERATIONAL  # 11. Maintenance status
    booking_schedule: List[BookingRecord] = field(default_factory=list)  # 12. Booking schedule
    active_events: List[ActiveEvent] = field(default_factory=list)  # 13. Active events
    ambient_audio_profile: AmbientAudioProfile = field(
        default_factory=lambda: default_audio_profile(VenueType.MULTIPURPOSE_COMPLEX)
    )  # 14. Dedicated ambient audio profile descriptor

    def get_equipment(self, item_id: str) -> Optional[EquipmentItem]:
        for item in self.equipment_inventory:
            if item.item_id == item_id:
                return item
        return None

    def distance_from_km(self, coords: Coordinates) -> float:
        return self.coordinates.distance_to_km(coords)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "venue_id": self.venue_id,
            "name": self.name,
            "coordinates": self.coordinates.to_dict(),
            "city": self.city,
            "district": self.district,
            "venue_type": self.venue_type.value,
            "sport_type": self.sport_type,
            "spectator_capacity": self.spectator_capacity,
            "athlete_capacity": self.athlete_capacity,
            "equipment_inventory": [e.to_dict() for e in self.equipment_inventory],
            "assigned_staff": [s.to_dict() for s in self.assigned_staff],
            "operating_hours": self.operating_hours.to_dict(),
            "usage_fee": str(money(self.usage_fee)),
            "maintenance_status": self.maintenance_status.value,
            "booking_schedule": [b.to_dict() for b in self.booking_schedule],
            "active_events": [ev.to_dict() for ev in self.active_events],
            "ambient_audio_profile": self.ambient_audio_profile.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Venue":
        return cls(
            venue_id=data["venue_id"],
            name=data["name"],
            coordinates=Coordinates.from_dict(data["coordinates"]),
            city=data["city"],
            district=data["district"],
            venue_type=VenueType(data["venue_type"]),
            sport_type=data["sport_type"],
            spectator_capacity=int(data["spectator_capacity"]),
            athlete_capacity=int(data["athlete_capacity"]),
            equipment_inventory=[EquipmentItem.from_dict(e) for e in data.get("equipment_inventory", [])],
            assigned_staff=[StaffMember.from_dict(s) for s in data.get("assigned_staff", [])],
            operating_hours=OperatingHours.from_dict(data["operating_hours"]),
            usage_fee=parse_decimal(data["usage_fee"]),
            maintenance_status=MaintenanceStatus(data.get("maintenance_status", MaintenanceStatus.OPERATIONAL.value)),
            booking_schedule=[BookingRecord.from_dict(b) for b in data.get("booking_schedule", [])],
            active_events=[ActiveEvent.from_dict(ev) for ev in data.get("active_events", [])],
            ambient_audio_profile=AmbientAudioProfile.from_dict(data["ambient_audio_profile"]),
        )


class VenueRegistry:
    """Searchable registry for all sports venues with distance calculations."""

    def __init__(self, adapters: Optional[SportsAdapters] = None) -> None:
        self.adapters = adapters or SportsAdapters.default()
        self.venues: Dict[str, Venue] = {}

    def register_venue(self, venue: Venue) -> None:
        self.venues[venue.venue_id] = venue
        self.adapters.locations.register_place(
            venue.venue_id, venue.name, venue.city, venue.district, venue.coordinates
        )
        self.adapters.qa.emit_event(
            "venue_registered",
            {"venue_id": venue.venue_id, "venue_type": venue.venue_type.value, "city": venue.city},
        )

    def get(self, venue_id: str) -> Optional[Venue]:
        return self.venues.get(venue_id)

    def list_all(self) -> List[Venue]:
        return list(self.venues.values())

    def search(
        self,
        query: str = "",
        venue_type: Optional[VenueType] = None,
        sport_type: Optional[str] = None,
        district: Optional[str] = None,
        max_fee: Optional[Decimal] = None,
        operational_only: bool = False,
        near: Optional[Coordinates] = None,
    ) -> List[Tuple[Venue, Optional[float]]]:
        """Filter venues and optionally sort by distance from coordinates."""
        q = query.strip().lower()
        results: List[Tuple[Venue, Optional[float]]] = []
        for venue in self.venues.values():
            if venue_type is not None and venue.venue_type != venue_type:
                continue
            if sport_type is not None and sport_type.lower() not in venue.sport_type.lower():
                continue
            if district is not None and district.lower() not in venue.district.lower():
                continue
            if max_fee is not None and venue.usage_fee > money(max_fee):
                continue
            if operational_only and venue.maintenance_status != MaintenanceStatus.OPERATIONAL:
                continue
            if q:
                haystack = " ".join(
                    [
                        venue.name.lower(),
                        venue.sport_type.lower(),
                        venue.venue_type.value.replace("_", " ").lower(),
                        venue.city.lower(),
                        venue.district.lower(),
                    ]
                )
                if q not in haystack:
                    continue
            dist = venue.distance_from_km(near) if near is not None else None
            results.append((venue, dist))

        if near is not None:
            results.sort(key=lambda item: item[1] if item[1] is not None else float("inf"))
        return results

    def to_dict(self) -> Dict[str, Any]:
        return {"venues": {k: v.to_dict() for k, v in self.venues.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any], adapters: Optional[SportsAdapters] = None) -> "VenueRegistry":
        reg = cls(adapters=adapters)
        for k, v in data.get("venues", {}).items():
            reg.venues[k] = Venue.from_dict(v)
        return reg
