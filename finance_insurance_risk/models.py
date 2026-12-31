"""Data models and enums for Life in Paradise finance_insurance_risk.

All monetary values, coverage limits, deductibles, reserves, payouts,
and solvency ratios use strict Decimal arithmetic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .geography import GeoRef
from .money import (
    ZERO,
    dec_to_str,
    money,
    ratio,
    require_non_negative,
    require_positive,
    require_rate,
)

SCHEMA_VERSION = 1


class InsurerCategory(str, Enum):
    GENERAL = "general"
    SPECIALTY = "specialty"
    COMMERCIAL = "commercial"


class InsuranceType(str, Enum):
    AUTO_VEHICLE = "auto_vehicle"
    BUILDING_REAL_ESTATE = "building_real_estate"
    PERSONAL_PROPERTY = "personal_property"
    CARGO_FREIGHT = "cargo_freight"
    TRAVEL = "travel"
    BUSINESS_LIABILITY = "business_liability"
    INDUSTRIAL_EQUIPMENT = "industrial_equipment"
    AGRICULTURE_LIVESTOCK_CROPS = "agriculture_livestock_crops"
    NATURAL_DISASTER_ENVIRONMENTAL = "natural_disaster_environmental"
    PROFESSIONAL_CYBER_DIGITAL = "professional_cyber_digital"


class AgentRole(str, Enum):
    AGENT = "agent"
    BROKER = "broker"
    CLAIMS_ADJUSTER = "claims_adjuster"
    UNDERWRITER = "underwriter"
    BRANCH_MANAGER = "branch_manager"


class PolicyStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    SUSPENDED = "suspended"
    PENDING_RENEWAL = "pending_renewal"


class ClaimStage(str, Enum):
    FILED = "filed"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"
    APPEALED = "appealed"


EXCLUDED_MEDICAL_TYPES = frozenset(
    {
        "medical",
        "health",
        "dental",
        "vision",
        "hospitalization",
        "health_insurance",
        "medical_insurance",
    }
)


@dataclass
class Exclusion:
    code: str
    description_en: str
    description_fa: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Exclusion":
        return cls(
            code=data["code"],
            description_en=data["description_en"],
            description_fa=data["description_fa"],
        )


@dataclass
class Branch:
    branch_id: str
    insurer_id: str
    name: str
    geo: GeoRef
    manager_id: Optional[str] = None
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "insurer_id": self.insurer_id,
            "name": self.name,
            "geo": self.geo.to_dict(),
            "manager_id": self.manager_id,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Branch":
        return cls(
            branch_id=data["branch_id"],
            insurer_id=data["insurer_id"],
            name=data["name"],
            geo=GeoRef.from_dict(data["geo"]),
            manager_id=data.get("manager_id"),
            active=bool(data.get("active", True)),
        )


@dataclass
class AgentBroker:
    staff_id: str
    name: str
    role: AgentRole
    insurer_id: str
    branch_id: Optional[str] = None
    license_number: str = ""
    licensed: bool = True
    commission_rate: Decimal = Decimal("0.0800")

    def __post_init__(self) -> None:
        self.role = AgentRole(self.role)
        self.commission_rate = require_rate(
            self.commission_rate, field_name="commission_rate", max_value=Decimal("0.5000")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role.value,
            "insurer_id": self.insurer_id,
            "branch_id": self.branch_id,
            "license_number": self.license_number,
            "licensed": self.licensed,
            "commission_rate": dec_to_str(self.commission_rate),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentBroker":
        return cls(
            staff_id=data["staff_id"],
            name=data["name"],
            role=AgentRole(data["role"]),
            insurer_id=data["insurer_id"],
            branch_id=data.get("branch_id"),
            license_number=data.get("license_number", ""),
            licensed=bool(data.get("licensed", True)),
            commission_rate=ratio(data.get("commission_rate", "0.0800")),
        )


@dataclass
class Insurer:
    insurer_id: str
    name: str
    name_fa: str
    category: InsurerCategory
    headquarters: GeoRef
    bank_account_id: str
    capital: Decimal
    reserves: Decimal = ZERO
    premium_revenue: Decimal = ZERO
    liabilities: Decimal = ZERO
    claims_paid_total: Decimal = ZERO
    service_quality: Decimal = Decimal("0.8000")
    price_multiplier: Decimal = Decimal("1.0000")
    active: bool = True
    bankrupt: bool = False
    merged_into: Optional[str] = None
    offered_types: List[InsuranceType] = field(default_factory=list)
    branches: Dict[str, Branch] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.category = InsurerCategory(self.category)
        self.capital = require_non_negative(self.capital, field_name="capital")
        self.reserves = require_non_negative(self.reserves, field_name="reserves")
        self.premium_revenue = require_non_negative(self.premium_revenue, field_name="premium_revenue")
        self.liabilities = require_non_negative(self.liabilities, field_name="liabilities")
        self.claims_paid_total = require_non_negative(self.claims_paid_total, field_name="claims_paid_total")
        self.service_quality = require_rate(self.service_quality, field_name="service_quality", max_value=Decimal("1.0000"))
        self.price_multiplier = require_rate(self.price_multiplier, field_name="price_multiplier", max_value=Decimal("5.0000"))
        self.offered_types = [InsuranceType(t) for t in self.offered_types]
        if not self.offered_types:
            self.offered_types = list(InsuranceType)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "insurer_id": self.insurer_id,
            "name": self.name,
            "name_fa": self.name_fa,
            "category": self.category.value,
            "headquarters": self.headquarters.to_dict(),
            "bank_account_id": self.bank_account_id,
            "capital": dec_to_str(self.capital),
            "reserves": dec_to_str(self.reserves),
            "premium_revenue": dec_to_str(self.premium_revenue),
            "liabilities": dec_to_str(self.liabilities),
            "claims_paid_total": dec_to_str(self.claims_paid_total),
            "service_quality": dec_to_str(self.service_quality),
            "price_multiplier": dec_to_str(self.price_multiplier),
            "active": self.active,
            "bankrupt": self.bankrupt,
            "merged_into": self.merged_into,
            "offered_types": [t.value for t in self.offered_types],
            "branches": {k: v.to_dict() for k, v in self.branches.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Insurer":
        return cls(
            insurer_id=data["insurer_id"],
            name=data["name"],
            name_fa=data.get("name_fa", data["name"]),
            category=InsurerCategory(data["category"]),
            headquarters=GeoRef.from_dict(data["headquarters"]),
            bank_account_id=data["bank_account_id"],
            capital=money(data["capital"]),
            reserves=money(data.get("reserves", "0.00")),
            premium_revenue=money(data.get("premium_revenue", "0.00")),
            liabilities=money(data.get("liabilities", "0.00")),
            claims_paid_total=money(data.get("claims_paid_total", "0.00")),
            service_quality=ratio(data.get("service_quality", "0.8000")),
            price_multiplier=ratio(data.get("price_multiplier", "1.0000")),
            active=bool(data.get("active", True)),
            bankrupt=bool(data.get("bankrupt", False)),
            merged_into=data.get("merged_into"),
            offered_types=[InsuranceType(t) for t in data.get("offered_types", [])],
            branches={k: Branch.from_dict(v) for k, v in data.get("branches", {}).items()},
        )


@dataclass
class CoInsuranceShare:
    insurer_id: str
    share_ratio: Decimal

    def __post_init__(self) -> None:
        self.share_ratio = require_rate(self.share_ratio, field_name="share_ratio", max_value=Decimal("1.0000"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "insurer_id": self.insurer_id,
            "share_ratio": dec_to_str(self.share_ratio),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CoInsuranceShare":
        return cls(
            insurer_id=data["insurer_id"],
            share_ratio=ratio(data["share_ratio"]),
        )


@dataclass
class ReinsuranceTreaty:
    treaty_id: str
    ceding_insurer_id: str
    pool_insurer_ids: List[str]
    retention_limit: Decimal
    ceded_share: Decimal
    treaty_cap: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        self.retention_limit = require_non_negative(self.retention_limit, field_name="retention_limit")
        self.ceded_share = require_rate(self.ceded_share, field_name="ceded_share", max_value=Decimal("1.0000"))
        self.treaty_cap = require_positive(self.treaty_cap, field_name="treaty_cap")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "treaty_id": self.treaty_id,
            "ceding_insurer_id": self.ceding_insurer_id,
            "pool_insurer_ids": list(self.pool_insurer_ids),
            "retention_limit": dec_to_str(self.retention_limit),
            "ceded_share": dec_to_str(self.ceded_share),
            "treaty_cap": dec_to_str(self.treaty_cap),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReinsuranceTreaty":
        return cls(
            treaty_id=data["treaty_id"],
            ceding_insurer_id=data["ceding_insurer_id"],
            pool_insurer_ids=list(data.get("pool_insurer_ids", [])),
            retention_limit=money(data["retention_limit"]),
            ceded_share=ratio(data["ceded_share"]),
            treaty_cap=money(data["treaty_cap"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class Policy:
    policy_id: str
    owner_id: str
    owner_bank_account_id: str
    insurer_id: str
    asset_id: str
    insurance_type: InsuranceType
    geo: GeoRef
    coverage_amount: Decimal
    liability_cap: Decimal
    deductible: Decimal
    annual_premium: Decimal
    start_date: str  # ISO YYYY-MM-DD
    end_date: str    # ISO YYYY-MM-DD
    renewal_date: str  # ISO YYYY-MM-DD
    status: PolicyStatus = PolicyStatus.ACTIVE
    exclusions: List[Exclusion] = field(default_factory=list)
    claims_count: int = 0
    total_paid_claims: Decimal = ZERO
    agent_id: Optional[str] = None
    co_insurance: List[CoInsuranceShare] = field(default_factory=list)
    allow_cap_override_rule: bool = False
    risk_score: Decimal = Decimal("1.0000")

    def __post_init__(self) -> None:
        self.insurance_type = InsuranceType(self.insurance_type)
        self.status = PolicyStatus(self.status)
        self.coverage_amount = require_positive(self.coverage_amount, field_name="coverage_amount")
        self.liability_cap = require_positive(self.liability_cap, field_name="liability_cap")
        self.deductible = require_non_negative(self.deductible, field_name="deductible")
        self.annual_premium = require_positive(self.annual_premium, field_name="annual_premium")
        self.total_paid_claims = require_non_negative(self.total_paid_claims, field_name="total_paid_claims")
        self.risk_score = require_rate(self.risk_score, field_name="risk_score", max_value=Decimal("10.0000"))

    def is_valid_on(self, date_str: str) -> bool:
        """Check whether policy is active and covers the given ISO date."""
        if self.status not in (PolicyStatus.ACTIVE, PolicyStatus.PENDING_RENEWAL):
            return False
        return self.start_date <= date_str <= self.end_date

    def remaining_cap(self) -> Decimal:
        """Return remaining payable amount under the liability cap."""
        rem = self.liability_cap - self.total_paid_claims
        return rem if rem > ZERO else ZERO

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "owner_id": self.owner_id,
            "owner_bank_account_id": self.owner_bank_account_id,
            "insurer_id": self.insurer_id,
            "asset_id": self.asset_id,
            "insurance_type": self.insurance_type.value,
            "geo": self.geo.to_dict(),
            "coverage_amount": dec_to_str(self.coverage_amount),
            "liability_cap": dec_to_str(self.liability_cap),
            "deductible": dec_to_str(self.deductible),
            "annual_premium": dec_to_str(self.annual_premium),
            "start_date": self.start_date,
            "end_date": self.end_date,
            "renewal_date": self.renewal_date,
            "status": self.status.value,
            "exclusions": [e.to_dict() for e in self.exclusions],
            "claims_count": self.claims_count,
            "total_paid_claims": dec_to_str(self.total_paid_claims),
            "agent_id": self.agent_id,
            "co_insurance": [c.to_dict() for c in self.co_insurance],
            "allow_cap_override_rule": self.allow_cap_override_rule,
            "risk_score": dec_to_str(self.risk_score),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Policy":
        return cls(
            policy_id=data["policy_id"],
            owner_id=data["owner_id"],
            owner_bank_account_id=data["owner_bank_account_id"],
            insurer_id=data["insurer_id"],
            asset_id=data["asset_id"],
            insurance_type=InsuranceType(data["insurance_type"]),
            geo=GeoRef.from_dict(data["geo"]),
            coverage_amount=money(data["coverage_amount"]),
            liability_cap=money(data["liability_cap"]),
            deductible=money(data["deductible"]),
            annual_premium=money(data["annual_premium"]),
            start_date=data["start_date"],
            end_date=data["end_date"],
            renewal_date=data["renewal_date"],
            status=PolicyStatus(data.get("status", "active")),
            exclusions=[Exclusion.from_dict(e) for e in data.get("exclusions", [])],
            claims_count=int(data.get("claims_count", 0)),
            total_paid_claims=money(data.get("total_paid_claims", "0.00")),
            agent_id=data.get("agent_id"),
            co_insurance=[CoInsuranceShare.from_dict(c) for c in data.get("co_insurance", [])],
            allow_cap_override_rule=bool(data.get("allow_cap_override_rule", False)),
            risk_score=ratio(data.get("risk_score", "1.0000")),
        )


@dataclass
class RecordedEvent:
    """Actual in-world event linked to claims verification."""

    event_id: str
    event_type: str  # e.g., "collision", "fire", "flood", "theft", "cyber_breach"
    asset_id: str
    occurred_on: str  # ISO YYYY-MM-DD
    geo: GeoRef
    estimated_loss: Decimal
    exclusion_code: Optional[str] = None
    verified: bool = True
    description: str = ""

    def __post_init__(self) -> None:
        self.estimated_loss = require_non_negative(self.estimated_loss, field_name="estimated_loss")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "asset_id": self.asset_id,
            "occurred_on": self.occurred_on,
            "geo": self.geo.to_dict(),
            "estimated_loss": dec_to_str(self.estimated_loss),
            "exclusion_code": self.exclusion_code,
            "verified": self.verified,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RecordedEvent":
        return cls(
            event_id=data["event_id"],
            event_type=data["event_type"],
            asset_id=data["asset_id"],
            occurred_on=data["occurred_on"],
            geo=GeoRef.from_dict(data["geo"]),
            estimated_loss=money(data["estimated_loss"]),
            exclusion_code=data.get("exclusion_code"),
            verified=bool(data.get("verified", True)),
            description=data.get("description", ""),
        )


@dataclass
class ClaimAuditEntry:
    timestamp: str
    from_stage: Optional[str]
    to_stage: str
    actor: str
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "from_stage": self.from_stage,
            "to_stage": self.to_stage,
            "actor": self.actor,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClaimAuditEntry":
        return cls(
            timestamp=data["timestamp"],
            from_stage=data.get("from_stage"),
            to_stage=data["to_stage"],
            actor=data["actor"],
            reason=data["reason"],
        )


@dataclass
class Claim:
    claim_id: str
    policy_id: str
    event_id: str
    asset_id: str
    claimant_id: str
    insurer_id: str
    requested_amount: Decimal
    approved_amount: Decimal = ZERO
    payout_amount: Decimal = ZERO
    stage: ClaimStage = ClaimStage.FILED
    decision_reason: str = ""
    idempotency_key: str = ""
    appeal_reason: str = ""
    appeal_count: int = 0
    settlement_tx_id: Optional[str] = None
    audit_history: List[ClaimAuditEntry] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.stage = ClaimStage(self.stage)
        self.requested_amount = require_non_negative(self.requested_amount, field_name="requested_amount")
        self.approved_amount = require_non_negative(self.approved_amount, field_name="approved_amount")
        self.payout_amount = require_non_negative(self.payout_amount, field_name="payout_amount")
        if not self.idempotency_key:
            self.idempotency_key = f"{self.event_id}:{self.asset_id}:{self.policy_id}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "policy_id": self.policy_id,
            "event_id": self.event_id,
            "asset_id": self.asset_id,
            "claimant_id": self.claimant_id,
            "insurer_id": self.insurer_id,
            "requested_amount": dec_to_str(self.requested_amount),
            "approved_amount": dec_to_str(self.approved_amount),
            "payout_amount": dec_to_str(self.payout_amount),
            "stage": self.stage.value,
            "decision_reason": self.decision_reason,
            "idempotency_key": self.idempotency_key,
            "appeal_reason": self.appeal_reason,
            "appeal_count": self.appeal_count,
            "settlement_tx_id": self.settlement_tx_id,
            "audit_history": [a.to_dict() for a in self.audit_history],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Claim":
        return cls(
            claim_id=data["claim_id"],
            policy_id=data["policy_id"],
            event_id=data["event_id"],
            asset_id=data["asset_id"],
            claimant_id=data["claimant_id"],
            insurer_id=data["insurer_id"],
            requested_amount=money(data["requested_amount"]),
            approved_amount=money(data.get("approved_amount", "0.00")),
            payout_amount=money(data.get("payout_amount", "0.00")),
            stage=ClaimStage(data.get("stage", "filed")),
            decision_reason=data.get("decision_reason", ""),
            idempotency_key=data.get("idempotency_key", ""),
            appeal_reason=data.get("appeal_reason", ""),
            appeal_count=int(data.get("appeal_count", 0)),
            settlement_tx_id=data.get("settlement_tx_id"),
            audit_history=[ClaimAuditEntry.from_dict(a) for a in data.get("audit_history", [])],
        )


@dataclass
class NPCProfile:
    npc_id: str
    name: str
    kind: str  # "household" | "business"
    annual_income: Decimal
    asset_id: str
    asset_value: Decimal
    insurance_type: InsuranceType
    geo: GeoRef
    bank_account_id: str
    risk_tolerance: Decimal = Decimal("0.5000")

    def __post_init__(self) -> None:
        self.annual_income = require_non_negative(self.annual_income, field_name="annual_income")
        self.asset_value = require_positive(self.asset_value, field_name="asset_value")
        self.insurance_type = InsuranceType(self.insurance_type)
        self.risk_tolerance = require_rate(self.risk_tolerance, field_name="risk_tolerance", max_value=Decimal("1.0000"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "kind": self.kind,
            "annual_income": dec_to_str(self.annual_income),
            "asset_id": self.asset_id,
            "asset_value": dec_to_str(self.asset_value),
            "insurance_type": self.insurance_type.value,
            "geo": self.geo.to_dict(),
            "bank_account_id": self.bank_account_id,
            "risk_tolerance": dec_to_str(self.risk_tolerance),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCProfile":
        return cls(
            npc_id=data["npc_id"],
            name=data["name"],
            kind=data["kind"],
            annual_income=money(data["annual_income"]),
            asset_id=data["asset_id"],
            asset_value=money(data["asset_value"]),
            insurance_type=InsuranceType(data["insurance_type"]),
            geo=GeoRef.from_dict(data["geo"]),
            bank_account_id=data["bank_account_id"],
            risk_tolerance=ratio(data.get("risk_tolerance", "0.5000")),
        )


@dataclass
class MarketOffer:
    insurer_id: str
    insurer_name: str
    insurance_type: InsuranceType
    annual_premium: Decimal
    coverage_amount: Decimal
    liability_cap: Decimal
    deductible: Decimal
    service_quality: Decimal
    competitiveness_score: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "insurer_id": self.insurer_id,
            "insurer_name": self.insurer_name,
            "insurance_type": self.insurance_type.value,
            "annual_premium": dec_to_str(self.annual_premium),
            "coverage_amount": dec_to_str(self.coverage_amount),
            "liability_cap": dec_to_str(self.liability_cap),
            "deductible": dec_to_str(self.deductible),
            "service_quality": dec_to_str(self.service_quality),
            "competitiveness_score": dec_to_str(self.competitiveness_score),
        }


@dataclass
class CatastropheReport:
    event_id: str
    geo: GeoRef
    hazard_type: str
    gross_loss: Decimal
    reinsured_loss: Decimal
    net_loss: Decimal
    affected_insurers: List[str]
    solvency_alerts: List[str]
    repricing_multiplier: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "geo": self.geo.to_dict(),
            "hazard_type": self.hazard_type,
            "gross_loss": dec_to_str(self.gross_loss),
            "reinsured_loss": dec_to_str(self.reinsured_loss),
            "net_loss": dec_to_str(self.net_loss),
            "affected_insurers": list(self.affected_insurers),
            "solvency_alerts": list(self.solvency_alerts),
            "repricing_multiplier": dec_to_str(self.repricing_multiplier),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CatastropheReport":
        return cls(
            event_id=data["event_id"],
            geo=GeoRef.from_dict(data["geo"]),
            hazard_type=data["hazard_type"],
            gross_loss=money(data["gross_loss"]),
            reinsured_loss=money(data["reinsured_loss"]),
            net_loss=money(data["net_loss"]),
            affected_insurers=list(data.get("affected_insurers", [])),
            solvency_alerts=list(data.get("solvency_alerts", [])),
            repricing_multiplier=ratio(data.get("repricing_multiplier", "1.0000")),
        )
