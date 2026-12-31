"""Insurance companies, branches, agents/brokers, underwriting, competition, and policy lifecycle."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .geography import GeoRef
from .hooks import (
    BankingPaymentHook,
    ClimateEcologyHook,
    EconomyHook,
    HealthInsuranceSeparationHook,
)
from .i18n import t
from .models import (
    AgentBroker,
    AgentRole,
    Branch,
    Exclusion,
    InsuranceType,
    Insurer,
    InsurerCategory,
    MarketOffer,
    Policy,
    PolicyStatus,
)
from .money import ZERO, money, ratio, require_non_negative, require_positive
from .risk_reinsurance import BASE_RISK_RATES, calculate_risk_score, calculate_solvency_ratio


DEFAULT_EXCLUSIONS: Dict[InsuranceType, List[Exclusion]] = {
    InsuranceType.AUTO_VEHICLE: [
        Exclusion(
            code="INTENTIONAL_DAMAGE",
            description_en="Intentional damage caused by the policyholder is excluded.",
            description_fa="خسارت عمدی توسط بیمه‌گذار پوشش داده نمی‌شود.",
        ),
        Exclusion(
            code="UNLICENSED_DRIVER",
            description_en="Losses while driven by an unlicensed operator are excluded.",
            description_fa="خسارت هنگام رانندگی توسط فرد فاقد گواهینامه پوشش داده نمی‌شود.",
        ),
    ],
    InsuranceType.BUILDING_REAL_ESTATE: [
        Exclusion(
            code="NORMAL_WEAR",
            description_en="Routine wear, tear, and gradual deterioration are excluded.",
            description_fa="استهلاک عادی و فرسودگی تدریجی پوشش داده نمی‌شود.",
        ),
    ],
    InsuranceType.NATURAL_DISASTER_ENVIRONMENTAL: [
        Exclusion(
            code="UNREPORTED_HAZARD",
            description_en="Losses from ignored mandatory evacuation/safety orders are excluded.",
            description_fa="خسارت ناشی از بی‌توجهی به دستورهای تخلیه و ایمنی الزامی پوشش داده نمی‌شود.",
        ),
    ],
    InsuranceType.PROFESSIONAL_CYBER_DIGITAL: [
        Exclusion(
            code="KNOWN_UNPATCHED",
            description_en="Known critical vulnerabilities left unpatched beyond 90 days are excluded.",
            description_fa="آسیب‌پذیری‌های بحرانی شناخته‌شده که بیش از ۹۰ روز اصلاح نشده‌اند پوشش داده نمی‌شوند.",
        ),
    ],
}


def calculate_annual_premium(
    *,
    insurance_type: InsuranceType,
    coverage_amount: Decimal,
    deductible: Decimal,
    risk_score: Decimal,
    claims_history_count: int = 0,
    insurer_price_multiplier: Decimal = Decimal("1.0000"),
) -> Decimal:
    """Strict Decimal premium formula based on asset type, risk score, deductible, and claims history."""
    cov = require_positive(coverage_amount, field_name="coverage_amount")
    ded = require_non_negative(deductible, field_name="deductible")
    base_rate = BASE_RISK_RATES.get(insurance_type, Decimal("0.0250"))

    # Higher deductible ratio grants modest discount (capped at 25%)
    ded_ratio = min(Decimal("0.2500"), (ded / cov).quantize(Decimal("0.0001")))
    ded_discount = Decimal("1.0000") - (ded_ratio * Decimal("0.5000"))

    # Claims history surcharge (+12% per prior claim, capped at +120%)
    claims_factor = min(
        Decimal("2.2000"),
        Decimal("1.0000") + (Decimal(max(0, claims_history_count)) * Decimal("0.1200")),
    )

    raw = cov * base_rate * ratio(risk_score) * ded_discount * claims_factor * ratio(insurer_price_multiplier)
    return max(Decimal("10.00"), money(raw))


class UnderwritingService:
    """Manages insurers, branches, agents/brokers, market competition, and policy lifecycle."""

    def __init__(
        self,
        *,
        insurers: Optional[Dict[str, Insurer]] = None,
        staff: Optional[Dict[str, AgentBroker]] = None,
        policies: Optional[Dict[str, Policy]] = None,
        banking_hook: Optional[BankingPaymentHook] = None,
        climate_hook: Optional[ClimateEcologyHook] = None,
        economy_hook: Optional[EconomyHook] = None,
        health_hook: Optional[HealthInsuranceSeparationHook] = None,
    ) -> None:
        self.insurers: Dict[str, Insurer] = insurers if insurers is not None else {}
        self.staff: Dict[str, AgentBroker] = staff if staff is not None else {}
        self.policies: Dict[str, Policy] = policies if policies is not None else {}
        self.banking_hook = banking_hook
        self.climate_hook = climate_hook
        self.economy_hook = economy_hook
        self.health_hook = health_hook or HealthInsuranceSeparationHook()
        self._policy_seq = len(self.policies)

    # --- Insurers, Branches, Agents/Brokers ---

    def register_insurer(self, insurer: Insurer) -> Insurer:
        self.insurers[insurer.insurer_id] = insurer
        if self.banking_hook:
            self.banking_hook.ensure_account(insurer.bank_account_id, money(insurer.capital + insurer.reserves))
        return insurer

    def add_branch(self, insurer_id: str, branch: Branch) -> Branch:
        insurer = self.insurers[insurer_id]
        insurer.branches[branch.branch_id] = branch
        return branch

    def register_staff(self, member: AgentBroker) -> AgentBroker:
        if member.insurer_id not in self.insurers:
            raise KeyError(f"Unknown insurer: {member.insurer_id}")
        self.staff[member.staff_id] = member
        return member

    def simulate_bankruptcy(self, insurer_id: str) -> Insurer:
        ins = self.insurers[insurer_id]
        ins.bankrupt = True
        ins.active = False
        # Suspend active policies pending transfer/re-issuance
        for p in self.policies.values():
            if p.insurer_id == insurer_id and p.status == PolicyStatus.ACTIVE:
                p.status = PolicyStatus.SUSPENDED
        return ins

    def merge_insurers(self, target_id: str, absorbed_id: str) -> Insurer:
        if target_id == absorbed_id:
            raise ValueError("Cannot merge an insurer into itself")
        target = self.insurers[target_id]
        absorbed = self.insurers[absorbed_id]
        target.capital = money(target.capital + absorbed.capital)
        target.reserves = money(target.reserves + absorbed.reserves)
        target.premium_revenue = money(target.premium_revenue + absorbed.premium_revenue)
        target.liabilities = money(target.liabilities + absorbed.liabilities)
        target.claims_paid_total = money(target.claims_paid_total + absorbed.claims_paid_total)
        for b_id, branch in absorbed.branches.items():
            branch.insurer_id = target_id
            target.branches[b_id] = branch
        for p in self.policies.values():
            if p.insurer_id == absorbed_id:
                p.insurer_id = target_id
                if p.status == PolicyStatus.SUSPENDED and target.active:
                    p.status = PolicyStatus.ACTIVE
        absorbed.capital = ZERO
        absorbed.reserves = ZERO
        absorbed.active = False
        absorbed.merged_into = target_id
        return target

    def expand_insurer(self, insurer_id: str, new_branch: Branch, expansion_cost: Decimal) -> bool:
        ins = self.insurers[insurer_id]
        cost = require_non_negative(expansion_cost, field_name="expansion_cost")
        if self.economy_hook and self.economy_hook.recession_active():
            return False
        if not ins.active or ins.capital < cost:
            return False
        ins.capital = money(ins.capital - cost)
        ins.branches[new_branch.branch_id] = new_branch
        return True

    # --- Market Competition ---

    def compare_offers(
        self,
        *,
        insurance_type: InsuranceType | str,
        coverage_amount: Decimal,
        deductible: Decimal,
        geo: GeoRef,
        claims_history_count: int = 0,
        activity_risk_factor: Decimal = Decimal("1.0000"),
    ) -> List[MarketOffer]:
        if isinstance(insurance_type, str):
            self.health_hook.validate_non_medical(insurance_type)
            itype = InsuranceType(insurance_type)
        else:
            itype = insurance_type

        risk_score = calculate_risk_score(
            insurance_type=itype,
            geo=geo,
            claims_history_count=claims_history_count,
            activity_risk_factor=activity_risk_factor,
            climate_hook=self.climate_hook,
            economy_hook=self.economy_hook,
        )
        offers: List[MarketOffer] = []
        for ins in self.insurers.values():
            if not ins.active or ins.bankrupt:
                continue
            if itype not in ins.offered_types:
                continue
            prem = calculate_annual_premium(
                insurance_type=itype,
                coverage_amount=coverage_amount,
                deductible=deductible,
                risk_score=risk_score,
                claims_history_count=claims_history_count,
                insurer_price_multiplier=ins.price_multiplier,
            )
            solv = calculate_solvency_ratio(ins, list(self.policies.values()))
            solv_bonus = min(Decimal("0.3000"), solv * Decimal("0.1000"))
            # Higher score = better value (lower price, higher service quality & solvency)
            comp_score = ratio(
                (Decimal("1000.0000") / prem) * (Decimal("0.5000") + ins.service_quality + solv_bonus)
            )
            offers.append(
                MarketOffer(
                    insurer_id=ins.insurer_id,
                    insurer_name=ins.name,
                    insurance_type=itype,
                    annual_premium=prem,
                    coverage_amount=money(coverage_amount),
                    liability_cap=money(coverage_amount),
                    deductible=money(deductible),
                    service_quality=ins.service_quality,
                    competitiveness_score=comp_score,
                )
            )
        offers.sort(key=lambda o: o.competitiveness_score, reverse=True)
        return offers

    # --- Policy Purchase, Renew, Modify, Cancel ---

    def purchase_policy(
        self,
        *,
        owner_id: str,
        owner_bank_account_id: str,
        insurer_id: str,
        asset_id: str,
        insurance_type: InsuranceType | str,
        geo: GeoRef,
        coverage_amount: Decimal,
        liability_cap: Optional[Decimal] = None,
        deductible: Decimal = ZERO,
        start_date: str = "2026-01-01",
        term_days: int = 365,
        claims_history_count: int = 0,
        activity_risk_factor: Decimal = Decimal("1.0000"),
        agent_id: Optional[str] = None,
        exclusions: Optional[List[Exclusion]] = None,
        policy_id: Optional[str] = None,
        allow_cap_override_rule: bool = False,
    ) -> Policy:
        if isinstance(insurance_type, str):
            self.health_hook.validate_non_medical(insurance_type)
            itype = InsuranceType(insurance_type)
        else:
            itype = insurance_type

        insurer = self.insurers[insurer_id]
        if not insurer.active or insurer.bankrupt:
            raise ValueError(f"Insurer {insurer_id} is not active")
        if itype not in insurer.offered_types:
            raise ValueError(f"Insurer {insurer_id} does not offer {itype.value}")

        risk_score = calculate_risk_score(
            insurance_type=itype,
            geo=geo,
            claims_history_count=claims_history_count,
            activity_risk_factor=activity_risk_factor,
            climate_hook=self.climate_hook,
            economy_hook=self.economy_hook,
        )
        cov = require_positive(coverage_amount, field_name="coverage_amount")
        cap = require_positive(liability_cap if liability_cap is not None else cov, field_name="liability_cap")
        ded = require_non_negative(deductible, field_name="deductible")

        premium = calculate_annual_premium(
            insurance_type=itype,
            coverage_amount=cov,
            deductible=ded,
            risk_score=risk_score,
            claims_history_count=claims_history_count,
            insurer_price_multiplier=insurer.price_multiplier,
        )

        self._policy_seq += 1
        pid = policy_id or f"pol_{self._policy_seq:06d}"

        if self.banking_hook:
            self.banking_hook.transfer(
                from_account=owner_bank_account_id,
                to_account=insurer.bank_account_id,
                amount=premium,
                purpose=f"premium_payment:{pid}",
                idempotency_key=f"prem:{pid}:initial",
            )

        # Record revenue & reserves allocation (60% of premium reserved for future liabilities)
        insurer.premium_revenue = money(insurer.premium_revenue + premium)
        reserve_add = money(premium * Decimal("0.6000"))
        insurer.reserves = money(insurer.reserves + reserve_add)
        insurer.capital = money(insurer.capital + (premium - reserve_add))

        # Optional commission hook for licensed agent/broker
        if agent_id and agent_id in self.staff:
            staff_member = self.staff[agent_id]
            if staff_member.licensed and staff_member.role in (AgentRole.AGENT, AgentRole.BROKER):
                commission = money(premium * staff_member.commission_rate)
                if insurer.capital >= commission:
                    insurer.capital = money(insurer.capital - commission)

        sd = date.fromisoformat(start_date)
        ed = sd + timedelta(days=max(1, term_days))
        policy = Policy(
            policy_id=pid,
            owner_id=owner_id,
            owner_bank_account_id=owner_bank_account_id,
            insurer_id=insurer_id,
            asset_id=asset_id,
            insurance_type=itype,
            geo=geo,
            coverage_amount=cov,
            liability_cap=cap,
            deductible=ded,
            annual_premium=premium,
            start_date=sd.isoformat(),
            end_date=ed.isoformat(),
            renewal_date=ed.isoformat(),
            status=PolicyStatus.ACTIVE,
            exclusions=list(exclusions) if exclusions is not None else list(DEFAULT_EXCLUSIONS.get(itype, [])),
            claims_count=claims_history_count,
            agent_id=agent_id,
            allow_cap_override_rule=allow_cap_override_rule,
            risk_score=risk_score,
        )
        self.policies[pid] = policy
        return policy

    def renew_policy(self, policy_id: str, *, renewal_date: Optional[str] = None, term_days: int = 365) -> Policy:
        policy = self.policies[policy_id]
        insurer = self.insurers[policy.insurer_id]
        if not insurer.active or insurer.bankrupt:
            raise ValueError(f"Insurer {insurer.insurer_id} is not active")

        risk_score = calculate_risk_score(
            insurance_type=policy.insurance_type,
            geo=policy.geo,
            claims_history_count=policy.claims_count,
            climate_hook=self.climate_hook,
            economy_hook=self.economy_hook,
        )
        new_premium = calculate_annual_premium(
            insurance_type=policy.insurance_type,
            coverage_amount=policy.coverage_amount,
            deductible=policy.deductible,
            risk_score=risk_score,
            claims_history_count=policy.claims_count,
            insurer_price_multiplier=insurer.price_multiplier,
        )

        new_start = date.fromisoformat(renewal_date or policy.end_date)
        new_end = new_start + timedelta(days=max(1, term_days))

        if self.banking_hook:
            self.banking_hook.transfer(
                from_account=policy.owner_bank_account_id,
                to_account=insurer.bank_account_id,
                amount=new_premium,
                purpose=f"premium_renewal:{policy_id}",
                idempotency_key=f"prem:{policy_id}:renew:{new_start.isoformat()}",
            )

        insurer.premium_revenue = money(insurer.premium_revenue + new_premium)
        reserve_add = money(new_premium * Decimal("0.6000"))
        insurer.reserves = money(insurer.reserves + reserve_add)
        insurer.capital = money(insurer.capital + (new_premium - reserve_add))

        policy.annual_premium = new_premium
        policy.risk_score = risk_score
        policy.start_date = new_start.isoformat()
        policy.end_date = new_end.isoformat()
        policy.renewal_date = new_end.isoformat()
        policy.status = PolicyStatus.ACTIVE
        return policy

    def modify_policy(
        self,
        policy_id: str,
        *,
        coverage_amount: Optional[Decimal] = None,
        deductible: Optional[Decimal] = None,
        liability_cap: Optional[Decimal] = None,
    ) -> Policy:
        policy = self.policies[policy_id]
        if policy.status == PolicyStatus.CANCELLED:
            raise ValueError(f"Cannot modify cancelled policy {policy_id}")
        if coverage_amount is not None:
            policy.coverage_amount = require_positive(coverage_amount, field_name="coverage_amount")
        if liability_cap is not None:
            policy.liability_cap = require_positive(liability_cap, field_name="liability_cap")
        if deductible is not None:
            policy.deductible = require_non_negative(deductible, field_name="deductible")

        insurer = self.insurers[policy.insurer_id]
        policy.annual_premium = calculate_annual_premium(
            insurance_type=policy.insurance_type,
            coverage_amount=policy.coverage_amount,
            deductible=policy.deductible,
            risk_score=policy.risk_score,
            claims_history_count=policy.claims_count,
            insurer_price_multiplier=insurer.price_multiplier,
        )
        return policy

    def cancel_policy(self, policy_id: str, *, cancel_date: str) -> Tuple[Policy, Decimal]:
        policy = self.policies[policy_id]
        if policy.status == PolicyStatus.CANCELLED:
            return policy, ZERO

        sd = date.fromisoformat(policy.start_date)
        ed = date.fromisoformat(policy.end_date)
        cd = date.fromisoformat(cancel_date)
        total_days = max(1, (ed - sd).days)
        remaining_days = max(0, (ed - cd).days)
        prorata_ratio = Decimal(remaining_days) / Decimal(total_days)
        refund = money(policy.annual_premium * prorata_ratio)

        insurer = self.insurers[policy.insurer_id]
        if refund > ZERO and self.banking_hook:
            refund_cap = min(refund, money(insurer.capital + insurer.reserves))
            if refund_cap > ZERO:
                self.banking_hook.transfer(
                    from_account=insurer.bank_account_id,
                    to_account=policy.owner_bank_account_id,
                    amount=refund_cap,
                    purpose=f"policy_cancel_refund:{policy_id}",
                    idempotency_key=f"refund:{policy_id}:{cancel_date}",
                )
                from_res = min(insurer.reserves, refund_cap)
                insurer.reserves = money(insurer.reserves - from_res)
                rem = money(refund_cap - from_res)
                insurer.capital = money(max(ZERO, insurer.capital - rem))
                refund = refund_cap

        policy.status = PolicyStatus.CANCELLED
        return policy, refund

    # --- Accessible Renewal & Expiration Notifications ---

    def get_notifications(self, *, as_of_date: str, window_days: int = 30, lang: str = "en") -> List[Dict[str, str]]:
        today = date.fromisoformat(as_of_date)
        notices: List[Dict[str, str]] = []
        for p in self.policies.values():
            if p.status in (PolicyStatus.CANCELLED, PolicyStatus.SUSPENDED):
                continue
            end_d = date.fromisoformat(p.end_date)
            days_left = (end_d - today).days
            if days_left < 0:
                p.status = PolicyStatus.EXPIRED
                notices.append(
                    {
                        "policy_id": p.policy_id,
                        "level": "assertive",
                        "message": t("expired_notice", lang, policy_id=p.policy_id, asset_id=p.asset_id, end_date=p.end_date),
                    }
                )
            elif days_left <= window_days:
                p.status = PolicyStatus.PENDING_RENEWAL
                notices.append(
                    {
                        "policy_id": p.policy_id,
                        "level": "polite",
                        "message": t(
                            "renewal_notice",
                            lang,
                            policy_id=p.policy_id,
                            asset_id=p.asset_id,
                            days=days_left,
                            end_date=p.end_date,
                        ),
                    }
                )
        return notices
