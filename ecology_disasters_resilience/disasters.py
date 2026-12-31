"""Section A: Natural Disaster Events — 11 strictly fictional event types."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import random
from typing import Any, Dict, List, Optional

from .adapters import EcologyPackagesBundle
from .models import AlertSeverity, CrisisStatus, D, DisasterType, LocalizedText, clamp, q2


DISASTER_TITLES: Dict[DisasterType, LocalizedText] = {
    DisasterType.FLOOD: LocalizedText("Urban Flood", "سیل شهری"),
    DisasterType.DROUGHT: LocalizedText("Regional Drought", "خشکسالی منطقه‌ای"),
    DisasterType.STORM: LocalizedText("Severe Wind Storm", "طوفان شدید"),
    DisasterType.HEATWAVE: LocalizedText("Extreme Heatwave", "موج گرمای شدید"),
    DisasterType.EXTREME_COLD: LocalizedText("Extreme Cold Snap", "سرمای شدید"),
    DisasterType.HEAVY_PRECIPITATION: LocalizedText("Heavy Precipitation", "بارش سنگین"),
    DisasterType.WILDFIRE: LocalizedText("Forest Wildfire", "آتش‌سوزی جنگل"),
    DisasterType.URBAN_SUBSIDENCE: LocalizedText("Urban Ground Subsidence", "فرونشست زمین شهری"),
    DisasterType.LANDSLIDE: LocalizedText("Hillside Landslide", "رانش زمین"),
    DisasterType.WATER_SOURCE_DISRUPTION: LocalizedText("Water-Source Disruption", "اختلال منبع آب"),
    DisasterType.POWER_GRID_DISRUPTION: LocalizedText("Power-Grid Disruption", "اختلال شبکه برق"),
}

ALL_DISASTER_TYPES: List[DisasterType] = list(DisasterType)


@dataclass
class DisasterEvent:
    """Strictly fictional in-world natural or infrastructure disaster event."""

    event_id: str
    disaster_type: DisasterType
    title: LocalizedText
    severity: float  # 0..100
    duration_ticks: int
    start_tick: int
    remaining_ticks: int
    affected_zones: List[str]
    economic_impact_cost: Decimal
    social_impact_index: float  # 0..100
    status: CrisisStatus = CrisisStatus.ACTIVE
    fictional_only: bool = True

    @property
    def alert_severity(self) -> AlertSeverity:
        if self.severity >= 75:
            return AlertSeverity.CRITICAL
        if self.severity >= 50:
            return AlertSeverity.WARNING
        if self.severity >= 25:
            return AlertSeverity.WATCH
        return AlertSeverity.ADVISORY

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "disaster_type": self.disaster_type.value,
            "title": self.title.to_dict(),
            "severity": round(self.severity, 2),
            "duration_ticks": self.duration_ticks,
            "start_tick": self.start_tick,
            "remaining_ticks": self.remaining_ticks,
            "affected_zones": list(self.affected_zones),
            "economic_impact_cost": str(q2(self.economic_impact_cost)),
            "social_impact_index": round(self.social_impact_index, 2),
            "status": self.status.value,
            "fictional_only": self.fictional_only,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DisasterEvent":
        return cls(
            event_id=str(data["event_id"]),
            disaster_type=DisasterType(data["disaster_type"]),
            title=LocalizedText.from_dict(data["title"]),
            severity=float(data["severity"]),
            duration_ticks=int(data["duration_ticks"]),
            start_tick=int(data["start_tick"]),
            remaining_ticks=int(data["remaining_ticks"]),
            affected_zones=list(data.get("affected_zones", [])),
            economic_impact_cost=D(data["economic_impact_cost"]),
            social_impact_index=float(data["social_impact_index"]),
            status=CrisisStatus(data.get("status", CrisisStatus.ACTIVE.value)),
            fictional_only=bool(data.get("fictional_only", True)),
        )


class NaturalDisasterEngine:
    """Computes environment-driven disaster probabilities and manages lifecycle."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self.rng = rng or random.Random(42)
        self.active_events: List[DisasterEvent] = []
        self.event_archive: List[DisasterEvent] = []
        self._seq: int = 0

    def compute_probabilities(self, packages: EcologyPackagesBundle) -> Dict[DisasterType, float]:
        cw = packages.climate_water
        eg = packages.energy_grid
        wc = packages.waste_circular
        pp = packages.protection_policy

        rain = cw.rainfall_mm
        temp = cw.temperature_c
        wind = cw.wind_speed_kmh
        drought = cw.drought_index
        water_pct = cw.water_reserve_pct()
        grid_stab = eg.grid_stability_pct
        pollution = wc.pollution_index

        forest_health = 80.0
        for b in packages.biomes.get_biomes():
            if "forest" in b.biome_id:
                forest_health = b.health_index
                break

        probs: Dict[DisasterType, float] = {
            DisasterType.FLOOD: clamp((rain - 25.0) * 0.008 + 0.015, 0.005, 0.65),
            DisasterType.DROUGHT: clamp((drought - 20.0) * 0.006 + (45.0 - water_pct) * 0.004, 0.005, 0.65),
            DisasterType.STORM: clamp((wind - 22.0) * 0.007 + 0.012, 0.005, 0.60),
            DisasterType.HEATWAVE: clamp((temp - 29.0) * 0.015 + 0.01, 0.005, 0.60),
            DisasterType.EXTREME_COLD: clamp((4.0 - temp) * 0.018 + 0.008, 0.005, 0.55),
            DisasterType.HEAVY_PRECIPITATION: clamp((rain - 18.0) * 0.009 + 0.018, 0.008, 0.65),
            DisasterType.WILDFIRE: clamp((temp - 24.0) * 0.01 + drought * 0.003 + (100.0 - forest_health) * 0.002, 0.005, 0.65),
            DisasterType.URBAN_SUBSIDENCE: clamp((40.0 - water_pct) * 0.005 + drought * 0.002 + 0.008, 0.005, 0.45),
            DisasterType.LANDSLIDE: clamp((rain - 22.0) * 0.006 + (100.0 - cw.soil_moisture_pct) * -0.001 + 0.009, 0.005, 0.50),
            DisasterType.WATER_SOURCE_DISRUPTION: clamp((35.0 - water_pct) * 0.008 + pollution * 0.002 + 0.01, 0.005, 0.55),
            DisasterType.POWER_GRID_DISRUPTION: clamp((90.0 - grid_stab) * 0.008 + (1 if eg.outage_active else 0) * 0.12 + 0.01, 0.005, 0.65),
        }
        # Environmental policy slightly lowers baseline ecological disaster probabilities
        mitigation = 1.0 - min(0.18, pp.protected_areas_count * 0.025)
        return {k: round(clamp(v * mitigation, 0.002, 0.75), 4) for k, v in probs.items()}

    def trigger_event(
        self,
        disaster_type: DisasterType,
        tick: int,
        affected_zones: List[str],
        severity: float = 62.0,
        duration_ticks: int = 4,
        packages: Optional[EcologyPackagesBundle] = None,
    ) -> DisasterEvent:
        self._seq += 1
        sev = clamp(severity, 5.0, 100.0)
        zone_factor = max(1, len(affected_zones))
        base_cost_per_zone = D("420000.00")
        econ_cost = q2(base_cost_per_zone * D(zone_factor) * (D(sev) / D("50")))
        social_idx = round(clamp(sev * 0.82 + zone_factor * 4.0), 2)

        event = DisasterEvent(
            event_id=f"dis_{tick}_{self._seq}_{disaster_type.value}",
            disaster_type=disaster_type,
            title=DISASTER_TITLES[disaster_type],
            severity=round(sev, 2),
            duration_ticks=max(1, duration_ticks),
            start_tick=tick,
            remaining_ticks=max(1, duration_ticks),
            affected_zones=list(affected_zones),
            economic_impact_cost=econ_cost,
            social_impact_index=social_idx,
            status=CrisisStatus.ACTIVE,
        )
        self.active_events.append(event)

        if packages is not None:
            self._apply_environmental_effects(event, packages)
        return event

    def _apply_environmental_effects(self, event: DisasterEvent, packages: EcologyPackagesBundle) -> None:
        dt = event.disaster_type
        sev = event.severity
        if dt in (DisasterType.FLOOD, DisasterType.HEAVY_PRECIPITATION):
            packages.climate_water.apply_rainfall(35.0 + sev * 0.5)
            packages.biomes.apply_habitat_impact("biome_wetland", -sev * 0.08, -1)
        elif dt == DisasterType.DROUGHT:
            packages.climate_water.drought_index = clamp(packages.climate_water.drought_index + sev * 0.4)
            packages.biomes.apply_habitat_impact("biome_grassland", -sev * 0.12, -2)
        elif dt == DisasterType.WILDFIRE:
            packages.biomes.apply_habitat_impact("biome_forest", -sev * 0.25, -5)
            packages.waste_circular.add_pollution(sev * 0.18)
            packages.protection_policy.air_quality_index = clamp(packages.protection_policy.air_quality_index - sev * 0.22)
        elif dt == DisasterType.POWER_GRID_DISRUPTION:
            packages.energy_grid.trigger_outage(sev * 0.45)
        elif dt == DisasterType.WATER_SOURCE_DISRUPTION:
            packages.protection_policy.water_quality_index = clamp(packages.protection_policy.water_quality_index - sev * 0.2)
            for s in packages.climate_water.sources[:1]:
                s.current_volume_m3 = q2(s.current_volume_m3 * D("0.82"))
        elif dt == DisasterType.HEATWAVE:
            packages.climate_water.temperature_c += sev * 0.12
            packages.energy_grid.grid_stability_pct = clamp(packages.energy_grid.grid_stability_pct - sev * 0.15)
        elif dt == DisasterType.EXTREME_COLD:
            packages.climate_water.temperature_c -= sev * 0.14
            packages.energy_grid.grid_stability_pct = clamp(packages.energy_grid.grid_stability_pct - sev * 0.12)
        elif dt == DisasterType.STORM:
            packages.climate_water.wind_speed_kmh += sev * 0.65
            packages.energy_grid.trigger_outage(sev * 0.2)
        elif dt in (DisasterType.URBAN_SUBSIDENCE, DisasterType.LANDSLIDE):
            packages.waste_circular.add_pollution(sev * 0.08)

    def roll_tick_events(
        self,
        tick: int,
        packages: EcologyPackagesBundle,
        zone_ids: List[str],
        max_new_events: int = 1,
    ) -> List[DisasterEvent]:
        probs = self.compute_probabilities(packages)
        triggered: List[DisasterEvent] = []
        for dt, prob in probs.items():
            if len(triggered) >= max_new_events:
                break
            if self.rng.random() < prob:
                count = min(len(zone_ids), self.rng.randint(1, max(1, min(3, len(zone_ids)))))
                affected = self.rng.sample(zone_ids, count)
                sev = self.rng.uniform(28.0, 88.0)
                dur = self.rng.randint(2, 6)
                triggered.append(self.trigger_event(dt, tick, affected, sev, dur, packages))
        return triggered

    def advance_events(self) -> List[DisasterEvent]:
        moved_to_recovery: List[DisasterEvent] = []
        still_active: List[DisasterEvent] = []
        for ev in self.active_events:
            ev.remaining_ticks -= 1
            if ev.remaining_ticks <= 0:
                ev.status = CrisisStatus.RECOVERY
                moved_to_recovery.append(ev)
            else:
                still_active.append(ev)
        self.active_events = still_active
        self.event_archive.extend(moved_to_recovery)
        return moved_to_recovery

    def close_event(self, event_id: str) -> Optional[DisasterEvent]:
        for ev in self.event_archive:
            if ev.event_id == event_id:
                ev.status = CrisisStatus.CLOSED
                return ev
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq": self._seq,
            "active_events": [e.to_dict() for e in self.active_events],
            "event_archive": [e.to_dict() for e in self.event_archive],
        }

    def load_dict(self, data: Dict[str, Any]) -> None:
        self._seq = int(data.get("seq", 0))
        self.active_events = [DisasterEvent.from_dict(x) for x in data.get("active_events", [])]
        self.event_archive = [DisasterEvent.from_dict(x) for x in data.get("event_archive", [])]
