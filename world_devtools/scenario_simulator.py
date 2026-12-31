"""Sandboxed Multi-Year Scenario Simulator (Section 47).

Runs isolated deep-copy simulations so the real player save is NEVER mutated.
Supports all 8 scenarios:
- population_growth
- economic_recession
- industrial_expansion
- resource_shortage
- transit_expansion
- mass_migration
- tourism_boom
- housing_expansion

Uses ``Decimal`` for all economic metrics and exports structured scenario reports.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .content_packs import SCHEMA_VERSION, normalize_world_data, to_decimal

Q2 = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Q2, rounding=ROUND_HALF_UP)


SCENARIO_NAMES: Tuple[str, ...] = (
    "population_growth",
    "economic_recession",
    "industrial_expansion",
    "resource_shortage",
    "transit_expansion",
    "mass_migration",
    "tourism_boom",
    "housing_expansion",
)

# Per-year multiplicative factors (Decimal strings for exact precision)
SCENARIO_MODIFIERS: Dict[str, Dict[str, str]] = {
    "baseline": {
        "pop_factor": "1.01",
        "gdp_factor": "1.02",
        "production_factor": "1.02",
        "consumption_factor": "1.01",
        "housing_factor": "1.01",
        "tourism_factor": "1.01",
        "transit_factor": "1.00",
        "infra_health_delta": "0.00",
        "unemployment_delta": "0.00",
    },
    "population_growth": {
        "pop_factor": "1.06",
        "gdp_factor": "1.03",
        "production_factor": "1.03",
        "consumption_factor": "1.05",
        "housing_factor": "1.02",
        "tourism_factor": "1.01",
        "transit_factor": "1.01",
        "infra_health_delta": "-0.01",
        "unemployment_delta": "0.30",
    },
    "economic_recession": {
        "pop_factor": "0.99",
        "gdp_factor": "0.93",
        "production_factor": "0.92",
        "consumption_factor": "0.94",
        "housing_factor": "1.00",
        "tourism_factor": "0.92",
        "transit_factor": "0.98",
        "infra_health_delta": "-0.02",
        "unemployment_delta": "1.80",
    },
    "industrial_expansion": {
        "pop_factor": "1.03",
        "gdp_factor": "1.07",
        "production_factor": "1.12",
        "consumption_factor": "1.06",
        "housing_factor": "1.02",
        "tourism_factor": "0.99",
        "transit_factor": "1.03",
        "infra_health_delta": "-0.015",
        "unemployment_delta": "-0.90",
    },
    "resource_shortage": {
        "pop_factor": "0.995",
        "gdp_factor": "0.96",
        "production_factor": "0.88",
        "consumption_factor": "0.95",
        "housing_factor": "1.00",
        "tourism_factor": "0.97",
        "transit_factor": "0.96",
        "infra_health_delta": "-0.03",
        "unemployment_delta": "1.10",
    },
    "transit_expansion": {
        "pop_factor": "1.025",
        "gdp_factor": "1.045",
        "production_factor": "1.04",
        "consumption_factor": "1.03",
        "housing_factor": "1.03",
        "tourism_factor": "1.05",
        "transit_factor": "1.15",
        "infra_health_delta": "0.01",
        "unemployment_delta": "-0.45",
    },
    "mass_migration": {
        "pop_factor": "1.11",
        "gdp_factor": "1.02",
        "production_factor": "1.04",
        "consumption_factor": "1.09",
        "housing_factor": "1.01",
        "tourism_factor": "1.00",
        "transit_factor": "1.02",
        "infra_health_delta": "-0.025",
        "unemployment_delta": "1.40",
    },
    "tourism_boom": {
        "pop_factor": "1.02",
        "gdp_factor": "1.06",
        "production_factor": "1.03",
        "consumption_factor": "1.07",
        "housing_factor": "1.02",
        "tourism_factor": "1.18",
        "transit_factor": "1.05",
        "infra_health_delta": "-0.005",
        "unemployment_delta": "-0.70",
    },
    "housing_expansion": {
        "pop_factor": "1.04",
        "gdp_factor": "1.035",
        "production_factor": "1.04",
        "consumption_factor": "1.04",
        "housing_factor": "1.14",
        "tourism_factor": "1.02",
        "transit_factor": "1.03",
        "infra_health_delta": "0.005",
        "unemployment_delta": "-0.50",
    },
}


@dataclass
class YearlySnapshot:
    """Single-year aggregated metrics inside a sandboxed simulation run."""

    year_offset: int
    population: int
    housing_capacity: int
    economy_capital: Decimal
    production: Decimal
    consumption: Decimal
    tourism_index_avg: Decimal
    transit_capacity: int
    infra_health_avg: Decimal
    unemployment_rate_pct: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "year_offset": self.year_offset,
            "population": self.population,
            "housing_capacity": self.housing_capacity,
            "economy_capital": str(self.economy_capital),
            "production": str(self.production),
            "consumption": str(self.consumption),
            "tourism_index_avg": str(self.tourism_index_avg),
            "transit_capacity": self.transit_capacity,
            "infra_health_avg": str(self.infra_health_avg),
            "unemployment_rate_pct": str(self.unemployment_rate_pct),
        }


@dataclass
class ScenarioResult:
    """Complete multi-year run result for either baseline or a named scenario."""

    scenario_name: str
    years: int
    snapshots: List[YearlySnapshot] = field(default_factory=list)

    @property
    def final(self) -> YearlySnapshot:
        return self.snapshots[-1]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_name": self.scenario_name,
            "years": self.years,
            "snapshots": [s.to_dict() for s in self.snapshots],
        }


@dataclass
class ScenarioComparison:
    """Baseline vs scenario delta comparison."""

    schema_version: int
    scenario_name: str
    years: int
    baseline: ScenarioResult
    scenario: ScenarioResult
    deltas: Dict[str, str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "scenario_name": self.scenario_name,
            "years": self.years,
            "baseline": self.baseline.to_dict(),
            "scenario": self.scenario.to_dict(),
            "deltas": dict(self.deltas),
        }


def _extract_snapshot(world: Dict[str, Any], year_offset: int, unemp_pct: Decimal) -> YearlySnapshot:
    entities = world["entities"]
    cities = entities["cities"]
    population = sum(int(c.get("population", 0)) for c in cities)
    housing_capacity = sum(int(c.get("housing_capacity", 0)) for c in cities)
    economy_capital = sum((to_decimal(c.get("capital")) for c in entities["companies"]), Decimal("0.00"))
    production = (
        sum((to_decimal(c.get("production")) for c in entities["companies"]), Decimal("0.00"))
        + sum((to_decimal(b.get("production")) for b in entities["businesses"]), Decimal("0.00"))
    )
    consumption = sum((to_decimal(b.get("consumption")) for b in entities["businesses"]), Decimal("0.00"))

    if cities:
        tourism_avg = sum((to_decimal(c.get("tourism_index"), "1.00") for c in cities), Decimal("0.00")) / Decimal(len(cities))
    else:
        tourism_avg = Decimal("1.00")

    transit_capacity = sum(int(t.get("capacity", 0)) for t in entities["transport"])
    if entities["infra"]:
        infra_avg = sum((to_decimal(i.get("health"), "1.00") for i in entities["infra"]), Decimal("0.00")) / Decimal(len(entities["infra"]))
    else:
        infra_avg = Decimal("1.00")

    return YearlySnapshot(
        year_offset=year_offset,
        population=population,
        housing_capacity=housing_capacity,
        economy_capital=_q2(economy_capital),
        production=_q2(production),
        consumption=_q2(consumption),
        tourism_index_avg=_q2(tourism_avg),
        transit_capacity=transit_capacity,
        infra_health_avg=_q2(infra_avg),
        unemployment_rate_pct=_q2(unemp_pct),
    )


def _initial_unemployment(world: Dict[str, Any]) -> Decimal:
    npcs = world["entities"]["npcs"]
    if not npcs:
        return Decimal("0.00")
    unemployed = sum(1 for n in npcs if not n.get("job_id"))
    return _q2((Decimal(unemployed) / Decimal(len(npcs))) * Decimal("100"))


def _run_isolated(raw_world: Dict[str, Any], modifier_key: str, years: int) -> ScenarioResult:
    # Strict deep-copy isolation guarantees the caller's world dict is NEVER mutated.
    sandbox = normalize_world_data(copy.deepcopy(raw_world))
    mods = SCENARIO_MODIFIERS[modifier_key]

    pop_f = Decimal(mods["pop_factor"])
    gdp_f = Decimal(mods["gdp_factor"])
    prod_f = Decimal(mods["production_factor"])
    cons_f = Decimal(mods["consumption_factor"])
    hous_f = Decimal(mods["housing_factor"])
    tour_f = Decimal(mods["tourism_factor"])
    tran_f = Decimal(mods["transit_factor"])
    infra_d = Decimal(mods["infra_health_delta"])
    unemp_d = Decimal(mods["unemployment_delta"])

    unemp_pct = _initial_unemployment(sandbox)
    snapshots = [_extract_snapshot(sandbox, 0, unemp_pct)]

    for yr in range(1, years + 1):
        entities = sandbox["entities"]
        for city in entities["cities"]:
            city["population"] = max(0, int((Decimal(int(city.get("population", 0))) * pop_f).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))
            city["housing_capacity"] = max(0, int((Decimal(int(city.get("housing_capacity", 0))) * hous_f).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))
            city["tourism_index"] = str(_q2(to_decimal(city.get("tourism_index"), "1.00") * tour_f))

        for comp in entities["companies"]:
            comp["capital"] = str(_q2(to_decimal(comp.get("capital")) * gdp_f))
            comp["production"] = str(_q2(to_decimal(comp.get("production")) * prod_f))

        for biz in entities["businesses"]:
            biz["revenue"] = str(_q2(to_decimal(biz.get("revenue")) * gdp_f))
            biz["production"] = str(_q2(to_decimal(biz.get("production")) * prod_f))
            biz["consumption"] = str(_q2(to_decimal(biz.get("consumption")) * cons_f))

        for trn in entities["transport"]:
            trn["capacity"] = max(0, int((Decimal(int(trn.get("capacity", 0))) * tran_f).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))

        for inf in entities["infra"]:
            new_health = to_decimal(inf.get("health"), "1.00") + infra_d
            new_health = max(Decimal("0.00"), min(Decimal("1.00"), new_health))
            inf["health"] = str(_q2(new_health))

        unemp_pct = max(Decimal("0.00"), min(Decimal("100.00"), unemp_pct + unemp_d))
        snapshots.append(_extract_snapshot(sandbox, yr, unemp_pct))

    return ScenarioResult(scenario_name=modifier_key, years=years, snapshots=snapshots)


def run_scenario_simulation(
    raw_world: Dict[str, Any],
    scenario_name: str,
    years: int = 5,
) -> ScenarioComparison:
    """Run baseline vs named scenario in isolated sandboxes and compute deltas."""
    if scenario_name not in SCENARIO_NAMES:
        raise ValueError(
            f"Unknown scenario {scenario_name!r}. Valid options: {', '.join(SCENARIO_NAMES)}"
        )
    if years < 1:
        raise ValueError("years must be >= 1")

    baseline_res = _run_isolated(raw_world, "baseline", years)
    scenario_res = _run_isolated(raw_world, scenario_name, years)

    b_end = baseline_res.final
    s_end = scenario_res.final
    deltas = {
        "population": str(s_end.population - b_end.population),
        "housing_capacity": str(s_end.housing_capacity - b_end.housing_capacity),
        "economy_capital": str(_q2(s_end.economy_capital - b_end.economy_capital)),
        "production": str(_q2(s_end.production - b_end.production)),
        "consumption": str(_q2(s_end.consumption - b_end.consumption)),
        "tourism_index_avg": str(_q2(s_end.tourism_index_avg - b_end.tourism_index_avg)),
        "transit_capacity": str(s_end.transit_capacity - b_end.transit_capacity),
        "infra_health_avg": str(_q2(s_end.infra_health_avg - b_end.infra_health_avg)),
        "unemployment_rate_pct": str(_q2(s_end.unemployment_rate_pct - b_end.unemployment_rate_pct)),
    }

    return ScenarioComparison(
        schema_version=SCHEMA_VERSION,
        scenario_name=scenario_name,
        years=years,
        baseline=baseline_res,
        scenario=scenario_res,
        deltas=deltas,
    )


def save_scenario_report(comparison: ScenarioComparison, path: str | Path) -> Path:
    """Save a scenario comparison report as UTF-8 JSON."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(comparison.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return out
