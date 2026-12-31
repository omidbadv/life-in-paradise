"""Section D: Fictional Disaster Economics with strict Decimal accounting."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List

from .disasters import DisasterEvent
from .models import D, q2


@dataclass
class DisasterEconomicImpact:
    """All monetary figures are strictly fictional in-world Decimal credits."""

    event_id: str
    damage_cost: Decimal
    production_disruption_pct: float
    goods_supply_shift_pct: float
    service_price_spike_pct: float
    infrastructure_repair_cost: Decimal
    reconstruction_budget: Decimal
    government_relief_grant: Decimal
    contractor_contract_value: Decimal
    insurance_payout: Decimal
    insurance_premium_shift_pct: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "damage_cost": str(q2(self.damage_cost)),
            "production_disruption_pct": round(self.production_disruption_pct, 2),
            "goods_supply_shift_pct": round(self.goods_supply_shift_pct, 2),
            "service_price_spike_pct": round(self.service_price_spike_pct, 2),
            "infrastructure_repair_cost": str(q2(self.infrastructure_repair_cost)),
            "reconstruction_budget": str(q2(self.reconstruction_budget)),
            "government_relief_grant": str(q2(self.government_relief_grant)),
            "contractor_contract_value": str(q2(self.contractor_contract_value)),
            "insurance_payout": str(q2(self.insurance_payout)),
            "insurance_premium_shift_pct": round(self.insurance_premium_shift_pct, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DisasterEconomicImpact":
        return cls(
            event_id=str(data["event_id"]),
            damage_cost=D(data["damage_cost"]),
            production_disruption_pct=float(data["production_disruption_pct"]),
            goods_supply_shift_pct=float(data["goods_supply_shift_pct"]),
            service_price_spike_pct=float(data["service_price_spike_pct"]),
            infrastructure_repair_cost=D(data["infrastructure_repair_cost"]),
            reconstruction_budget=D(data["reconstruction_budget"]),
            government_relief_grant=D(data["government_relief_grant"]),
            contractor_contract_value=D(data["contractor_contract_value"]),
            insurance_payout=D(data["insurance_payout"]),
            insurance_premium_shift_pct=float(data["insurance_premium_shift_pct"]),
        )


class DisasterEconomyEngine:
    """Computes fictional Decimal damage, repair, grant, contract, and insurance impacts."""

    def __init__(self, disaster_reserve_fund: Decimal = D("18000000.00")) -> None:
        self.disaster_reserve_fund: Decimal = q2(disaster_reserve_fund)
        self.total_damage_recorded: Decimal = D("0.00")
        self.total_grants_disbursed: Decimal = D("0.00")
        self.total_contracts_signed: Decimal = D("0.00")
        self.total_insurance_payouts: Decimal = D("0.00")
        self.sustainability_investments: Decimal = D("0.00")
        self.impacts: List[DisasterEconomicImpact] = []

    def assess_event(self, event: DisasterEvent, insured_ratio: Decimal = D("0.35")) -> DisasterEconomicImpact:
        damage = q2(event.economic_impact_cost)
        prod_disruption = min(65.0, event.severity * 0.52)
        supply_shift = -min(45.0, event.severity * 0.36)
        price_spike = min(40.0, event.severity * 0.30)

        repair_cost = q2(damage * D("0.62"))
        recon_budget = q2(repair_cost * D("1.15"))
        grant = q2(min(self.disaster_reserve_fund, recon_budget * D("0.40")))
        contract_val = q2(recon_budget * D("0.78"))
        ins_payout = q2(damage * insured_ratio)
        ins_shift_pct = round(min(22.0, event.severity * 0.18), 2)

        self.disaster_reserve_fund = q2(max(Decimal("0.00"), self.disaster_reserve_fund - grant))
        self.total_damage_recorded = q2(self.total_damage_recorded + damage)
        self.total_grants_disbursed = q2(self.total_grants_disbursed + grant)
        self.total_contracts_signed = q2(self.total_contracts_signed + contract_val)
        self.total_insurance_payouts = q2(self.total_insurance_payouts + ins_payout)

        impact = DisasterEconomicImpact(
            event_id=event.event_id,
            damage_cost=damage,
            production_disruption_pct=round(prod_disruption, 2),
            goods_supply_shift_pct=round(supply_shift, 2),
            service_price_spike_pct=round(price_spike, 2),
            infrastructure_repair_cost=repair_cost,
            reconstruction_budget=recon_budget,
            government_relief_grant=grant,
            contractor_contract_value=contract_val,
            insurance_payout=ins_payout,
            insurance_premium_shift_pct=ins_shift_pct,
        )
        self.impacts.append(impact)
        return impact

    def record_sustainability_investment(self, amount: Decimal) -> Decimal:
        amt = q2(amount)
        self.sustainability_investments = q2(self.sustainability_investments + amt)
        return self.sustainability_investments

    def generate_report(self) -> Dict[str, Any]:
        return {
            "fictional_currency": "CREDITS",
            "events_assessed": len(self.impacts),
            "disaster_reserve_fund": str(q2(self.disaster_reserve_fund)),
            "total_damage_recorded": str(q2(self.total_damage_recorded)),
            "total_grants_disbursed": str(q2(self.total_grants_disbursed)),
            "total_contracts_signed": str(q2(self.total_contracts_signed)),
            "total_insurance_payouts": str(q2(self.total_insurance_payouts)),
            "sustainability_investments": str(q2(self.sustainability_investments)),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "disaster_reserve_fund": str(q2(self.disaster_reserve_fund)),
            "total_damage_recorded": str(q2(self.total_damage_recorded)),
            "total_grants_disbursed": str(q2(self.total_grants_disbursed)),
            "total_contracts_signed": str(q2(self.total_contracts_signed)),
            "total_insurance_payouts": str(q2(self.total_insurance_payouts)),
            "sustainability_investments": str(q2(self.sustainability_investments)),
            "impacts": [i.to_dict() for i in self.impacts],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self.disaster_reserve_fund = D(data.get("disaster_reserve_fund", "18000000.00"))
        self.total_damage_recorded = D(data.get("total_damage_recorded", "0"))
        self.total_grants_disbursed = D(data.get("total_grants_disbursed", "0"))
        self.total_contracts_signed = D(data.get("total_contracts_signed", "0"))
        self.total_insurance_payouts = D(data.get("total_insurance_payouts", "0"))
        self.sustainability_investments = D(data.get("sustainability_investments", "0"))
        self.impacts = [DisasterEconomicImpact.from_dict(x) for x in data.get("impacts", [])]
