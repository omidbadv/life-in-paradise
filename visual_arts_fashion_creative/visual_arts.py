"""Section A: Visual Arts — artist roles, styles, training, commissions, and works.

All artworks, studios, and training programs are strictly fictional / in-world.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .models import (
    ZERO,
    clamp_score,
    dec_str,
    require_positive,
    to_decimal,
)


class ArtistRole(str, Enum):
    """The 7 core visual artist professions."""

    PAINTER = "painter"
    SCULPTOR = "sculptor"
    GRAPHIC_DESIGNER = "graphic_designer"
    PHOTOGRAPHER = "photographer"
    DIGITAL_ARTIST = "digital_artist"
    ILLUSTRATOR = "illustrator"
    HANDICRAFT_ARTIST = "handicraft_artist"


ARTIST_ROLE_LABELS: Dict[ArtistRole, Dict[str, str]] = {
    ArtistRole.PAINTER: {"en": "Painter", "fa": "نقاش"},
    ArtistRole.SCULPTOR: {"en": "Sculptor", "fa": "مجسمه‌ساز"},
    ArtistRole.GRAPHIC_DESIGNER: {"en": "Graphic Designer", "fa": "طراح گرافیک"},
    ArtistRole.PHOTOGRAPHER: {"en": "Photographer", "fa": "عکاس"},
    ArtistRole.DIGITAL_ARTIST: {"en": "Digital Artist", "fa": "هنرمند دیجیتال"},
    ArtistRole.ILLUSTRATOR: {"en": "Illustrator", "fa": "تصویرگر"},
    ArtistRole.HANDICRAFT_ARTIST: {"en": "Handicraft Artist", "fa": "هنرمند صنایع دستی"},
}


@dataclass
class Artwork:
    """A fictional artwork created inside the Life in Paradise world."""

    artwork_id: str
    title: str
    artist_id: str
    role_origin: ArtistRole
    style: str
    medium: str
    description: str
    year_created: int
    quality_score: float = 50.0
    fame: float = 10.0
    base_value: Decimal = field(default_factory=lambda: Decimal("500.00"))
    owner_id: str = ""
    on_public_display: bool = False
    display_venue_id: Optional[str] = None
    provenance: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.base_value = to_decimal(self.base_value)
        self.quality_score = clamp_score(self.quality_score)
        self.fame = clamp_score(self.fame)
        if not self.owner_id:
            self.owner_id = self.artist_id
        if not self.provenance:
            self.provenance.append(
                {
                    "event": "created",
                    "owner_id": self.artist_id,
                    "price": dec_str(ZERO),
                    "year": self.year_created,
                    "notes": f"Original work created by {self.artist_id}",
                }
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artwork_id": self.artwork_id,
            "title": self.title,
            "artist_id": self.artist_id,
            "role_origin": self.role_origin.value,
            "style": self.style,
            "medium": self.medium,
            "description": self.description,
            "year_created": self.year_created,
            "quality_score": self.quality_score,
            "fame": self.fame,
            "base_value": dec_str(self.base_value),
            "owner_id": self.owner_id,
            "on_public_display": self.on_public_display,
            "display_venue_id": self.display_venue_id,
            "provenance": list(self.provenance),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Artwork":
        return cls(
            artwork_id=data["artwork_id"],
            title=data["title"],
            artist_id=data["artist_id"],
            role_origin=ArtistRole(data["role_origin"]),
            style=data["style"],
            medium=data["medium"],
            description=data.get("description", ""),
            year_created=int(data["year_created"]),
            quality_score=float(data.get("quality_score", 50.0)),
            fame=float(data.get("fame", 10.0)),
            base_value=to_decimal(data.get("base_value", "500.00")),
            owner_id=data.get("owner_id", data["artist_id"]),
            on_public_display=bool(data.get("on_public_display", False)),
            display_venue_id=data.get("display_venue_id"),
            provenance=list(data.get("provenance", [])),
        )


@dataclass
class ArtCommission:
    """Paid commission assigned to a visual artist."""

    commission_id: str
    artist_id: str
    client_id: str
    title: str
    style: str
    fee: Decimal
    status: str = "open"  # open | completed | cancelled
    artwork_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.fee = require_positive(self.fee, "commission fee")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "commission_id": self.commission_id,
            "artist_id": self.artist_id,
            "client_id": self.client_id,
            "title": self.title,
            "style": self.style,
            "fee": dec_str(self.fee),
            "status": self.status,
            "artwork_id": self.artwork_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtCommission":
        return cls(
            commission_id=data["commission_id"],
            artist_id=data["artist_id"],
            client_id=data["client_id"],
            title=data["title"],
            style=data["style"],
            fee=to_decimal(data["fee"]),
            status=data.get("status", "open"),
            artwork_id=data.get("artwork_id"),
        )


@dataclass
class ArtistProfile:
    """Visual artist profile tracking role, style, skill, history, income, and reputation."""

    artist_id: str
    name: str
    role: ArtistRole
    style: str
    skill: float = 40.0
    reputation: float = 20.0
    total_income: Decimal = field(default_factory=lambda: Decimal("0.00"))
    training_hours: int = 0
    history: List[str] = field(default_factory=list)
    created_artwork_ids: List[str] = field(default_factory=list)
    is_blind: bool = False

    def __post_init__(self) -> None:
        self.skill = clamp_score(self.skill)
        self.reputation = clamp_score(self.reputation)
        self.total_income = to_decimal(self.total_income)

    def record_income(self, amount: Decimal, reason: str) -> Decimal:
        """Add verified positive Decimal income and append to history."""
        val = require_positive(amount, "artist income")
        self.total_income = to_decimal(self.total_income + val)
        self.history.append(f"Earned {dec_str(val)} ({reason})")
        return self.total_income

    def train(self, program_name: str, hours: int, tuition: Decimal = ZERO) -> Dict[str, Any]:
        """Improve artistic skill through training."""
        if hours <= 0:
            raise ValueError("Training hours must be positive")
        tuition_dec = to_decimal(tuition)
        gain = min(18.0, round(hours * 0.45, 2))
        rep_gain = min(6.0, round(hours * 0.1, 2))
        self.training_hours += hours
        self.skill = clamp_score(self.skill + gain)
        self.reputation = clamp_score(self.reputation + rep_gain)
        self.history.append(
            f"Completed {hours}h training '{program_name}' (tuition {dec_str(tuition_dec)}, +{gain} skill)"
        )
        return {
            "artist_id": self.artist_id,
            "program_name": program_name,
            "hours_added": hours,
            "skill_after": self.skill,
            "reputation_after": self.reputation,
            "tuition": dec_str(tuition_dec),
        }

    def create_artwork(
        self,
        artwork_id: str,
        title: str,
        medium: str,
        description: str,
        year_created: int,
        style_override: Optional[str] = None,
    ) -> Artwork:
        """Create a new fictional artwork scaled by the artist's skill and reputation."""
        quality = clamp_score(self.skill * 0.8 + self.reputation * 0.25 + 10.0)
        fame = clamp_score(self.reputation * 0.4 + quality * 0.1)
        base_value = to_decimal(
            Decimal("200.00")
            + Decimal(str(round(quality, 2))) * Decimal("18.50")
            + Decimal(str(round(self.reputation, 2))) * Decimal("12.00")
        )
        chosen_style = style_override or self.style
        art = Artwork(
            artwork_id=artwork_id,
            title=title,
            artist_id=self.artist_id,
            role_origin=self.role,
            style=chosen_style,
            medium=medium,
            description=description,
            year_created=year_created,
            quality_score=quality,
            fame=fame,
            base_value=base_value,
            owner_id=self.artist_id,
        )
        self.created_artwork_ids.append(artwork_id)
        self.reputation = clamp_score(self.reputation + 2.5)
        self.history.append(f"Created artwork '{title}' ({artwork_id})")
        return art

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artist_id": self.artist_id,
            "name": self.name,
            "role": self.role.value,
            "style": self.style,
            "skill": self.skill,
            "reputation": self.reputation,
            "total_income": dec_str(self.total_income),
            "training_hours": self.training_hours,
            "history": list(self.history),
            "created_artwork_ids": list(self.created_artwork_ids),
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtistProfile":
        return cls(
            artist_id=data["artist_id"],
            name=data["name"],
            role=ArtistRole(data["role"]),
            style=data["style"],
            skill=float(data.get("skill", 40.0)),
            reputation=float(data.get("reputation", 20.0)),
            total_income=to_decimal(data.get("total_income", "0.00")),
            training_hours=int(data.get("training_hours", 0)),
            history=list(data.get("history", [])),
            created_artwork_ids=list(data.get("created_artwork_ids", [])),
            is_blind=bool(data.get("is_blind", False)),
        )


class VisualArtsSystem:
    """Registry managing artists, artworks, training, and art commissions."""

    def __init__(self) -> None:
        self.artists: Dict[str, ArtistProfile] = {}
        self.artworks: Dict[str, Artwork] = {}
        self.commissions: Dict[str, ArtCommission] = {}

    def register_artist(self, artist: ArtistProfile) -> ArtistProfile:
        self.artists[artist.artist_id] = artist
        return artist

    def create_artwork(
        self,
        artist_id: str,
        artwork_id: str,
        title: str,
        medium: str,
        description: str,
        year_created: int,
        style_override: Optional[str] = None,
    ) -> Artwork:
        artist = self.artists[artist_id]
        art = artist.create_artwork(
            artwork_id=artwork_id,
            title=title,
            medium=medium,
            description=description,
            year_created=year_created,
            style_override=style_override,
        )
        self.artworks[art.artwork_id] = art
        return art

    def create_commission(
        self,
        commission_id: str,
        artist_id: str,
        client_id: str,
        title: str,
        style: str,
        fee: Decimal,
    ) -> ArtCommission:
        if artist_id not in self.artists:
            raise KeyError(f"Unknown artist: {artist_id}")
        commission = ArtCommission(
            commission_id=commission_id,
            artist_id=artist_id,
            client_id=client_id,
            title=title,
            style=style,
            fee=fee,
        )
        self.commissions[commission_id] = commission
        return commission

    def complete_commission(
        self,
        commission_id: str,
        artwork_id: str,
        medium: str,
        description: str,
        year_created: int,
    ) -> Artwork:
        commission = self.commissions[commission_id]
        if commission.status != "open":
            raise ValueError(f"Commission {commission_id} is not open")
        artist = self.artists[commission.artist_id]
        art = artist.create_artwork(
            artwork_id=artwork_id,
            title=commission.title,
            medium=medium,
            description=description,
            year_created=year_created,
            style_override=commission.style,
        )
        art.owner_id = commission.client_id
        art.provenance.append(
            {
                "event": "commissioned",
                "owner_id": commission.client_id,
                "price": dec_str(commission.fee),
                "year": year_created,
                "notes": f"Completed commission {commission_id}",
            }
        )
        artist.record_income(commission.fee, f"commission {commission_id}")
        commission.status = "completed"
        commission.artwork_id = artwork_id
        self.artworks[artwork_id] = art
        return art

    def list_by_role(self, role: ArtistRole) -> List[ArtistProfile]:
        return [a for a in self.artists.values() if a.role == role]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artists": {k: v.to_dict() for k, v in self.artists.items()},
            "artworks": {k: v.to_dict() for k, v in self.artworks.items()},
            "commissions": {k: v.to_dict() for k, v in self.commissions.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VisualArtsSystem":
        sys = cls()
        for k, v in data.get("artists", {}).items():
            sys.artists[k] = ArtistProfile.from_dict(v)
        for k, v in data.get("artworks", {}).items():
            sys.artworks[k] = Artwork.from_dict(v)
        for k, v in data.get("commissions", {}).items():
            sys.commissions[k] = ArtCommission.from_dict(v)
        return sys
