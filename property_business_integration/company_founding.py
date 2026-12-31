"""Section A: Player Construction Company Founding & Operations.

Supports:
- Registering company with name, specialization, HQ office, initial capital (Decimal)
- Hiring manager, engineers, and staff
- Purchasing equipment & leasing office space
- Obtaining operating license & registering in economy + bank account (Decimal)
- Commercial contracts, receiving tenders, submitting price bids
- Managing concurrent projects
- Profit/loss calculation (Decimal)
- Branch expansion & company sale/transfer
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: str  # manager, engineer, architect, worker, clerk
    monthly_salary: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role,
            "monthly_salary": self.monthly_salary,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffMember":
        return cls(
            staff_id=data["staff_id"],
            name=data["name"],
            role=data["role"],
            monthly_salary=quantize_money(data["monthly_salary"]),
        )


@dataclass
class EquipmentItem:
    equipment_id: str
    name: str
    purchase_cost: Decimal
    condition_pct: Decimal = Decimal("100.00")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "equipment_id": self.equipment_id,
            "name": self.name,
            "purchase_cost": self.purchase_cost,
            "condition_pct": self.condition_pct,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquipmentItem":
        return cls(
            equipment_id=data["equipment_id"],
            name=data["name"],
            purchase_cost=quantize_money(data["purchase_cost"]),
            condition_pct=to_decimal(data.get("condition_pct", "100.00"), "0.01"),
        )


@dataclass
class TenderOffer:
    tender_id: str
    title: str
    issuer: str
    budget_cap: Decimal
    contract_type: str = "commercial_build"
    status: str = "open"  # open, bid_submitted, awarded, rejected
    submitted_bid: Optional[Decimal] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tender_id": self.tender_id,
            "title": self.title,
            "issuer": self.issuer,
            "budget_cap": self.budget_cap,
            "contract_type": self.contract_type,
            "status": self.status,
            "submitted_bid": self.submitted_bid,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TenderOffer":
        return cls(
            tender_id=data["tender_id"],
            title=data["title"],
            issuer=data["issuer"],
            budget_cap=quantize_money(data["budget_cap"]),
            contract_type=data.get("contract_type", "commercial_build"),
            status=data.get("status", "open"),
            submitted_bid=quantize_money(data["submitted_bid"]) if data.get("submitted_bid") is not None else None,
        )


@dataclass
class CompanyProject:
    project_id: str
    name: str
    parcel_id: str
    contract_value: Decimal
    estimated_cost: Decimal
    delivery_date: str
    progress_pct: Decimal = Decimal("0.00")
    actual_spend: Decimal = Decimal("0.00")
    assigned_staff_ids: List[str] = field(default_factory=list)
    material_stock: Dict[str, int] = field(default_factory=dict)
    status: str = "active"  # active, completed, suspended

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "parcel_id": self.parcel_id,
            "contract_value": self.contract_value,
            "estimated_cost": self.estimated_cost,
            "delivery_date": self.delivery_date,
            "progress_pct": self.progress_pct,
            "actual_spend": self.actual_spend,
            "assigned_staff_ids": list(self.assigned_staff_ids),
            "material_stock": dict(self.material_stock),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CompanyProject":
        return cls(
            project_id=data["project_id"],
            name=data["name"],
            parcel_id=data["parcel_id"],
            contract_value=quantize_money(data["contract_value"]),
            estimated_cost=quantize_money(data["estimated_cost"]),
            delivery_date=data["delivery_date"],
            progress_pct=to_decimal(data.get("progress_pct", "0.00"), "0.01"),
            actual_spend=quantize_money(data.get("actual_spend", "0.00")),
            assigned_staff_ids=list(data.get("assigned_staff_ids", [])),
            material_stock=dict(data.get("material_stock", {})),
            status=data.get("status", "active"),
        )


@dataclass
class ConstructionCompany:
    """Core entity for player-owned or NPC-owned construction companies."""

    company_id: str
    name: str
    owner_id: str
    specialization: str
    hq_office: str
    initial_capital: Decimal
    bank_balance: Decimal = Decimal("0.00")
    bank_account_id: Optional[str] = None
    economy_registered: bool = False
    operating_license_id: Optional[str] = None
    leased_office: Optional[str] = None
    office_monthly_rent: Decimal = Decimal("0.00")
    staff: Dict[str, StaffMember] = field(default_factory=dict)
    equipment: Dict[str, EquipmentItem] = field(default_factory=dict)
    branches: List[str] = field(default_factory=list)
    tenders: Dict[str, TenderOffer] = field(default_factory=dict)
    contracts: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    projects: Dict[str, CompanyProject] = field(default_factory=dict)
    total_revenue: Decimal = Decimal("0.00")
    total_expenses: Decimal = Decimal("0.00")
    status: str = "active"  # active, sold, transferred

    def __post_init__(self) -> None:
        self.initial_capital = quantize_money(self.initial_capital)
        if self.bank_balance == Decimal("0.00") and self.initial_capital > Decimal("0.00"):
            self.bank_balance = self.initial_capital
        else:
            self.bank_balance = quantize_money(self.bank_balance)

    def register_in_economy(self, bank_account_id: str) -> None:
        self.economy_registered = True
        self.bank_account_id = bank_account_id

    def obtain_license(self, license_id: str, fee: Decimal = Decimal("0.00")) -> None:
        fee_dec = quantize_money(fee)
        if fee_dec > self.bank_balance:
            raise ValueError("Insufficient bank balance for operating license fee")
        self.bank_balance = quantize_money(self.bank_balance - fee_dec)
        self.total_expenses = quantize_money(self.total_expenses + fee_dec)
        self.operating_license_id = license_id

    def lease_office(self, office_address: str, monthly_rent: Decimal) -> None:
        self.leased_office = office_address
        self.office_monthly_rent = quantize_money(monthly_rent)

    def hire_staff(self, staff_id: str, name: str, role: str, monthly_salary: Decimal) -> StaffMember:
        member = StaffMember(
            staff_id=staff_id,
            name=name,
            role=role,
            monthly_salary=quantize_money(monthly_salary),
        )
        self.staff[staff_id] = member
        return member

    def purchase_equipment(self, equipment_id: str, name: str, cost: Decimal) -> EquipmentItem:
        cost_dec = quantize_money(cost)
        if cost_dec > self.bank_balance:
            raise ValueError(f"Insufficient funds to purchase {name}")
        self.bank_balance = quantize_money(self.bank_balance - cost_dec)
        self.total_expenses = quantize_money(self.total_expenses + cost_dec)
        item = EquipmentItem(equipment_id=equipment_id, name=name, purchase_cost=cost_dec)
        self.equipment[equipment_id] = item
        return item

    def receive_tender(self, tender: TenderOffer) -> None:
        self.tenders[tender.tender_id] = tender

    def submit_bid(self, tender_id: str, bid_amount: Decimal) -> TenderOffer:
        tender = self.tenders[tender_id]
        bid = quantize_money(bid_amount)
        if bid <= Decimal("0.00"):
            raise ValueError("Bid amount must be positive")
        tender.submitted_bid = bid
        tender.status = "bid_submitted"
        return tender

    def award_tender(self, tender_id: str) -> Dict[str, Any]:
        tender = self.tenders[tender_id]
        if tender.submitted_bid is None:
            raise ValueError("Cannot award tender without a submitted bid")
        if tender.submitted_bid > tender.budget_cap:
            tender.status = "rejected"
            return {"tender_id": tender_id, "awarded": False}
        tender.status = "awarded"
        contract_id = f"CNT-{tender_id}"
        contract = {
            "contract_id": contract_id,
            "tender_id": tender_id,
            "contract_type": tender.contract_type,
            "value": tender.submitted_bid,
            "status": "active",
        }
        self.contracts[contract_id] = contract
        return {"tender_id": tender_id, "awarded": True, "contract": contract}

    def start_project(self, project: CompanyProject) -> CompanyProject:
        if not self.operating_license_id:
            raise PermissionError("Company must hold an operating license before starting projects")
        self.projects[project.project_id] = project
        return project

    def advance_project(
        self,
        project_id: str,
        progress_delta: Decimal,
        spend_delta: Decimal = Decimal("0.00"),
    ) -> CompanyProject:
        proj = self.projects[project_id]
        spend = quantize_money(spend_delta)
        if spend > self.bank_balance:
            raise ValueError("Insufficient bank balance for project expenditure")
        self.bank_balance = quantize_money(self.bank_balance - spend)
        self.total_expenses = quantize_money(self.total_expenses + spend)
        proj.actual_spend = quantize_money(proj.actual_spend + spend)
        proj.progress_pct = min(
            Decimal("100.00"),
            to_decimal(proj.progress_pct + to_decimal(progress_delta), "0.01"),
        )
        if proj.progress_pct >= Decimal("100.00") and proj.status != "completed":
            proj.status = "completed"
            self.bank_balance = quantize_money(self.bank_balance + proj.contract_value)
            self.total_revenue = quantize_money(self.total_revenue + proj.contract_value)
        return proj

    def expand_branch(self, district: str, setup_cost: Decimal) -> None:
        cost = quantize_money(setup_cost)
        if cost > self.bank_balance:
            raise ValueError("Insufficient funds for branch expansion")
        self.bank_balance = quantize_money(self.bank_balance - cost)
        self.total_expenses = quantize_money(self.total_expenses + cost)
        if district not in self.branches:
            self.branches.append(district)

    def calculate_monthly_payroll(self) -> Decimal:
        return quantize_money(sum((s.monthly_salary for s in self.staff.values()), Decimal("0.00")))

    def calculate_profit_loss(self) -> Dict[str, Decimal]:
        net = quantize_money(self.total_revenue - self.total_expenses)
        payroll = self.calculate_monthly_payroll()
        return {
            "total_revenue": self.total_revenue,
            "total_expenses": self.total_expenses,
            "net_profit": net,
            "monthly_payroll": payroll,
            "monthly_office_rent": self.office_monthly_rent,
            "bank_balance": self.bank_balance,
        }

    def sell_or_transfer(self, new_owner_id: str, sale_price: Decimal = Decimal("0.00")) -> Decimal:
        price = quantize_money(sale_price)
        self.owner_id = new_owner_id
        self.status = "sold" if price > Decimal("0.00") else "transferred"
        if price > Decimal("0.00"):
            self.total_revenue = quantize_money(self.total_revenue + price)
        return price

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "company_id": self.company_id,
            "name": self.name,
            "owner_id": self.owner_id,
            "specialization": self.specialization,
            "hq_office": self.hq_office,
            "initial_capital": self.initial_capital,
            "bank_balance": self.bank_balance,
            "bank_account_id": self.bank_account_id,
            "economy_registered": self.economy_registered,
            "operating_license_id": self.operating_license_id,
            "leased_office": self.leased_office,
            "office_monthly_rent": self.office_monthly_rent,
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
            "equipment": {k: v.to_dict() for k, v in self.equipment.items()},
            "branches": list(self.branches),
            "tenders": {k: v.to_dict() for k, v in self.tenders.items()},
            "contracts": dict(self.contracts),
            "projects": {k: v.to_dict() for k, v in self.projects.items()},
            "total_revenue": self.total_revenue,
            "total_expenses": self.total_expenses,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConstructionCompany":
        comp = cls(
            company_id=data["company_id"],
            name=data["name"],
            owner_id=data["owner_id"],
            specialization=data["specialization"],
            hq_office=data["hq_office"],
            initial_capital=quantize_money(data["initial_capital"]),
            bank_balance=quantize_money(data["bank_balance"]),
            bank_account_id=data.get("bank_account_id"),
            economy_registered=bool(data.get("economy_registered", False)),
            operating_license_id=data.get("operating_license_id"),
            leased_office=data.get("leased_office"),
            office_monthly_rent=quantize_money(data.get("office_monthly_rent", "0.00")),
            branches=list(data.get("branches", [])),
            contracts={
                k: {**v, "value": quantize_money(v["value"])} if "value" in v else dict(v)
                for k, v in data.get("contracts", {}).items()
            },
            total_revenue=quantize_money(data.get("total_revenue", "0.00")),
            total_expenses=quantize_money(data.get("total_expenses", "0.00")),
            status=data.get("status", "active"),
        )
        comp.staff = {k: StaffMember.from_dict(v) for k, v in data.get("staff", {}).items()}
        comp.equipment = {k: EquipmentItem.from_dict(v) for k, v in data.get("equipment", {}).items()}
        comp.tenders = {k: TenderOffer.from_dict(v) for k, v in data.get("tenders", {}).items()}
        comp.projects = {k: CompanyProject.from_dict(v) for k, v in data.get("projects", {}).items()}
        return comp
