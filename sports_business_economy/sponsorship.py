"""Section D: Sponsorships, Endorsements, Stadium/Media Ads & Effectiveness Evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping
import uuid

from .ledger import AccountingLedger, ZERO, money


class SponsorshipTargetType(str, Enum):
    ATHLETE = "athlete"
    CLUB = "club"
    COMPETITION = "competition"
    STADIUM_AD = "stadium_ad"
    MEDIA_AD = "media_ad"


class ContractStatus(str, Enum):
    ACTIVE = "active"
    RENEWED = "renewed"
    TERMINATED = "terminated"
    EXPIRED = "expired"


@dataclass
class SponsorCompany:
    """Strictly fictional in-world sponsor company."""

    sponsor_id: str
    name: str
    industry: str
    annual_budget: Decimal
    brand_tier: int = 3

    def __post_init__(self) -> None:
        self.annual_budget = money(self.annual_budget)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sponsor_id": self.sponsor_id,
            "name": self.name,
            "industry": self.industry,
            "annual_budget": str(self.annual_budget),
            "brand_tier": self.brand_tier,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SponsorCompany:
        return cls(
            sponsor_id=str(data["sponsor_id"]),
            name=str(data["name"]),
            industry=str(data["industry"]),
            annual_budget=money(data["annual_budget"]),
            brand_tier=int(data.get("brand_tier", 3)),
        )


@dataclass
class DeliverableObligation:
    description: str
    completed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"description": self.description, "completed": self.completed}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DeliverableObligation:
        return cls(description=str(data["description"]), completed=bool(data.get("completed", False)))


@dataclass
class SponsorshipContract:
    contract_id: str
    sponsor_id: str
    target_type: SponsorshipTargetType
    target_id: str
    annual_value: Decimal
    duration_years: int
    deliverables: list[DeliverableObligation] = field(default_factory=list)
    status: ContractStatus = ContractStatus.ACTIVE
    paid_years: int = 0
    effectiveness_score: Decimal = Decimal("0.00")

    @property
    def total_contract_value(self) -> Decimal:
        return money(self.annual_value * self.duration_years)

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "sponsor_id": self.sponsor_id,
            "target_type": self.target_type.value,
            "target_id": self.target_id,
            "annual_value": str(self.annual_value),
            "duration_years": self.duration_years,
            "deliverables": [d.to_dict() for d in self.deliverables],
            "status": self.status.value,
            "paid_years": self.paid_years,
            "effectiveness_score": str(self.effectiveness_score),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SponsorshipContract:
        return cls(
            contract_id=str(data["contract_id"]),
            sponsor_id=str(data["sponsor_id"]),
            target_type=SponsorshipTargetType(data["target_type"]),
            target_id=str(data["target_id"]),
            annual_value=money(data["annual_value"]),
            duration_years=int(data["duration_years"]),
            deliverables=[DeliverableObligation.from_dict(d) for d in data.get("deliverables", [])],
            status=ContractStatus(data.get("status", "active")),
            paid_years=int(data.get("paid_years", 0)),
            effectiveness_score=money(data.get("effectiveness_score", "0.00")),
        )


class SponsorshipEngine:
    """Lifecycle engine for fictional sponsors, multi-year contracts, deliverables, and evaluations."""

    def __init__(self, ledger: AccountingLedger) -> None:
        self.ledger = ledger
        self.sponsors: dict[str, SponsorCompany] = {}
        self.contracts: dict[str, SponsorshipContract] = {}

    def register_sponsor(
        self,
        *,
        name: str,
        industry: str,
        annual_budget: Any,
        brand_tier: int = 3,
        sponsor_id: str | None = None,
    ) -> SponsorCompany:
        sid = sponsor_id or f"SPN-{uuid.uuid4().hex[:8].upper()}"
        sponsor = SponsorCompany(
            sponsor_id=sid,
            name=name,
            industry=industry,
            annual_budget=money(annual_budget),
            brand_tier=brand_tier,
        )
        self.sponsors[sid] = sponsor
        return sponsor

    def sign_contract(
        self,
        *,
        sponsor_id: str,
        target_type: SponsorshipTargetType,
        target_id: str,
        annual_value: Any,
        duration_years: int = 1,
        deliverables: list[str] | None = None,
        record_first_year_payment: bool = True,
    ) -> SponsorshipContract:
        if sponsor_id not in self.sponsors:
            raise KeyError(f"Unknown sponsor_id: {sponsor_id}")
        if duration_years <= 0:
            raise ValueError("duration_years must be positive.")
        sponsor = self.sponsors[sponsor_id]
        val = money(annual_value)
        if val <= ZERO:
            raise ValueError("annual_value must be positive.")
        if val > sponsor.annual_budget:
            raise ValueError(f"Sponsor {sponsor.name} budget exceeded: {val} > {sponsor.annual_budget}")

        cid = f"SMC-{uuid.uuid4().hex[:8].upper()}"
        obligations = [DeliverableObligation(description=item) for item in (deliverables or [])]
        contract = SponsorshipContract(
            contract_id=cid,
            sponsor_id=sponsor_id,
            target_type=target_type,
            target_id=target_id,
            annual_value=val,
            duration_years=duration_years,
            deliverables=obligations,
        )
        self.contracts[cid] = contract
        if record_first_year_payment:
            self.record_installment(cid)
        return contract

    def record_installment(self, contract_id: str) -> Decimal:
        contract = self.contracts[contract_id]
        if contract.status == ContractStatus.TERMINATED:
            raise ValueError(f"Cannot record payment on terminated contract {contract_id}.")
        contract.paid_years += 1
        sponsor = self.sponsors[contract.sponsor_id]
        account_map = {
            SponsorshipTargetType.ATHLETE: "endorsement_revenue",
            SponsorshipTargetType.CLUB: "sponsorship_revenue",
            SponsorshipTargetType.COMPETITION: "competition_sponsorship_revenue",
            SponsorshipTargetType.STADIUM_AD: "stadium_advertising_revenue",
            SponsorshipTargetType.MEDIA_AD: "media_advertising_revenue",
        }
        self.ledger.record_cash_revenue(
            entity_id=contract.target_id,
            revenue_account=account_map[contract.target_type],
            amount=contract.annual_value,
            description=f"Sponsorship installment from {sponsor.name} ({contract.target_type.value})",
            reference_id=contract_id,
            category="sponsorship",
        )
        return contract.annual_value

    def complete_deliverable(self, contract_id: str, index: int) -> DeliverableObligation:
        contract = self.contracts[contract_id]
        contract.deliverables[index].completed = True
        return contract.deliverables[index]

    def evaluate_effectiveness(self, contract_id: str, impressions: int, conversions: int) -> Decimal:
        contract = self.contracts[contract_id]
        if not contract.deliverables:
            deliverable_ratio = Decimal("1.00")
        else:
            done = sum(1 for d in contract.deliverables if d.completed)
            deliverable_ratio = Decimal(done) / Decimal(len(contract.deliverables))
        reach_factor = min(Decimal("1.00"), Decimal(impressions) / Decimal("100000"))
        conversion_factor = min(Decimal("1.00"), Decimal(conversions) / Decimal("2000"))
        score = money((deliverable_ratio * Decimal("50") + reach_factor * Decimal("30") + conversion_factor * Decimal("20")))
        contract.effectiveness_score = score
        return score

    def renew_contract(self, contract_id: str, additional_years: int, new_annual_value: Any | None = None) -> SponsorshipContract:
        contract = self.contracts[contract_id]
        if contract.status == ContractStatus.TERMINATED:
            raise ValueError("Cannot renew a terminated contract.")
        if additional_years <= 0:
            raise ValueError("additional_years must be positive.")
        contract.duration_years += additional_years
        if new_annual_value is not None:
            contract.annual_value = money(new_annual_value)
        contract.status = ContractStatus.RENEWED
        return contract

    def terminate_contract(self, contract_id: str, penalty_fee: Any = "0.00") -> Decimal:
        contract = self.contracts[contract_id]
        contract.status = ContractStatus.TERMINATED
        fee = money(penalty_fee)
        if fee > ZERO:
            self.ledger.record_cash_expense(
                entity_id=contract.target_id,
                expense_account="sponsorship_termination_penalty",
                amount=fee,
                description=f"Early termination penalty for {contract_id}",
                reference_id=contract_id,
                category="sponsorship_termination",
            )
        return fee

    def to_dict(self) -> dict[str, Any]:
        return {
            "sponsors": {k: v.to_dict() for k, v in self.sponsors.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.sponsors = {k: SponsorCompany.from_dict(v) for k, v in data.get("sponsors", {}).items()}
        self.contracts = {k: SponsorshipContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
