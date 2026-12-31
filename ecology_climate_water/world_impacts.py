"""Section C: Cross-system World Impacts coupled to climate & weather events."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .adapters import EcologyAdapterHub
from .climate import WeatherSnapshot
from .schema import clamp_decimal, dec_str, to_decimal
from .weather_events import WeatherEvent


@dataclass
class WorldImpactReport:
    """Computed multipliers and operational shifts across city & ecology systems."""

    day: int
    region_id: str
    electricity_demand_multiplier: Decimal
    transit_slowdown_pct: Decimal
    municipal_snow_load_index: Decimal
    water_demand_multiplier: Decimal
    agriculture_stress_index: Decimal
    tourism_activity_multiplier: Decimal
    maritime_safety_index: Decimal
    sports_event_status: str  # "open", "delayed", "cancelled"
    npc_outdoor_attendance_multiplier: Decimal
    temporary_closures: List[str] = field(default_factory=list)
    municipal_shift_adjustment: str = "standard"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "day": self.day,
            "region_id": self.region_id,
            "electricity_demand_multiplier": dec_str(self.electricity_demand_multiplier, "0.01"),
            "transit_slowdown_pct": dec_str(self.transit_slowdown_pct, "0.1"),
            "municipal_snow_load_index": dec_str(self.municipal_snow_load_index, "0.1"),
            "water_demand_multiplier": dec_str(self.water_demand_multiplier, "0.01"),
            "agriculture_stress_index": dec_str(self.agriculture_stress_index, "0.01"),
            "tourism_activity_multiplier": dec_str(self.tourism_activity_multiplier, "0.01"),
            "maritime_safety_index": dec_str(self.maritime_safety_index, "0.01"),
            "sports_event_status": self.sports_event_status,
            "npc_outdoor_attendance_multiplier": dec_str(
                self.npc_outdoor_attendance_multiplier, "0.01"
            ),
            "temporary_closures": list(self.temporary_closures),
            "municipal_shift_adjustment": self.municipal_shift_adjustment,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorldImpactReport":
        return cls(
            day=int(data["day"]),
            region_id=str(data["region_id"]),
            electricity_demand_multiplier=to_decimal(
                data["electricity_demand_multiplier"], "0.01"
            ),
            transit_slowdown_pct=to_decimal(data["transit_slowdown_pct"], "0.1"),
            municipal_snow_load_index=to_decimal(data["municipal_snow_load_index"], "0.1"),
            water_demand_multiplier=to_decimal(data["water_demand_multiplier"], "0.01"),
            agriculture_stress_index=to_decimal(data["agriculture_stress_index"], "0.01"),
            tourism_activity_multiplier=to_decimal(data["tourism_activity_multiplier"], "0.01"),
            maritime_safety_index=to_decimal(data["maritime_safety_index"], "0.01"),
            sports_event_status=str(data["sports_event_status"]),
            npc_outdoor_attendance_multiplier=to_decimal(
                data["npc_outdoor_attendance_multiplier"], "0.01"
            ),
            temporary_closures=list(data.get("temporary_closures", [])),
            municipal_shift_adjustment=str(data.get("municipal_shift_adjustment", "standard")),
        )


def compute_world_impacts(
    snapshot: WeatherSnapshot,
    active_events: List[WeatherEvent],
    adapter_hub: EcologyAdapterHub | None = None,
) -> WorldImpactReport:
    """Compute world impacts and emit clean adapter hooks for downstream packages."""
    event_types = {e.event_type for e in active_events if e.region_id == snapshot.region_id}
    max_drought = max(
        (
            e.severity
            for e in active_events
            if e.region_id == snapshot.region_id and e.event_type == "drought"
        ),
        default=0,
    )

    elec_mult = Decimal("1.00")
    if snapshot.temp_avg_c > Decimal("24.0"):
        elec_mult += (snapshot.temp_avg_c - Decimal("24.0")) * Decimal("0.03")
    elif snapshot.temp_avg_c < Decimal("10.0"):
        elec_mult += (Decimal("10.0") - snapshot.temp_avg_c) * Decimal("0.035")
    elec_mult = clamp_decimal(to_decimal(elec_mult, "0.01"), Decimal("0.90"), Decimal("2.20"))

    transit_slow = snapshot.rainfall_mm * Decimal("0.9") + snapshot.fog_density_pct * Decimal("0.25")
    if "flood" in event_types:
        transit_slow += Decimal("35.0")
    if "snow" in event_types:
        transit_slow += Decimal("22.0")
    transit_slow = clamp_decimal(to_decimal(transit_slow, "0.1"), Decimal("0.0"), Decimal("85.0"))

    snow_load = clamp_decimal(
        to_decimal(snapshot.snow_cm * Decimal("4.5"), "0.1"),
        Decimal("0.0"),
        Decimal("100.0"),
    )

    water_mult = Decimal("1.00")
    if snapshot.temp_avg_c > Decimal("22.0"):
        water_mult += (snapshot.temp_avg_c - Decimal("22.0")) * Decimal("0.025")
    if max_drought > 0:
        water_mult += Decimal(str(max_drought)) * Decimal("0.04")
    water_mult = clamp_decimal(to_decimal(water_mult, "0.01"), Decimal("0.90"), Decimal("1.90"))

    agri_stress = snapshot.aridity_index * Decimal("0.70") + Decimal(str(max_drought)) * Decimal("0.12")
    if snapshot.rainfall_mm >= Decimal("10.0"):
        agri_stress -= Decimal("0.12")
    agri_stress = clamp_decimal(to_decimal(agri_stress, "0.01"), Decimal("0.05"), Decimal("1.00"))

    tourism_mult = Decimal("1.00")
    if snapshot.rainfall_mm > Decimal("15.0") or "natural_storm" in event_types or "flood" in event_types:
        tourism_mult -= Decimal("0.35")
    elif "extreme_heat" in event_types or "extreme_cold" in event_types:
        tourism_mult -= Decimal("0.25")
    elif Decimal("16.0") <= snapshot.temp_avg_c <= Decimal("26.0"):
        tourism_mult += Decimal("0.12")
    tourism_mult = clamp_decimal(to_decimal(tourism_mult, "0.01"), Decimal("0.20"), Decimal("1.40"))

    maritime_safety = clamp_decimal(
        to_decimal(
            Decimal("100.0") - max(Decimal("0.0"), snapshot.wind_kmh - Decimal("10.0")) * Decimal("1.6"),
            "0.1",
        ),
        Decimal("0.0"),
        Decimal("100.0"),
    )

    closures: List[str] = []
    sports_status = "open"
    npc_mult = Decimal("1.00")
    shift_adj = "standard"

    if "natural_storm" in event_types or "flood" in event_types or snapshot.wind_kmh >= Decimal("65.0"):
        sports_status = "cancelled"
        npc_mult = Decimal("0.25")
        closures.extend(["outdoor_stadium", "harbor_ferry", "city_parks"])
        shift_adj = "emergency_response_24h"
    elif "extreme_heat" in event_types or max_drought >= 4:
        sports_status = "delayed"
        npc_mult = Decimal("0.55")
        closures.append("midday_outdoor_markets")
        shift_adj = "early_morning_evening_split"
    elif "heavy_rain" in event_types or "snow" in event_types or "extreme_cold" in event_types:
        sports_status = "delayed"
        npc_mult = Decimal("0.60")
        shift_adj = "snow_drainage_crew_rotation" if "snow" in event_types else "drainage_standby"
    elif "dense_fog" in event_types:
        npc_mult = Decimal("0.75")
        closures.append("coastal_sightseeing_deck")
    elif snapshot.rainfall_mm > Decimal("5.0"):
        npc_mult = Decimal("0.82")

    if maritime_safety < Decimal("40.0") and "harbor_ferry" not in closures:
        closures.append("harbor_ferry")

    report = WorldImpactReport(
        day=snapshot.day,
        region_id=snapshot.region_id,
        electricity_demand_multiplier=elec_mult,
        transit_slowdown_pct=transit_slow,
        municipal_snow_load_index=snow_load,
        water_demand_multiplier=water_mult,
        agriculture_stress_index=agri_stress,
        tourism_activity_multiplier=tourism_mult,
        maritime_safety_index=maritime_safety,
        sports_event_status=sports_status,
        npc_outdoor_attendance_multiplier=to_decimal(npc_mult, "0.01"),
        temporary_closures=closures,
        municipal_shift_adjustment=shift_adj,
    )

    if adapter_hub is not None:
        adapter_hub.emit(
            "ecology_natural_biomes",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "aridity_index": dec_str(snapshot.aridity_index, "0.01"),
                "rainfall_mm": dec_str(snapshot.rainfall_mm, "0.1"),
                "agriculture_stress_index": dec_str(agri_stress, "0.01"),
            },
        )
        adapter_hub.emit(
            "energy",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "electricity_demand_multiplier": dec_str(elec_mult, "0.01"),
            },
        )
        adapter_hub.emit(
            "transit",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "transit_slowdown_pct": dec_str(transit_slow, "0.1"),
                "closures": closures,
            },
        )
        adapter_hub.emit(
            "tourism",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "tourism_activity_multiplier": dec_str(tourism_mult, "0.01"),
            },
        )
        adapter_hub.emit(
            "sports",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "sports_event_status": sports_status,
            },
        )
        adapter_hub.emit(
            "npc_attendance",
            {
                "day": snapshot.day,
                "region_id": snapshot.region_id,
                "npc_outdoor_attendance_multiplier": dec_str(npc_mult, "0.01"),
            },
        )

    return report
