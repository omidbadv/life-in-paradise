"""Section F: Urban permits lifecycle, document validation, compliance check, and Decimal fees."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import dec_str, load_json, to_decimal
from .parcels import Parcel
from .regulations import BuildingPlan, RegulationsEngine

_DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "data" / "zoning_rules.json"


class PermitType(str, Enum):
    BUILDING = "building"
    DEMOLITION = "demolition"
    REZONING = "rezoning"
    EXTRA_FLOORS = "extra_floors"
    FACADE_MODIFICATION = "facade_modification"
    PROPERTY_EXPANSION = "property_expansion"


class PermitStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    NEEDS_REVISION = "needs_revision"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class PermitHistoryEntry:
    status: PermitStatus
    actor: str
    note: str
    timestamp: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "status": self.status.value,
            "actor": self.actor,
            "note": self.note,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "PermitHistoryEntry":
        return cls(
            status=PermitStatus(data["status"]),
            actor=data["actor"],
            note=data["note"],
            timestamp=data["timestamp"],
        )


@dataclass
class PermitApplication:
    permit_id: str
    permit_type: PermitType
    parcel_id: str
    applicant_id: str
    submitted_documents: List[str]
    target_area_sqm: Decimal
    status: PermitStatus = PermitStatus.SUBMITTED
    fee_amount: Decimal = field(default_factory=lambda: Decimal("0.00"))
    turnaround_days: int = 0
    missing_documents: List[str] = field(default_factory=list)
    compliance_violations: List[Dict[str, str]] = field(default_factory=list)
    building_plan: Optional[BuildingPlan] = None
    revision_count: int = 0
    history: List[PermitHistoryEntry] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "permit_id": self.permit_id,
            "permit_type": self.permit_type.value,
            "parcel_id": self.parcel_id,
            "applicant_id": self.applicant_id,
            "submitted_documents": list(self.submitted_documents),
            "target_area_sqm": dec_str(self.target_area_sqm),
            "status": self.status.value,
            "fee_amount": dec_str(self.fee_amount),
            "turnaround_days": self.turnaround_days,
            "missing_documents": list(self.missing_documents),
            "compliance_violations": copy.deepcopy(self.compliance_violations),
            "building_plan": self.building_plan.to_dict() if self.building_plan else None,
            "revision_count": self.revision_count,
            "history": [h.to_dict() for h in self.history],
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PermitApplication":
        bp_raw = data.get("building_plan")
        return cls(
            permit_id=data["permit_id"],
            permit_type=PermitType(data["permit_type"]),
            parcel_id=data["parcel_id"],
            applicant_id=data["applicant_id"],
            submitted_documents=list(data.get("submitted_documents", [])),
            target_area_sqm=to_decimal(data["target_area_sqm"]),
            status=PermitStatus(data["status"]),
            fee_amount=to_decimal(data.get("fee_amount", "0.00")),
            turnaround_days=int(data.get("turnaround_days", 0)),
            missing_documents=list(data.get("missing_documents", [])),
            compliance_violations=copy.deepcopy(data.get("compliance_violations", [])),
            building_plan=BuildingPlan.from_dict(bp_raw) if bp_raw else None,
            revision_count=int(data.get("revision_count", 0)),
            history=[PermitHistoryEntry.from_dict(h) for h in data.get("history", [])],
            metadata=copy.deepcopy(data.get("metadata", {})),
        )


class PermitOffice:
    """Data-driven permit office handling submission, review, revision, approval, and fees."""

    def __init__(
        self,
        regulations: Optional[RegulationsEngine] = None,
        rules_path: Optional[Path] = None,
    ) -> None:
        self.rules_path = rules_path or _DEFAULT_RULES_PATH
        self.regulations = regulations or RegulationsEngine(rules_path=self.rules_path)
        raw = load_json(self.rules_path)
        self.permit_rules: Dict[str, Dict[str, Any]] = raw["permit_rules"]
        self.applications: Dict[str, PermitApplication] = {}

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def calculate_fee(self, permit_type: PermitType, area_sqm: Decimal) -> Decimal:
        rule = self.permit_rules[permit_type.value]
        base = to_decimal(rule["base_fee"])
        per_sqm = to_decimal(rule["fee_per_sqm"])
        return to_decimal(base + (to_decimal(area_sqm) * per_sqm))

    def required_documents(self, permit_type: PermitType) -> List[str]:
        return list(self.permit_rules[permit_type.value]["required_documents"])

    def submit(
        self,
        permit_id: str,
        permit_type: PermitType,
        parcel: Parcel,
        applicant_id: str,
        submitted_documents: List[str],
        target_area_sqm: Optional[Decimal] = None,
        building_plan: Optional[BuildingPlan] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PermitApplication:
        rule = self.permit_rules[permit_type.value]
        area = to_decimal(
            target_area_sqm
            if target_area_sqm is not None
            else (building_plan.total_floor_area_sqm if building_plan else parcel.area_sqm)
        )
        fee = self.calculate_fee(permit_type, area)
        app = PermitApplication(
            permit_id=permit_id,
            permit_type=permit_type,
            parcel_id=parcel.parcel_id,
            applicant_id=applicant_id,
            submitted_documents=list(dict.fromkeys(submitted_documents)),
            target_area_sqm=area,
            status=PermitStatus.SUBMITTED,
            fee_amount=fee,
            turnaround_days=int(rule["turnaround_days"]),
            building_plan=building_plan,
            history=[
                PermitHistoryEntry(
                    status=PermitStatus.SUBMITTED,
                    actor=applicant_id,
                    note="Application submitted.",
                    timestamp=self._now(),
                )
            ],
            metadata=copy.deepcopy(metadata or {}),
        )
        self.applications[permit_id] = app
        return app

    def review(
        self,
        permit_id: str,
        parcel: Parcel,
        reviewer: str = "urban_review_board",
    ) -> PermitApplication:
        app = self.applications[permit_id]
        app.status = PermitStatus.UNDER_REVIEW
        app.history.append(
            PermitHistoryEntry(
                status=PermitStatus.UNDER_REVIEW,
                actor=reviewer,
                note="Review started.",
                timestamp=self._now(),
            )
        )

        # 1. Document checklist validation
        req_docs = self.required_documents(app.permit_type)
        app.missing_documents = [d for d in req_docs if d not in app.submitted_documents]

        # 2. Automated zoning compliance check
        rule = self.permit_rules[app.permit_type.value]
        app.compliance_violations = []
        if rule.get("requires_compliance_check", False) and app.building_plan is not None:
            report = self.regulations.check_compliance(parcel, app.building_plan)
            if not report.compliant:
                app.compliance_violations = [v.to_dict() for v in report.violations]

        if app.missing_documents or app.compliance_violations:
            app.status = PermitStatus.NEEDS_REVISION
            reasons: List[str] = []
            if app.missing_documents:
                reasons.append(f"missing_docs={','.join(app.missing_documents)}")
            if app.compliance_violations:
                codes = ",".join(v["code"] for v in app.compliance_violations)
                reasons.append(f"violations={codes}")
            app.history.append(
                PermitHistoryEntry(
                    status=PermitStatus.NEEDS_REVISION,
                    actor=reviewer,
                    note="; ".join(reasons),
                    timestamp=self._now(),
                )
            )
        else:
            app.status = PermitStatus.APPROVED
            app.history.append(
                PermitHistoryEntry(
                    status=PermitStatus.APPROVED,
                    actor=reviewer,
                    note=f"Approved. Fee={dec_str(app.fee_amount)}.",
                    timestamp=self._now(),
                )
            )
        return app

    def revise(
        self,
        permit_id: str,
        added_documents: Optional[List[str]] = None,
        updated_plan: Optional[BuildingPlan] = None,
        note: str = "Applicant submitted revision.",
    ) -> PermitApplication:
        app = self.applications[permit_id]
        if app.status not in (PermitStatus.NEEDS_REVISION, PermitStatus.DRAFT):
            raise ValueError(f"Permit {permit_id} cannot be revised from status {app.status.value}.")
        if added_documents:
            app.submitted_documents = list(dict.fromkeys(app.submitted_documents + added_documents))
        if updated_plan is not None:
            app.building_plan = updated_plan
            app.target_area_sqm = to_decimal(updated_plan.total_floor_area_sqm)
            app.fee_amount = self.calculate_fee(app.permit_type, app.target_area_sqm)
        app.revision_count += 1
        app.status = PermitStatus.SUBMITTED
        app.history.append(
            PermitHistoryEntry(
                status=PermitStatus.SUBMITTED,
                actor=app.applicant_id,
                note=f"Revision #{app.revision_count}: {note}",
                timestamp=self._now(),
            )
        )
        return app

    def reject(self, permit_id: str, reviewer: str, reason: str) -> PermitApplication:
        app = self.applications[permit_id]
        app.status = PermitStatus.REJECTED
        app.history.append(
            PermitHistoryEntry(
                status=PermitStatus.REJECTED,
                actor=reviewer,
                note=reason,
                timestamp=self._now(),
            )
        )
        return app

    def to_dict(self) -> Dict[str, Any]:
        return {k: v.to_dict() for k, v in self.applications.items()}

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        regulations: Optional[RegulationsEngine] = None,
        rules_path: Optional[Path] = None,
    ) -> "PermitOffice":
        office = cls(regulations=regulations, rules_path=rules_path)
        for k, v in data.items():
            office.applications[k] = PermitApplication.from_dict(v)
        return office
