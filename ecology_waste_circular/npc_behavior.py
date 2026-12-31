"""Section H — NPC Citizen Behavior & Environmental Education.

Models household generation patterns, NPC source separation, recycling center
visits, buying refurbished goods, neighborhood participation, reactions to poor
service (emits aria-live="assertive" when cleanliness drops low), environmental
education programs, and regional behavior variance. Characters are sighted by
default (is_blind=False).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .core import (
    AriaAnnouncement,
    CharacterProfile,
    D,
    SCHEMA_VERSION,
    clamp_decimal,
    kg,
    pct,
    serialize_with_schema,
    validate_schema,
)


@dataclass
class DistrictBehaviorProfile:
    district: str
    households: int
    daily_kg_per_household: Decimal
    source_separation_prob: Decimal  # 0.00 - 1.00
    recycling_visit_rate: Decimal  # 0.00 - 1.00
    refurbished_buy_rate: Decimal  # 0.00 - 1.00
    participation_score: Decimal  # 0 - 100
    regional_variance_factor: Decimal = Decimal("1.00")

    def estimated_daily_generation_kg(self) -> Decimal:
        return kg(D(self.households) * self.daily_kg_per_household * self.regional_variance_factor)

    def apply_education_program(self, intensity: Decimal = Decimal("1.00")) -> None:
        """Boost separation, recycling visits, refurbished buying, and participation."""
        boost = Decimal("0.08") * D(intensity)
        self.source_separation_prob = clamp_decimal(
            self.source_separation_prob + boost, Decimal("0.00"), Decimal("0.98")
        ).quantize(Decimal("0.01"))
        self.recycling_visit_rate = clamp_decimal(
            self.recycling_visit_rate + (boost * Decimal("0.75")), Decimal("0.00"), Decimal("0.95")
        ).quantize(Decimal("0.01"))
        self.refurbished_buy_rate = clamp_decimal(
            self.refurbished_buy_rate + (boost * Decimal("0.60")), Decimal("0.00"), Decimal("0.90")
        ).quantize(Decimal("0.01"))
        self.participation_score = pct(
            clamp_decimal(self.participation_score + (Decimal("10.00") * D(intensity)), Decimal("0"), Decimal("100"))
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "district": self.district,
            "households": self.households,
            "daily_kg_per_household": str(self.daily_kg_per_household),
            "source_separation_prob": str(self.source_separation_prob),
            "recycling_visit_rate": str(self.recycling_visit_rate),
            "refurbished_buy_rate": str(self.refurbished_buy_rate),
            "participation_score": str(self.participation_score),
            "regional_variance_factor": str(self.regional_variance_factor),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "DistrictBehaviorProfile":
        return cls(
            district=str(data["district"]),
            households=int(data["households"]),
            daily_kg_per_household=D(data["daily_kg_per_household"]),
            source_separation_prob=D(data["source_separation_prob"]),
            recycling_visit_rate=D(data["recycling_visit_rate"]),
            refurbished_buy_rate=D(data["refurbished_buy_rate"]),
            participation_score=D(data["participation_score"]),
            regional_variance_factor=D(data.get("regional_variance_factor", "1.00")),
        )


class CitizenBehaviorSimulator:
    """Simulates NPC citizen waste habits, education impact, and service alerts."""

    def __init__(
        self,
        districts: List[DistrictBehaviorProfile] | None = None,
        characters: List[CharacterProfile] | None = None,
    ) -> None:
        items = districts if districts is not None else self._default_districts()
        self.districts: Dict[str, DistrictBehaviorProfile] = {d.district: d for d in items}
        self.characters: List[CharacterProfile] = (
            list(characters) if characters is not None else self._default_characters()
        )
        self.education_campaigns_run: int = 0
        self.announcements: List[AriaAnnouncement] = []

    @staticmethod
    def _default_districts() -> List[DistrictBehaviorProfile]:
        return [
            DistrictBehaviorProfile(
                district="central",
                households=120,
                daily_kg_per_household=Decimal("2.400"),
                source_separation_prob=Decimal("0.68"),
                recycling_visit_rate=Decimal("0.42"),
                refurbished_buy_rate=Decimal("0.35"),
                participation_score=Decimal("71.00"),
                regional_variance_factor=Decimal("1.00"),
            ),
            DistrictBehaviorProfile(
                district="harbor",
                households=95,
                daily_kg_per_household=Decimal("2.650"),
                source_separation_prob=Decimal("0.55"),
                recycling_visit_rate=Decimal("0.36"),
                refurbished_buy_rate=Decimal("0.28"),
                participation_score=Decimal("60.00"),
                regional_variance_factor=Decimal("1.08"),
            ),
            DistrictBehaviorProfile(
                district="old_quarter",
                households=80,
                daily_kg_per_household=Decimal("2.100"),
                source_separation_prob=Decimal("0.74"),
                recycling_visit_rate=Decimal("0.51"),
                refurbished_buy_rate=Decimal("0.46"),
                participation_score=Decimal("78.50"),
                regional_variance_factor=Decimal("0.92"),
            ),
        ]

    @staticmethod
    def _default_characters() -> List[CharacterProfile]:
        return [
            CharacterProfile("npc_01", "Mina Karimi", "مینا کریمی", is_blind=False, preferred_lang="fa", district="central"),
            CharacterProfile("npc_02", "Evan Brooks", "ایوان بروکس", is_blind=False, preferred_lang="en", district="harbor"),
            CharacterProfile("npc_03", "Sora Naderi", "سارا نادری", is_blind=False, preferred_lang="fa", district="old_quarter"),
        ]

    def run_education_program(self, district: str | None = None, intensity: Decimal = Decimal("1.00")) -> AriaAnnouncement:
        targets = [self.districts[district]] if district else list(self.districts.values())
        for prof in targets:
            prof.apply_education_program(intensity)
        self.education_campaigns_run += 1
        target_label = district if district else "all districts"
        target_label_fa = district if district else "همه مناطق"
        ann = AriaAnnouncement(
            message_en=f"Environmental education program completed for {target_label}.",
            message_fa=f"برنامه آموزش محیط‌زیستی برای {target_label_fa} تکمیل شد.",
            live="polite",
            category="education",
        )
        self.announcements.append(ann)
        return ann

    def evaluate_service_reaction(self, district: str, cleanliness_index: Decimal) -> AriaAnnouncement:
        """React to service quality; emit aria-live='assertive' if cleanliness drops below 60."""
        prof = self.districts[district]
        score = D(cleanliness_index)
        if score < Decimal("60.00"):
            prof.participation_score = pct(max(Decimal("0.00"), prof.participation_score - Decimal("12.00")))
            ann = AriaAnnouncement(
                message_en=f"ALERT: Low cleanliness ({score}/100) in {district}. Citizens report missed pickups.",
                message_fa=f"هشدار: پاکیزگی پایین ({score}/100) در منطقه {district}. شهروندان از تأخیر جمع‌آوری شکایت دارند.",
                live="assertive",
                category="cleanliness_alert",
            )
        else:
            ann = AriaAnnouncement(
                message_en=f"District {district} cleanliness is steady at {score}/100.",
                message_fa=f"شاخص پاکیزگی منطقه {district} در سطح پایدار {score}/100 است.",
                live="polite",
                category="cleanliness_status",
            )
        self.announcements.append(ann)
        return ann

    def daily_household_summary(self) -> Dict[str, Decimal]:
        total_gen = kg(sum((d.estimated_daily_generation_kg() for d in self.districts.values()), Decimal("0.000")))
        sep_kg = kg(
            sum(
                (d.estimated_daily_generation_kg() * d.source_separation_prob for d in self.districts.values()),
                Decimal("0.000"),
            )
        )
        visits = kg(
            sum((D(d.households) * d.recycling_visit_rate for d in self.districts.values()), Decimal("0.000"))
        )
        refurb_buyers = kg(
            sum((D(d.households) * d.refurbished_buy_rate for d in self.districts.values()), Decimal("0.000"))
        )
        return {
            "total_household_generation_kg": total_gen,
            "expected_source_separated_kg": sep_kg,
            "expected_recycling_center_visits": visits,
            "expected_refurbished_buyers": refurb_buyers,
        }

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "districts": [d.to_dict() for d in self.districts.values()],
                "characters": [c.to_dict() for c in self.characters],
                "education_campaigns_run": self.education_campaigns_run,
                "announcements": [a.to_dict() for a in self.announcements],
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CitizenBehaviorSimulator":
        validate_schema(data, SCHEMA_VERSION)
        districts = [DistrictBehaviorProfile.from_dict(d) for d in data.get("districts", [])]  # type: ignore[attr-defined]
        chars = [CharacterProfile.from_dict(c) for c in data.get("characters", [])]  # type: ignore[attr-defined]
        sim = cls(districts=districts, characters=chars)
        sim.education_campaigns_run = int(data.get("education_campaigns_run", 0))
        sim.announcements = [AriaAnnouncement.from_dict(a) for a in data.get("announcements", [])]  # type: ignore[attr-defined]
        return sim
