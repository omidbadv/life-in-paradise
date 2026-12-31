"""Section D: International Agreements — 10 types, obligations, Decimal economic impact, renewal/termination, and history."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .common import LocalizedText, SCHEMA_VERSION, decimal_to_str, to_decimal, utc_now_iso

AGREEMENT_TYPES = (
    "trade",
    "tourism",
    "education",
    "university",
    "research",
    "transport",
    "cultural",
    "industrial",
    "environmental",
    "skilled_labor_exchange",
)

AGREEMENT_STATUSES = ("draft", "active", "renewed", "suspended", "terminated", "expired")


@dataclass
class AgreementHistoryEntry:
    """Audit trail entry for an international agreement."""

    event: str  # created, activated, renewed, suspended, terminated, obligation_updated
    note: LocalizedText
    timestamp: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event": self.event,
            "note": self.note.to_dict(),
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AgreementHistoryEntry":
        return cls(
            event=str(data["event"]),
            note=LocalizedText.from_dict(data["note"]),
            timestamp=str(data.get("timestamp", utc_now_iso())),
        )


@dataclass
class InternationalAgreement:
    """Bilateral or multilateral international agreement with Decimal value tracking."""

    agreement_id: str
    agreement_type: str
    title: LocalizedText
    parties: list[str]
    duration_months: int
    obligations: list[LocalizedText] = field(default_factory=list)
    estimated_annual_value: Decimal = field(default_factory=lambda: Decimal("0.00"))
    social_impact_score: int = 0  # 0..100
    execution_status: str = "active"
    signed_at: str = field(default_factory=utc_now_iso)
    renewal_count: int = 0
    history: list[AgreementHistoryEntry] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.agreement_type not in AGREEMENT_TYPES:
            raise ValueError(f"Unsupported agreement_type: {self.agreement_type}")
        if self.execution_status not in AGREEMENT_STATUSES:
            raise ValueError(f"Unsupported execution_status: {self.execution_status}")
        if len(self.parties) < 2:
            raise ValueError("An international agreement requires at least 2 parties.")
        self.estimated_annual_value = to_decimal(self.estimated_annual_value)
        if not self.history:
            self.history.append(
                AgreementHistoryEntry(
                    event="created",
                    note=LocalizedText(
                        en=f"Agreement '{self.title.en}' established for {self.duration_months} months.",
                        fa=f"توافق‌نامه «{self.title.fa}» برای مدت {self.duration_months} ماه ثبت شد.",
                    ),
                )
            )

    def renew(self, extra_months: int, note: LocalizedText | None = None) -> None:
        if extra_months <= 0:
            raise ValueError("Renewal duration must be positive.")
        if self.execution_status == "terminated":
            raise ValueError("Cannot renew a terminated agreement.")
        self.duration_months += int(extra_months)
        self.renewal_count += 1
        self.execution_status = "renewed"
        self.history.append(
            AgreementHistoryEntry(
                event="renewed",
                note=note
                or LocalizedText(
                    en=f"Renewed for {extra_months} months (total {self.duration_months} months).",
                    fa=f"به مدت {extra_months} ماه تمدید شد (مجموع {self.duration_months} ماه).",
                ),
            )
        )

    def terminate(self, reason: LocalizedText) -> None:
        self.execution_status = "terminated"
        self.history.append(AgreementHistoryEntry(event="terminated", note=reason))

    def projected_total_value(self) -> Decimal:
        """Compute total projected economic value over full duration using Decimal math."""
        years = Decimal(self.duration_months) / Decimal("12")
        return to_decimal(self.estimated_annual_value * years)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agreement_id": self.agreement_id,
            "agreement_type": self.agreement_type,
            "title": self.title.to_dict(),
            "parties": list(self.parties),
            "duration_months": int(self.duration_months),
            "obligations": [o.to_dict() for o in self.obligations],
            "estimated_annual_value": decimal_to_str(self.estimated_annual_value),
            "projected_total_value": decimal_to_str(self.projected_total_value()),
            "social_impact_score": int(self.social_impact_score),
            "execution_status": self.execution_status,
            "signed_at": self.signed_at,
            "renewal_count": int(self.renewal_count),
            "history": [h.to_dict() for h in self.history],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InternationalAgreement":
        return cls(
            agreement_id=str(data["agreement_id"]),
            agreement_type=str(data["agreement_type"]),
            title=LocalizedText.from_dict(data["title"]),
            parties=[str(p) for p in data["parties"]],
            duration_months=int(data["duration_months"]),
            obligations=[LocalizedText.from_dict(o) for o in data.get("obligations", [])],
            estimated_annual_value=to_decimal(data.get("estimated_annual_value", "0.00")),
            social_impact_score=int(data.get("social_impact_score", 0)),
            execution_status=str(data.get("execution_status", "active")),
            signed_at=str(data.get("signed_at", utc_now_iso())),
            renewal_count=int(data.get("renewal_count", 0)),
            history=[AgreementHistoryEntry.from_dict(h) for h in data.get("history", [])],
        )


class AgreementsRegistry:
    """Registry storing all international agreements."""

    def __init__(self) -> None:
        self.agreements: dict[str, InternationalAgreement] = {}

    def register(self, agreement: InternationalAgreement) -> None:
        self.agreements[agreement.agreement_id] = agreement

    def get(self, agreement_id: str) -> InternationalAgreement:
        if agreement_id not in self.agreements:
            raise KeyError(f"Unknown agreement_id: {agreement_id}")
        return self.agreements[agreement_id]

    def by_type(self, agreement_type: str) -> list[InternationalAgreement]:
        return [a for a in self.agreements.values() if a.agreement_type == agreement_type]

    def active_for_country(self, country_id: str) -> list[InternationalAgreement]:
        return [
            a
            for a in self.agreements.values()
            if country_id in a.parties and a.execution_status in ("active", "renewed")
        ]

    def total_active_annual_value(self) -> Decimal:
        total = Decimal("0.00")
        for a in self.agreements.values():
            if a.execution_status in ("active", "renewed"):
                total += a.estimated_annual_value
        return to_decimal(total)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "agreements": {aid: a.to_dict() for aid, a in sorted(self.agreements.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AgreementsRegistry":
        reg = cls()
        for adata in data.get("agreements", {}).values():
            reg.register(InternationalAgreement.from_dict(adata))
        return reg
