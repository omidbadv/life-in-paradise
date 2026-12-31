"""Section E: Neighborhood Cultural Identity, Legal Street Art,
Cultural Attractiveness & Local Economic Impact (Decimal).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .i18n import LocalizedText
from .operations import VenueManager
from .serialization import SCHEMA_VERSION, decimal_to_str, money, to_decimal


@dataclass
class CulturalGroup:
    """Local community cultural club, ensemble, or arts circle."""

    group_id: str
    name: LocalizedText
    focus: str
    member_count: int
    home_venue_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_id": self.group_id,
            "name": self.name.to_dict(),
            "focus": self.focus,
            "member_count": self.member_count,
            "home_venue_id": self.home_venue_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalGroup":
        return cls(
            group_id=data["group_id"],
            name=LocalizedText.from_dict(data["name"]),
            focus=data["focus"],
            member_count=int(data["member_count"]),
            home_venue_id=data["home_venue_id"],
        )


@dataclass
class LegalStreetArtActivity:
    """Approved, legal, non-destructive street art activity (e.g., chalk murals,
    authorized acoustic busking, lantern installations).
    """

    activity_id: str
    title: LocalizedText
    kind: str  # "permitted_mural" | "acoustic_busking" | "chalk_plaza" | "lantern_installation"
    location_label: LocalizedText
    permit_code: str
    is_legal: bool = True
    is_non_destructive: bool = True
    lead_artist_id: str = ""
    estimated_viewers: int = 0

    def __post_init__(self) -> None:
        if not self.is_legal or not self.is_non_destructive:
            raise ValueError("Only legal, non-destructive street art activities are permitted.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "activity_id": self.activity_id,
            "title": self.title.to_dict(),
            "kind": self.kind,
            "location_label": self.location_label.to_dict(),
            "permit_code": self.permit_code,
            "is_legal": self.is_legal,
            "is_non_destructive": self.is_non_destructive,
            "lead_artist_id": self.lead_artist_id,
            "estimated_viewers": self.estimated_viewers,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LegalStreetArtActivity":
        return cls(
            activity_id=data["activity_id"],
            title=LocalizedText.from_dict(data["title"]),
            kind=data["kind"],
            location_label=LocalizedText.from_dict(data["location_label"]),
            permit_code=data["permit_code"],
            is_legal=bool(data.get("is_legal", True)),
            is_non_destructive=bool(data.get("is_non_destructive", True)),
            lead_artist_id=data.get("lead_artist_id", ""),
            estimated_viewers=int(data.get("estimated_viewers", 0)),
        )


@dataclass
class EconomicImpactSummary:
    """Computed Decimal economic impact of cultural events on a neighborhood."""

    direct_ticket_revenue: Decimal
    indirect_hospitality_spend: Decimal
    multiplier_used: Decimal
    total_economic_impact: Decimal
    total_attendance: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "direct_ticket_revenue": decimal_to_str(self.direct_ticket_revenue),
            "indirect_hospitality_spend": decimal_to_str(self.indirect_hospitality_spend),
            "multiplier_used": decimal_to_str(self.multiplier_used),
            "total_economic_impact": decimal_to_str(self.total_economic_impact),
            "total_attendance": self.total_attendance,
        }


@dataclass
class NeighborhoodCulture:
    """Represents a neighborhood's cultural identity and computed impacts."""

    neighborhood_id: str
    name: LocalizedText
    identity_tagline: LocalizedText
    popular_activities: List[LocalizedText] = field(default_factory=list)
    flagship_venue_ids: List[str] = field(default_factory=list)
    local_event_ids: List[str] = field(default_factory=list)
    cultural_groups: List[CulturalGroup] = field(default_factory=list)
    street_art_activities: List[LegalStreetArtActivity] = field(default_factory=list)
    avg_visitor_ancillary_spend: Decimal = Decimal("14.50")  # Dining, transit, crafts per attendee
    local_multiplier: Decimal = Decimal("1.35")

    def __post_init__(self) -> None:
        self.avg_visitor_ancillary_spend = money(self.avg_visitor_ancillary_spend)
        self.local_multiplier = to_decimal(self.local_multiplier).quantize(Decimal("0.01"))

    def compute_attractiveness_score(self, managers: List[VenueManager]) -> Decimal:
        """Compute a 0.00-100.00 neighborhood cultural attractiveness index."""
        base = Decimal("20.00")
        venue_bonus = min(Decimal("25.00"), Decimal(len(managers)) * Decimal("4.50"))
        flagship_bonus = min(
            Decimal("15.00"),
            Decimal(sum(1 for m in managers if m.venue.is_flagship or m.venue.venue_id in self.flagship_venue_ids))
            * Decimal("5.00"),
        )
        group_bonus = min(Decimal("12.00"), Decimal(len(self.cultural_groups)) * Decimal("3.00"))
        street_art_bonus = min(Decimal("10.00"), Decimal(len(self.street_art_activities)) * Decimal("2.50"))

        sat_scores = [m.average_satisfaction for m in managers if m.surveys]
        if sat_scores:
            avg_sat = sum(sat_scores, Decimal("0.00")) / Decimal(len(sat_scores))
            sat_bonus = min(Decimal("18.00"), avg_sat * Decimal("3.60"))
        else:
            sat_bonus = Decimal("0.00")

        total = base + venue_bonus + flagship_bonus + group_bonus + street_art_bonus + sat_bonus
        return min(Decimal("100.00"), total).quantize(Decimal("0.01"))

    def compute_economic_impact(self, managers: List[VenueManager]) -> EconomicImpactSummary:
        """Compute direct ticket revenue, indirect local spend, and multiplied impact."""
        direct_tickets = money(
            sum(
                (ev.gross_ticket_revenue for m in managers for ev in m.events),
                Decimal("0.00"),
            )
        )
        attendance = sum(m.total_attendance for m in managers)
        indirect = money(Decimal(attendance) * self.avg_visitor_ancillary_spend)
        total = money((direct_tickets + indirect) * self.local_multiplier)
        return EconomicImpactSummary(
            direct_ticket_revenue=direct_tickets,
            indirect_hospitality_spend=indirect,
            multiplier_used=self.local_multiplier,
            total_economic_impact=total,
            total_attendance=attendance,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "neighborhood_id": self.neighborhood_id,
            "name": self.name.to_dict(),
            "identity_tagline": self.identity_tagline.to_dict(),
            "popular_activities": [a.to_dict() for a in self.popular_activities],
            "flagship_venue_ids": list(self.flagship_venue_ids),
            "local_event_ids": list(self.local_event_ids),
            "cultural_groups": [g.to_dict() for g in self.cultural_groups],
            "street_art_activities": [s.to_dict() for s in self.street_art_activities],
            "avg_visitor_ancillary_spend": decimal_to_str(self.avg_visitor_ancillary_spend),
            "local_multiplier": decimal_to_str(self.local_multiplier),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NeighborhoodCulture":
        return cls(
            neighborhood_id=data["neighborhood_id"],
            name=LocalizedText.from_dict(data["name"]),
            identity_tagline=LocalizedText.from_dict(data["identity_tagline"]),
            popular_activities=[LocalizedText.from_dict(a) for a in data.get("popular_activities", [])],
            flagship_venue_ids=list(data.get("flagship_venue_ids", [])),
            local_event_ids=list(data.get("local_event_ids", [])),
            cultural_groups=[CulturalGroup.from_dict(g) for g in data.get("cultural_groups", [])],
            street_art_activities=[
                LegalStreetArtActivity.from_dict(s) for s in data.get("street_art_activities", [])
            ],
            avg_visitor_ancillary_spend=to_decimal(data.get("avg_visitor_ancillary_spend", "14.50")),
            local_multiplier=to_decimal(data.get("local_multiplier", "1.35")),
        )
