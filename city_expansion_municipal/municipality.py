"""Section D: Municipal Management (Org/Depts, Capital Budget, Tenders, Contracts, صورت‌وضعیت, Handover, Archive)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .public_works import ProjectStatus, PublicWorksProject
from .types import (
    D,
    LocalizedText,
    decimal_to_str,
    money,
    parse_iso_date,
    quantize_pct,
)


class DepartmentType(str, Enum):
    URBAN_DEVELOPMENT_ORG = "urban_development_org"
    URBAN_PLANNING_DEPT = "urban_planning_dept"
    CITY_REAL_ESTATE_DEPT = "city_real_estate_dept"
    STREET_MAINTENANCE_DEPT = "street_maintenance_dept"
    NEIGHBORHOOD_SERVICES_DEPT = "neighborhood_services_dept"


@dataclass
class MunicipalDepartment:
    dept_type: DepartmentType
    name: LocalizedText
    annual_budget: Decimal
    headcount: int

    def __post_init__(self) -> None:
        self.annual_budget = money(self.annual_budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dept_type": self.dept_type.value,
            "name": self.name.to_dict(),
            "annual_budget": decimal_to_str(self.annual_budget),
            "headcount": self.headcount,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MunicipalDepartment":
        return cls(
            dept_type=DepartmentType(data["dept_type"]),
            name=LocalizedText.from_dict(data["name"]),
            annual_budget=money(data["annual_budget"]),
            headcount=int(data["headcount"]),
        )


@dataclass
class TenderBid:
    contractor_id: str
    contractor_name: str
    bid_amount: Decimal
    estimated_days: int
    quality_score: Decimal = Decimal("80.00")

    def __post_init__(self) -> None:
        self.bid_amount = money(self.bid_amount)
        self.quality_score = quantize_pct(self.quality_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contractor_id": self.contractor_id,
            "contractor_name": self.contractor_name,
            "bid_amount": decimal_to_str(self.bid_amount),
            "estimated_days": self.estimated_days,
            "quality_score": decimal_to_str(self.quality_score),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TenderBid":
        return cls(
            contractor_id=str(data["contractor_id"]),
            contractor_name=str(data["contractor_name"]),
            bid_amount=money(data["bid_amount"]),
            estimated_days=int(data["estimated_days"]),
            quality_score=quantize_pct(data.get("quality_score", "80.00")),
        )


@dataclass
class Tender:
    tender_id: str
    project_id: str
    title: LocalizedText
    budget_ceiling: Decimal
    opened_date: date
    bids: List[TenderBid] = field(default_factory=list)
    winning_contractor_id: Optional[str] = None
    awarded: bool = False

    def __post_init__(self) -> None:
        self.budget_ceiling = money(self.budget_ceiling)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tender_id": self.tender_id,
            "project_id": self.project_id,
            "title": self.title.to_dict(),
            "budget_ceiling": decimal_to_str(self.budget_ceiling),
            "opened_date": self.opened_date.isoformat(),
            "bids": [b.to_dict() for b in self.bids],
            "winning_contractor_id": self.winning_contractor_id,
            "awarded": self.awarded,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Tender":
        return cls(
            tender_id=str(data["tender_id"]),
            project_id=str(data["project_id"]),
            title=LocalizedText.from_dict(data["title"]),
            budget_ceiling=money(data["budget_ceiling"]),
            opened_date=parse_iso_date(data["opened_date"]),
            bids=[TenderBid.from_dict(b) for b in data.get("bids", [])],
            winning_contractor_id=data.get("winning_contractor_id"),
            awarded=bool(data.get("awarded", False)),
        )


@dataclass
class ContractorContract:
    contract_id: str
    project_id: str
    tender_id: str
    contractor_id: str
    contract_amount: Decimal
    signed_date: date
    duration_days: int
    paid_to_date: Decimal = Decimal("0.00")
    active: bool = True

    def __post_init__(self) -> None:
        self.contract_amount = money(self.contract_amount)
        self.paid_to_date = money(self.paid_to_date)

    @property
    def remaining_balance(self) -> Decimal:
        return money(self.contract_amount - self.paid_to_date)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "project_id": self.project_id,
            "tender_id": self.tender_id,
            "contractor_id": self.contractor_id,
            "contract_amount": decimal_to_str(self.contract_amount),
            "signed_date": self.signed_date.isoformat(),
            "duration_days": self.duration_days,
            "paid_to_date": decimal_to_str(self.paid_to_date),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContractorContract":
        return cls(
            contract_id=str(data["contract_id"]),
            project_id=str(data["project_id"]),
            tender_id=str(data["tender_id"]),
            contractor_id=str(data["contractor_id"]),
            contract_amount=money(data["contract_amount"]),
            signed_date=parse_iso_date(data["signed_date"]),
            duration_days=int(data["duration_days"]),
            paid_to_date=money(data.get("paid_to_date", "0.00")),
            active=bool(data.get("active", True)),
        )


@dataclass
class ProgressPaymentCertificate:
    """Progress-payment certificate (صورت‌وضعیت) issued for verified work progress."""

    certificate_id: str
    contract_id: str
    project_id: str
    sequence_no: int
    reported_progress_pct: Decimal
    gross_amount: Decimal
    retention_pct: Decimal
    net_payable: Decimal
    submitted_date: date
    approved: bool = False
    approved_date: Optional[date] = None

    def __post_init__(self) -> None:
        self.reported_progress_pct = quantize_pct(self.reported_progress_pct)
        self.gross_amount = money(self.gross_amount)
        self.retention_pct = quantize_pct(self.retention_pct)
        self.net_payable = money(self.net_payable)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "certificate_id": self.certificate_id,
            "contract_id": self.contract_id,
            "project_id": self.project_id,
            "sequence_no": self.sequence_no,
            "reported_progress_pct": decimal_to_str(self.reported_progress_pct),
            "gross_amount": decimal_to_str(self.gross_amount),
            "retention_pct": decimal_to_str(self.retention_pct),
            "net_payable": decimal_to_str(self.net_payable),
            "submitted_date": self.submitted_date.isoformat(),
            "approved": self.approved,
            "approved_date": self.approved_date.isoformat() if self.approved_date else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProgressPaymentCertificate":
        return cls(
            certificate_id=str(data["certificate_id"]),
            contract_id=str(data["contract_id"]),
            project_id=str(data["project_id"]),
            sequence_no=int(data["sequence_no"]),
            reported_progress_pct=quantize_pct(data["reported_progress_pct"]),
            gross_amount=money(data["gross_amount"]),
            retention_pct=quantize_pct(data["retention_pct"]),
            net_payable=money(data["net_payable"]),
            submitted_date=parse_iso_date(data["submitted_date"]),
            approved=bool(data.get("approved", False)),
            approved_date=parse_iso_date(data["approved_date"]) if data.get("approved_date") else None,
        )


@dataclass
class SupervisionInspection:
    inspection_id: str
    project_id: str
    inspection_date: date
    inspector: str
    observed_progress_pct: Decimal
    passed: bool
    notes: LocalizedText

    def __post_init__(self) -> None:
        self.observed_progress_pct = quantize_pct(self.observed_progress_pct)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "inspection_id": self.inspection_id,
            "project_id": self.project_id,
            "inspection_date": self.inspection_date.isoformat(),
            "inspector": self.inspector,
            "observed_progress_pct": decimal_to_str(self.observed_progress_pct),
            "passed": self.passed,
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SupervisionInspection":
        return cls(
            inspection_id=str(data["inspection_id"]),
            project_id=str(data["project_id"]),
            inspection_date=parse_iso_date(data["inspection_date"]),
            inspector=str(data["inspector"]),
            observed_progress_pct=quantize_pct(data["observed_progress_pct"]),
            passed=bool(data["passed"]),
            notes=LocalizedText.from_dict(data["notes"]),
        )


@dataclass
class FinancialReport:
    capital_budget_initial: Decimal
    capital_budget_remaining: Decimal
    total_committed: Decimal
    total_disbursed: Decimal
    active_contracts_count: int
    approved_certificates_count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "capital_budget_initial": decimal_to_str(self.capital_budget_initial),
            "capital_budget_remaining": decimal_to_str(self.capital_budget_remaining),
            "total_committed": decimal_to_str(self.total_committed),
            "total_disbursed": decimal_to_str(self.total_disbursed),
            "active_contracts_count": self.active_contracts_count,
            "approved_certificates_count": self.approved_certificates_count,
        }


@dataclass
class PerformanceReport:
    total_projects: int
    in_progress_projects: int
    completed_projects: int
    archived_projects: int
    average_progress_pct: Decimal
    inspections_passed: int
    inspections_failed: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_projects": self.total_projects,
            "in_progress_projects": self.in_progress_projects,
            "completed_projects": self.completed_projects,
            "archived_projects": self.archived_projects,
            "average_progress_pct": decimal_to_str(self.average_progress_pct),
            "inspections_passed": self.inspections_passed,
            "inspections_failed": self.inspections_failed,
        }


class Municipality:
    """Central municipal management entity handling depts, tenders, contracts, صورت‌وضعیت & archive."""

    def __init__(self, city_name: LocalizedText, capital_budget: Decimal) -> None:
        self.city_name = city_name
        self.capital_budget_initial = money(capital_budget)
        self.capital_budget = money(capital_budget)
        self.departments: Dict[str, MunicipalDepartment] = self._default_departments()
        self.projects: Dict[str, PublicWorksProject] = {}
        self.tenders: Dict[str, Tender] = {}
        self.contracts: Dict[str, ContractorContract] = {}
        self.certificates: Dict[str, ProgressPaymentCertificate] = {}
        self.inspections: List[SupervisionInspection] = []
        self.archive: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _default_departments() -> Dict[str, MunicipalDepartment]:
        items = [
            (DepartmentType.URBAN_DEVELOPMENT_ORG, LocalizedText("Urban Development Organization", "سازمان توسعه شهری"), Decimal("1000000.00"), 45),
            (DepartmentType.URBAN_PLANNING_DEPT, LocalizedText("Urban Planning Department", "اداره برنامه‌ریزی شهری"), Decimal("600000.00"), 28),
            (DepartmentType.CITY_REAL_ESTATE_DEPT, LocalizedText("City Real Estate Department", "اداره املاک و مستغلات شهری"), Decimal("450000.00"), 20),
            (DepartmentType.STREET_MAINTENANCE_DEPT, LocalizedText("Street Maintenance Department", "اداره نگهداری معابر"), Decimal("500000.00"), 55),
            (DepartmentType.NEIGHBORHOOD_SERVICES_DEPT, LocalizedText("Neighborhood Services Department", "اداره خدمات محله"), Decimal("400000.00"), 38),
        ]
        return {
            dt.value: MunicipalDepartment(dt, name, budget, head)
            for dt, name, budget, head in items
        }

    def register_project(self, project: PublicWorksProject) -> PublicWorksProject:
        self.projects[project.project_id] = project
        return project

    def prioritize_projects(self) -> List[PublicWorksProject]:
        """Prioritize projects by explicit priority ascending, then budget descending."""
        return sorted(
            self.projects.values(),
            key=lambda p: (p.priority, -p.budget, p.project_id),
        )

    def open_tender(self, tender_id: str, project_id: str, opened_date: date) -> Tender:
        project = self.projects[project_id]
        project.status = ProjectStatus.TENDERING
        tender = Tender(
            tender_id=tender_id,
            project_id=project_id,
            title=LocalizedText(
                en=f"Tender: {project.name.en}",
                fa=f"مناقصه: {project.name.fa}",
            ),
            budget_ceiling=project.budget,
            opened_date=opened_date,
        )
        self.tenders[tender_id] = tender
        return tender

    def submit_bid(self, tender_id: str, bid: TenderBid) -> None:
        tender = self.tenders[tender_id]
        if tender.awarded:
            raise ValueError(f"Tender {tender_id} is already awarded")
        tender.bids.append(bid)

    def award_tender_and_sign_contract(
        self,
        tender_id: str,
        contract_id: str,
        signed_date: date,
    ) -> ContractorContract:
        """Select best qualifying bid (within ceiling, value/quality ratio) and sign contract."""
        tender = self.tenders[tender_id]
        if tender.awarded:
            raise ValueError(f"Tender {tender_id} already awarded")
        valid_bids = [b for b in tender.bids if b.bid_amount <= tender.budget_ceiling]
        if not valid_bids:
            raise ValueError(f"No bids within budget ceiling {tender.budget_ceiling} for tender {tender_id}")
        # Weighted score: lower bid amount & higher quality_score
        winner = min(
            valid_bids,
            key=lambda b: b.bid_amount / max(D("1.00"), b.quality_score / D("100.00")),
        )
        tender.winning_contractor_id = winner.contractor_id
        tender.awarded = True

        project = self.projects[tender.project_id]
        project.contractor_id = winner.contractor_id
        project.status = ProjectStatus.CONTRACTED

        contract = ContractorContract(
            contract_id=contract_id,
            project_id=project.project_id,
            tender_id=tender_id,
            contractor_id=winner.contractor_id,
            contract_amount=winner.bid_amount,
            signed_date=signed_date,
            duration_days=winner.estimated_days,
        )
        self.contracts[contract_id] = contract
        return contract

    def record_supervision(
        self,
        inspection_id: str,
        project_id: str,
        inspection_date: date,
        inspector: str,
        observed_progress_pct: Decimal,
        passed: bool,
        notes: LocalizedText,
    ) -> SupervisionInspection:
        insp = SupervisionInspection(
            inspection_id=inspection_id,
            project_id=project_id,
            inspection_date=inspection_date,
            inspector=inspector,
            observed_progress_pct=observed_progress_pct,
            passed=passed,
            notes=notes,
        )
        self.inspections.append(insp)
        return insp

    def submit_progress_payment_certificate(
        self,
        certificate_id: str,
        contract_id: str,
        reported_progress_pct: Decimal,
        submitted_date: date,
        retention_pct: Decimal = Decimal("5.00"),
    ) -> ProgressPaymentCertificate:
        """Create a progress-payment certificate (صورت‌وضعیت) for incremental work."""
        contract = self.contracts[contract_id]
        seq = sum(1 for c in self.certificates.values() if c.contract_id == contract_id) + 1
        gross = money(contract.contract_amount * (quantize_pct(reported_progress_pct) / D("100")))
        net = money(gross * (D("1") - quantize_pct(retention_pct) / D("100")))
        cert = ProgressPaymentCertificate(
            certificate_id=certificate_id,
            contract_id=contract_id,
            project_id=contract.project_id,
            sequence_no=seq,
            reported_progress_pct=reported_progress_pct,
            gross_amount=gross,
            retention_pct=retention_pct,
            net_payable=net,
            submitted_date=submitted_date,
        )
        self.certificates[certificate_id] = cert
        return cert

    def approve_progress_payment_certificate(
        self,
        certificate_id: str,
        approved_date: date,
    ) -> ProgressPaymentCertificate:
        """Approve صورت‌وضعیت and disburse Decimal net payable from capital budget."""
        cert = self.certificates[certificate_id]
        if cert.approved:
            raise ValueError(f"Certificate {certificate_id} already approved")
        if self.capital_budget < cert.net_payable:
            raise ValueError(
                f"Insufficient capital budget: need {cert.net_payable}, have {self.capital_budget}"
            )
        contract = self.contracts[cert.contract_id]
        project = self.projects[cert.project_id]

        self.capital_budget = money(self.capital_budget - cert.net_payable)
        contract.paid_to_date = money(contract.paid_to_date + cert.net_payable)
        project.spent_budget = money(project.spent_budget + cert.net_payable)
        cert.approved = True
        cert.approved_date = approved_date
        return cert

    def handover_and_archive_project(
        self,
        project_id: str,
        handover_date: date,
    ) -> Dict[str, Any]:
        """Hand over a completed project and store its record in the completed projects archive."""
        project = self.projects[project_id]
        if project.progress_pct < Decimal("100.00"):
            raise ValueError(f"Project {project_id} is only {project.progress_pct}% complete")
        project.status = ProjectStatus.HANDED_OVER
        for contract in self.contracts.values():
            if contract.project_id == project_id:
                contract.active = False
        record = {
            "project_id": project_id,
            "work_type": project.work_type.value,
            "name": project.name.to_dict(),
            "neighborhood_id": project.neighborhood_id,
            "budget": decimal_to_str(project.budget),
            "spent_budget": decimal_to_str(project.spent_budget),
            "contractor_id": project.contractor_id,
            "handover_date": handover_date.isoformat(),
        }
        project.status = ProjectStatus.ARCHIVED
        self.archive[project_id] = record
        return record

    def financial_report(self) -> FinancialReport:
        committed = money(sum((c.contract_amount for c in self.contracts.values()), Decimal("0.00")))
        disbursed = money(sum((c.paid_to_date for c in self.contracts.values()), Decimal("0.00")))
        return FinancialReport(
            capital_budget_initial=self.capital_budget_initial,
            capital_budget_remaining=self.capital_budget,
            total_committed=committed,
            total_disbursed=disbursed,
            active_contracts_count=sum(1 for c in self.contracts.values() if c.active),
            approved_certificates_count=sum(1 for c in self.certificates.values() if c.approved),
        )

    def performance_report(self) -> PerformanceReport:
        total = len(self.projects)
        avg_prog = (
            quantize_pct(sum((p.progress_pct for p in self.projects.values()), Decimal("0.00")) / D(total))
            if total > 0
            else Decimal("0.00")
        )
        return PerformanceReport(
            total_projects=total,
            in_progress_projects=sum(1 for p in self.projects.values() if p.status == ProjectStatus.IN_PROGRESS),
            completed_projects=sum(
                1 for p in self.projects.values()
                if p.status in (ProjectStatus.COMPLETED, ProjectStatus.HANDED_OVER, ProjectStatus.ARCHIVED)
            ),
            archived_projects=len(self.archive),
            average_progress_pct=avg_prog,
            inspections_passed=sum(1 for i in self.inspections if i.passed),
            inspections_failed=sum(1 for i in self.inspections if not i.passed),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "city_name": self.city_name.to_dict(),
            "capital_budget_initial": decimal_to_str(self.capital_budget_initial),
            "capital_budget": decimal_to_str(self.capital_budget),
            "departments": {k: v.to_dict() for k, v in self.departments.items()},
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
            "tenders": {k: v.to_dict() for k, v in self.tenders.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "certificates": {k: v.to_dict() for k, v in self.certificates.items()},
            "inspections": [i.to_dict() for i in self.inspections],
            "archive": dict(self.archive),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Municipality":
        m = cls(
            city_name=LocalizedText.from_dict(data["city_name"]),
            capital_budget=money(data["capital_budget_initial"]),
        )
        m.capital_budget = money(data["capital_budget"])
        m.departments = {k: MunicipalDepartment.from_dict(v) for k, v in data.get("departments", {}).items()}
        m.projects = {k: PublicWorksProject.from_dict(v) for k, v in data.get("projects", {}).items()}
        m.tenders = {k: Tender.from_dict(v) for k, v in data.get("tenders", {}).items()}
        m.contracts = {k: ContractorContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        m.certificates = {k: ProgressPaymentCertificate.from_dict(v) for k, v in data.get("certificates", {}).items()}
        m.inspections = [SupervisionInspection.from_dict(i) for i in data.get("inspections", [])]
        m.archive = dict(data.get("archive", {}))
        return m
