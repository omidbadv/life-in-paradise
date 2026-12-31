"""Section A: Construction Companies (9 types, capital, staff, fleet, history, ratings)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from .core import dec_to_str, money, pick_text, str_to_dec


class CompanyType(str, Enum):
    CONTRACTOR = "contractor"
    ARCHITECTURE_FIRM = "architecture_firm"
    ENGINEERING_FIRM = "engineering_firm"
    MEP_FACILITIES = "mep_facilities"
    DEMOLITION = "demolition"
    RENOVATION = "renovation"
    MATERIALS_MANUFACTURER = "materials_manufacturer"
    EQUIPMENT_SUPPLIER = "equipment_supplier"
    PROJECT_CONSULTANCY = "project_consultancy"


COMPANY_TYPE_LABELS: dict[CompanyType, tuple[str, str]] = {
    CompanyType.CONTRACTOR: ("Contractor", "پیمانکار"),
    CompanyType.ARCHITECTURE_FIRM: ("Architecture Firm", "دفتر معماری"),
    CompanyType.ENGINEERING_FIRM: ("Engineering Firm", "شرکت مهندسی"),
    CompanyType.MEP_FACILITIES: ("MEP / Facilities Company", "شرکت تأسیسات"),
    CompanyType.DEMOLITION: ("Demolition Company", "شرکت تخریب"),
    CompanyType.RENOVATION: ("Renovation Company", "شرکت بازسازی"),
    CompanyType.MATERIALS_MANUFACTURER: ("Materials Manufacturer", "تولیدکننده مصالح"),
    CompanyType.EQUIPMENT_SUPPLIER: ("Equipment Supplier", "تأمین‌کننده ماشین‌آلات"),
    CompanyType.PROJECT_CONSULTANCY: ("Project Consultancy", "مشاور پروژه"),
}


@dataclass
class CompanyRecord:
    """Work history entry for a construction company."""

    project_id: str
    title: str
    outcome: str
    on_time: bool
    quality_score: Decimal
    contract_value: Decimal

    def __post_init__(self) -> None:
        self.quality_score = money(self.quality_score)
        self.contract_value = money(self.contract_value)

    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "title": self.title,
            "outcome": self.outcome,
            "on_time": self.on_time,
            "quality_score": dec_to_str(self.quality_score),
            "contract_value": dec_to_str(self.contract_value),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CompanyRecord":
        return cls(
            project_id=data["project_id"],
            title=data["title"],
            outcome=data["outcome"],
            on_time=bool(data["on_time"]),
            quality_score=str_to_dec(data["quality_score"]),
            contract_value=str_to_dec(data["contract_value"]),
        )


@dataclass
class Company:
    """Construction-sector company entity with rating and capital tracking."""

    company_id: str
    name: str
    company_type: CompanyType
    hq_office: str
    manager_name: str
    initial_capital: Decimal
    current_capital: Decimal | None = None
    staff_ids: list[str] = field(default_factory=list)
    equipment_ids: list[str] = field(default_factory=list)
    specialization: str = ""
    rating: Decimal = Decimal("3.50")
    credibility_score: Decimal = Decimal("70.00")
    work_history: list[CompanyRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.company_type, str):
            self.company_type = CompanyType(self.company_type)
        self.initial_capital = money(self.initial_capital)
        if self.current_capital is None:
            self.current_capital = self.initial_capital
        else:
            self.current_capital = money(self.current_capital)
        self.rating = money(self.rating)
        self.credibility_score = money(self.credibility_score)

    def label(self, lang: str = "en") -> str:
        en, fa = COMPANY_TYPE_LABELS[self.company_type]
        return pick_text(lang, en, fa)

    def adjust_capital(self, delta: Decimal) -> Decimal:
        self.current_capital = money(self.current_capital + money(delta))
        return self.current_capital

    def record_project_completion(
        self,
        project_id: str,
        title: str,
        on_time: bool,
        quality_score: Decimal,
        contract_value: Decimal,
        had_dispute: bool = False,
    ) -> Decimal:
        """Append work history and recalculate rating (0.00-5.00) & credibility (0-100)."""
        q = money(max(Decimal("0.00"), min(Decimal("5.00"), money(quality_score))))
        outcome = "completed_on_time" if on_time else "completed_delayed"
        self.work_history.append(
            CompanyRecord(
                project_id=project_id,
                title=title,
                outcome=outcome,
                on_time=on_time,
                quality_score=q,
                contract_value=money(contract_value),
            )
        )
        # Weighted update toward new quality with schedule & dispute adjustments
        new_rating = (self.rating * Decimal("0.70")) + (q * Decimal("0.30"))
        if on_time:
            new_rating += Decimal("0.15")
        else:
            new_rating -= Decimal("0.20")
        if had_dispute:
            new_rating -= Decimal("0.25")
        new_rating = max(Decimal("0.00"), min(Decimal("5.00"), new_rating))
        self.rating = money(new_rating)

        cred = self.rating * Decimal("20.00")
        if len(self.work_history) >= 3:
            cred += Decimal("3.00")
        self.credibility_score = money(max(Decimal("0.00"), min(Decimal("100.00"), cred)))
        return self.rating

    def to_dict(self) -> dict:
        return {
            "company_id": self.company_id,
            "name": self.name,
            "company_type": self.company_type.value,
            "hq_office": self.hq_office,
            "manager_name": self.manager_name,
            "initial_capital": dec_to_str(self.initial_capital),
            "current_capital": dec_to_str(self.current_capital),
            "staff_ids": list(self.staff_ids),
            "equipment_ids": list(self.equipment_ids),
            "specialization": self.specialization,
            "rating": dec_to_str(self.rating),
            "credibility_score": dec_to_str(self.credibility_score),
            "work_history": [r.to_dict() for r in self.work_history],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Company":
        return cls(
            company_id=data["company_id"],
            name=data["name"],
            company_type=CompanyType(data["company_type"]),
            hq_office=data["hq_office"],
            manager_name=data["manager_name"],
            initial_capital=str_to_dec(data["initial_capital"]),
            current_capital=str_to_dec(data.get("current_capital", data["initial_capital"])),
            staff_ids=list(data.get("staff_ids", [])),
            equipment_ids=list(data.get("equipment_ids", [])),
            specialization=data.get("specialization", ""),
            rating=str_to_dec(data.get("rating", "3.50")),
            credibility_score=str_to_dec(data.get("credibility_score", "70.00")),
            work_history=[CompanyRecord.from_dict(r) for r in data.get("work_history", [])],
        )


def build_default_companies() -> dict[str, Company]:
    """Create a starter registry covering all 9 construction company types."""
    entries = [
        Company("COMP-01", "Paradise Build Contractors", CompanyType.CONTRACTOR, "Central Ave 12", "Reza Karimi", Decimal("5000000.00"), specialization="High-rise & mixed-use", rating=Decimal("4.10"), credibility_score=Decimal("82.00")),
        Company("COMP-02", "Mehr Architecture Studio", CompanyType.ARCHITECTURE_FIRM, "Art District 5", "Sara Ahmadi", Decimal("1200000.00"), specialization="Contemporary urban design", rating=Decimal("4.40"), credibility_score=Decimal("88.00")),
        Company("COMP-03", "Sazan Structural Engineering", CompanyType.ENGINEERING_FIRM, "Tech Park 8", "Ali Moradi", Decimal("1800000.00"), specialization="Seismic frames & geotech", rating=Decimal("4.30"), credibility_score=Decimal("86.00")),
        Company("COMP-04", "Aria MEP & Facilities", CompanyType.MEP_FACILITIES, "Industrial Zone 4", "Nima Rahimi", Decimal("1500000.00"), specialization="HVAC, electrical & plumbing", rating=Decimal("4.00"), credibility_score=Decimal("80.00")),
        Company("COMP-05", "ClearSite Demolition", CompanyType.DEMOLITION, "North Ring 21", "Behzad Shirazi", Decimal("900000.00"), specialization="Safe controlled demolition", rating=Decimal("3.80"), credibility_score=Decimal("76.00")),
        Company("COMP-06", "Noavaran Renovation", CompanyType.RENOVATION, "Old Town 17", "Laleh Tehrani", Decimal("850000.00"), specialization="Retrofitting & interior rehab", rating=Decimal("4.05"), credibility_score=Decimal("81.00")),
        Company("COMP-07", "Zagros Materials Mfg", CompanyType.MATERIALS_MANUFACTURER, "South Industrial 1", "Kamran Jafari", Decimal("4500000.00"), specialization="Cement, concrete & steel", rating=Decimal("4.20"), credibility_score=Decimal("84.00")),
        Company("COMP-08", "Pars Heavy Equipment", CompanyType.EQUIPMENT_SUPPLIER, "Logistics Hub 9", "Hamid Rezaei", Decimal("3200000.00"), specialization="Cranes, excavators & mixers", rating=Decimal("4.15"), credibility_score=Decimal("83.00")),
        Company("COMP-09", "Rahbord Project Consultancy", CompanyType.PROJECT_CONSULTANCY, "Civic Tower 14", "Mina Hosseini", Decimal("1100000.00"), specialization="Cost control & QA supervision", rating=Decimal("4.35"), credibility_score=Decimal("87.00")),
    ]
    return {c.company_id: c for c in entries}
