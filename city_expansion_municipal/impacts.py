"""Section F: Economy & Population Impact (Jobs, Land Values, Rents, Migration, Cost-of-Living, Before/After)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .types import D, LocalizedText, RealEstateMarketAdapter, decimal_to_str, money, quantize_pct


@dataclass
class NeighborhoodMetricsSnapshot:
    """Point-in-time economic and demographic metrics for a neighborhood."""

    neighborhood_id: str
    label: str
    land_value_per_sqm: Decimal
    avg_monthly_rent: Decimal
    cost_of_living_index: Decimal
    population: int
    housing_capacity: int
    housing_demand_index: Decimal
    construction_jobs: int
    permanent_jobs: int
    commercial_activity_index: Decimal
    transit_demand_per_hour: int
    service_capacity_score: Decimal  # 0..100

    def __post_init__(self) -> None:
        self.land_value_per_sqm = money(self.land_value_per_sqm)
        self.avg_monthly_rent = money(self.avg_monthly_rent)
        self.cost_of_living_index = quantize_pct(self.cost_of_living_index)
        self.housing_demand_index = quantize_pct(self.housing_demand_index)
        self.commercial_activity_index = quantize_pct(self.commercial_activity_index)
        self.service_capacity_score = quantize_pct(self.service_capacity_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "neighborhood_id": self.neighborhood_id,
            "label": self.label,
            "land_value_per_sqm": decimal_to_str(self.land_value_per_sqm),
            "avg_monthly_rent": decimal_to_str(self.avg_monthly_rent),
            "cost_of_living_index": decimal_to_str(self.cost_of_living_index),
            "population": self.population,
            "housing_capacity": self.housing_capacity,
            "housing_demand_index": decimal_to_str(self.housing_demand_index),
            "construction_jobs": self.construction_jobs,
            "permanent_jobs": self.permanent_jobs,
            "commercial_activity_index": decimal_to_str(self.commercial_activity_index),
            "transit_demand_per_hour": self.transit_demand_per_hour,
            "service_capacity_score": decimal_to_str(self.service_capacity_score),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NeighborhoodMetricsSnapshot":
        return cls(
            neighborhood_id=str(data["neighborhood_id"]),
            label=str(data["label"]),
            land_value_per_sqm=money(data["land_value_per_sqm"]),
            avg_monthly_rent=money(data["avg_monthly_rent"]),
            cost_of_living_index=quantize_pct(data["cost_of_living_index"]),
            population=int(data["population"]),
            housing_capacity=int(data["housing_capacity"]),
            housing_demand_index=quantize_pct(data["housing_demand_index"]),
            construction_jobs=int(data["construction_jobs"]),
            permanent_jobs=int(data["permanent_jobs"]),
            commercial_activity_index=quantize_pct(data["commercial_activity_index"]),
            transit_demand_per_hour=int(data["transit_demand_per_hour"]),
            service_capacity_score=quantize_pct(data["service_capacity_score"]),
        )


@dataclass
class BeforeAfterReport:
    """Measurable before-vs-after development impact report."""

    neighborhood_id: str
    before: NeighborhoodMetricsSnapshot
    after: NeighborhoodMetricsSnapshot
    land_value_delta: Decimal
    rent_delta: Decimal
    cost_of_living_delta: Decimal
    population_delta: int
    total_jobs_delta: int
    service_capacity_delta: Decimal
    summary: LocalizedText

    def to_dict(self) -> Dict[str, Any]:
        return {
            "neighborhood_id": self.neighborhood_id,
            "before": self.before.to_dict(),
            "after": self.after.to_dict(),
            "land_value_delta": decimal_to_str(self.land_value_delta),
            "rent_delta": decimal_to_str(self.rent_delta),
            "cost_of_living_delta": decimal_to_str(self.cost_of_living_delta),
            "population_delta": self.population_delta,
            "total_jobs_delta": self.total_jobs_delta,
            "service_capacity_delta": decimal_to_str(self.service_capacity_delta),
            "summary": self.summary.to_dict(),
        }


class ImpactAnalyzer:
    """Applies development impacts and produces before-vs-after bilingual reports."""

    def __init__(self) -> None:
        self.snapshots: Dict[str, List[NeighborhoodMetricsSnapshot]] = {}
        self.current: Dict[str, NeighborhoodMetricsSnapshot] = {}

    def initialize_neighborhood(self, snapshot: NeighborhoodMetricsSnapshot) -> None:
        self.current[snapshot.neighborhood_id] = snapshot
        self.snapshots[snapshot.neighborhood_id] = [
            NeighborhoodMetricsSnapshot.from_dict(snapshot.to_dict())
        ]

    def apply_project_impact(
        self,
        neighborhood_id: str,
        label: str,
        land_value_delta: Decimal = Decimal("0.00"),
        rent_delta: Decimal = Decimal("0.00"),
        cost_of_living_delta: Decimal = Decimal("0.00"),
        migration_population: int = 0,
        new_housing_units: int = 0,
        construction_jobs_added: int = 0,
        permanent_jobs_added: int = 0,
        commercial_boost: Decimal = Decimal("0.00"),
        service_capacity_boost: Decimal = Decimal("0.00"),
        market_adapter: Optional[RealEstateMarketAdapter] = None,
    ) -> NeighborhoodMetricsSnapshot:
        cur = self.current[neighborhood_id]
        lv_d = money(land_value_delta)
        rent_d = money(rent_delta)
        col_d = quantize_pct(cost_of_living_delta)
        comm_d = quantize_pct(commercial_boost)
        svc_d = quantize_pct(service_capacity_boost)

        new_pop = max(0, cur.population + migration_population)
        new_cap = max(0, cur.housing_capacity + new_housing_units)
        # Housing demand index rises with migration, eases slightly with new supply
        demand_shift = quantize_pct(D(migration_population) * D("0.04") - D(new_housing_units) * D("0.06"))
        new_demand = quantize_pct(max(D("10.00"), cur.housing_demand_index + demand_shift))
        new_transit = max(0, int((D(new_pop) * D("0.18")).to_integral_value()))
        new_svc = quantize_pct(min(D("100.00"), max(D("0.00"), cur.service_capacity_score + svc_d)))

        updated = NeighborhoodMetricsSnapshot(
            neighborhood_id=neighborhood_id,
            label=label,
            land_value_per_sqm=money(max(Decimal("0.00"), cur.land_value_per_sqm + lv_d)),
            avg_monthly_rent=money(max(Decimal("0.00"), cur.avg_monthly_rent + rent_d)),
            cost_of_living_index=quantize_pct(max(Decimal("50.00"), cur.cost_of_living_index + col_d)),
            population=new_pop,
            housing_capacity=new_cap,
            housing_demand_index=new_demand,
            construction_jobs=max(0, cur.construction_jobs + construction_jobs_added),
            permanent_jobs=max(0, cur.permanent_jobs + permanent_jobs_added),
            commercial_activity_index=quantize_pct(max(Decimal("0.00"), cur.commercial_activity_index + comm_d)),
            transit_demand_per_hour=new_transit,
            service_capacity_score=new_svc,
        )
        self.current[neighborhood_id] = updated
        self.snapshots[neighborhood_id].append(
            NeighborhoodMetricsSnapshot.from_dict(updated.to_dict())
        )
        if market_adapter is not None:
            if lv_d != Decimal("0.00"):
                market_adapter.apply_land_value_change(neighborhood_id, lv_d)
            if rent_d != Decimal("0.00"):
                market_adapter.apply_rent_change(neighborhood_id, rent_d)
        return updated

    def before_after_report(self, neighborhood_id: str) -> BeforeAfterReport:
        history = self.snapshots[neighborhood_id]
        before = history[0]
        after = history[-1]
        lv_d = money(after.land_value_per_sqm - before.land_value_per_sqm)
        rent_d = money(after.avg_monthly_rent - before.avg_monthly_rent)
        col_d = quantize_pct(after.cost_of_living_index - before.cost_of_living_index)
        pop_d = after.population - before.population
        jobs_before = before.construction_jobs + before.permanent_jobs
        jobs_after = after.construction_jobs + after.permanent_jobs
        jobs_d = jobs_after - jobs_before
        svc_d = quantize_pct(after.service_capacity_score - before.service_capacity_score)

        summary = LocalizedText(
            en=(
                f"Neighborhood {neighborhood_id}: land value {before.land_value_per_sqm} -> {after.land_value_per_sqm} "
                f"({lv_d:+}), rent {before.avg_monthly_rent} -> {after.avg_monthly_rent} ({rent_d:+}), "
                f"pop {before.population} -> {after.population} ({pop_d:+}), "
                f"jobs +{jobs_d}, service score {before.service_capacity_score} -> {after.service_capacity_score}."
            ),
            fa=(
                f"محله {neighborhood_id}: ارزش زمین {before.land_value_per_sqm} ← {after.land_value_per_sqm} "
                f"({lv_d:+})، اجاره {before.avg_monthly_rent} ← {after.avg_monthly_rent} ({rent_d:+})، "
                f"جمعیت {before.population} ← {after.population} ({pop_d:+})، "
                f"اشتغال +{jobs_d}، امتیاز خدمات {before.service_capacity_score} ← {after.service_capacity_score}."
            ),
        )
        return BeforeAfterReport(
            neighborhood_id=neighborhood_id,
            before=before,
            after=after,
            land_value_delta=lv_d,
            rent_delta=rent_d,
            cost_of_living_delta=col_d,
            population_delta=pop_d,
            total_jobs_delta=jobs_d,
            service_capacity_delta=svc_d,
            summary=summary,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshots": {
                k: [s.to_dict() for s in v] for k, v in self.snapshots.items()
            },
            "current": {k: v.to_dict() for k, v in self.current.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImpactAnalyzer":
        ia = cls()
        ia.snapshots = {
            k: [NeighborhoodMetricsSnapshot.from_dict(s) for s in v]
            for k, v in data.get("snapshots", {}).items()
        }
        ia.current = {
            k: NeighborhoodMetricsSnapshot.from_dict(v)
            for k, v in data.get("current", {}).items()
        }
        return ia
