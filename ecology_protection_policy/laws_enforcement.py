"""Section D: Environmental Laws & Enforcement (STRICTLY FICTIONAL).

All environmental laws, permits, EIA checks, inspections, violations,
Decimal fines, remediation workflows, and law revision histories are
in-world game mechanics ONLY — NOT real legal advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional

from .common import ZERO, d2s, dec, money, s2d


class LawDomain(str, Enum):
    WATER_PROTECTION = "water_protection"
    FORESTRY = "forestry"
    HUNTING_RULES = "fictional_hunting_rules"
    FISHING_RULES = "fishing_rules"
    WASTE_LAWS = "waste_laws"
    EMISSIONS_LIMITS = "emissions_limits"
    RESOURCE_MANAGEMENT = "resource_management"


@dataclass
class LawRevision:
    version: int
    tick: int
    summary_en: str
    summary_fa: str
    numeric_limit: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "tick": self.tick,
            "summary_en": self.summary_en,
            "summary_fa": self.summary_fa,
            "numeric_limit": d2s(self.numeric_limit),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LawRevision":
        return cls(
            version=int(data["version"]),
            tick=int(data["tick"]),
            summary_en=str(data["summary_en"]),
            summary_fa=str(data["summary_fa"]),
            numeric_limit=s2d(data["numeric_limit"]),
        )


@dataclass
class EnvironmentalLaw:
    law_id: str
    domain: LawDomain
    title_en: str
    title_fa: str
    numeric_limit: Decimal
    unit: str
    base_fine: Decimal
    penalty_per_excess_unit: Decimal
    version: int = 1
    revisions: List[LawRevision] = field(default_factory=list)

    def revise(
        self, tick: int, new_limit: Decimal, summary_en: str, summary_fa: str
    ) -> LawRevision:
        self.version += 1
        self.numeric_limit = dec(new_limit)
        rev = LawRevision(
            version=self.version,
            tick=tick,
            summary_en=summary_en,
            summary_fa=summary_fa,
            numeric_limit=self.numeric_limit,
        )
        self.revisions.append(rev)
        return rev

    def compute_fine(self, measured_value: Decimal) -> Decimal:
        val = dec(measured_value)
        if val <= self.numeric_limit:
            return ZERO
        excess = val - self.numeric_limit
        return money(self.base_fine + excess * self.penalty_per_excess_unit)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "law_id": self.law_id,
            "domain": self.domain.value,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "numeric_limit": d2s(self.numeric_limit),
            "unit": self.unit,
            "base_fine": d2s(self.base_fine),
            "penalty_per_excess_unit": d2s(self.penalty_per_excess_unit),
            "version": self.version,
            "revisions": [r.to_dict() for r in self.revisions],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnvironmentalLaw":
        return cls(
            law_id=str(data["law_id"]),
            domain=LawDomain(data["domain"]),
            title_en=str(data["title_en"]),
            title_fa=str(data["title_fa"]),
            numeric_limit=s2d(data["numeric_limit"]),
            unit=str(data["unit"]),
            base_fine=s2d(data["base_fine"]),
            penalty_per_excess_unit=s2d(data["penalty_per_excess_unit"]),
            version=int(data.get("version", 1)),
            revisions=[LawRevision.from_dict(r) for r in data.get("revisions", [])],
        )


@dataclass
class Permit:
    permit_id: str
    entity_id: str
    permit_type: str  # "industrial" or "mining"
    zone_id: str
    emission_cap: Decimal
    active: bool = True
    issued_tick: int = 0
    eia_passed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "permit_id": self.permit_id,
            "entity_id": self.entity_id,
            "permit_type": self.permit_type,
            "zone_id": self.zone_id,
            "emission_cap": d2s(self.emission_cap),
            "active": self.active,
            "issued_tick": self.issued_tick,
            "eia_passed": self.eia_passed,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Permit":
        return cls(
            permit_id=str(data["permit_id"]),
            entity_id=str(data["entity_id"]),
            permit_type=str(data["permit_type"]),
            zone_id=str(data["zone_id"]),
            emission_cap=s2d(data["emission_cap"]),
            active=bool(data.get("active", True)),
            issued_tick=int(data.get("issued_tick", 0)),
            eia_passed=bool(data.get("eia_passed", False)),
        )


@dataclass
class EIAAssessment:
    assessment_id: str
    entity_id: str
    zone_id: str
    projected_air_impact: Decimal
    projected_water_impact: Decimal
    projected_soil_impact: Decimal
    mitigation_plan_present: bool
    approved: bool
    score: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "entity_id": self.entity_id,
            "zone_id": self.zone_id,
            "projected_air_impact": d2s(self.projected_air_impact),
            "projected_water_impact": d2s(self.projected_water_impact),
            "projected_soil_impact": d2s(self.projected_soil_impact),
            "mitigation_plan_present": self.mitigation_plan_present,
            "approved": self.approved,
            "score": d2s(self.score),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EIAAssessment":
        return cls(
            assessment_id=str(data["assessment_id"]),
            entity_id=str(data["entity_id"]),
            zone_id=str(data["zone_id"]),
            projected_air_impact=s2d(data["projected_air_impact"]),
            projected_water_impact=s2d(data["projected_water_impact"]),
            projected_soil_impact=s2d(data["projected_soil_impact"]),
            mitigation_plan_present=bool(data["mitigation_plan_present"]),
            approved=bool(data["approved"]),
            score=s2d(data["score"]),
        )


@dataclass
class ViolationReport:
    violation_id: str
    tick: int
    entity_id: str
    law_id: str
    zone_id: str
    measured_value: Decimal
    limit_value: Decimal
    fine_amount: Decimal
    fine_paid: bool = False
    remediation_status: str = "pending"  # "pending", "in_progress", "completed"
    remediation_note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "violation_id": self.violation_id,
            "tick": self.tick,
            "entity_id": self.entity_id,
            "law_id": self.law_id,
            "zone_id": self.zone_id,
            "measured_value": d2s(self.measured_value),
            "limit_value": d2s(self.limit_value),
            "fine_amount": d2s(self.fine_amount),
            "fine_paid": self.fine_paid,
            "remediation_status": self.remediation_status,
            "remediation_note": self.remediation_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ViolationReport":
        return cls(
            violation_id=str(data["violation_id"]),
            tick=int(data["tick"]),
            entity_id=str(data["entity_id"]),
            law_id=str(data["law_id"]),
            zone_id=str(data["zone_id"]),
            measured_value=s2d(data["measured_value"]),
            limit_value=s2d(data["limit_value"]),
            fine_amount=s2d(data["fine_amount"]),
            fine_paid=bool(data.get("fine_paid", False)),
            remediation_status=str(data.get("remediation_status", "pending")),
            remediation_note=str(data.get("remediation_note", "")),
        )


@dataclass
class LawsEnforcementSystem:
    laws: Dict[str, EnvironmentalLaw] = field(default_factory=dict)
    permits: Dict[str, Permit] = field(default_factory=dict)
    assessments: List[EIAAssessment] = field(default_factory=list)
    violations: List[ViolationReport] = field(default_factory=list)
    total_fines_collected: Decimal = ZERO

    def register_law(self, law: EnvironmentalLaw) -> None:
        self.laws[law.law_id] = law

    def run_eia(
        self,
        assessment_id: str,
        entity_id: str,
        zone_id: str,
        projected_air_impact: Decimal,
        projected_water_impact: Decimal,
        projected_soil_impact: Decimal,
        mitigation_plan_present: bool,
    ) -> EIAAssessment:
        """Execute an in-game Environmental Impact Assessment (EIA)."""
        total_impact = (
            dec(projected_air_impact)
            + dec(projected_water_impact)
            + dec(projected_soil_impact)
        )
        base_score = Decimal("100.00") - total_impact
        if mitigation_plan_present:
            base_score += Decimal("20.00")
        score = max(Decimal("0.00"), min(Decimal("100.00"), dec(base_score)))
        approved = score >= Decimal("60.00") and mitigation_plan_present
        eia = EIAAssessment(
            assessment_id=assessment_id,
            entity_id=entity_id,
            zone_id=zone_id,
            projected_air_impact=dec(projected_air_impact),
            projected_water_impact=dec(projected_water_impact),
            projected_soil_impact=dec(projected_soil_impact),
            mitigation_plan_present=mitigation_plan_present,
            approved=approved,
            score=score,
        )
        self.assessments.append(eia)
        return eia

    def issue_permit(
        self,
        permit_id: str,
        entity_id: str,
        permit_type: str,
        zone_id: str,
        emission_cap: Decimal,
        issued_tick: int,
        eia: Optional[EIAAssessment] = None,
    ) -> Permit:
        if permit_type not in ("industrial", "mining"):
            raise ValueError("permit_type must be 'industrial' or 'mining'.")
        eia_ok = bool(eia and eia.approved)
        permit = Permit(
            permit_id=permit_id,
            entity_id=entity_id,
            permit_type=permit_type,
            zone_id=zone_id,
            emission_cap=dec(emission_cap),
            active=eia_ok,
            issued_tick=issued_tick,
            eia_passed=eia_ok,
        )
        self.permits[permit_id] = permit
        return permit

    def inspect(
        self,
        tick: int,
        entity_id: str,
        law_id: str,
        zone_id: str,
        measured_value: Decimal,
    ) -> Optional[ViolationReport]:
        """Inspect an entity against a fictional environmental law."""
        law = self.laws.get(law_id)
        if law is None:
            raise KeyError(f"Unknown law_id: {law_id}")
        fine = law.compute_fine(measured_value)
        if fine <= ZERO:
            return None
        violation_id = f"vio_{tick}_{len(self.violations) + 1:04d}"
        report = ViolationReport(
            violation_id=violation_id,
            tick=tick,
            entity_id=entity_id,
            law_id=law_id,
            zone_id=zone_id,
            measured_value=dec(measured_value),
            limit_value=law.numeric_limit,
            fine_amount=fine,
            fine_paid=False,
            remediation_status="pending",
        )
        self.violations.append(report)
        return report

    def collect_fine(self, violation_id: str) -> Decimal:
        for v in self.violations:
            if v.violation_id == violation_id:
                if not v.fine_paid:
                    v.fine_paid = True
                    self.total_fines_collected = money(
                        self.total_fines_collected + v.fine_amount
                    )
                    return v.fine_amount
                return ZERO
        raise KeyError(f"Unknown violation_id: {violation_id}")

    def start_remediation(self, violation_id: str, note: str = "") -> ViolationReport:
        for v in self.violations:
            if v.violation_id == violation_id:
                v.remediation_status = "in_progress"
                v.remediation_note = note
                return v
        raise KeyError(f"Unknown violation_id: {violation_id}")

    def complete_remediation(self, violation_id: str, note: str = "") -> ViolationReport:
        for v in self.violations:
            if v.violation_id == violation_id:
                v.remediation_status = "completed"
                if note:
                    v.remediation_note = note
                return v
        raise KeyError(f"Unknown violation_id: {violation_id}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "laws": {k: v.to_dict() for k, v in self.laws.items()},
            "permits": {k: v.to_dict() for k, v in self.permits.items()},
            "assessments": [a.to_dict() for a in self.assessments],
            "violations": [v.to_dict() for v in self.violations],
            "total_fines_collected": d2s(self.total_fines_collected),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LawsEnforcementSystem":
        return cls(
            laws={k: EnvironmentalLaw.from_dict(v) for k, v in data.get("laws", {}).items()},
            permits={k: Permit.from_dict(v) for k, v in data.get("permits", {}).items()},
            assessments=[EIAAssessment.from_dict(a) for a in data.get("assessments", [])],
            violations=[ViolationReport.from_dict(v) for v in data.get("violations", [])],
            total_fines_collected=s2d(data.get("total_fines_collected", "0.00")),
        )


def build_default_laws() -> LawsEnforcementSystem:
    """Create one fictional law for each of the 7 enforcement domains."""
    sys = LawsEnforcementSystem()
    defaults = [
        EnvironmentalLaw(
            "law_water", LawDomain.WATER_PROTECTION,
            "Clean Watershed Act (Fictional)", "قانون حفاظت از آب‌های شیرین (داستانی)",
            dec("50.00"), "mg/L", money("5000.00"), money("250.00"),
        ),
        EnvironmentalLaw(
            "law_forestry", LawDomain.FORESTRY,
            "Sustainable Canopy Act (Fictional)", "قانون جنگل‌داری پایدار (داستانی)",
            dec("250.00"), "hectares/tick", money("8000.00"), money("120.00"),
        ),
        EnvironmentalLaw(
            "law_hunting", LawDomain.HUNTING_RULES,
            "Wildlife Quiet Season Rule (Fictional)", "آیین‌نامه فصل امن حیات وحش (داستانی)",
            dec("0.00"), "unauthorized_hunts", money("10000.00"), money("2500.00"),
        ),
        EnvironmentalLaw(
            "law_fishing", LawDomain.FISHING_RULES,
            "Coastal Fisheries Limit (Fictional)", "محدودیت صید ساحلی (داستانی)",
            dec("350.00"), "tons/tick", money("4000.00"), money("90.00"),
        ),
        EnvironmentalLaw(
            "law_waste", LawDomain.WASTE_LAWS,
            "Zero-Dumping Standard (Fictional)", "استاندارد پسماند صفر (داستانی)",
            dec("100.00"), "tons", money("3500.00"), money("150.00"),
        ),
        EnvironmentalLaw(
            "law_emissions", LawDomain.EMISSIONS_LIMITS,
            "Industrial Air Emissions Cap (Fictional)", "سقف آلاینده‌های هوای صنعتی (داستانی)",
            dec("60.00"), "emission_units", money("7500.00"), money("400.00"),
        ),
        EnvironmentalLaw(
            "law_resource", LawDomain.RESOURCE_MANAGEMENT,
            "Natural Reserve Stewardship Law (Fictional)", "قانون بهره‌برداری مسئولانه از منابع (داستانی)",
            dec("400.00"), "units/tick", money("6000.00"), money("180.00"),
        ),
    ]
    for law in defaults:
        law.revisions.append(
            LawRevision(1, 0, "Initial fictional statute enacted.", "تصویب اولیه قانون داستانی.", law.numeric_limit)
        )
        sys.register_law(law)
    return sys
