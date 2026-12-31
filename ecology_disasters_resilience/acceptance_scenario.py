"""Section K: Final Acceptance Scenario end-to-end execution."""

from __future__ import annotations

from typing import Any, Dict

from .adapters import ConservationProject, PowerPlant
from .models import D, DisasterType, LocalizedText, SimulationEventRecord, q2
from .resilience import PreventiveProject
from .simulation import EcologyResilienceSimulation


def run_acceptance_scenario(seed: int = 2026) -> Dict[str, Any]:
    """Run the full multi-stage acceptance scenario end-to-end.

    Flow:
    1. Population + industrial demand growth triggers water & energy shortages.
    2. Municipality limits water consumption; energy firms expand capacity;
       farmers adapt crops via ecosystem bridge; environment agency launches
       restoration; media reports real simulation metrics.
    3. A fictional natural disaster strikes (flood in Harbor District).
    4. Crisis agency, utilities, healthcare, NPCs, and reconstruction respond.
    5. Recovery completes and outcomes are persisted in economy, population,
       nature, and city history.
    """
    sim = EcologyResilienceSimulation(seed=seed)
    initial_pop = sim.total_population
    initial_capacity_mw = sim.packages.energy_grid.total_capacity_mw()

    # Stage 1: Population and industrial demand surge
    for d in sim.districts:
        d.population = int(d.population * 1.25)
        d.power_demand_mw = q2(d.power_demand_mw * D("1.85"))
        d.water_demand_m3_day = q2(d.water_demand_m3_day * D("3.20"))

    # Simulate low reservoir / drought stress prior to response
    sim.packages.climate_water.drought_index = 62.0
    for s in sim.packages.climate_water.sources:
        s.current_volume_m3 = q2(s.capacity_m3 * D("0.34"))

    stress_tick = sim.step_tick(allow_random_disasters=False, rainfall_mm=2.0)

    # Stage 2: Coordinated institutional adaptation
    # Municipality limits consumption
    sim.packages.climate_water.set_rationing_multiplier(0.75)
    # Energy firm expands renewable capacity
    sim.packages.energy_grid.add_capacity(
        PowerPlant("pp_solar_exp", "East Mesa Solar Expansion", "solar", D("240.00"), D("0.00"), True, 0.0)
    )
    sim.packages.energy_grid.add_capacity(
        PowerPlant("pp_bat_exp", "Harbor Grid Battery", "battery", D("110.00"), D("0.00"), True, 0.0)
    )
    # Environment agency runs restoration & preventive investment
    sim.packages.protection_policy.start_restoration_project(
        ConservationProject("cp_accept_1", "Harbor Watershed Buffer", "biome_wetland", D("1150000.00"), 25.0, False)
    )
    sim.resilience.invest_in_preventive_project(
        PreventiveProject(
            "prev_accept_1",
            "Harbor Stormwater Culverts",
            "dist_harbor",
            D("1400000.00"),
            resilience_boost=6.5,
            drainage_boost=14.0,
            infra_boost=8.0,
        ),
        sim.districts,
    )
    sim.economy.record_sustainability_investment(D("2550000.00"))

    adapt_tick = sim.step_tick(allow_random_disasters=False, rainfall_mm=28.0)

    # Stage 3: Fictional natural disaster strikes
    disaster_bundle = sim.handle_disaster(
        disaster_type=DisasterType.FLOOD,
        affected_zones=["dist_harbor"],
        severity=68.0,
        duration_ticks=2,
    )
    disaster_event = disaster_bundle["event"]

    # Stage 4: Crisis response, NPC dispatch/relocation, and reconstruction ticks
    for _ in range(4):
        sim.step_tick(allow_random_disasters=False, rainfall_mm=16.0, advance_reconstruction_pct=35.0)

    # Stage 5: Record final acceptance milestone into city history
    sim.city_history.append(
        SimulationEventRecord(
            event_id="hist_acceptance_complete",
            tick=sim.tick,
            category="acceptance_closure",
            summary=LocalizedText(
                en="Acceptance scenario closed: demand surge adapted, fictional flood recovered, history persisted.",
                fa="سناریوی پذیرش بسته شد: رشد تقاضا مدیریت شد، سیل فرضی بازیابی شد و تاریخچه ثبت گردید.",
            ),
            metadata={
                "final_population": sim.total_population,
                "damage_recorded": str(sim.economy.total_damage_recorded),
            },
        )
    )

    final_resilience = sim.resilience.compute_snapshot(sim.districts, sim.packages)
    bridge_crop = sim.bridge.last_sync.get("weather_to_agriculture")

    return {
        "scenario_status": "completed",
        "ticks_run": sim.tick,
        "initial_population": initial_pop,
        "final_population": sim.total_population,
        "initial_capacity_mw": str(initial_capacity_mw),
        "final_capacity_mw": str(sim.packages.energy_grid.total_capacity_mw()),
        "stress_power_deficit_mw": stress_tick["power"]["deficit_mw"],
        "adapt_power_deficit_mw": adapt_tick["power"]["deficit_mw"],
        "crop_adaptation_mode": bridge_crop.payload["crop_adaptation"] if bridge_crop else "unknown",
        "media_bulletins_count": len(sim.bridge.media_bulletins),
        "disaster_event_id": disaster_event.event_id,
        "alerts_issued": len(sim.crisis.alerts),
        "assessments_completed": len(sim.crisis.assessments),
        "npc_reactions_logged": len(sim.npc_ai.reaction_log),
        "reconstruction_closed_count": len(sim.reconstruction.archive),
        "economy_report": sim.economy.generate_report(),
        "final_resilience_index": final_resilience.resilience_index,
        "city_history_count": len(sim.city_history),
        "simulation": sim,
    }
