"""Section E: Urban Environment & Public Spaces (Amenities, Maintenance, Events, Footfall)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .types import D, LocalizedText, decimal_to_str, parse_iso_date, quantize_pct


class PublicSpaceType(str, Enum):
    NEIGHBORHOOD_PARK = "neighborhood_park"
    LARGE_CITY_PARK = "large_city_park"
    SQUARE = "square"
    PEDESTRIAN_STREET = "pedestrian_street"
    COMMERCIAL_STREET = "commercial_street"
    CULTURAL_SPACE = "cultural_space"
    PLAYGROUND = "playground"


@dataclass
class SpaceAmenities:
    seating_areas: int = 0
    public_restrooms: int = 0
    childrens_playground: bool = False
    lighting: bool = True
    water_fountain: bool = False
    wifi: bool = False
    shaded_canopy: bool = False

    def amenity_score(self) -> Decimal:
        score = D("1.00")
        score += min(D("0.20"), D(self.seating_areas) * D("0.01"))
        score += min(D("0.15"), D(self.public_restrooms) * D("0.05"))
        if self.childrens_playground:
            score += D("0.10")
        if self.lighting:
            score += D("0.08")
        if self.water_fountain:
            score += D("0.05")
        if self.wifi:
            score += D("0.04")
        if self.shaded_canopy:
            score += D("0.06")
        return quantize_pct(score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seating_areas": self.seating_areas,
            "public_restrooms": self.public_restrooms,
            "childrens_playground": self.childrens_playground,
            "lighting": self.lighting,
            "water_fountain": self.water_fountain,
            "wifi": self.wifi,
            "shaded_canopy": self.shaded_canopy,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SpaceAmenities":
        return cls(
            seating_areas=int(data.get("seating_areas", 0)),
            public_restrooms=int(data.get("public_restrooms", 0)),
            childrens_playground=bool(data.get("childrens_playground", False)),
            lighting=bool(data.get("lighting", True)),
            water_fountain=bool(data.get("water_fountain", False)),
            wifi=bool(data.get("wifi", False)),
            shaded_canopy=bool(data.get("shaded_canopy", False)),
        )


@dataclass
class LocalEvent:
    event_id: str
    title: LocalizedText
    event_date: date
    activity_type: str  # "market", "festival", "concert", "sports", "community"
    footfall_multiplier: Decimal = Decimal("1.50")

    def __post_init__(self) -> None:
        self.footfall_multiplier = quantize_pct(self.footfall_multiplier)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title.to_dict(),
            "event_date": self.event_date.isoformat(),
            "activity_type": self.activity_type,
            "footfall_multiplier": decimal_to_str(self.footfall_multiplier),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalEvent":
        return cls(
            event_id=str(data["event_id"]),
            title=LocalizedText.from_dict(data["title"]),
            event_date=parse_iso_date(data["event_date"]),
            activity_type=str(data["activity_type"]),
            footfall_multiplier=quantize_pct(data.get("footfall_multiplier", "1.50")),
        )


@dataclass
class PublicSpace:
    space_id: str
    space_type: PublicSpaceType
    name: LocalizedText
    neighborhood_id: str
    base_capacity: int
    amenities: SpaceAmenities = field(default_factory=SpaceAmenities)
    maintenance_level: Decimal = Decimal("85.00")  # 0..100
    events: List[LocalEvent] = field(default_factory=list)
    last_footfall: int = 0

    def __post_init__(self) -> None:
        self.maintenance_level = quantize_pct(self.maintenance_level)

    def estimate_footfall(
        self,
        hour_of_day: int,
        weather: str = "clear",
        is_weekend: bool = False,
        event_active: bool = False,
    ) -> int:
        """Dynamic citizen footfall driven by time-of-day, weather/condition, maintenance & events."""
        # Time-of-day factor
        if 6 <= hour_of_day < 10:
            tod = D("0.45")
        elif 10 <= hour_of_day < 14:
            tod = D("0.65")
        elif 14 <= hour_of_day < 17:
            tod = D("0.55")
        elif 17 <= hour_of_day < 21:
            tod = D("0.95")
        elif 21 <= hour_of_day <= 23:
            tod = D("0.40") if self.amenities.lighting else D("0.12")
        else:
            tod = D("0.08")

        # Weather condition factor
        w_map = {
            "clear": D("1.00"),
            "cloudy": D("0.90"),
            "windy": D("0.75"),
            "rain": D("0.35"),
            "storm": D("0.10"),
            "snow": D("0.40"),
            "heatwave": D("0.50") if not self.amenities.shaded_canopy else D("0.75"),
        }
        weather_f = w_map.get(weather.lower(), D("0.85"))
        maint_f = max(D("0.20"), self.maintenance_level / D("100"))
        weekend_f = D("1.25") if is_weekend else D("1.00")
        event_f = D("1.00")
        if event_active and self.events:
            event_f = max(e.footfall_multiplier for e in self.events)
        elif event_active:
            event_f = D("1.50")

        raw = D(self.base_capacity) * tod * weather_f * maint_f * weekend_f * event_f * self.amenities.amenity_score()
        count = max(0, int(raw.to_integral_value()))
        self.last_footfall = count
        return count

    def apply_maintenance(self, boost_pct: Decimal) -> Decimal:
        self.maintenance_level = quantize_pct(min(D("100.00"), self.maintenance_level + quantize_pct(boost_pct)))
        return self.maintenance_level

    def degrade_maintenance(self, drop_pct: Decimal) -> Decimal:
        self.maintenance_level = quantize_pct(max(D("0.00"), self.maintenance_level - quantize_pct(drop_pct)))
        return self.maintenance_level

    def to_dict(self) -> Dict[str, Any]:
        return {
            "space_id": self.space_id,
            "space_type": self.space_type.value,
            "name": self.name.to_dict(),
            "neighborhood_id": self.neighborhood_id,
            "base_capacity": self.base_capacity,
            "amenities": self.amenities.to_dict(),
            "maintenance_level": decimal_to_str(self.maintenance_level),
            "events": [e.to_dict() for e in self.events],
            "last_footfall": self.last_footfall,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublicSpace":
        return cls(
            space_id=str(data["space_id"]),
            space_type=PublicSpaceType(data["space_type"]),
            name=LocalizedText.from_dict(data["name"]),
            neighborhood_id=str(data["neighborhood_id"]),
            base_capacity=int(data["base_capacity"]),
            amenities=SpaceAmenities.from_dict(data.get("amenities", {})),
            maintenance_level=quantize_pct(data.get("maintenance_level", "85.00")),
            events=[LocalEvent.from_dict(e) for e in data.get("events", [])],
            last_footfall=int(data.get("last_footfall", 0)),
        )


class PublicSpaceManager:
    """Manages urban public spaces, maintenance, events, and social footfall."""

    def __init__(self) -> None:
        self.spaces: Dict[str, PublicSpace] = {}

    def add_space(self, space: PublicSpace) -> PublicSpace:
        self.spaces[space.space_id] = space
        return space

    def schedule_event(self, space_id: str, event: LocalEvent) -> LocalEvent:
        self.spaces[space_id].events.append(event)
        return event

    def perform_maintenance(self, space_id: str, boost_pct: Decimal = Decimal("15.00")) -> Decimal:
        return self.spaces[space_id].apply_maintenance(boost_pct)

    def simulate_footfall(
        self,
        hour_of_day: int,
        weather: str = "clear",
        is_weekend: bool = False,
        event_active: bool = False,
    ) -> Dict[str, int]:
        return {
            sid: sp.estimate_footfall(hour_of_day, weather, is_weekend, event_active)
            for sid, sp in self.spaces.items()
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"spaces": {k: v.to_dict() for k, v in self.spaces.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PublicSpaceManager":
        mgr = cls()
        for k, v in data.get("spaces", {}).items():
            mgr.spaces[k] = PublicSpace.from_dict(v)
        return mgr
