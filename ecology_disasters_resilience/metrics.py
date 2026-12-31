"""Section L: Live extracted final metrics and Markdown report generator."""

from __future__ import annotations

from typing import Any, Dict, Optional

from .disasters import ALL_DISASTER_TYPES
from .ecosystem_bridge import BRIDGE_LINK_NAMES
from .models import FICTIONAL_SIMULATION_NOTICE, SCHEMA_VERSION
from .simulation import EcologyResilienceSimulation


def extract_live_metrics(
    sim: EcologyResilienceSimulation,
    test_summary: Optional[Dict[str, Any]] = None,
    benchmark_summary: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Extract exact live counts and indices directly from the simulation state."""
    biomes = sim.packages.biomes.get_biomes()
    protected_areas = sim.packages.protection_policy.protected_areas_count
    water_sources = sim.packages.climate_water.get_water_sources()
    power_plants = sim.packages.energy_grid.get_power_plants()
    projects = sim.packages.protection_policy.get_projects()
    res_snap = sim.resilience.compute_snapshot(sim.districts, sim.packages)

    return {
        "schema_version": SCHEMA_VERSION,
        "fictional_notice": FICTIONAL_SIMULATION_NOTICE,
        "biomes_count": len(biomes),
        "registered_species_count": sim.packages.biomes.get_total_species_count(),
        "protected_areas_count": protected_areas,
        "water_sources_count": len(water_sources),
        "water_reserve_m3": str(sim.packages.climate_water.total_water_reserve_m3()),
        "water_reserve_pct": sim.packages.climate_water.water_reserve_pct(),
        "power_plants_count": len(power_plants),
        "generation_capacity_mw": str(sim.packages.energy_grid.total_capacity_mw()),
        "simulated_consumption_mw": str(sim.packages.energy_grid.simulated_consumption_mw),
        "recycling_centers_count": sim.packages.waste_circular.recycling_centers,
        "recycling_rate_pct": sim.packages.waste_circular.recycling_rate_pct(),
        "pollution_index": round(sim.packages.waste_circular.pollution_index, 2),
        "air_quality_index": round(sim.packages.protection_policy.air_quality_index, 2),
        "water_quality_index": round(sim.packages.protection_policy.water_quality_index, 2),
        "environmental_quality_composite": sim.packages.protection_policy.env_quality_composite(),
        "urban_resilience_index": res_snap.resilience_index,
        "conservation_projects_count": len(projects),
        "conservation_projects_completed": sum(1 for p in projects if p.completed),
        "disaster_scenario_types_count": len(ALL_DISASTER_TYPES),
        "disaster_scenario_types": [dt.value for dt in ALL_DISASTER_TYPES],
        "bridge_links_count": len(BRIDGE_LINK_NAMES),
        "accessibility": {
            "languages": ["en", "fa"],
            "directions": ["ltr", "rtl"],
            "aria_live_supported": ["polite", "assertive"],
            "screen_reader_friendly_cli": True,
            "forced_custom_tts": False,
            "default_is_blind": False,
        },
        "economy_report": sim.economy.generate_report(),
        "integration_tests": test_summary or {"status": "not_run_in_extractor"},
        "benchmark": benchmark_summary or {"status": "not_run_in_extractor"},
        "caveats": [
            "Packages 01-05 are bridged via typed Protocol adapters with standalone default implementations when upstream modules are not mounted in the current checkout.",
            "All disasters, alerts, grants, contracts, and insurance impacts are strictly fictional in-world gameplay mechanics.",
            "GitHub branch push and pull-request merge await user execution locally.",
        ],
    }


def render_final_metrics_markdown(metrics: Dict[str, Any]) -> str:
    acc = metrics["accessibility"]
    tests = metrics["integration_tests"]
    bench = metrics["benchmark"]
    econ = metrics["economy_report"]

    lines = [
        "# Final Ecology & Resilience Metrics Report (Package 06)",
        "",
        f"> **Notice:** {metrics['fictional_notice']}",
        "",
        "## Live Extracted Simulation Metrics",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Schema Version | `{metrics['schema_version']}` (`v0 -> v1` migration supported) |",
        f"| Biomes | {metrics['biomes_count']} |",
        f"| Registered Species | {metrics['registered_species_count']} |",
        f"| Protected Areas | {metrics['protected_areas_count']} |",
        f"| Water Sources | {metrics['water_sources_count']} |",
        f"| Water Reserve | {metrics['water_reserve_m3']} m3 ({metrics['water_reserve_pct']}%) |",
        f"| Power Plants | {metrics['power_plants_count']} |",
        f"| Generation Capacity | {metrics['generation_capacity_mw']} MW |",
        f"| Simulated Consumption | {metrics['simulated_consumption_mw']} MW |",
        f"| Recycling Centers | {metrics['recycling_centers_count']} |",
        f"| Recycling Rate | {metrics['recycling_rate_pct']}% |",
        f"| Pollution Index | {metrics['pollution_index']} / 100 |",
        f"| Air Quality Index | {metrics['air_quality_index']} / 100 |",
        f"| Water Quality Index | {metrics['water_quality_index']} / 100 |",
        f"| Environmental Quality Composite | {metrics['environmental_quality_composite']} / 100 |",
        f"| Urban Resilience Index | {metrics['urban_resilience_index']} / 100 |",
        f"| Conservation Projects | {metrics['conservation_projects_count']} ({metrics['conservation_projects_completed']} completed) |",
        f"| Disaster Scenario Types | {metrics['disaster_scenario_types_count']} |",
        f"| Cross-System Bridge Links | {metrics['bridge_links_count']} |",
        "",
        "## Fictional Disaster Economics (`Decimal`, Credits)",
        "",
        f"- Reserve Fund Remaining: `{econ.get('disaster_reserve_fund')}`",
        f"- Total Damage Recorded: `{econ.get('total_damage_recorded')}`",
        f"- Total Relief Grants Disbursed: `{econ.get('total_grants_disbursed')}`",
        f"- Total Reconstruction Contracts: `{econ.get('total_contracts_signed')}`",
        f"- Total Insurance Payouts: `{econ.get('total_insurance_payouts')}`",
        f"- Sustainability Investments: `{econ.get('sustainability_investments')}`",
        "",
        "## Integration Tests & Accessibility Status",
        "",
        f"- Integration Tests: `{tests}`",
        f"- Languages: `{', '.join(acc['languages'])}` (`{', '.join(acc['directions'])}`)",
        f"- `aria-live`: `{', '.join(acc['aria_live_supported'])}`",
        f"- Forced Custom TTS: `{acc['forced_custom_tts']}` (NVDA / system screen-reader friendly CLI)",
        f"- Default Character Sighted (`is_blind=False`): `{not acc['default_is_blind']}`",
        "",
        "## Long-Run Benchmark (`perf_counter` + `tracemalloc`)",
        "",
        f"- Result: `{bench}`",
        "",
        "## Remaining Caveats & Delivery Status",
        "",
    ]
    for c in metrics["caveats"]:
        lines.append(f"- {c}")
    lines.append("")
    return "\n".join(lines)
