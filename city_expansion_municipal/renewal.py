"""Section B: Urban Renewal (Detection, Renovation Plans, Relocation, Property Value Lift)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .types import (
    D,
    LocalizedText,
    RealEstateMarketAdapter,
    decimal_to_str,
    money,
    parse_iso_date,
    quantize_pct,
)


class ParcelCondition(str, Enum):
    GOOD = "good"
    FAIR = "fair"
    DETERIORATED = "deteriorated"
    VACANT = "vacant"
    UNDERSERVED = "underserved"


class RenewalType(str, Enum):
    BUILDING = "building"
    RESIDENTIAL_COMPLEX = "residential_complex"
    COMMERCIAL_CENTER = "commercial_center"
    STREET_UPGRADE = "street_upgrade"
    PUBLIC_SPACE = "public_space"


class RenewalStatus(str, Enum):
    PLANNED = "planned"
    RELOCATING = "relocating"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


@dataclass
class RenewalTarget:
    """Parcel, building, or neighborhood flagged for urban renewal."""

    target_id: str
    parcel_id: str
    neighborhood_id: str
    name: LocalizedText
    condition: ParcelCondition
    current_value: Decimal
    residents_count: int = 0
    service_score: Decimal = Decimal("50.00")  # 0..100

    def __post_init__(self) -> None:
        self.current_value = money(self.current_value)
        self.service_score = quantize_pct(self.service_score)

    def needs_renewal(self) -> bool:
        return self.condition in (
            ParcelCondition.DETERIORATED,
            ParcelCondition.VACANT,
            ParcelCondition.UNDERSERVED,
        ) or self.service_score < Decimal("45.00")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": self.target_id,
            "parcel_id": self.parcel_id,
            "neighborhood_id": self.neighborhood_id,
            "name": self.name.to_dict(),
            "condition": self.condition.value,
            "current_value": decimal_to_str(self.current_value),
            "residents_count": self.residents_count,
            "service_score": decimal_to_str(self.service_score),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RenewalTarget":
        return cls(
            target_id=str(data["target_id"]),
            parcel_id=str(data["parcel_id"]),
            neighborhood_id=str(data["neighborhood_id"]),
            name=LocalizedText.from_dict(data["name"]),
            condition=ParcelCondition(data["condition"]),
            current_value=money(data["current_value"]),
            residents_count=int(data.get("residents_count", 0)),
            service_score=quantize_pct(data.get("service_score", "50.00")),
        )


@dataclass
class RelocationRecord:
    """Tracks temporary resident relocation during urban renewal."""

    relocation_id: str
    plan_id: str
    residents_count: int
    temporary_district: str
    stipend_per_resident: Decimal
    start_date: date
    returned: bool = False

    def __post_init__(self) -> None:
        self.stipend_per_resident = money(self.stipend_per_resident)

    @property
    def total_stipend(self) -> Decimal:
        return money(self.stipend_per_resident * self.residents_count)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "relocation_id": self.relocation_id,
            "plan_id": self.plan_id,
            "residents_count": self.residents_count,
            "temporary_district": self.temporary_district,
            "stipend_per_resident": decimal_to_str(self.stipend_per_resident),
            "start_date": self.start_date.isoformat(),
            "returned": self.returned,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RelocationRecord":
        return cls(
            relocation_id=str(data["relocation_id"]),
            plan_id=str(data["plan_id"]),
            residents_count=int(data["residents_count"]),
            temporary_district=str(data["temporary_district"]),
            stipend_per_resident=money(data["stipend_per_resident"]),
            start_date=parse_iso_date(data["start_date"]),
            returned=bool(data.get("returned", False)),
        )


@dataclass
class RenewalPlan:
    """Renovation plan with Decimal budget, contractor, timeline, relocation & value lift."""

    plan_id: str
    target_id: str
    neighborhood_id: str
    renewal_type: RenewalType
    title: LocalizedText
    budget: Decimal
    contractor_id: str
    duration_days: int
    start_date: date
    expected_value_lift_pct: Decimal
    status: RenewalStatus = RenewalStatus.PLANNED
    actual_value_lift: Decimal = Decimal("0.00")
    quality_delta: Decimal = Decimal("0.00")
    relocation_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.budget = money(self.budget)
        self.expected_value_lift_pct = quantize_pct(self.expected_value_lift_pct)
        self.actual_value_lift = money(self.actual_value_lift)
        self.quality_delta = quantize_pct(self.quality_delta)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "target_id": self.target_id,
            "neighborhood_id": self.neighborhood_id,
            "renewal_type": self.renewal_type.value,
            "title": self.title.to_dict(),
            "budget": decimal_to_str(self.budget),
            "contractor_id": self.contractor_id,
            "duration_days": self.duration_days,
            "start_date": self.start_date.isoformat(),
            "expected_value_lift_pct": decimal_to_str(self.expected_value_lift_pct),
            "status": self.status.value,
            "actual_value_lift": decimal_to_str(self.actual_value_lift),
            "quality_delta": decimal_to_str(self.quality_delta),
            "relocation_id": self.relocation_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RenewalPlan":
        return cls(
            plan_id=str(data["plan_id"]),
            target_id=str(data["target_id"]),
            neighborhood_id=str(data["neighborhood_id"]),
            renewal_type=RenewalType(data["renewal_type"]),
            title=LocalizedText.from_dict(data["title"]),
            budget=money(data["budget"]),
            contractor_id=str(data["contractor_id"]),
            duration_days=int(data["duration_days"]),
            start_date=parse_iso_date(data["start_date"]),
            expected_value_lift_pct=quantize_pct(data["expected_value_lift_pct"]),
            status=RenewalStatus(data.get("status", "planned")),
            actual_value_lift=money(data.get("actual_value_lift", "0.00")),
            quality_delta=quantize_pct(data.get("quality_delta", "0.00")),
            relocation_id=data.get("relocation_id"),
        )


@dataclass
class QualityLogEntry:
    """Neighborhood quality change log entry."""

    entry_date: date
    neighborhood_id: str
    plan_id: str
    quality_delta: Decimal
    note: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_date": self.entry_date.isoformat(),
            "neighborhood_id": self.neighborhood_id,
            "plan_id": self.plan_id,
            "quality_delta": decimal_to_str(quantize_pct(self.quality_delta)),
            "note": self.note.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "QualityLogEntry":
        return cls(
            entry_date=parse_iso_date(data["entry_date"]),
            neighborhood_id=str(data["neighborhood_id"]),
            plan_id=str(data["plan_id"]),
            quality_delta=quantize_pct(data["quality_delta"]),
            note=LocalizedText.from_dict(data["note"]),
        )


class UrbanRenewalManager:
    """Manages urban renewal detection, renovation plans, relocations, and quality logs."""

    def __init__(self) -> None:
        self.targets: Dict[str, RenewalTarget] = {}
        self.plans: Dict[str, RenewalPlan] = {}
        self.relocations: Dict[str, RelocationRecord] = {}
        self.quality_log: List[QualityLogEntry] = []

    def register_target(self, target: RenewalTarget) -> RenewalTarget:
        self.targets[target.target_id] = target
        return target

    def detect_candidates(
        self,
        neighborhood_id: Optional[str] = None,
    ) -> List[RenewalTarget]:
        """Detect deteriorated buildings, vacant parcels, and underserved areas."""
        result: List[RenewalTarget] = []
        for t in self.targets.values():
            if neighborhood_id is not None and t.neighborhood_id != neighborhood_id:
                continue
            if t.needs_renewal():
                result.append(t)
        return result

    def create_plan(self, plan: RenewalPlan) -> RenewalPlan:
        if plan.target_id not in self.targets:
            raise KeyError(f"Unknown renewal target: {plan.target_id}")
        self.plans[plan.plan_id] = plan
        return plan

    def relocate_residents(
        self,
        plan_id: str,
        relocation_id: str,
        temporary_district: str,
        stipend_per_resident: Decimal,
        start_date: date,
    ) -> RelocationRecord:
        plan = self.plans[plan_id]
        target = self.targets[plan.target_id]
        record = RelocationRecord(
            relocation_id=relocation_id,
            plan_id=plan_id,
            residents_count=target.residents_count,
            temporary_district=temporary_district,
            stipend_per_resident=money(stipend_per_resident),
            start_date=start_date,
        )
        self.relocations[relocation_id] = record
        plan.relocation_id = relocation_id
        plan.status = RenewalStatus.RELOCATING
        return record

    def start_plan(self, plan_id: str) -> RenewalPlan:
        plan = self.plans[plan_id]
        plan.status = RenewalStatus.IN_PROGRESS
        return plan

    def complete_plan(
        self,
        plan_id: str,
        completion_date: date,
        market_adapter: Optional[RealEstateMarketAdapter] = None,
    ) -> RenewalPlan:
        """Complete renewal, return relocated residents, lift property value, log quality."""
        plan = self.plans[plan_id]
        target = self.targets[plan.target_id]

        lift = money(target.current_value * (plan.expected_value_lift_pct / D("100")))
        target.current_value = money(target.current_value + lift)
        target.condition = ParcelCondition.GOOD
        quality_boost = quantize_pct(min(D("35.00"), plan.expected_value_lift_pct * D("0.8")))
        target.service_score = quantize_pct(min(D("100.00"), target.service_score + quality_boost))

        plan.actual_value_lift = lift
        plan.quality_delta = quality_boost
        plan.status = RenewalStatus.COMPLETED

        if plan.relocation_id and plan.relocation_id in self.relocations:
            self.relocations[plan.relocation_id].returned = True

        if market_adapter is not None:
            market_adapter.apply_land_value_change(plan.neighborhood_id, lift)

        self.quality_log.append(
            QualityLogEntry(
                entry_date=completion_date,
                neighborhood_id=plan.neighborhood_id,
                plan_id=plan_id,
                quality_delta=quality_boost,
                note=LocalizedText(
                    en=f"Completed renewal '{plan.title.en}' (+{quality_boost} quality, +{lift} value).",
                    fa=f"بازآفرینی «{plan.title.fa}» تکمیل شد (+{quality_boost} کیفیت، +{lift} ارزش).",
                ),
            )
        )
        return plan

    def to_dict(self) -> Dict[str, Any]:
        return {
            "targets": {k: v.to_dict() for k, v in self.targets.items()},
            "plans": {k: v.to_dict() for k, v in self.plans.items()},
            "relocations": {k: v.to_dict() for k, v in self.relocations.items()},
            "quality_log": [e.to_dict() for e in self.quality_log],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UrbanRenewalManager":
        mgr = cls()
        for k, v in data.get("targets", {}).items():
            mgr.targets[k] = RenewalTarget.from_dict(v)
        for k, v in data.get("plans", {}).items():
            mgr.plans[k] = RenewalPlan.from_dict(v)
        for k, v in data.get("relocations", {}).items():
            mgr.relocations[k] = RelocationRecord.from_dict(v)
        mgr.quality_log = [QualityLogEntry.from_dict(e) for e in data.get("quality_log", [])]
        return mgr
