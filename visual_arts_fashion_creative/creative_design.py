"""Section F: Creative Design & Architecture — 8 disciplines, contracts, and build hooks."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .adapters import ArchitectureInteriorAdapter
from .models import ZERO, clamp_score, dec_str, require_positive, to_decimal


class DesignDiscipline(str, Enum):
    """The 8 professional creative design disciplines."""

    PRODUCT = "product"
    FURNITURE = "furniture"
    INTERIOR = "interior"
    INDUSTRIAL = "industrial"
    PACKAGING = "packaging"
    GRAPHIC = "graphic"
    BRAND_IDENTITY = "brand_identity"
    EXHIBITION_SPACE = "exhibition_space"


@dataclass
class DesignFirm:
    """Creative design firm handling commercial contracts and designer reputation."""

    firm_id: str
    name: str
    lead_designer: str
    disciplines: List[DesignDiscipline]
    reputation: float = 45.0
    total_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    completed_projects: int = 0

    def __post_init__(self) -> None:
        self.reputation = clamp_score(self.reputation)
        self.total_revenue = to_decimal(self.total_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "firm_id": self.firm_id,
            "name": self.name,
            "lead_designer": self.lead_designer,
            "disciplines": [d.value for d in self.disciplines],
            "reputation": self.reputation,
            "total_revenue": dec_str(self.total_revenue),
            "completed_projects": self.completed_projects,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DesignFirm":
        return cls(
            firm_id=data["firm_id"],
            name=data["name"],
            lead_designer=data["lead_designer"],
            disciplines=[DesignDiscipline(d) for d in data.get("disciplines", [])],
            reputation=float(data.get("reputation", 45.0)),
            total_revenue=to_decimal(data.get("total_revenue", "0.00")),
            completed_projects=int(data.get("completed_projects", 0)),
        )


@dataclass
class DesignContract:
    """Commercial design order linking into construction and goods market adapters."""

    contract_id: str
    firm_id: str
    client_name: str
    discipline: DesignDiscipline
    project_name: str
    contract_fee: Decimal
    estimated_build_cost: Decimal
    status: str = "active"  # active | completed

    def __post_init__(self) -> None:
        self.contract_fee = require_positive(self.contract_fee, "design contract fee")
        self.estimated_build_cost = to_decimal(self.estimated_build_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "firm_id": self.firm_id,
            "client_name": self.client_name,
            "discipline": self.discipline.value,
            "project_name": self.project_name,
            "contract_fee": dec_str(self.contract_fee),
            "estimated_build_cost": dec_str(self.estimated_build_cost),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DesignContract":
        return cls(
            contract_id=data["contract_id"],
            firm_id=data["firm_id"],
            client_name=data["client_name"],
            discipline=DesignDiscipline(data["discipline"]),
            project_name=data["project_name"],
            contract_fee=to_decimal(data["contract_fee"]),
            estimated_build_cost=to_decimal(data.get("estimated_build_cost", "0.00")),
            status=data.get("status", "active"),
        )


class CreativeDesignSystem:
    """Manages creative design firms, 8 disciplines, contracts, and architecture/goods hooks."""

    def __init__(self, arch_adapter: Optional[ArchitectureInteriorAdapter] = None) -> None:
        self.firms: Dict[str, DesignFirm] = {}
        self.contracts: Dict[str, DesignContract] = {}
        self.arch_adapter = arch_adapter

    def register_firm(self, firm: DesignFirm) -> DesignFirm:
        self.firms[firm.firm_id] = firm
        return firm

    def create_contract(self, contract: DesignContract) -> DesignContract:
        if contract.firm_id not in self.firms:
            raise KeyError(f"Unknown design firm: {contract.firm_id}")
        self.contracts[contract.contract_id] = contract
        return contract

    def complete_contract(self, contract_id: str) -> Dict[str, Any]:
        contract = self.contracts[contract_id]
        if contract.status != "active":
            raise ValueError(f"Contract {contract_id} is not active")
        firm = self.firms[contract.firm_id]
        contract.status = "completed"
        firm.total_revenue = to_decimal(firm.total_revenue + contract.contract_fee)
        firm.completed_projects += 1
        firm.reputation = clamp_score(firm.reputation + 4.0)

        hook_result: Dict[str, Any] = {"status": "no_adapter"}
        if self.arch_adapter:
            if contract.discipline in {
                DesignDiscipline.INTERIOR,
                DesignDiscipline.EXHIBITION_SPACE,
                DesignDiscipline.INDUSTRIAL,
            }:
                hook_result = self.arch_adapter.submit_design_spec(
                    contract_id=contract.contract_id,
                    discipline=contract.discipline.value,
                    project_name=contract.project_name,
                    estimated_build_cost=contract.estimated_build_cost,
                )
            else:
                hook_result = self.arch_adapter.register_goods_product(
                    product_id=contract.contract_id,
                    name=contract.project_name,
                    category=contract.discipline.value,
                    unit_price=contract.estimated_build_cost,
                )
        return {
            "contract_id": contract_id,
            "project_name": contract.project_name,
            "revenue": dec_str(contract.contract_fee),
            "firm_reputation": firm.reputation,
            "adapter_hook": hook_result,
        }

    def total_revenue(self) -> Decimal:
        total = ZERO
        for f in self.firms.values():
            total = to_decimal(total + f.total_revenue)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "firms": {k: v.to_dict() for k, v in self.firms.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreativeDesignSystem":
        sys = cls()
        for k, v in data.get("firms", {}).items():
            sys.firms[k] = DesignFirm.from_dict(v)
        for k, v in data.get("contracts", {}).items():
            sys.contracts[k] = DesignContract.from_dict(v)
        return sys
