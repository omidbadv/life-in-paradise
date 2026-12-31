"""Master orchestrator tying Ecology Packages 01-05 to Package 06 (Sections A-I)."""

from __future__ import annotations

from decimal import Decimal
import random
from typing import Any, Dict, List, Optional

from .adapters import EcologyPackagesBundle
from .crisis_management import CrisisManagementAgency, PublicAlert
from .disaster_economy import DisasterEconomicImpact, DisasterEconomyEngine
from .disasters import DisasterEvent, NaturalDisasterEngine
from .ecosystem_bridge import CrossSystemEcosystemBridge
from .models import (
    D,
    DisasterType,
    DistrictState,
    FICTIONAL_SIMULATION_NOTICE,
    LocalizedText,
    SimulationEventRecord,
    q2,
)
from .npc_ai import NPCCrisisAI
from .reconstruction import ReconstructionEngine, ReconstructionProject
from .resilience import UrbanResilienceEngine


def default_districts() -> List[DistrictState]:
    return [
        DistrictState(
            district_id="dist_central",
            name=LocalizedText("Central Civic District", "منطقه مرکزی"),
            population=48000,
            elevation_m=28.0,
            drainage_quality=78.0,
            infrastructure_health=82.0,
            green_cover_pct=26.0,
            hospital_capacity=280,
            power_demand_mw=D("165.00"),
            water_demand_m3_day=D("14200.00"),
            alternate_routes=4,
        ),
        DistrictState(
            district_id="dist_north",
            name=LocalizedText("North Ridge District", "منطقه شمالی"),
            population=32000,
            elevation_m=64.0,
            drainage_quality=74.0,
            infrastructure_health=76.0,
            green_cover_pct=38.0,
            hospital_capacity=160,
            power_demand_mw=D("115.00"),
            water_demand_m3_day=D("9800.00"),
            alternate_routes=3,
        ),
        DistrictState(
            district_id="dist_harbor",
            name=LocalizedText("Harbor Industrial District", "منطقه صنعتی بندر"),
            population=36000,
            elevation_m=7.5,
            drainage_quality=61.0,
            infrastructure_health=69.0,
            green_cover_pct=14.0,
            hospital_capacity=140,
            power_demand_mw=D("130.00"),
            water_demand_m3_day=D("11400.00"),
            alternate_routes=2,
        ),
    ]


class EcologyResilienceSimulation:
    """Unified strictly fictional Ecology & Resilience simulation engine."""

    def __init__(
        self,
        seed: int = 42,
        packages: Optional[EcologyPackagesBundle] = None,
        districts: Optional[List[DistrictState]] = None,
    ) -> None:
        self.tick: int = 0
        self.seed: int = seed
        self.fictional_notice: str = FICTIONAL_SIMULATION_NOTICE
        self.packages: EcologyPackagesBundle = packages or EcologyPackagesBundle()
        self.districts: List[DistrictState] = districts or default_districts()
        self.disasters = NaturalDisasterEngine(rng=random.Random(seed))
        self.crisis = CrisisManagementAgency()
        self.resilience = UrbanResilienceEngine("Paradise Metro")
        self.economy = DisasterEconomyEngine()
        self.reconstruction = ReconstructionEngine()
        self.npc_ai = NPCCrisisAI()
        self.bridge = CrossSystemEcosystemBridge()
        self.city_history: List[SimulationEventRecord] = []
        self.resilience.evaluate_district_vulnerability(self.districts)

    @property
    def total_population(self) -> int:
        return sum(d.population for d in self.districts)

    def _total_power_demand(self) -> Decimal:
        return q2(sum((d.power_demand_mw for d in self.districts), Decimal("0")))

    def _total_water_demand(self) -> Decimal:
        return q2(sum((d.water_demand_m3_day for d in self.districts), Decimal("0")))

    def handle_disaster(
        self,
        disaster_type: DisasterType,
        affected_zones: Optional[List[str]] = None,
        severity: float = 65.0,
        duration_ticks: int = 3,
    ) -> Dict[str, Any]:
        zones = affected_zones or [self.districts[-1].district_id]
        event = self.disasters.trigger_event(
            disaster_type=disaster_type,
            tick=self.tick,
            affected_zones=zones,
            severity=severity,
            duration_ticks=duration_ticks,
            packages=self.packages,
        )
        alert = self.crisis.issue_alert(event, self.tick)
        coord = self.crisis.coordinate_response(event, self.tick)
        econ = self.economy.assess_event(event)
        recon = self.reconstruction.create_recovery_plan(event, econ)
        npc_actions = self.npc_ai.process_alert(alert, safe_district_id=self.districts[0].district_id)

        self.city_history.append(
            SimulationEventRecord(
                event_id=f"hist_{self.tick}_{event.event_id}",
                tick=self.tick,
                category="disaster",
                summary=LocalizedText(
                    en=f"Fictional {event.title.en} impacted {zones}; recovery plan {recon.project_id} opened.",
                    fa=f"{event.title.fa} فرضی بر مناطق {zones} اثر گذاشت؛ طرح بازسازی {recon.project_id} ایجاد شد.",
                ),
                metadata={"severity": event.severity, "damage_cost": str(econ.damage_cost)},
            )
        )
        return {
            "event": event,
            "alert": alert,
            "coordination": coord,
            "economy": econ,
            "reconstruction": recon,
            "npc_actions": npc_actions,
        }

    def step_tick(
        self,
        allow_random_disasters: bool = True,
        rainfall_mm: Optional[float] = None,
        advance_reconstruction_pct: float = 35.0,
    ) -> Dict[str, Any]:
        self.tick += 1

        if rainfall_mm is not None:
            self.packages.climate_water.apply_rainfall(rainfall_mm)
        else:
            # Gentle ambient hydrological drift
            self.packages.climate_water.apply_rainfall(self.packages.climate_water.rainfall_mm)

        growth_info = self.packages.biomes.advance_growth_tick(
            self.packages.climate_water.rainfall_mm,
            self.packages.climate_water.temperature_c,
        )
        water_info = self.packages.climate_water.consume_water(self._total_water_demand())
        power_info = self.packages.energy_grid.dispatch(self._total_power_demand())
        waste_tons = self.total_population * 0.0008
        waste_info = self.packages.waste_circular.collect_and_process(waste_tons)
        completed_cons = self.packages.protection_policy.advance_projects(10.0)

        new_events: List[DisasterEvent] = []
        if allow_random_disasters:
            zone_ids = [d.district_id for d in self.districts]
            new_events = self.disasters.roll_tick_events(self.tick, self.packages, zone_ids, max_new_events=1)
            for ev in new_events:
                alrt: PublicAlert = self.crisis.issue_alert(ev, self.tick)
                self.crisis.coordinate_response(ev, self.tick)
                econ: DisasterEconomicImpact = self.economy.assess_event(ev)
                self.reconstruction.create_recovery_plan(ev, econ)
                self.npc_ai.process_alert(alrt, safe_district_id=self.districts[0].district_id)

        moved_to_recovery = self.disasters.advance_events()
        for ev in moved_to_recovery:
            self.crisis.run_post_crisis_assessment(ev)

        closed_recons: List[str] = []
        for proj in list(self.reconstruction.projects):
            if not proj.closed:
                updated: Optional[ReconstructionProject] = self.reconstruction.advance_project(
                    proj.project_id, advance_reconstruction_pct, self.districts, self.packages
                )
                if updated and updated.closed:
                    closed_recons.append(updated.project_id)
                    self.disasters.close_event(updated.event_id)

        if not self.disasters.active_events and not any(not p.closed for p in self.reconstruction.projects):
            self.npc_ai.return_to_normal()

        self.resilience.evaluate_district_vulnerability(self.districts)
        res_snap = self.resilience.compute_snapshot(self.districts, self.packages)

        open_recons = [p for p in self.reconstruction.projects if not p.closed]
        recon_budget_total = q2(sum((p.budget for p in open_recons), Decimal("0")))
        bridge_sync = self.bridge.sync_all({
            "biomes_count": len(self.packages.biomes.get_biomes()),
            "rainfall_mm": self.packages.climate_water.rainfall_mm,
            "water_reserve_pct": self.packages.climate_water.water_reserve_pct(),
            "power_deficit_mw": power_info["deficit_mw"],
            "consumption_mw": power_info["demand_mw"],
            "recycling_rate_pct": self.packages.waste_circular.recycling_rate_pct(),
            "env_quality_index": self.packages.protection_policy.env_quality_composite(),
            "laws_count": len(self.packages.protection_policy.environmental_laws),
            "green_budget": str(q2(self.packages.protection_policy.green_budget_allocated)),
            "active_crises": len(self.disasters.active_events),
            "reconstruction_projects": len(open_recons),
            "reconstruction_budget": str(recon_budget_total),
        })

        return {
            "tick": self.tick,
            "growth": growth_info,
            "water": water_info,
            "power": power_info,
            "waste": waste_info,
            "completed_conservation": completed_cons,
            "new_disasters": [e.event_id for e in new_events],
            "closed_reconstructions": closed_recons,
            "resilience_index": res_snap.resilience_index,
            "bridge_links_synced": len(bridge_sync),
        }

    def export_state(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "seed": self.seed,
            "packages": self.packages.to_dict(),
            "districts": [d.to_dict() for d in self.districts],
            "disasters": self.disasters.to_dict(),
            "crisis": self.crisis.to_dict(),
            "resilience": self.resilience.to_dict(),
            "economy": self.economy.to_dict(),
            "reconstruction": self.reconstruction.to_dict(),
            "npc_ai": self.npc_ai.to_dict(),
            "bridge": self.bridge.to_dict(),
            "city_history": [h.to_dict() for h in self.city_history],
        }

    def import_state(self, state: Dict[str, Any]) -> None:
        self.tick = int(state.get("tick", 0))
        self.seed = int(state.get("seed", 42))
        if "packages" in state:
            self.packages.load_dict(state["packages"])
        if "districts" in state:
            self.districts = [DistrictState.from_dict(x) for x in state["districts"]]
        if "disasters" in state:
            self.disasters.load_dict(state["disasters"])
        if "crisis" in state:
            self.crisis.load_dict(state["crisis"])
        if "resilience" in state:
            self.resilience.load_dict(state["resilience"])
        if "economy" in state:
            self.economy.load_dict(state["economy"])
        if "reconstruction" in state:
            self.reconstruction.load_dict(state["reconstruction"])
        if "npc_ai" in state:
            self.npc_ai.load_dict(state["npc_ai"])
        if "bridge" in state:
            self.bridge.load_dict(state["bridge"])
        self.city_history = [SimulationEventRecord.from_dict(x) for x in state.get("city_history", [])]
