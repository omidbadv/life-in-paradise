"""Section E: Pollution & Monitoring.

Tracks four environmental quality indices (0-100, higher is cleaner/better):
- air_quality_index
- water_quality_index
- soil_quality_index
- noise_quality_index (inverse of noise pollution: 100 = quiet, 0 = extreme noise)

Plus pollution sources (e.g., fictional factories), industrial zone /
high-traffic / water source monitoring stations, reports, regional
comparisons, gradual index drift, and policy effect computation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .common import clamp_dec, d2s, dec, s2d


@dataclass
class PollutionSource:
    source_id: str
    name_en: str
    name_fa: str
    zone_id: str
    source_type: str  # "factory", "traffic", "mining", "agriculture"
    air_emission: Decimal = Decimal("0.00")
    water_emission: Decimal = Decimal("0.00")
    soil_emission: Decimal = Decimal("0.00")
    noise_emission: Decimal = Decimal("0.00")
    scrubber_installed: bool = False
    active: bool = True

    def effective_emissions(self) -> Dict[str, Decimal]:
        if not self.active:
            return {
                "air": Decimal("0.00"),
                "water": Decimal("0.00"),
                "soil": Decimal("0.00"),
                "noise": Decimal("0.00"),
            }
        factor = Decimal("0.25") if self.scrubber_installed else Decimal("1.00")
        return {
            "air": dec(self.air_emission * factor),
            "water": dec(self.water_emission * factor),
            "soil": dec(self.soil_emission * factor),
            "noise": dec(self.noise_emission * factor),
        }

    def total_emission_units(self) -> Decimal:
        eff = self.effective_emissions()
        return dec(eff["air"] + eff["water"] + eff["soil"])

    def install_remediation_scrubber(self) -> None:
        self.scrubber_installed = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "zone_id": self.zone_id,
            "source_type": self.source_type,
            "air_emission": d2s(self.air_emission),
            "water_emission": d2s(self.water_emission),
            "soil_emission": d2s(self.soil_emission),
            "noise_emission": d2s(self.noise_emission),
            "scrubber_installed": self.scrubber_installed,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PollutionSource":
        return cls(
            source_id=str(data["source_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            zone_id=str(data["zone_id"]),
            source_type=str(data["source_type"]),
            air_emission=s2d(data.get("air_emission", "0.00")),
            water_emission=s2d(data.get("water_emission", "0.00")),
            soil_emission=s2d(data.get("soil_emission", "0.00")),
            noise_emission=s2d(data.get("noise_emission", "0.00")),
            scrubber_installed=bool(data.get("scrubber_installed", False)),
            active=bool(data.get("active", True)),
        )


@dataclass
class MonitoringZone:
    zone_id: str
    name_en: str
    name_fa: str
    zone_category: str  # "industrial", "high_traffic", "water_source", "reserve"
    air_quality_index: Decimal = Decimal("80.00")
    water_quality_index: Decimal = Decimal("80.00")
    soil_quality_index: Decimal = Decimal("80.00")
    noise_pollution_index: Decimal = Decimal("25.00")  # lower is quieter (0-100)

    def overall_health(self) -> Decimal:
        quietness = Decimal("100.00") - self.noise_pollution_index
        return dec(
            (
                self.air_quality_index
                + self.water_quality_index
                + self.soil_quality_index
                + quietness
            )
            / Decimal("4")
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "zone_category": self.zone_category,
            "air_quality_index": d2s(self.air_quality_index),
            "water_quality_index": d2s(self.water_quality_index),
            "soil_quality_index": d2s(self.soil_quality_index),
            "noise_pollution_index": d2s(self.noise_pollution_index),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MonitoringZone":
        return cls(
            zone_id=str(data["zone_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            zone_category=str(data["zone_category"]),
            air_quality_index=s2d(data.get("air_quality_index", "80.00")),
            water_quality_index=s2d(data.get("water_quality_index", "80.00")),
            soil_quality_index=s2d(data.get("soil_quality_index", "80.00")),
            noise_pollution_index=s2d(data.get("noise_pollution_index", "25.00")),
        )


@dataclass
class PollutionReport:
    tick: int
    zone_id: str
    air_quality_index: Decimal
    water_quality_index: Decimal
    soil_quality_index: Decimal
    noise_pollution_index: Decimal
    spike_detected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "zone_id": self.zone_id,
            "air_quality_index": d2s(self.air_quality_index),
            "water_quality_index": d2s(self.water_quality_index),
            "soil_quality_index": d2s(self.soil_quality_index),
            "noise_pollution_index": d2s(self.noise_pollution_index),
            "spike_detected": self.spike_detected,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PollutionReport":
        return cls(
            tick=int(data["tick"]),
            zone_id=str(data["zone_id"]),
            air_quality_index=s2d(data["air_quality_index"]),
            water_quality_index=s2d(data["water_quality_index"]),
            soil_quality_index=s2d(data["soil_quality_index"]),
            noise_pollution_index=s2d(data["noise_pollution_index"]),
            spike_detected=bool(data.get("spike_detected", False)),
        )


@dataclass
class MonitoringSystem:
    zones: Dict[str, MonitoringZone] = field(default_factory=dict)
    sources: Dict[str, PollutionSource] = field(default_factory=dict)
    reports: List[PollutionReport] = field(default_factory=list)

    def register_zone(self, zone: MonitoringZone) -> None:
        self.zones[zone.zone_id] = zone

    def register_source(self, source: PollutionSource) -> None:
        self.sources[source.source_id] = source

    def get_zone(self, zone_id: str) -> Optional[MonitoringZone]:
        return self.zones.get(zone_id)

    def get_source(self, source_id: str) -> Optional[PollutionSource]:
        return self.sources.get(source_id)

    def apply_restoration_improvement(
        self,
        zone_id: str,
        air_gain: Decimal = Decimal("0.00"),
        water_gain: Decimal = Decimal("0.00"),
        soil_gain: Decimal = Decimal("0.00"),
        noise_reduction: Decimal = Decimal("0.00"),
    ) -> None:
        zone = self.zones.get(zone_id)
        if zone is None:
            return
        zone.air_quality_index = clamp_dec(zone.air_quality_index + dec(air_gain))
        zone.water_quality_index = clamp_dec(zone.water_quality_index + dec(water_gain))
        zone.soil_quality_index = clamp_dec(zone.soil_quality_index + dec(soil_gain))
        zone.noise_pollution_index = clamp_dec(zone.noise_pollution_index - dec(noise_reduction))

    def compute_policy_effect(
        self, zone_id: str, policy_reduction_pct: Decimal
    ) -> Dict[str, str]:
        """Estimate index recovery from a green policy reduction percentage."""
        zone = self.zones[zone_id]
        factor = dec(policy_reduction_pct) / Decimal("100")
        air_proj = clamp_dec(zone.air_quality_index + Decimal("15.00") * factor)
        water_proj = clamp_dec(zone.water_quality_index + Decimal("12.00") * factor)
        soil_proj = clamp_dec(zone.soil_quality_index + Decimal("10.00") * factor)
        return {
            "zone_id": zone_id,
            "projected_air_quality": d2s(air_proj),
            "projected_water_quality": d2s(water_proj),
            "projected_soil_quality": d2s(soil_proj),
        }

    def tick(self, tick_number: int, policy_bonus: Decimal = Decimal("0.00")) -> List[PollutionReport]:
        """Apply gradual index drift based on active sources and natural recovery."""
        new_reports: List[PollutionReport] = []
        for zid, zone in self.zones.items():
            air_load = Decimal("0.00")
            water_load = Decimal("0.00")
            soil_load = Decimal("0.00")
            noise_load = Decimal("0.00")
            for src in self.sources.values():
                if src.zone_id == zid and src.active:
                    eff = src.effective_emissions()
                    air_load += eff["air"]
                    water_load += eff["water"]
                    soil_load += eff["soil"]
                    noise_load += eff["noise"]

            # Gradual drift: natural self-cleaning + policy bonus minus scaled emission load
            air_drift = Decimal("1.20") + policy_bonus - (air_load * Decimal("0.08"))
            water_drift = Decimal("1.00") + policy_bonus - (water_load * Decimal("0.08"))
            soil_drift = Decimal("0.80") + policy_bonus - (soil_load * Decimal("0.07"))
            noise_drift = (noise_load * Decimal("0.08")) - Decimal("1.00") - policy_bonus

            zone.air_quality_index = clamp_dec(zone.air_quality_index + dec(air_drift))
            zone.water_quality_index = clamp_dec(zone.water_quality_index + dec(water_drift))
            zone.soil_quality_index = clamp_dec(zone.soil_quality_index + dec(soil_drift))
            zone.noise_pollution_index = clamp_dec(zone.noise_pollution_index + dec(noise_drift))

            spike = (
                zone.air_quality_index < Decimal("50.00")
                or zone.water_quality_index < Decimal("50.00")
                or zone.soil_quality_index < Decimal("50.00")
                or zone.noise_pollution_index > Decimal("75.00")
            )
            rep = PollutionReport(
                tick=tick_number,
                zone_id=zid,
                air_quality_index=zone.air_quality_index,
                water_quality_index=zone.water_quality_index,
                soil_quality_index=zone.soil_quality_index,
                noise_pollution_index=zone.noise_pollution_index,
                spike_detected=spike,
            )
            self.reports.append(rep)
            new_reports.append(rep)
        return new_reports

    def compare_regions(self) -> List[Dict[str, str]]:
        """Rank zones from cleanest to most polluted by overall health."""
        ranked = sorted(self.zones.values(), key=lambda z: z.overall_health(), reverse=True)
        return [
            {
                "zone_id": z.zone_id,
                "name_en": z.name_en,
                "overall_health": d2s(z.overall_health()),
                "air": d2s(z.air_quality_index),
                "water": d2s(z.water_quality_index),
                "soil": d2s(z.soil_quality_index),
                "noise": d2s(z.noise_pollution_index),
            }
            for z in ranked
        ]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zones": {k: v.to_dict() for k, v in self.zones.items()},
            "sources": {k: v.to_dict() for k, v in self.sources.items()},
            "reports": [r.to_dict() for r in self.reports],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MonitoringSystem":
        return cls(
            zones={k: MonitoringZone.from_dict(v) for k, v in data.get("zones", {}).items()},
            sources={k: PollutionSource.from_dict(v) for k, v in data.get("sources", {}).items()},
            reports=[PollutionReport.from_dict(r) for r in data.get("reports", [])],
        )


def build_default_monitoring() -> MonitoringSystem:
    """Create industrial, high-traffic, water-source, and reserve zones."""
    sys = MonitoringSystem()
    sys.register_zone(
        MonitoringZone(
            "central_basin", "Central Industrial Basin", "حوزه صنعتی مرکزی",
            "industrial", dec("68.00"), dec("70.00"), dec("72.00"), dec("48.00"),
        )
    )
    sys.register_zone(
        MonitoringZone(
            "metro_corridor", "Metro High-Traffic Corridor", "کریدور پرترافیک مترو",
            "high_traffic", dec("64.00"), dec("78.00"), dec("75.00"), dec("62.00"),
        )
    )
    sys.register_zone(
        MonitoringZone(
            "north_valley", "North Valley Watershed", "حوضه آبریز دره شمالی",
            "water_source", dec("84.00"), dec("86.00"), dec("82.00"), dec("22.00"),
        )
    )
    sys.register_zone(
        MonitoringZone(
            "highlands", "Highlands Biosphere Zone", "منطقه زیست‌کره ارتفاعات",
            "reserve", dec("91.00"), dec("90.00"), dec("88.00"), dec("15.00"),
        )
    )
    return sys
