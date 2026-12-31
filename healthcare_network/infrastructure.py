"""Section A: National Health Infrastructure, regional networks, and access index."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import InsufficientBudgetError, SCHEMA_VERSION, clamp, money, money_to_str
from .facilities import HealthcareFacility


@dataclass
class QualityStandard:
    standard_id: str
    title: str
    min_score: float = 70.0
    max_wait_minutes: int = 45
    min_staff_per_bed: float = 0.25

    def to_dict(self) -> Dict[str, Any]:
        return {
            "standard_id": self.standard_id,
            "title": self.title,
            "min_score": self.min_score,
            "max_wait_minutes": self.max_wait_minutes,
            "min_staff_per_bed": self.min_staff_per_bed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "QualityStandard":
        return cls(
            standard_id=data["standard_id"],
            title=data["title"],
            min_score=float(data.get("min_score", 70.0)),
            max_wait_minutes=int(data.get("max_wait_minutes", 45)),
            min_staff_per_bed=float(data.get("min_staff_per_bed", 0.25)),
        )


@dataclass
class InspectionReport:
    report_id: str
    facility_id: str
    inspector_id: str
    score: float
    passed: bool
    findings: List[str] = field(default_factory=list)
    turn: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "facility_id": self.facility_id,
            "inspector_id": self.inspector_id,
            "score": self.score,
            "passed": self.passed,
            "findings": list(self.findings),
            "turn": self.turn,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InspectionReport":
        return cls(
            report_id=data["report_id"],
            facility_id=data["facility_id"],
            inspector_id=data["inspector_id"],
            score=float(data["score"]),
            passed=bool(data["passed"]),
            findings=list(data.get("findings", [])),
            turn=int(data.get("turn", 0)),
        )


@dataclass
class CityPopulationRecord:
    city: str
    province: str
    population: int
    urban_org_name: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city": self.city,
            "province": self.province,
            "population": self.population,
            "urban_org_name": self.urban_org_name,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CityPopulationRecord":
        return cls(
            city=data["city"],
            province=data["province"],
            population=int(data["population"]),
            urban_org_name=data["urban_org_name"],
        )


class ProvincialHealthcareNetwork:
    """Groups urban health organizations and facilities under a province."""

    def __init__(self, province_name: str, allocated_budget: Decimal = Decimal("0.00")) -> None:
        self.province_name = province_name
        self.allocated_budget = money(allocated_budget)
        self.city_records: Dict[str, CityPopulationRecord] = {}
        self.facility_ids: List[str] = []

    def register_city(self, city: str, population: int, urban_org_name: str) -> CityPopulationRecord:
        record = CityPopulationRecord(
            city=city,
            province=self.province_name,
            population=population,
            urban_org_name=urban_org_name,
        )
        self.city_records[city] = record
        return record

    def link_facility(self, facility_id: str) -> None:
        if facility_id not in self.facility_ids:
            self.facility_ids.append(facility_id)

    def total_population(self) -> int:
        return sum(c.population for c in self.city_records.values())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_name": self.province_name,
            "allocated_budget": money_to_str(self.allocated_budget),
            "city_records": {k: v.to_dict() for k, v in self.city_records.items()},
            "facility_ids": list(self.facility_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProvincialHealthcareNetwork":
        net = cls(
            province_name=data["province_name"],
            allocated_budget=money(data.get("allocated_budget", "0.00")),
        )
        net.city_records = {
            k: CityPopulationRecord.from_dict(v) for k, v in data.get("city_records", {}).items()
        }
        net.facility_ids = list(data.get("facility_ids", []))
        return net


class MinistryOfHealth:
    """Top-level national health infrastructure, budgets, inspections, and metrics."""

    def __init__(self, national_budget: Decimal = Decimal("5000000.00")) -> None:
        self.national_budget: Decimal = money(national_budget)
        self.provinces: Dict[str, ProvincialHealthcareNetwork] = {}
        self.facilities: Dict[str, HealthcareFacility] = {}
        self.standards: Dict[str, QualityStandard] = {}
        self.inspections: List[InspectionReport] = []
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:04d}"

    def add_province(self, province_name: str, budget_grant: Decimal = Decimal("0.00")) -> ProvincialHealthcareNetwork:
        grant = money(budget_grant)
        if grant > self.national_budget:
            raise InsufficientBudgetError("National budget insufficient for provincial grant.")
        self.national_budget = money(self.national_budget - grant)
        net = ProvincialHealthcareNetwork(province_name, allocated_budget=grant)
        self.provinces[province_name] = net
        return net

    def register_facility(self, facility: HealthcareFacility, province_name: str) -> None:
        self.facilities[facility.facility_id] = facility
        if province_name not in self.provinces:
            self.provinces[province_name] = ProvincialHealthcareNetwork(province_name)
        self.provinces[province_name].link_facility(facility.facility_id)

    def allocate_budget_to_facility(self, facility_id: str, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Allocation amount must be non-negative.")
        if self.national_budget < amt:
            raise InsufficientBudgetError(
                f"National budget {self.national_budget} cannot cover allocation {amt}."
            )
        self.national_budget = money(self.national_budget - amt)
        facility = self.facilities[facility_id]
        return facility.add_funds(amt)

    def add_quality_standard(self, standard: QualityStandard) -> None:
        self.standards[standard.standard_id] = standard

    def inspect_facility(
        self,
        facility_id: str,
        inspector_id: str,
        staff_count: int,
        avg_wait_minutes: int,
        turn: int = 0,
    ) -> InspectionReport:
        facility = self.facilities[facility_id]
        findings: List[str] = []
        score = 100.0
        min_required_score = 70.0
        max_wait = 45
        min_staff_per_bed = 0.25

        if self.standards:
            min_required_score = max(s.min_score for s in self.standards.values())
            max_wait = min(s.max_wait_minutes for s in self.standards.values())
            min_staff_per_bed = max(s.min_staff_per_bed for s in self.standards.values())

        staff_ratio = (staff_count / facility.capacity) if facility.capacity > 0 else 1.0
        if staff_ratio < min_staff_per_bed:
            score -= 20.0
            findings.append("staff_to_capacity_below_standard")
        if avg_wait_minutes > max_wait:
            score -= min(25.0, (avg_wait_minutes - max_wait) * 0.5)
            findings.append("average_wait_above_standard")
        if not facility.is_active:
            score -= 50.0
            findings.append("facility_inactive")

        score = round(clamp(score), 2)
        passed = score >= min_required_score
        facility.quality_score = score
        report = InspectionReport(
            report_id=self._next_id("INSP"),
            facility_id=facility_id,
            inspector_id=inspector_id,
            score=score,
            passed=passed,
            findings=findings,
            turn=turn,
        )
        self.inspections.append(report)
        return report

    def regional_capacity(self, province_name: Optional[str] = None) -> int:
        if province_name:
            prov = self.provinces[province_name]
            return sum(self.facilities[fid].capacity for fid in prov.facility_ids if fid in self.facilities)
        return sum(f.capacity for f in self.facilities.values() if f.is_active)

    def healthcare_access_index(self, city: Optional[str] = None) -> float:
        """Compute normalized Healthcare Access Index (0..100).

        Uses an administrative planning benchmark of 4.0 capacity units per 1,000 residents.
        """
        total_pop = 0
        total_cap = 0
        for prov in self.provinces.values():
            for c_name, record in prov.city_records.items():
                if city is None or c_name == city:
                    total_pop += record.population
        for fac in self.facilities.values():
            if not fac.is_active:
                continue
            if city is None or fac.city == city:
                total_cap += fac.capacity
        if total_pop <= 0:
            return 0.0
        target_capacity = (total_pop / 1000.0) * 4.0
        if target_capacity <= 0:
            return 0.0
        ratio = (total_cap / target_capacity) * 100.0
        return round(clamp(ratio), 2)

    def public_health_statistical_report(self) -> Dict[str, Any]:
        total_facilities = len(self.facilities)
        active_facilities = sum(1 for f in self.facilities.values() if f.is_active)
        avg_quality = (
            round(sum(f.quality_score for f in self.facilities.values()) / total_facilities, 2)
            if total_facilities
            else 0.0
        )
        by_type: Dict[str, int] = {}
        for fac in self.facilities.values():
            key = fac.facility_type.value
            by_type[key] = by_type.get(key, 0) + 1
        return {
            "schema_version": SCHEMA_VERSION,
            "national_budget": money_to_str(self.national_budget),
            "total_provinces": len(self.provinces),
            "total_facilities": total_facilities,
            "active_facilities": active_facilities,
            "total_capacity": self.regional_capacity(),
            "total_population": sum(p.total_population() for p in self.provinces.values()),
            "healthcare_access_index": self.healthcare_access_index(),
            "average_quality_score": avg_quality,
            "facilities_by_type": by_type,
            "inspection_count": len(self.inspections),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "national_budget": money_to_str(self.national_budget),
            "provinces": {k: v.to_dict() for k, v in self.provinces.items()},
            "facilities": {k: v.to_dict() for k, v in self.facilities.items()},
            "standards": {k: v.to_dict() for k, v in self.standards.items()},
            "inspections": [r.to_dict() for r in self.inspections],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MinistryOfHealth":
        moh = cls(national_budget=money(data.get("national_budget", "0.00")))
        moh._seq = int(data.get("seq", 0))
        moh.provinces = {
            k: ProvincialHealthcareNetwork.from_dict(v) for k, v in data.get("provinces", {}).items()
        }
        moh.facilities = {
            k: HealthcareFacility.from_dict(v) for k, v in data.get("facilities", {}).items()
        }
        moh.standards = {
            k: QualityStandard.from_dict(v) for k, v in data.get("standards", {}).items()
        }
        moh.inspections = [InspectionReport.from_dict(r) for r in data.get("inspections", [])]
        return moh
