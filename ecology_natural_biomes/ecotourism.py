"""Section F: Nature & Ecotourism — parks, trails, lodges, audio-ready guides, rules, and Decimal economics."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import TourismAdapter
from .biomes import BiomeProfile
from .models import LocalizedText, clamp, to_decimal


class EcoSiteType(str, Enum):
    NATIONAL_PARK = "national_park"
    PROTECTED_RESERVE = "protected_reserve"
    ECOTOURISM_ZONE = "ecotourism_zone"
    WALKING_TRAIL = "walking_trail"
    MOUNTAIN_TRAIL = "mountain_trail"
    GUIDE_CENTER = "guide_center"
    CAMPGROUND = "campground"
    ECO_LODGE = "eco_lodge"


@dataclass
class EcotourismSite:
    """Nature tourism destination with Decimal fees, visitor rules, and footprint impact."""

    site_id: str
    site_type: EcoSiteType
    biome_id: str
    name: LocalizedText
    entry_fee: Decimal
    lodge_nightly_rate: Decimal = Decimal("0.00")
    conservation_share_ratio: Decimal = Decimal("0.35")
    daily_visitor_cap: int = 120
    visit_schedule: LocalizedText = field(
        default_factory=lambda: LocalizedText(en="07:00-18:00", fa="۰۷:۰۰ تا ۱۸:۰۰")
    )
    visitor_rules: List[LocalizedText] = field(default_factory=list)
    footprint_per_visitor: float = 0.0004  # habitat integrity reduction per visitor
    total_visitors: int = 0
    total_revenue: Decimal = Decimal("0.00")

    def calculate_visit_fee(self, visitors: int, nights: int = 0) -> Dict[str, Decimal]:
        count = max(0, visitors)
        nights_clean = max(0, nights)
        entry_total = to_decimal(self.entry_fee * Decimal(count))
        lodging_total = to_decimal(self.lodge_nightly_rate * Decimal(count * nights_clean))
        gross = to_decimal(entry_total + lodging_total)
        conservation = to_decimal(gross * self.conservation_share_ratio)
        return {
            "entry_total": entry_total,
            "lodging_total": lodging_total,
            "gross_total": gross,
            "conservation_share": conservation,
        }

    def record_visit(
        self,
        visitors: int,
        biome: BiomeProfile,
        tourism_adapter: Optional[TourismAdapter] = None,
        nights: int = 0,
    ) -> Dict[str, Any]:
        allowed = min(max(0, visitors), self.daily_visitor_cap)
        rejected = max(0, visitors - allowed)
        fees = self.calculate_visit_fee(allowed, nights=nights)

        self.total_visitors += allowed
        self.total_revenue = to_decimal(self.total_revenue + fees["gross_total"])

        # Tourism footprint reduces habitat integrity mildly; sensitive biomes feel it more
        impact = allowed * self.footprint_per_visitor * (0.6 + biome.environmental_sensitivity)
        biome.habitat_integrity = round(clamp(biome.habitat_integrity - impact, 0.20, 1.0), 4)
        biome.recompute_health()

        if tourism_adapter and allowed > 0:
            tourism_adapter.record_visit(
                zone_id=self.site_id,
                visitors=allowed,
                fee_total=fees["gross_total"],
                conservation_share=fees["conservation_share"],
            )

        return {
            "site_id": self.site_id,
            "allowed_visitors": allowed,
            "rejected_over_cap": rejected,
            "footprint_impact": round(impact, 5),
            "gross_total": fees["gross_total"],
            "conservation_share": fees["conservation_share"],
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "site_id": self.site_id,
            "site_type": self.site_type.value,
            "biome_id": self.biome_id,
            "name": self.name.to_dict(),
            "entry_fee": str(to_decimal(self.entry_fee)),
            "lodge_nightly_rate": str(to_decimal(self.lodge_nightly_rate)),
            "conservation_share_ratio": str(self.conservation_share_ratio),
            "daily_visitor_cap": self.daily_visitor_cap,
            "visit_schedule": self.visit_schedule.to_dict(),
            "visitor_rules": [r.to_dict() for r in self.visitor_rules],
            "footprint_per_visitor": round(self.footprint_per_visitor, 6),
            "total_visitors": self.total_visitors,
            "total_revenue": str(to_decimal(self.total_revenue)),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EcotourismSite":
        return cls(
            site_id=str(data["site_id"]),
            site_type=EcoSiteType(data["site_type"]),
            biome_id=str(data["biome_id"]),
            name=LocalizedText.from_dict(data["name"]),
            entry_fee=to_decimal(data.get("entry_fee", "0.00")),
            lodge_nightly_rate=to_decimal(data.get("lodge_nightly_rate", "0.00")),
            conservation_share_ratio=Decimal(str(data.get("conservation_share_ratio", "0.35"))),
            daily_visitor_cap=int(data.get("daily_visitor_cap", 120)),
            visit_schedule=LocalizedText.from_dict(data.get("visit_schedule", {})),
            visitor_rules=[LocalizedText.from_dict(r) for r in data.get("visitor_rules", [])],
            footprint_per_visitor=float(data.get("footprint_per_visitor", 0.0004)),
            total_visitors=int(data.get("total_visitors", 0)),
            total_revenue=to_decimal(data.get("total_revenue", "0.00")),
        )


@dataclass
class WildlifeTour:
    """Scheduled wildlife observation tour linked to a guide center or park."""

    tour_id: str
    site_id: str
    title: LocalizedText
    ticket_price: Decimal
    schedule_text: LocalizedText
    target_species_ids: List[str] = field(default_factory=list)
    max_group_size: int = 12

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tour_id": self.tour_id,
            "site_id": self.site_id,
            "title": self.title.to_dict(),
            "ticket_price": str(to_decimal(self.ticket_price)),
            "schedule_text": self.schedule_text.to_dict(),
            "target_species_ids": list(self.target_species_ids),
            "max_group_size": self.max_group_size,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WildlifeTour":
        return cls(
            tour_id=str(data["tour_id"]),
            site_id=str(data["site_id"]),
            title=LocalizedText.from_dict(data["title"]),
            ticket_price=to_decimal(data.get("ticket_price", "0.00")),
            schedule_text=LocalizedText.from_dict(data.get("schedule_text", {})),
            target_species_ids=list(data.get("target_species_ids", [])),
            max_group_size=int(data.get("max_group_size", 12)),
        )


@dataclass
class AudioReadySpeciesGuide:
    """Text/metadata audio-ready guide entry for NVDA/screen-reader narration (no forced TTS)."""

    guide_id: str
    species_id: str
    title: LocalizedText
    transcript: LocalizedText
    habitat_summary: LocalizedText
    sound_cue_metadata: str  # e.g., "ambient:reed-breeze; call:soft-double-chirp"
    duration_seconds: int = 45

    def to_dict(self) -> Dict[str, Any]:
        return {
            "guide_id": self.guide_id,
            "species_id": self.species_id,
            "title": self.title.to_dict(),
            "transcript": self.transcript.to_dict(),
            "habitat_summary": self.habitat_summary.to_dict(),
            "sound_cue_metadata": self.sound_cue_metadata,
            "duration_seconds": self.duration_seconds,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioReadySpeciesGuide":
        return cls(
            guide_id=str(data["guide_id"]),
            species_id=str(data["species_id"]),
            title=LocalizedText.from_dict(data["title"]),
            transcript=LocalizedText.from_dict(data["transcript"]),
            habitat_summary=LocalizedText.from_dict(data["habitat_summary"]),
            sound_cue_metadata=str(data.get("sound_cue_metadata", "")),
            duration_seconds=int(data.get("duration_seconds", 45)),
        )
