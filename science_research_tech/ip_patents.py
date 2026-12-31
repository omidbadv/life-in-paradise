"""Section I: Intellectual Property & Innovation (Strictly Fictional In-World).

Covers fictional patents, trademarks, software copyrights, scientific works
registration, licensing agreements, technology transfer contracts, Decimal
royalty revenue, innovation competitions, industry impact of inventions,
and achievement archive.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, money_from, money_str

IP_TYPES = ("patent", "trademark", "software_copyright", "scientific_work")


@dataclass
class IPRecord:
    ip_id: str
    title: str
    ip_type: str
    owner_id: str  # researcher or center id
    field_id: str
    tech_domain_id: Optional[str] = None
    source_project_id: Optional[str] = None
    status: str = "registered"  # registered, licensed, archived
    industry_impact_score: Decimal = field(default_factory=lambda: D("0.00"))
    total_royalty_revenue: Decimal = field(default_factory=lambda: D("0.00"))
    is_fictional: bool = True

    def __post_init__(self) -> None:
        if self.ip_type not in IP_TYPES:
            raise ValueError(f"Invalid ip_type {self.ip_type!r}; expected one of {IP_TYPES}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ip_id": self.ip_id,
            "title": self.title,
            "ip_type": self.ip_type,
            "owner_id": self.owner_id,
            "field_id": self.field_id,
            "tech_domain_id": self.tech_domain_id,
            "source_project_id": self.source_project_id,
            "status": self.status,
            "industry_impact_score": money_str(self.industry_impact_score),
            "total_royalty_revenue": money_str(self.total_royalty_revenue),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IPRecord":
        return cls(
            ip_id=str(data["ip_id"]),
            title=str(data["title"]),
            ip_type=str(data["ip_type"]),
            owner_id=str(data["owner_id"]),
            field_id=str(data["field_id"]),
            tech_domain_id=data.get("tech_domain_id"),
            source_project_id=data.get("source_project_id"),
            status=str(data.get("status", "registered")),
            industry_impact_score=money_from(data.get("industry_impact_score", "0.00")),
            total_royalty_revenue=money_from(data.get("total_royalty_revenue", "0.00")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class LicenseAgreement:
    """Licensing or technology transfer contract linking IP to a tech company."""

    license_id: str
    ip_id: str
    licensor_id: str
    licensee_company_id: str
    agreement_type: str = "tech_transfer"  # licensing, tech_transfer
    upfront_fee: Decimal = field(default_factory=lambda: D("0.00"))
    royalty_rate: Decimal = field(default_factory=lambda: D("0.05"))  # 5%
    royalties_collected: Decimal = field(default_factory=lambda: D("0.00"))
    status: str = "active"
    is_fictional: bool = True

    def record_royalty_on_revenue(self, gross_revenue: Decimal) -> Decimal:
        royalty = D(D(gross_revenue) * self.royalty_rate)
        self.royalties_collected = D(self.royalties_collected + royalty)
        return royalty

    def to_dict(self) -> Dict[str, Any]:
        return {
            "license_id": self.license_id,
            "ip_id": self.ip_id,
            "licensor_id": self.licensor_id,
            "licensee_company_id": self.licensee_company_id,
            "agreement_type": self.agreement_type,
            "upfront_fee": money_str(self.upfront_fee),
            "royalty_rate": str(self.royalty_rate),
            "royalties_collected": money_str(self.royalties_collected),
            "status": self.status,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LicenseAgreement":
        return cls(
            license_id=str(data["license_id"]),
            ip_id=str(data["ip_id"]),
            licensor_id=str(data["licensor_id"]),
            licensee_company_id=str(data["licensee_company_id"]),
            agreement_type=str(data.get("agreement_type", "tech_transfer")),
            upfront_fee=money_from(data.get("upfront_fee", "0.00")),
            royalty_rate=Decimal(str(data.get("royalty_rate", "0.05"))),
            royalties_collected=money_from(data.get("royalties_collected", "0.00")),
            status=str(data.get("status", "active")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class IPAndInnovationOffice:
    """Manages fictional IP registrations, licensing/tech transfer, royalties, and archive."""

    def __init__(self) -> None:
        self.records: Dict[str, IPRecord] = {}
        self.licenses: Dict[str, LicenseAgreement] = {}
        self.competitions: List[Dict[str, Any]] = []
        self.achievement_archive: List[Dict[str, Any]] = []

    def register_ip(self, record: IPRecord) -> IPRecord:
        self.records[record.ip_id] = record
        self.achievement_archive.append(
            {
                "ip_id": record.ip_id,
                "title": record.title,
                "ip_type": record.ip_type,
                "owner_id": record.owner_id,
                "is_fictional": True,
            }
        )
        return record

    def create_license(
        self,
        license_id: str,
        ip_id: str,
        licensee_company_id: str,
        upfront_fee: Decimal,
        royalty_rate: Decimal = Decimal("0.05"),
        agreement_type: str = "tech_transfer",
    ) -> LicenseAgreement:
        ip_rec = self.records[ip_id]
        fee = D(upfront_fee)
        agreement = LicenseAgreement(
            license_id=license_id,
            ip_id=ip_id,
            licensor_id=ip_rec.owner_id,
            licensee_company_id=licensee_company_id,
            agreement_type=agreement_type,
            upfront_fee=fee,
            royalty_rate=Decimal(str(royalty_rate)),
        )
        self.licenses[license_id] = agreement
        ip_rec.status = "licensed"
        ip_rec.total_royalty_revenue = D(ip_rec.total_royalty_revenue + fee)
        ip_rec.industry_impact_score = D(ip_rec.industry_impact_score + Decimal("15.00"))
        return agreement

    def settle_royalty(self, license_id: str, gross_revenue: Decimal) -> Decimal:
        agreement = self.licenses[license_id]
        royalty = agreement.record_royalty_on_revenue(gross_revenue)
        ip_rec = self.records[agreement.ip_id]
        ip_rec.total_royalty_revenue = D(ip_rec.total_royalty_revenue + royalty)
        ip_rec.industry_impact_score = D(ip_rec.industry_impact_score + Decimal("5.00"))
        return royalty

    def run_innovation_competition(self, title: str, ip_ids: List[str], prize: Decimal) -> Dict[str, Any]:
        candidates = [self.records[i] for i in ip_ids if i in self.records]
        if not candidates:
            raise ValueError("No valid IP records entered.")
        winner = max(candidates, key=lambda r: r.industry_impact_score)
        entry = {
            "title": title,
            "winner_ip_id": winner.ip_id,
            "winner_title": winner.title,
            "prize": money_str(D(prize)),
            "is_fictional": True,
        }
        self.competitions.append(entry)
        return entry

    def total_royalty_revenue(self) -> Decimal:
        total = D("0.00")
        for r in self.records.values():
            total = D(total + r.total_royalty_revenue)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "records": {k: v.to_dict() for k, v in self.records.items()},
            "licenses": {k: v.to_dict() for k, v in self.licenses.items()},
            "competitions": list(self.competitions),
            "achievement_archive": list(self.achievement_archive),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IPAndInnovationOffice":
        office = cls()
        office.records = {k: IPRecord.from_dict(v) for k, v in data.get("records", {}).items()}
        office.licenses = {k: LicenseAgreement.from_dict(v) for k, v in data.get("licenses", {}).items()}
        office.competitions = list(data.get("competitions", []))
        office.achievement_archive = list(data.get("achievement_archive", []))
        return office
