"""Economic Diversity engine using Decimal for all wages, housing, living cost, FX, and GDP metrics."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional

from .models import Country, EconomicArchetype, quantize_money, to_decimal
from .registry import CountryRegistry


@dataclass(frozen=True)
class EconomicComparison:
    base_country_id: str
    target_country_id: str
    cost_of_living_ratio: Decimal
    salary_usd_diff: Decimal
    housing_price_usd_diff: Decimal
    service_cost_usd_diff: Decimal
    affordability_ratio_base: Decimal
    affordability_ratio_target: Decimal
    gdp_diff_billions_usd: Decimal


class EconomyAnalyzer:
    """Compares sovereign economies across all 7 archetypes with exact Decimal arithmetic."""

    ALL_ARCHETYPES: tuple[EconomicArchetype, ...] = (
        EconomicArchetype.INDUSTRIAL,
        EconomicArchetype.AGRICULTURAL,
        EconomicArchetype.TOURISM,
        EconomicArchetype.TRADE,
        EconomicArchetype.TECHNOLOGY,
        EconomicArchetype.SERVICES,
        EconomicArchetype.MIXED,
    )

    def __init__(self, registry: CountryRegistry) -> None:
        self.registry = registry

    def countries_by_archetype(self, archetype: EconomicArchetype | str) -> List[Country]:
        target = archetype if isinstance(archetype, EconomicArchetype) else EconomicArchetype(str(archetype).lower())
        return [c for c in self.registry.all_countries() if c.economy.archetype == target]

    def archetype_coverage(self) -> Dict[str, List[str]]:
        coverage: Dict[str, List[str]] = {a.value: [] for a in self.ALL_ARCHETYPES}
        for country in self.registry.all_countries():
            coverage[country.economy.archetype.value].append(country.country_id)
        return coverage

    def convert_currency(
        self,
        amount: Decimal | str | int,
        from_country_id: str,
        to_country_id: str,
    ) -> Decimal:
        """Convert monetary amount using Decimal FX rates via USD pivot."""
        amt = to_decimal(amount)
        src = self.registry.require(from_country_id).economy
        dst = self.registry.require(to_country_id).economy
        usd_value = amt * src.fx_to_usd
        converted = usd_value / dst.fx_to_usd
        return quantize_money(converted)

    def housing_years_of_salary(self, country_id: str) -> Decimal:
        econ = self.registry.require(country_id).economy
        annual_salary = econ.average_monthly_salary_usd * Decimal("12")
        if annual_salary <= 0:
            raise ValueError(f"Non-positive annual salary for {country_id}")
        return quantize_money(econ.average_housing_price_usd / annual_salary)

    def compare(self, base_country_id: str, target_country_id: str) -> EconomicComparison:
        base = self.registry.require(base_country_id).economy
        target = self.registry.require(target_country_id).economy
        col_ratio = quantize_money(target.cost_of_living_index / base.cost_of_living_index)
        salary_diff = quantize_money(target.average_monthly_salary_usd - base.average_monthly_salary_usd)
        housing_diff = quantize_money(target.average_housing_price_usd - base.average_housing_price_usd)
        service_diff = quantize_money(target.average_service_cost_usd - base.average_service_cost_usd)
        gdp_diff = quantize_money(target.gdp_billions_usd - base.gdp_billions_usd)
        return EconomicComparison(
            base_country_id=base_country_id,
            target_country_id=target_country_id,
            cost_of_living_ratio=col_ratio,
            salary_usd_diff=salary_diff,
            housing_price_usd_diff=housing_diff,
            service_cost_usd_diff=service_diff,
            affordability_ratio_base=self.housing_years_of_salary(base_country_id),
            affordability_ratio_target=self.housing_years_of_salary(target_country_id),
            gdp_diff_billions_usd=gdp_diff,
        )

    def rank_by_metric(self, metric: str, descending: bool = True) -> List[tuple[str, Decimal]]:
        valid = {
            "cost_of_living_index": lambda e: e.cost_of_living_index,
            "average_monthly_salary_usd": lambda e: e.average_monthly_salary_usd,
            "average_housing_price_usd": lambda e: e.average_housing_price_usd,
            "average_service_cost_usd": lambda e: e.average_service_cost_usd,
            "gdp_billions_usd": lambda e: e.gdp_billions_usd,
            "population_density_per_km2": lambda e: e.population_density_per_km2,
        }
        if metric not in valid:
            raise ValueError(f"Unsupported economic metric: {metric!r}")
        getter = valid[metric]
        pairs = [(c.country_id, getter(c.economy)) for c in self.registry.all_countries()]
        pairs.sort(key=lambda item: item[1], reverse=descending)
        return pairs

    def capacity_snapshot(self, country_id: str) -> Dict[str, object]:
        econ = self.registry.require(country_id).economy
        return {
            "country_id": country_id,
            "archetype": econ.archetype.value,
            "job_availability_index": econ.job_availability_index,
            "education_capacity_index": econ.education_capacity_index,
            "healthcare_capacity_index": econ.healthcare_capacity_index,
            "population_density_per_km2": str(econ.population_density_per_km2),
        }
