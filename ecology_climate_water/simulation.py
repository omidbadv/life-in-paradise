"""Simulation orchestrator tying Sections A-G together with schema_version=1 delta JSON."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import EcologyAdapterHub
from .agriculture_climate import AgricultureClimateSystem, create_default_agriculture
from .climate import RegionalClimate, create_default_regions
from .schema import (
    AccessibleMessage,
    CharacterProfile,
    LocalizedText,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    dumps_canonical_json,
    loads_canonical_json,
    validate_schema_version,
)
from .urban_water import UrbanWaterAuthority, create_default_urban_authority
from .water_quality import WaterQualityMonitor, create_default_water_quality
from .water_resources import WaterResourceNetwork, create_default_water_resources
from .weather_events import WeatherEventManager
from .world_impacts import WorldImpactReport, compute_world_impacts


@dataclass
class EcologyClimateWaterSimulation:
    """Unified simulation state for Climate, Weather & Water Resource Management."""

    day: int = 1
    regions: Dict[str, RegionalClimate] = field(default_factory=create_default_regions)
    weather_events: WeatherEventManager = field(default_factory=WeatherEventManager)
    water_resources: WaterResourceNetwork = field(default_factory=create_default_water_resources)
    urban_water: UrbanWaterAuthority = field(default_factory=create_default_urban_authority)
    water_quality: WaterQualityMonitor = field(default_factory=create_default_water_quality)
    agriculture: AgricultureClimateSystem = field(default_factory=create_default_agriculture)
    characters: Dict[str, CharacterProfile] = field(
        default_factory=lambda: {
            "player_default": CharacterProfile(
                character_id="player_default",
                name="Aria",
                is_blind=False,
                preferred_lang="en",
                screen_reader_mode=False,
            )
        }
    )
    last_impacts: Dict[str, WorldImpactReport] = field(default_factory=dict)
    system_alerts: List[AccessibleMessage] = field(default_factory=list)
    adapter_hub: EcologyAdapterHub = field(default_factory=EcologyAdapterHub, repr=False)

    def advance_day(self) -> Dict[str, Any]:
        """Advance climate, weather events, world impacts, water, quality, urban policy, and crops."""
        self.day += 1
        self.weather_events.advance_day(self.day)

        rainfall_by_region: Dict[str, Decimal] = {}
        drought_by_region: Dict[str, int] = {}
        demand_mult_by_region: Dict[str, Decimal] = {}

        for region_id, climate in self.regions.items():
            snap = climate.advance_day()
            applied = self.weather_events.apply_active_to_region(climate)
            impact = compute_world_impacts(snap, applied, self.adapter_hub)
            self.last_impacts[region_id] = impact
            rainfall_by_region[region_id] = snap.rainfall_mm
            drought_sev = self.weather_events.max_drought_severity(region_id)
            drought_by_region[region_id] = drought_sev
            demand_mult_by_region[region_id] = impact.water_demand_multiplier
            if drought_sev > 0:
                self.water_quality.apply_drought_concentration(region_id, drought_sev)

        water_step = self.water_resources.step_day(
            rainfall_by_region=rainfall_by_region,
            drought_severity_by_region=drought_by_region,
            demand_multiplier_by_region=demand_mult_by_region,
        )
        fill_pct = self.water_resources.overall_fill_pct()

        policy_alert = self.urban_water.evaluate_shortage_policy(fill_pct, self.day)
        self.system_alerts.append(policy_alert)

        agri_step = self.agriculture.step_day(
            rainfall_by_region=rainfall_by_region,
            drought_severity_by_region=drought_by_region,
            water_fill_pct=fill_pct,
        )

        # Keep urban tank level coupled loosely to overall fill ratio
        self.urban_water.storage_tank_level_ml = (
            self.urban_water.storage_tank_capacity_ml * (fill_pct / Decimal("100"))
        ).quantize(Decimal("0.01"))

        return {
            "day": self.day,
            "water": water_step,
            "fill_pct": fill_pct,
            "shortage_level": self.urban_water.shortage_level,
            "agriculture": agri_step,
        }

    def trigger_weather_event(
        self,
        event_type: str,
        region_id: str,
        duration_days: int = 4,
        severity: int = 3,
        notes: Optional[LocalizedText] = None,
    ) -> AccessibleMessage:
        event = self.weather_events.trigger_event(
            event_type=event_type,
            region_id=region_id,
            day=self.day,
            duration_days=duration_days,
            severity=severity,
            notes=notes,
        )
        if region_id in self.regions:
            climate = self.regions[region_id]
            event.apply_to_climate(climate)
            self.last_impacts[region_id] = compute_world_impacts(
                climate.ensure_snapshot(),
                [e for e in self.weather_events.active_events if e.region_id == region_id],
                self.adapter_hub,
            )
        alert = event.to_alert(self.day)
        self.system_alerts.append(alert)
        return alert

    def active_alerts(self, limit: int = 10) -> List[AccessibleMessage]:
        return self.system_alerts[-limit:]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "day": self.day,
            "regions": {rid: r.to_dict() for rid, r in self.regions.items()},
            "weather_events": self.weather_events.to_dict(),
            "water_resources": self.water_resources.to_dict(),
            "urban_water": self.urban_water.to_dict(),
            "water_quality": self.water_quality.to_dict(),
            "agriculture": self.agriculture.to_dict(),
            "characters": {cid: c.to_dict() for cid, c in self.characters.items()},
            "last_impacts": {rid: rep.to_dict() for rid, rep in self.last_impacts.items()},
            "system_alerts": [a.to_dict() for a in self.system_alerts],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EcologyClimateWaterSimulation":
        validate_schema_version(data)
        return cls(
            day=int(data["day"]),
            regions={rid: RegionalClimate.from_dict(r) for rid, r in data["regions"].items()},
            weather_events=WeatherEventManager.from_dict(data["weather_events"]),
            water_resources=WaterResourceNetwork.from_dict(data["water_resources"]),
            urban_water=UrbanWaterAuthority.from_dict(data["urban_water"]),
            water_quality=WaterQualityMonitor.from_dict(data["water_quality"]),
            agriculture=AgricultureClimateSystem.from_dict(data["agriculture"]),
            characters={
                cid: CharacterProfile.from_dict(c) for cid, c in data.get("characters", {}).items()
            },
            last_impacts={
                rid: WorldImpactReport.from_dict(rep)
                for rid, rep in data.get("last_impacts", {}).items()
            },
            system_alerts=[AccessibleMessage.from_dict(a) for a in data.get("system_alerts", [])],
        )

    def to_json(self) -> str:
        return dumps_canonical_json(self.to_dict())

    @classmethod
    def from_json(cls, raw: str) -> "EcologyClimateWaterSimulation":
        return cls.from_dict(loads_canonical_json(raw))

    def diff_from(self, base_state: Dict[str, Any]) -> Dict[str, Any]:
        """Compute minimal delta JSON dict from a prior snapshot."""
        return compute_delta(base_state, self.to_dict())

    @classmethod
    def restore_from_delta(
        cls, base_state: Dict[str, Any], delta: Dict[str, Any]
    ) -> "EcologyClimateWaterSimulation":
        merged = apply_delta(base_state, delta)
        return cls.from_dict(merged)
