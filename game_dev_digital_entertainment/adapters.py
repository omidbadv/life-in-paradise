"""Clean adapter interfaces for sibling life-in-paradise modules.

Supports:
- cultural_infrastructure/ (venues, gaming festivals, cultural grants)
- music_industry/ (game composers, licensed fictional soundtracks)
- film_theatre_media/ (adaptations, trailers, press & broadcast media links)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, d_from_str, d_to_str


@dataclass
class CulturalVenueLink:
    """Adapter record linking gaming events/arenas to cultural_infrastructure/."""

    venue_id: str
    venue_name: str
    district: str
    capacity: int
    cultural_grant: Decimal = field(default_factory=lambda: D("0.00"))
    module: str = "cultural_infrastructure"

    def __post_init__(self) -> None:
        self.cultural_grant = D(self.cultural_grant)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module": self.module,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "district": self.district,
            "capacity": self.capacity,
            "cultural_grant": d_to_str(self.cultural_grant),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalVenueLink":
        return cls(
            venue_id=data["venue_id"],
            venue_name=data["venue_name"],
            district=data["district"],
            capacity=int(data["capacity"]),
            cultural_grant=d_from_str(data.get("cultural_grant", "0.00")),
            module=data.get("module", "cultural_infrastructure"),
        )


@dataclass
class MusicComposerLink:
    """Adapter record linking game composers/soundtracks to music_industry/."""

    composer_id: str
    composer_name: str
    track_title: str
    commission_fee: Decimal
    royalty_rate: Decimal = field(default_factory=lambda: D("0.05"))
    module: str = "music_industry"

    def __post_init__(self) -> None:
        self.commission_fee = D(self.commission_fee)
        self.royalty_rate = D(self.royalty_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module": self.module,
            "composer_id": self.composer_id,
            "composer_name": self.composer_name,
            "track_title": self.track_title,
            "commission_fee": d_to_str(self.commission_fee),
            "royalty_rate": d_to_str(self.royalty_rate),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MusicComposerLink":
        return cls(
            composer_id=data["composer_id"],
            composer_name=data["composer_name"],
            track_title=data["track_title"],
            commission_fee=d_from_str(data["commission_fee"]),
            royalty_rate=d_from_str(data.get("royalty_rate", "0.05")),
            module=data.get("module", "music_industry"),
        )


@dataclass
class FilmTheatreMediaLink:
    """Adapter record linking games/esports coverage to film_theatre_media/."""

    media_id: str
    title: str
    media_type: str  # "trailer" | "documentary" | "broadcast" | "press_review" | "adaptation"
    outlet_name: str
    license_fee: Decimal = field(default_factory=lambda: D("0.00"))
    module: str = "film_theatre_media"

    def __post_init__(self) -> None:
        self.license_fee = D(self.license_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module": self.module,
            "media_id": self.media_id,
            "title": self.title,
            "media_type": self.media_type,
            "outlet_name": self.outlet_name,
            "license_fee": d_to_str(self.license_fee),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmTheatreMediaLink":
        return cls(
            media_id=data["media_id"],
            title=data["title"],
            media_type=data["media_type"],
            outlet_name=data["outlet_name"],
            license_fee=d_from_str(data.get("license_fee", "0.00")),
            module=data.get("module", "film_theatre_media"),
        )


@dataclass
class IndustryAdapterHub:
    """Registry holding cross-module links cleanly without tight coupling."""

    cultural_venues: List[CulturalVenueLink] = field(default_factory=list)
    music_links: List[MusicComposerLink] = field(default_factory=list)
    media_links: List[FilmTheatreMediaLink] = field(default_factory=list)

    def link_venue(self, venue: CulturalVenueLink) -> None:
        self.cultural_venues.append(venue)

    def link_composer(self, composer: MusicComposerLink) -> None:
        self.music_links.append(composer)

    def link_media(self, media: FilmTheatreMediaLink) -> None:
        self.media_links.append(media)

    def total_music_commissions(self) -> Decimal:
        total = Decimal("0.00")
        for item in self.music_links:
            total += item.commission_fee
        return D(total)

    def total_media_licenses(self) -> Decimal:
        total = Decimal("0.00")
        for item in self.media_links:
            total += item.license_fee
        return D(total)

    def total_cultural_grants(self) -> Decimal:
        total = Decimal("0.00")
        for item in self.cultural_venues:
            total += item.cultural_grant
        return D(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cultural_venues": [v.to_dict() for v in self.cultural_venues],
            "music_links": [m.to_dict() for m in self.music_links],
            "media_links": [m.to_dict() for m in self.media_links],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IndustryAdapterHub":
        return cls(
            cultural_venues=[
                CulturalVenueLink.from_dict(v) for v in data.get("cultural_venues", [])
            ],
            music_links=[
                MusicComposerLink.from_dict(m) for m in data.get("music_links", [])
            ],
            media_links=[
                FilmTheatreMediaLink.from_dict(m) for m in data.get("media_links", [])
            ],
        )
