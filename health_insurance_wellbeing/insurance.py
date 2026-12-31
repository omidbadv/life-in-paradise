"""Section D: Insurance System (Basic, Supplemental, Private, Decimal Adjudication & Stacking)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .models import LocalizedText, ZERO, decimal_to_str, to_decimal


@dataclass
class InsuranceCompany:
    """In-game insurance carrier."""

    company_id: str
    name: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {"company_id": self.company_id, "name": self.name.to_dict()}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsuranceCompany":
        return cls(
            company_id=str(data["company_id"]),
            name=LocalizedText.from_dict(data["name"]),
        )


@dataclass
class InsurancePlan:
    """Insurance plan tier with Decimal premium, deductible, coverage cap, and service rates."""

    plan_id: str
    company_id: str
    name: LocalizedText
    tier: str  # "basic", "supplemental", "private"
    monthly_premium: Decimal
    deductible: Decimal
    coverage_cap: Decimal
    coverage_rates: Dict[str, Decimal] = field(default_factory=dict)  # service_type -> 0.00..1.00

    def __post_init__(self) -> None:
        self.monthly_premium = to_decimal(self.monthly_premium)
        self.deductible = to_decimal(self.deductible)
        self.coverage_cap = to_decimal(self.coverage_cap)
        self.coverage_rates = {k: to_decimal(v) for k, v in self.coverage_rates.items()}

    def rate_for(self, service_type: str) -> Decimal:
        return self.coverage_rates.get(service_type, Decimal("0.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "company_id": self.company_id,
            "name": self.name.to_dict(),
            "tier": self.tier,
            "monthly_premium": decimal_to_str(self.monthly_premium),
            "deductible": decimal_to_str(self.deductible),
            "coverage_cap": decimal_to_str(self.coverage_cap),
            "coverage_rates": {k: decimal_to_str(v) for k, v in self.coverage_rates.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsurancePlan":
        return cls(
            plan_id=str(data["plan_id"]),
            company_id=str(data["company_id"]),
            name=LocalizedText.from_dict(data["name"]),
            tier=str(data["tier"]),
            monthly_premium=to_decimal(data["monthly_premium"]),
            deductible=to_decimal(data["deductible"]),
            coverage_cap=to_decimal(data["coverage_cap"]),
            coverage_rates={k: to_decimal(v) for k, v in data.get("coverage_rates", {}).items()},
        )


@dataclass
class InsuranceContract:
    """Active policyholder contract tracking deductible used and cap remaining."""

    contract_id: str
    policyholder_id: str
    plan_id: str
    start_day: int
    end_day: int
    deductible_used: Decimal = ZERO
    payout_used: Decimal = ZERO
    status: str = "active"  # "active", "expired", "switched"

    def __post_init__(self) -> None:
        self.deductible_used = to_decimal(self.deductible_used)
        self.payout_used = to_decimal(self.payout_used)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "policyholder_id": self.policyholder_id,
            "plan_id": self.plan_id,
            "start_day": self.start_day,
            "end_day": self.end_day,
            "deductible_used": decimal_to_str(self.deductible_used),
            "payout_used": decimal_to_str(self.payout_used),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsuranceContract":
        return cls(
            contract_id=str(data["contract_id"]),
            policyholder_id=str(data["policyholder_id"]),
            plan_id=str(data["plan_id"]),
            start_day=int(data["start_day"]),
            end_day=int(data["end_day"]),
            deductible_used=to_decimal(data.get("deductible_used", ZERO)),
            payout_used=to_decimal(data.get("payout_used", ZERO)),
            status=str(data.get("status", "active")),
        )


@dataclass
class InsuranceClaim:
    """Submitted and adjudicated insurance claim with exact Decimal shares."""

    claim_id: str
    policyholder_id: str
    contract_ids: List[str]
    service_type: str
    billed_amount: Decimal
    day_submitted: int
    visit_id: Optional[str] = None
    status: str = "submitted"  # "submitted", "approved", "partially_approved", "denied", "reimbursed"
    deductible_applied: Decimal = ZERO
    insurer_share: Decimal = ZERO
    patient_share: Decimal = ZERO
    payout_breakdown: Dict[str, str] = field(default_factory=dict)
    reimbursement_paid: Decimal = ZERO
    decision_note: str = ""

    def __post_init__(self) -> None:
        self.billed_amount = to_decimal(self.billed_amount)
        self.deductible_applied = to_decimal(self.deductible_applied)
        self.insurer_share = to_decimal(self.insurer_share)
        self.patient_share = to_decimal(self.patient_share)
        self.reimbursement_paid = to_decimal(self.reimbursement_paid)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "policyholder_id": self.policyholder_id,
            "contract_ids": list(self.contract_ids),
            "service_type": self.service_type,
            "billed_amount": decimal_to_str(self.billed_amount),
            "day_submitted": self.day_submitted,
            "visit_id": self.visit_id,
            "status": self.status,
            "deductible_applied": decimal_to_str(self.deductible_applied),
            "insurer_share": decimal_to_str(self.insurer_share),
            "patient_share": decimal_to_str(self.patient_share),
            "payout_breakdown": dict(self.payout_breakdown),
            "reimbursement_paid": decimal_to_str(self.reimbursement_paid),
            "decision_note": self.decision_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsuranceClaim":
        return cls(
            claim_id=str(data["claim_id"]),
            policyholder_id=str(data["policyholder_id"]),
            contract_ids=list(data.get("contract_ids", [])),
            service_type=str(data["service_type"]),
            billed_amount=to_decimal(data["billed_amount"]),
            day_submitted=int(data["day_submitted"]),
            visit_id=data.get("visit_id"),
            status=str(data.get("status", "submitted")),
            deductible_applied=to_decimal(data.get("deductible_applied", ZERO)),
            insurer_share=to_decimal(data.get("insurer_share", ZERO)),
            patient_share=to_decimal(data.get("patient_share", ZERO)),
            payout_breakdown={k: str(v) for k, v in data.get("payout_breakdown", {}).items()},
            reimbursement_paid=to_decimal(data.get("reimbursement_paid", ZERO)),
            decision_note=str(data.get("decision_note", "")),
        )


@dataclass
class InsurancePaymentRecord:
    """Premium or reimbursement payment entry."""

    payment_id: str
    policyholder_id: str
    contract_id: Optional[str]
    claim_id: Optional[str]
    payment_type: str  # "premium" or "reimbursement"
    amount: Decimal
    day: int

    def __post_init__(self) -> None:
        self.amount = to_decimal(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "payment_id": self.payment_id,
            "policyholder_id": self.policyholder_id,
            "contract_id": self.contract_id,
            "claim_id": self.claim_id,
            "payment_type": self.payment_type,
            "amount": decimal_to_str(self.amount),
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsurancePaymentRecord":
        return cls(
            payment_id=str(data["payment_id"]),
            policyholder_id=str(data["policyholder_id"]),
            contract_id=data.get("contract_id"),
            claim_id=data.get("claim_id"),
            payment_type=str(data["payment_type"]),
            amount=to_decimal(data["amount"]),
            day=int(data["day"]),
        )


class InsuranceSystem:
    """Manages companies, plans (basic/supplemental/private), contracts, stacking, claims, renewals."""

    def __init__(self) -> None:
        self.companies: Dict[str, InsuranceCompany] = {
            "co-civic": InsuranceCompany(
                company_id="co-civic",
                name=LocalizedText(en="Paradise Civic Insurance", fa="بیمه مدنی پردیس"),
            ),
            "co-horizon": InsuranceCompany(
                company_id="co-horizon",
                name=LocalizedText(en="Horizon Supplemental Health", fa="بیمه تکمیلی افق"),
            ),
            "co-crest": InsuranceCompany(
                company_id="co-crest",
                name=LocalizedText(en="Crest Private Assurance", fa="بیمه خصوصی کرست"),
            ),
        }
        self.plans: Dict[str, InsurancePlan] = {
            "plan-basic": InsurancePlan(
                plan_id="plan-basic",
                company_id="co-civic",
                name=LocalizedText(en="Civic Basic Care", fa="طرح پایه مدنی"),
                tier="basic",
                monthly_premium=Decimal("45.00"),
                deductible=Decimal("30.00"),
                coverage_cap=Decimal("1000.00"),
                coverage_rates={
                    "general_visit": Decimal("0.70"),
                    "diagnostic": Decimal("0.65"),
                    "inpatient": Decimal("0.75"),
                    "medicine": Decimal("0.60"),
                    "preventive_checkup": Decimal("0.90"),
                    "sports_service": Decimal("0.50"),
                    "elder_health_service": Decimal("0.85"),
                    "child_health_service": Decimal("0.90"),
                },
            ),
            "plan-supp": InsurancePlan(
                plan_id="plan-supp",
                company_id="co-horizon",
                name=LocalizedText(en="Horizon Supplemental Plus", fa="طرح تکمیلی افق پلاس"),
                tier="supplemental",
                monthly_premium=Decimal("35.00"),
                deductible=Decimal("10.00"),
                coverage_cap=Decimal("1500.00"),
                coverage_rates={
                    "general_visit": Decimal("0.60"),
                    "diagnostic": Decimal("0.70"),
                    "inpatient": Decimal("0.80"),
                    "medicine": Decimal("0.55"),
                    "preventive_checkup": Decimal("0.80"),
                    "sports_service": Decimal("0.70"),
                    "elder_health_service": Decimal("0.75"),
                    "child_health_service": Decimal("0.75"),
                },
            ),
            "plan-private": InsurancePlan(
                plan_id="plan-private",
                company_id="co-crest",
                name=LocalizedText(en="Crest Private Premier", fa="طرح خصوصی کرست پریمیر"),
                tier="private",
                monthly_premium=Decimal("110.00"),
                deductible=Decimal("0.00"),
                coverage_cap=Decimal("4000.00"),
                coverage_rates={
                    "general_visit": Decimal("0.90"),
                    "diagnostic": Decimal("0.90"),
                    "inpatient": Decimal("0.95"),
                    "medicine": Decimal("0.85"),
                    "preventive_checkup": Decimal("1.00"),
                    "sports_service": Decimal("0.85"),
                    "elder_health_service": Decimal("0.90"),
                    "child_health_service": Decimal("0.95"),
                },
            ),
        }
        self.contracts: Dict[str, InsuranceContract] = {}
        self.claims: Dict[str, InsuranceClaim] = {}
        self.payments: List[InsurancePaymentRecord] = []
        self._contract_seq = 0
        self._claim_seq = 0
        self._payment_seq = 0

    def enroll(
        self,
        policyholder_id: str,
        plan_id: str,
        start_day: int = 1,
        duration_days: int = 30,
    ) -> InsuranceContract:
        if plan_id not in self.plans:
            raise KeyError(f"Unknown insurance plan: {plan_id}")
        self._contract_seq += 1
        cid = f"con-{self._contract_seq:04d}"
        contract = InsuranceContract(
            contract_id=cid,
            policyholder_id=policyholder_id,
            plan_id=plan_id,
            start_day=start_day,
            end_day=start_day + duration_days,
            status="active",
        )
        self.contracts[cid] = contract
        return contract

    def active_contracts_for(self, policyholder_id: str) -> List[InsuranceContract]:
        tier_order = {"basic": 0, "private": 1, "supplemental": 2}
        active = [
            c
            for c in self.contracts.values()
            if c.policyholder_id == policyholder_id and c.status == "active"
        ]
        active.sort(key=lambda c: (tier_order.get(self.plans[c.plan_id].tier, 9), c.contract_id))
        return active

    def submit_claim(
        self,
        policyholder_id: str,
        service_type: str,
        billed_amount: Decimal,
        day: int,
        contract_ids: Optional[Sequence[str]] = None,
        visit_id: Optional[str] = None,
    ) -> InsuranceClaim:
        if contract_ids is None:
            chosen = [c.contract_id for c in self.active_contracts_for(policyholder_id)]
        else:
            chosen = list(contract_ids)

        self._claim_seq += 1
        claim_id = f"clm-{self._claim_seq:04d}"
        claim = InsuranceClaim(
            claim_id=claim_id,
            policyholder_id=policyholder_id,
            contract_ids=chosen,
            service_type=service_type,
            billed_amount=to_decimal(billed_amount),
            day_submitted=day,
            visit_id=visit_id,
            status="submitted",
        )
        self.claims[claim_id] = claim
        return claim

    def adjudicate_claim(self, claim_id: str) -> InsuranceClaim:
        """Adjudicate a claim across one or stacked contracts (e.g. basic + supplemental).

        Applies per-contract deductible, coverage rate, and remaining coverage cap strictly
        using Decimal arithmetic so insurer_share + patient_share == billed_amount.
        """
        if claim_id not in self.claims:
            raise KeyError(f"Unknown claim_id: {claim_id}")
        claim = self.claims[claim_id]
        billed = to_decimal(claim.billed_amount)
        remaining_patient = billed
        total_insurer = ZERO
        total_deductible = ZERO
        breakdown: Dict[str, str] = {}

        # Sort contracts so basic/primary runs before supplemental stacking
        tier_order = {"basic": 0, "private": 1, "supplemental": 2}
        ordered_ids = sorted(
            claim.contract_ids,
            key=lambda cid: tier_order.get(self.plans[self.contracts[cid].plan_id].tier, 9)
            if cid in self.contracts
            else 99,
        )

        for cid in ordered_ids:
            if remaining_patient <= ZERO:
                break
            contract = self.contracts.get(cid)
            if not contract or contract.status != "active":
                continue
            plan = self.plans[contract.plan_id]
            rate = plan.rate_for(claim.service_type)
            if rate <= ZERO:
                breakdown[cid] = "0.00"
                continue

            # Remaining deductible on this contract
            rem_ded = max(ZERO, to_decimal(plan.deductible - contract.deductible_used))
            ded_charge = min(remaining_patient, rem_ded)
            eligible = max(ZERO, remaining_patient - ded_charge)
            raw_payout = to_decimal(eligible * rate)
            rem_cap = max(ZERO, to_decimal(plan.coverage_cap - contract.payout_used))
            actual_payout = min(raw_payout, rem_cap)

            contract.deductible_used = to_decimal(contract.deductible_used + ded_charge)
            contract.payout_used = to_decimal(contract.payout_used + actual_payout)

            total_deductible = to_decimal(total_deductible + ded_charge)
            total_insurer = to_decimal(total_insurer + actual_payout)
            remaining_patient = to_decimal(remaining_patient - actual_payout)
            breakdown[cid] = decimal_to_str(actual_payout)

        claim.deductible_applied = total_deductible
        claim.insurer_share = total_insurer
        claim.patient_share = to_decimal(billed - total_insurer)
        claim.payout_breakdown = breakdown

        if total_insurer <= ZERO:
            claim.status = "denied"
            claim.decision_note = "No active coverage or cap reached for this service."
        elif claim.patient_share == ZERO:
            claim.status = "approved"
            claim.decision_note = "Fully covered by active plan(s)."
        else:
            claim.status = "partially_approved"
            claim.decision_note = "Covered within deductible, rate, and cap limits."
        return claim

    def record_premium_payment(self, contract_id: str, day: int) -> InsurancePaymentRecord:
        contract = self.contracts[contract_id]
        plan = self.plans[contract.plan_id]
        self._payment_seq += 1
        rec = InsurancePaymentRecord(
            payment_id=f"pay-{self._payment_seq:04d}",
            policyholder_id=contract.policyholder_id,
            contract_id=contract_id,
            claim_id=None,
            payment_type="premium",
            amount=plan.monthly_premium,
            day=day,
        )
        self.payments.append(rec)
        return rec

    def mark_reimbursed(self, claim_id: str, day: int) -> InsurancePaymentRecord:
        claim = self.claims[claim_id]
        if claim.insurer_share <= ZERO:
            raise ValueError("Cannot reimburse a claim with zero insurer share.")
        self._payment_seq += 1
        claim.reimbursement_paid = claim.insurer_share
        claim.status = "reimbursed"
        rec = InsurancePaymentRecord(
            payment_id=f"pay-{self._payment_seq:04d}",
            policyholder_id=claim.policyholder_id,
            contract_id=claim.contract_ids[0] if claim.contract_ids else None,
            claim_id=claim_id,
            payment_type="reimbursement",
            amount=claim.insurer_share,
            day=day,
        )
        self.payments.append(rec)
        return rec

    def renew_contract(self, contract_id: str, duration_days: int = 30) -> InsuranceContract:
        contract = self.contracts[contract_id]
        contract.end_day += duration_days
        contract.deductible_used = ZERO
        contract.payout_used = ZERO
        contract.status = "active"
        return contract

    def switch_plan(
        self,
        contract_id: str,
        new_plan_id: str,
        day: int,
        duration_days: int = 30,
    ) -> InsuranceContract:
        if new_plan_id not in self.plans:
            raise KeyError(f"Unknown insurance plan: {new_plan_id}")
        old = self.contracts[contract_id]
        old.status = "switched"
        return self.enroll(
            policyholder_id=old.policyholder_id,
            plan_id=new_plan_id,
            start_day=day,
            duration_days=duration_days,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_seq": self._contract_seq,
            "claim_seq": self._claim_seq,
            "payment_seq": self._payment_seq,
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "plans": {k: v.to_dict() for k, v in self.plans.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "claims": {k: v.to_dict() for k, v in self.claims.items()},
            "payments": [p.to_dict() for p in self.payments],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InsuranceSystem":
        sys = cls()
        sys._contract_seq = int(data.get("contract_seq", 0))
        sys._claim_seq = int(data.get("claim_seq", 0))
        sys._payment_seq = int(data.get("payment_seq", 0))
        if data.get("companies"):
            sys.companies = {k: InsuranceCompany.from_dict(v) for k, v in data["companies"].items()}
        if data.get("plans"):
            sys.plans = {k: InsurancePlan.from_dict(v) for k, v in data["plans"].items()}
        sys.contracts = {k: InsuranceContract.from_dict(v) for k, v in data.get("contracts", {}).items()}
        sys.claims = {k: InsuranceClaim.from_dict(v) for k, v in data.get("claims", {}).items()}
        sys.payments = [InsurancePaymentRecord.from_dict(p) for p in data.get("payments", [])]
        return sys
