"""Section F: Clean Energy, Fictional Emissions Index, Incentives & Energy Mix Transition.

All emissions indices, cost benchmarks, and government incentives are strictly fictional game data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .power_plants import PLANT_SPECS, PlantType, PowerPlant, RENEWABLE_PLANT_TYPES
from .types_and_decimal import clamp_decimal, dec_str, q_energy, q_money, q_ratio, to_decimal


# Fictional government clean-energy incentive per MWh generated (game currency)
FICTIONAL_INCENTIVE_PER_MWH: Dict[PlantType, Decimal] = {
    PlantType.SOLAR: Decimal("18.50"),
    PlantType.WIND: Decimal("17.00"),
    PlantType.HYDROELECTRIC: Decimal("9.50"),
    PlantType.GEOTHERMAL: Decimal("14.00"),
    PlantType.BIOMASS: Decimal("7.50"),
    PlantType.ENERGY_STORAGE: Decimal("6.00"),
    PlantType.GAS: Decimal("0.00"),
    PlantType.THERMAL: Decimal("0.00"),
}


def source_cost_comparison() -> List[Dict[str, str]]:
    """Compare fictional cost per MWh (fuel + amortized fixed maintenance) and efficiency."""
    rows: List[Dict[str, str]] = []
    for ptype in PlantType:
        spec = PLANT_SPECS[ptype]
        # Amortized fixed maintenance per MWh assuming ~720h/month at 65% avg factor
        est_mwh_per_mw_month = Decimal("720") * Decimal("0.65")
        maint_per_mwh = q_money(spec.fixed_maintenance_per_mw_month / est_mwh_per_mw_month)
        total_opex_per_mwh = q_money(spec.fuel_cost_per_mwh + maint_per_mwh)
        rows.append(
            {
                "plant_type": ptype.value,
                "name_en": spec.display_name_en,
                "name_fa": spec.display_name_fa,
                "is_renewable": str(spec.is_renewable),
                "efficiency": dec_str(spec.default_efficiency),
                "fuel_cost_per_mwh": dec_str(spec.fuel_cost_per_mwh),
                "maintenance_per_mwh_est": dec_str(maint_per_mwh),
                "total_opex_per_mwh": dec_str(total_opex_per_mwh),
                "emissions_index_per_mwh": dec_str(spec.emissions_index_per_mwh),
                "fictional_incentive_per_mwh": dec_str(FICTIONAL_INCENTIVE_PER_MWH[ptype]),
            }
        )
    return rows


def calculate_fictional_incentive(plant: PowerPlant, generated_mwh: Any) -> Decimal:
    """Calculate fictional government clean-energy incentive in Decimal game currency."""
    rate = FICTIONAL_INCENTIVE_PER_MWH.get(plant.plant_type, Decimal("0.00"))
    return q_money(to_decimal(generated_mwh) * rate)


def evaluate_energy_mix(
    generation_by_plant_mwh: Dict[str, Decimal],
    plants: Dict[str, PowerPlant],
    reduction_program_bonus: Decimal = Decimal("0.0000"),
) -> Dict[str, Any]:
    """Compute renewable share %, weighted fictional emissions index, and environmental quality."""
    total_mwh = Decimal("0.000")
    renewable_mwh = Decimal("0.000")
    total_emissions_units = Decimal("0.0000")
    breakdown_by_type: Dict[str, Decimal] = {}

    for pid, mwh_raw in generation_by_plant_mwh.items():
        mwh = q_energy(max(Decimal("0"), to_decimal(mwh_raw)))
        plant = plants.get(pid)
        if plant is None or mwh <= Decimal("0"):
            continue
        spec = PLANT_SPECS[plant.plant_type]
        total_mwh += mwh
        if plant.plant_type in RENEWABLE_PLANT_TYPES:
            renewable_mwh += mwh
        total_emissions_units += mwh * spec.emissions_index_per_mwh
        key = plant.plant_type.value
        breakdown_by_type[key] = q_energy(breakdown_by_type.get(key, Decimal("0")) + mwh)

    if total_mwh <= Decimal("0"):
        return {
            "total_mwh": "0.000",
            "renewable_mwh": "0.000",
            "renewable_share_percent": "0.0000",
            "emissions_index_avg": "0.0000",
            "environmental_quality_score": "100.0000",
            "breakdown_by_type": {},
        }

    renewable_share = q_ratio((renewable_mwh / total_mwh) * Decimal("100"))
    avg_emissions = q_ratio(total_emissions_units / total_mwh)
    # Apply emissions reduction program factor (capped at 40% reduction)
    eff_reduction = clamp_decimal(reduction_program_bonus, Decimal("0"), Decimal("0.40"))
    adjusted_emissions = q_ratio(avg_emissions * (Decimal("1") - eff_reduction))
    # Map fictional emissions index (0..820) to environmental quality score (0..100)
    quality = q_ratio(
        clamp_decimal(
            Decimal("100") - (adjusted_emissions / Decimal("8.2")),
            Decimal("0"),
            Decimal("100"),
        )
    )
    return {
        "total_mwh": dec_str(q_energy(total_mwh)),
        "renewable_mwh": dec_str(q_energy(renewable_mwh)),
        "renewable_share_percent": dec_str(renewable_share),
        "emissions_index_avg": dec_str(adjusted_emissions),
        "environmental_quality_score": dec_str(quality),
        "breakdown_by_type": {k: dec_str(v) for k, v in sorted(breakdown_by_type.items())},
    }


@dataclass
class CleanEnergyTracker:
    """Tracks clean energy investments, emissions reduction programs, and mix transitions."""

    clean_investment_total: Decimal = Decimal("0.00")
    incentives_disbursed_total: Decimal = Decimal("0.00")
    reduction_programs: List[Dict[str, str]] = field(default_factory=list)
    transition_history: List[Dict[str, str]] = field(default_factory=list)

    @property
    def active_reduction_bonus(self) -> Decimal:
        total = sum(
            (to_decimal(p["reduction_ratio"]) for p in self.reduction_programs),
            Decimal("0.0000"),
        )
        return q_ratio(clamp_decimal(total, Decimal("0"), Decimal("0.40")))

    def invest_clean_energy(self, amount: Any, note: str = "renewable_expansion") -> Decimal:
        amt = q_money(amount)
        if amt <= Decimal("0"):
            raise ValueError("Investment amount must be positive")
        self.clean_investment_total = q_money(self.clean_investment_total + amt)
        return amt

    def enroll_reduction_program(self, program_name: str, reduction_ratio: Any) -> Decimal:
        ratio = q_ratio(clamp_decimal(to_decimal(reduction_ratio), Decimal("0"), Decimal("0.25")))
        self.reduction_programs.append(
            {"name": program_name, "reduction_ratio": dec_str(ratio)}
        )
        return self.active_reduction_bonus

    def record_incentive_disbursed(self, amount: Any) -> Decimal:
        amt = q_money(amount)
        self.incentives_disbursed_total = q_money(self.incentives_disbursed_total + amt)
        return amt

    def record_snapshot(self, period_label: str, mix_report: Dict[str, Any]) -> None:
        self.transition_history.append(
            {
                "period": period_label,
                "renewable_share_percent": str(mix_report.get("renewable_share_percent", "0")),
                "emissions_index_avg": str(mix_report.get("emissions_index_avg", "0")),
                "environmental_quality_score": str(
                    mix_report.get("environmental_quality_score", "100")
                ),
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "clean_investment_total": dec_str(self.clean_investment_total),
            "incentives_disbursed_total": dec_str(self.incentives_disbursed_total),
            "reduction_programs": list(self.reduction_programs),
            "transition_history": list(self.transition_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CleanEnergyTracker":
        return cls(
            clean_investment_total=q_money(data.get("clean_investment_total", "0")),
            incentives_disbursed_total=q_money(data.get("incentives_disbursed_total", "0")),
            reduction_programs=list(data.get("reduction_programs", [])),
            transition_history=list(data.get("transition_history", [])),
        )
