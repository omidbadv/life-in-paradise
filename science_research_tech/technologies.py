"""Section H: Simulatable Technologies — 14 Independent In-World Domains.

Software, AI, robotics, hardware, telecom, edtech, fintech, agritech, transport
tech, clean energy, envtech, cloud services, medtech equipment, information security.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import BilingualText, D, money_from, money_str

FOURTEEN_TECH_DEFS: List[Dict[str, str]] = [
    {"id": "software", "en": "Software", "fa": "نرم‌افزار"},
    {"id": "ai", "en": "Artificial Intelligence", "fa": "هوش مصنوعی"},
    {"id": "robotics", "en": "Robotics", "fa": "رباتیک"},
    {"id": "hardware", "en": "Hardware", "fa": "سخت‌افزار"},
    {"id": "telecom", "en": "Telecommunications", "fa": "مخابرات"},
    {"id": "edtech", "en": "Educational Technology", "fa": "فناوری آموزشی"},
    {"id": "fintech", "en": "Financial Technology", "fa": "فناوری مالی"},
    {"id": "agritech", "en": "Agricultural Technology", "fa": "فناوری کشاورزی"},
    {"id": "transport_tech", "en": "Transportation Technology", "fa": "فناوری حمل‌ونقل"},
    {"id": "clean_energy", "en": "Clean Energy", "fa": "انرژی پاک"},
    {"id": "envtech", "en": "Environmental Technology", "fa": "فناوری محیط‌زیست"},
    {"id": "cloud_services", "en": "Cloud Services", "fa": "خدمات ابری"},
    {"id": "medtech_equipment", "en": "MedTech Equipment", "fa": "تجهیزات پزشکی"},
    {"id": "information_security", "en": "Information Security", "fa": "امنیت اطلاعات"},
]


@dataclass
class TechnologyDomain:
    domain_id: str
    name: BilingualText
    maturity_level: int = 1  # 1 (emerging) .. 10 (mature)
    market_value: Decimal = field(default_factory=lambda: D("0.00"))
    active_companies: List[str] = field(default_factory=list)
    linked_patent_ids: List[str] = field(default_factory=list)
    jobs_created: int = 0
    is_fictional: bool = True

    def advance_maturity(self, steps: int = 1) -> int:
        self.maturity_level = max(1, min(10, self.maturity_level + steps))
        return self.maturity_level

    def add_market_value(self, amount: Decimal) -> Decimal:
        self.market_value = D(self.market_value + D(amount))
        return self.market_value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain_id": self.domain_id,
            "name": self.name.to_dict(),
            "maturity_level": self.maturity_level,
            "market_value": money_str(self.market_value),
            "active_companies": list(self.active_companies),
            "linked_patent_ids": list(self.linked_patent_ids),
            "jobs_created": self.jobs_created,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechnologyDomain":
        return cls(
            domain_id=str(data["domain_id"]),
            name=BilingualText.from_dict(data["name"]),
            maturity_level=int(data.get("maturity_level", 1)),
            market_value=money_from(data.get("market_value", "0.00")),
            active_companies=list(data.get("active_companies", [])),
            linked_patent_ids=list(data.get("linked_patent_ids", [])),
            jobs_created=int(data.get("jobs_created", 0)),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class TechnologyRegistry:
    """Registry holding all 14 simulatable technology domains."""

    def __init__(self, populate_defaults: bool = True) -> None:
        self.domains: Dict[str, TechnologyDomain] = {}
        if populate_defaults:
            for item in FOURTEEN_TECH_DEFS:
                self.domains[item["id"]] = TechnologyDomain(
                    domain_id=item["id"],
                    name=BilingualText(en=item["en"], fa=item["fa"]),
                    maturity_level=3,
                )

    def get(self, domain_id: str) -> Optional[TechnologyDomain]:
        return self.domains.get(domain_id)

    def require(self, domain_id: str) -> TechnologyDomain:
        if domain_id not in self.domains:
            raise KeyError(f"Unknown technology domain: {domain_id!r}")
        return self.domains[domain_id]

    def total_economic_value(self) -> Decimal:
        total = D("0.00")
        for d in self.domains.values():
            total = D(total + d.market_value)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {did: d.to_dict() for did, d in self.domains.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TechnologyRegistry":
        reg = cls(populate_defaults=False)
        for did, ddata in data.items():
            reg.domains[did] = TechnologyDomain.from_dict(ddata)
        return reg
