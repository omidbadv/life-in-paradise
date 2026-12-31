"""Section C: Bilateral Country Relations — score/tier, cooperation, disputes, negotiations, drift, and trade/tourism/travel impacts."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .common import LocalizedText, RATE_QUANT, SCHEMA_VERSION, decimal_to_str, to_decimal, utc_now_iso

RELATION_TIERS = ("strained", "neutral", "friendly", "strategic")


def pair_key(country_a: str, country_b: str) -> str:
    """Canonical unordered bilateral pair key."""
    if country_a == country_b:
        raise ValueError("Bilateral relation requires two distinct countries.")
    a, b = sorted((country_a, country_b))
    return f"{a}:{b}"


def score_to_tier(score: int) -> str:
    """Map relation score (-100..100) to diplomatic tier."""
    if score >= 75:
        return "strategic"
    if score >= 30:
        return "friendly"
    if score >= -19:
        return "neutral"
    return "strained"


@dataclass
class DiplomaticDispute:
    """Fictional diplomatic dispute between two countries."""

    dispute_id: str
    title: LocalizedText
    description: LocalizedText
    severity: int = 1  # 1..5
    status: str = "open"  # open, negotiating, resolved
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dispute_id": self.dispute_id,
            "title": self.title.to_dict(),
            "description": self.description.to_dict(),
            "severity": int(self.severity),
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticDispute":
        return cls(
            dispute_id=str(data["dispute_id"]),
            title=LocalizedText.from_dict(data["title"]),
            description=LocalizedText.from_dict(data["description"]),
            severity=int(data.get("severity", 1)),
            status=str(data.get("status", "open")),
            created_at=str(data.get("created_at", utc_now_iso())),
        )


@dataclass
class NegotiationLog:
    """Record of a bilateral negotiation round."""

    negotiation_id: str
    topic: LocalizedText
    outcome: LocalizedText
    score_delta: int
    logged_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "negotiation_id": self.negotiation_id,
            "topic": self.topic.to_dict(),
            "outcome": self.outcome.to_dict(),
            "score_delta": int(self.score_delta),
            "logged_at": self.logged_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NegotiationLog":
        return cls(
            negotiation_id=str(data["negotiation_id"]),
            topic=LocalizedText.from_dict(data["topic"]),
            outcome=LocalizedText.from_dict(data["outcome"]),
            score_delta=int(data.get("score_delta", 0)),
            logged_at=str(data.get("logged_at", utc_now_iso())),
        )


@dataclass
class BilateralImpact:
    """Computed Decimal impacts on trade, tourism, and citizen travel."""

    trade_multiplier: Decimal
    tourism_multiplier: Decimal
    travel_ease_score: Decimal  # 0.0000 .. 1.0000
    visa_regime: str  # visa_free, e_visa, standard_visa, restricted

    def to_dict(self) -> dict[str, str]:
        return {
            "trade_multiplier": decimal_to_str(self.trade_multiplier),
            "tourism_multiplier": decimal_to_str(self.tourism_multiplier),
            "travel_ease_score": decimal_to_str(self.travel_ease_score),
            "visa_regime": self.visa_regime,
        }


@dataclass
class BilateralRelation:
    """Bilateral relationship state between two sovereign countries."""

    country_a: str
    country_b: str
    score: int = 20  # -100 .. 100
    commercial_ties: int = 50  # 0..100
    cultural_cooperation: int = 50
    scientific_cooperation: int = 40
    tourism_cooperation: int = 50
    agreement_ids: list[str] = field(default_factory=list)
    treaties: list[str] = field(default_factory=list)
    disputes: list[DiplomaticDispute] = field(default_factory=list)
    negotiations: list[NegotiationLog] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.country_a, self.country_b = sorted((self.country_a, self.country_b))
        self.score = max(-100, min(100, int(self.score)))

    @property
    def key(self) -> str:
        return pair_key(self.country_a, self.country_b)

    @property
    def tier(self) -> str:
        return score_to_tier(self.score)

    def adjust_score(self, delta: int) -> int:
        self.score = max(-100, min(100, self.score + int(delta)))
        return self.score

    def apply_drift(self, step_toward_neutral: int = 1) -> int:
        """Gradual relation drift influenced by active agreements, open disputes, and natural decay."""
        open_disputes = sum(1 for d in self.disputes if d.status != "resolved")
        drift = 0
        if len(self.agreement_ids) > 0:
            drift += min(3, len(self.agreement_ids))
        if open_disputes > 0:
            drift -= min(5, open_disputes * 2)
        if drift == 0:
            if self.score > 10:
                drift = -step_toward_neutral
            elif self.score < -10:
                drift = step_toward_neutral
        return self.adjust_score(drift)

    def add_dispute(self, dispute: DiplomaticDispute) -> None:
        self.disputes.append(dispute)
        self.adjust_score(-dispute.severity * 4)

    def resolve_dispute(self, dispute_id: str, bonus: int = 5) -> DiplomaticDispute:
        for d in self.disputes:
            if d.dispute_id == dispute_id:
                d.status = "resolved"
                self.adjust_score(bonus)
                return d
        raise KeyError(f"Dispute not found: {dispute_id}")

    def log_negotiation(self, entry: NegotiationLog) -> None:
        self.negotiations.append(entry)
        self.adjust_score(entry.score_delta)

    def link_agreement(self, agreement_id: str, is_treaty: bool = False) -> None:
        if agreement_id not in self.agreement_ids:
            self.agreement_ids.append(agreement_id)
        if is_treaty and agreement_id not in self.treaties:
            self.treaties.append(agreement_id)

    def compute_impacts(self) -> BilateralImpact:
        """Compute deterministic Decimal multipliers for trade, tourism, and citizen travel."""
        score_d = Decimal(self.score)
        trade_bonus = Decimal(len(self.agreement_ids)) * Decimal("0.04")
        trade_mult = to_decimal(Decimal("1.0000") + (score_d / Decimal("250")) + trade_bonus, quant=RATE_QUANT)
        trade_mult = max(Decimal("0.4000"), min(Decimal("2.0000"), trade_mult))

        tourism_bonus = Decimal(self.tourism_cooperation) / Decimal("500")
        tourism_mult = to_decimal(Decimal("1.0000") + (score_d / Decimal("220")) + tourism_bonus, quant=RATE_QUANT)
        tourism_mult = max(Decimal("0.3500"), min(Decimal("2.1000"), tourism_mult))

        ease_raw = (score_d + Decimal("100")) / Decimal("200")
        travel_ease = to_decimal(max(Decimal("0.0500"), min(Decimal("1.0000"), ease_raw)), quant=RATE_QUANT)

        if self.tier == "strategic":
            visa = "visa_free"
        elif self.tier == "friendly":
            visa = "e_visa"
        elif self.tier == "neutral":
            visa = "standard_visa"
        else:
            visa = "restricted"

        return BilateralImpact(
            trade_multiplier=trade_mult,
            tourism_multiplier=tourism_mult,
            travel_ease_score=travel_ease,
            visa_regime=visa,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "country_a": self.country_a,
            "country_b": self.country_b,
            "score": int(self.score),
            "tier": self.tier,
            "commercial_ties": int(self.commercial_ties),
            "cultural_cooperation": int(self.cultural_cooperation),
            "scientific_cooperation": int(self.scientific_cooperation),
            "tourism_cooperation": int(self.tourism_cooperation),
            "agreement_ids": list(self.agreement_ids),
            "treaties": list(self.treaties),
            "disputes": [d.to_dict() for d in self.disputes],
            "negotiations": [n.to_dict() for n in self.negotiations],
            "impacts": self.compute_impacts().to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BilateralRelation":
        return cls(
            country_a=str(data["country_a"]),
            country_b=str(data["country_b"]),
            score=int(data.get("score", 20)),
            commercial_ties=int(data.get("commercial_ties", 50)),
            cultural_cooperation=int(data.get("cultural_cooperation", 50)),
            scientific_cooperation=int(data.get("scientific_cooperation", 40)),
            tourism_cooperation=int(data.get("tourism_cooperation", 50)),
            agreement_ids=[str(x) for x in data.get("agreement_ids", [])],
            treaties=[str(x) for x in data.get("treaties", [])],
            disputes=[DiplomaticDispute.from_dict(d) for d in data.get("disputes", [])],
            negotiations=[NegotiationLog.from_dict(n) for n in data.get("negotiations", [])],
        )


class RelationsRegistry:
    """Registry managing bilateral relations across all country pairs."""

    def __init__(self) -> None:
        self.relations: dict[str, BilateralRelation] = {}

    def set_relation(self, relation: BilateralRelation) -> None:
        self.relations[relation.key] = relation

    def get(self, country_a: str, country_b: str) -> BilateralRelation:
        key = pair_key(country_a, country_b)
        if key not in self.relations:
            raise KeyError(f"No bilateral relation found for {key}")
        return self.relations[key]

    def get_or_create(self, country_a: str, country_b: str, initial_score: int = 10) -> BilateralRelation:
        key = pair_key(country_a, country_b)
        if key not in self.relations:
            self.relations[key] = BilateralRelation(country_a=country_a, country_b=country_b, score=initial_score)
        return self.relations[key]

    def apply_global_drift(self) -> dict[str, int]:
        return {key: rel.apply_drift() for key, rel in self.relations.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "relations": {k: v.to_dict() for k, v in sorted(self.relations.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RelationsRegistry":
        reg = cls()
        for rdata in data.get("relations", {}).values():
            reg.set_relation(BilateralRelation.from_dict(rdata))
        return reg
