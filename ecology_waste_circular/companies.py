"""Section E — Waste Service Companies (4 Types).

All companies are strictly fictional in-world game entities:
- collection
- recycling
- industrial_waste
- repair_reuse

Supports hiring, fleet management, municipal & factory contracts, Decimal
revenue/expense tracking, branch expansion, and market competition.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .core import D, SCHEMA_VERSION, money, pct, serialize_with_schema, tr, validate_schema

COMPANY_TYPES: List[str] = [
    "collection",
    "recycling",
    "industrial_waste",
    "repair_reuse",
]


@dataclass
class ServiceContract:
    contract_id: str
    client_name: str
    client_type: str  # municipal, factory
    monthly_value: Decimal
    active: bool = True

    def to_dict(self) -> Dict[str, object]:
        return {
            "contract_id": self.contract_id,
            "client_name": self.client_name,
            "client_type": self.client_type,
            "monthly_value": str(self.monthly_value),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "ServiceContract":
        return cls(
            contract_id=str(data["contract_id"]),
            client_name=str(data["client_name"]),
            client_type=str(data["client_type"]),
            monthly_value=D(data["monthly_value"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class WasteServiceCompany:
    company_id: str
    company_type: str
    name_en: str
    name_fa: str
    staff_count: int
    fleet_size: int
    branches: List[str]
    revenue: Decimal = Decimal("0.00")
    expense: Decimal = Decimal("0.00")
    reputation_score: Decimal = Decimal("75.00")  # 0-100
    contracts: List[ServiceContract] = field(default_factory=list)

    def hire_staff(self, count: int, onboarding_cost_per_person: Decimal) -> Decimal:
        self.staff_count += count
        cost = money(D(count) * D(onboarding_cost_per_person))
        self.expense = money(self.expense + cost)
        return cost

    def expand_fleet(self, vehicles: int, unit_cost: Decimal) -> Decimal:
        self.fleet_size += vehicles
        cost = money(D(vehicles) * D(unit_cost))
        self.expense = money(self.expense + cost)
        return cost

    def open_branch(self, district: str, setup_cost: Decimal) -> Decimal:
        cost = money(setup_cost)
        if district not in self.branches:
            self.branches.append(district)
            self.expense = money(self.expense + cost)
            return cost
        return Decimal("0.00")

    def add_contract(self, contract: ServiceContract) -> None:
        self.contracts.append(contract)

    def settle_monthly_cycle(self, payroll_per_staff: Decimal, upkeep_per_vehicle: Decimal) -> Dict[str, Decimal]:
        contract_rev = money(sum((c.monthly_value for c in self.contracts if c.active), Decimal("0.00")))
        payroll = money(D(self.staff_count) * D(payroll_per_staff))
        fleet_upkeep = money(D(self.fleet_size) * D(upkeep_per_vehicle))
        total_exp = money(payroll + fleet_upkeep)
        self.revenue = money(self.revenue + contract_rev)
        self.expense = money(self.expense + total_exp)
        return {
            "contract_revenue": contract_rev,
            "payroll": payroll,
            "fleet_upkeep": fleet_upkeep,
            "net_period": money(contract_rev - total_exp),
        }

    def net_profit(self) -> Decimal:
        return money(self.revenue - self.expense)

    def localized_name(self, lang: str = "en") -> str:
        return tr(lang, self.name_en, self.name_fa)

    def to_dict(self) -> Dict[str, object]:
        return {
            "company_id": self.company_id,
            "company_type": self.company_type,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "staff_count": self.staff_count,
            "fleet_size": self.fleet_size,
            "branches": list(self.branches),
            "revenue": str(self.revenue),
            "expense": str(self.expense),
            "reputation_score": str(self.reputation_score),
            "contracts": [c.to_dict() for c in self.contracts],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "WasteServiceCompany":
        return cls(
            company_id=str(data["company_id"]),
            company_type=str(data["company_type"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            staff_count=int(data["staff_count"]),
            fleet_size=int(data["fleet_size"]),
            branches=list(data["branches"]),
            revenue=D(data.get("revenue", "0.00")),
            expense=D(data.get("expense", "0.00")),
            reputation_score=D(data.get("reputation_score", "75.00")),
            contracts=[ServiceContract.from_dict(c) for c in data.get("contracts", [])],  # type: ignore[attr-defined]
        )


def build_default_companies() -> List[WasteServiceCompany]:
    return [
        WasteServiceCompany(
            company_id="comp_collect_01",
            company_type="collection",
            name_en="HarborLine Civic Haulers",
            name_fa="ناوگان حمل شهری هاربرلاین",
            staff_count=42,
            fleet_size=12,
            branches=["central", "harbor"],
            reputation_score=Decimal("82.00"),
            contracts=[
                ServiceContract("mc_01", "Solstice Harbor Municipality", "municipal", Decimal("28500.00")),
            ],
        ),
        WasteServiceCompany(
            company_id="comp_recycle_01",
            company_type="recycling",
            name_en="VerdantLoop Recovery Corp",
            name_fa="شرکت بازیابی وردنت‌لوپ",
            staff_count=68,
            fleet_size=8,
            branches=["industrial_east"],
            reputation_score=Decimal("88.50"),
            contracts=[
                ServiceContract("mc_02", "Northwind Packaging Co.", "factory", Decimal("19400.00")),
            ],
        ),
        WasteServiceCompany(
            company_id="comp_ind_01",
            company_type="industrial_waste",
            name_en="SlateGuard Industrial Services",
            name_fa="خدمات صنعتی اسلیت‌گارد",
            staff_count=31,
            fleet_size=9,
            branches=["industrial_east", "foundry_row"],
            reputation_score=Decimal("79.00"),
            contracts=[
                ServiceContract("mc_03", "CopperGate Fabrication", "factory", Decimal("22100.00")),
            ],
        ),
        WasteServiceCompany(
            company_id="comp_repair_01",
            company_type="repair_reuse",
            name_en="SecondSpark Guild & Repair",
            name_fa="انجمن و تعمیرات سکنداسپارک",
            staff_count=24,
            fleet_size=4,
            branches=["central", "old_quarter"],
            reputation_score=Decimal("91.00"),
            contracts=[
                ServiceContract("mc_04", "Solstice Schools Network", "municipal", Decimal("9600.00")),
            ],
        ),
    ]


class WasteMarket:
    """Manages competing fictional waste service companies and market share."""

    def __init__(self, companies: List[WasteServiceCompany] | None = None) -> None:
        items = companies if companies is not None else build_default_companies()
        self.companies: Dict[str, WasteServiceCompany] = {c.company_id: c for c in items}

    def market_share_pct(self) -> Dict[str, Decimal]:
        """Compute share of total active contract value (%) across companies."""
        values: Dict[str, Decimal] = {}
        for cid, comp in self.companies.items():
            values[cid] = money(sum((c.monthly_value for c in comp.contracts if c.active), Decimal("0.00")))
        total = money(sum(values.values(), Decimal("0.00")))
        if total <= 0:
            return {cid: Decimal("0.00") for cid in self.companies}
        return {cid: pct((val / total) * Decimal("100")) for cid, val in values.items()}

    def score_bid(self, company_id: str, bid_amount: Decimal) -> Decimal:
        """Lower bid + higher reputation + larger fleet yields a stronger competitive score."""
        comp = self.companies[company_id]
        price_factor = Decimal("100000") / max(D(bid_amount), Decimal("1.00"))
        rep_bonus = comp.reputation_score * Decimal("0.60")
        fleet_bonus = D(comp.fleet_size) * Decimal("2.50")
        return money(price_factor + rep_bonus + fleet_bonus)

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {"companies": [c.to_dict() for c in self.companies.values()]},
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "WasteMarket":
        validate_schema(data, SCHEMA_VERSION)
        items = [WasteServiceCompany.from_dict(c) for c in data["companies"]]  # type: ignore[index]
        return cls(companies=items)
