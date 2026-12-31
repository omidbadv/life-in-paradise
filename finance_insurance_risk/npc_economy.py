"""NPC household/business insurance decisions, economy integration, and employment roles."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional

from .hooks import AssetDomainHooks, EconomyHook
from .i18n import ROLE_LABELS, normalize_lang
from .models import (
    AgentBroker,
    AgentRole,
    Insurer,
    NPCProfile,
    Policy,
)
from .money import ZERO, money, ratio
from .risk_reinsurance import calculate_risk_score, calculate_solvency_ratio
from .underwriting import UnderwritingService


@dataclass
class NPCDecision:
    npc_id: str
    purchased: bool
    policy_id: Optional[str]
    insurer_id: Optional[str]
    reason: str
    premium: Decimal = ZERO


class NPCEconomyService:
    """Drives NPC insurance purchases, job roles, and economic sector hooks."""

    def __init__(
        self,
        *,
        underwriting: UnderwritingService,
        economy_hook: Optional[EconomyHook] = None,
        asset_hooks: Optional[AssetDomainHooks] = None,
    ) -> None:
        self.underwriting = underwriting
        self.economy_hook = economy_hook
        self.asset_hooks = asset_hooks or AssetDomainHooks()

    def decide_and_purchase(
        self,
        npc: NPCProfile,
        *,
        start_date: str = "2026-01-01",
    ) -> NPCDecision:
        """Household or business decides whether to buy coverage based on income, assets, and risk."""
        deductible = money(npc.asset_value * Decimal("0.0500"))
        offers = self.underwriting.compare_offers(
            insurance_type=npc.insurance_type,
            coverage_amount=npc.asset_value,
            deductible=deductible,
            geo=npc.geo,
        )
        if not offers:
            return NPCDecision(
                npc_id=npc.npc_id,
                purchased=False,
                policy_id=None,
                insurer_id=None,
                reason="No active insurers offer this coverage type",
            )

        best = offers[0]
        # Affordability cap: households spend up to 8% of income; businesses up to 15%
        cap_ratio = Decimal("0.1500") if npc.kind == "business" else Decimal("0.0800")
        max_budget = money(npc.annual_income * cap_ratio)

        risk_score = calculate_risk_score(
            insurance_type=npc.insurance_type,
            geo=npc.geo,
            climate_hook=self.underwriting.climate_hook,
            economy_hook=self.economy_hook,
        )

        # High risk raises willingness to spend slightly
        effective_budget = money(max_budget * (Decimal("0.9000") + (risk_score * Decimal("0.2000"))))

        if best.annual_premium > effective_budget and npc.risk_tolerance > Decimal("0.7000"):
            return NPCDecision(
                npc_id=npc.npc_id,
                purchased=False,
                policy_id=None,
                insurer_id=None,
                reason=f"Premium {best.annual_premium} exceeds budget {effective_budget}",
            )

        if self.underwriting.banking_hook:
            bal = self.underwriting.banking_hook.get_balance(npc.bank_account_id)
            if bal < best.annual_premium:
                return NPCDecision(
                    npc_id=npc.npc_id,
                    purchased=False,
                    policy_id=None,
                    insurer_id=None,
                    reason=f"Insufficient account balance {bal} for premium {best.annual_premium}",
                )

        policy = self.underwriting.purchase_policy(
            owner_id=npc.npc_id,
            owner_bank_account_id=npc.bank_account_id,
            insurer_id=best.insurer_id,
            asset_id=npc.asset_id,
            insurance_type=npc.insurance_type,
            geo=npc.geo,
            coverage_amount=npc.asset_value,
            deductible=deductible,
            start_date=start_date,
        )
        return NPCDecision(
            npc_id=npc.npc_id,
            purchased=True,
            policy_id=policy.policy_id,
            insurer_id=best.insurer_id,
            reason="Selected best price/service offer",
            premium=policy.annual_premium,
        )

    def apply_post_catastrophe_repricing_impact(
        self,
        insurers: Dict[str, Insurer],
        policies: Dict[str, Policy],
    ) -> Dict[str, Dict[str, str]]:
        """Summarize post-catastrophe pricing multiplier & solvency impact per insurer."""
        pol_list = list(policies.values())
        summary: Dict[str, Dict[str, str]] = {}
        for ins_id, ins in insurers.items():
            solv = calculate_solvency_ratio(ins, pol_list)
            summary[ins_id] = {
                "price_multiplier": format(ratio(ins.price_multiplier), "f"),
                "solvency_ratio": format(solv, "f"),
                "active": str(ins.active),
                "bankrupt": str(ins.bankrupt),
            }
        return summary

    @staticmethod
    def list_job_roles(lang: str = "en") -> List[Dict[str, str]]:
        code = normalize_lang(lang)
        return [
            {"role": role.value, "label": ROLE_LABELS[role.value][code]}
            for role in AgentRole
        ]

    def hire_employee(
        self,
        *,
        staff_id: str,
        name: str,
        role: AgentRole,
        insurer_id: str,
        branch_id: Optional[str] = None,
        license_number: str = "",
        commission_rate: Decimal = Decimal("0.0800"),
    ) -> AgentBroker:
        member = AgentBroker(
            staff_id=staff_id,
            name=name,
            role=role,
            insurer_id=insurer_id,
            branch_id=branch_id,
            license_number=license_number or f"LIC-{staff_id.upper()}",
            licensed=True,
            commission_rate=commission_rate,
        )
        return self.underwriting.register_staff(member)
