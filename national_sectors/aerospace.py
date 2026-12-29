"""Aerospace Bases & Spaceports subsystem (`aerospace.py` — پایگاه‌های هوا و فضا).

Includes launch pads, mission control centers, satellite ground stations,
research hangars, weather-gated launch windows (`weather_time/` hooks),
satellite missions (`weather`, `telecom`, `earth_observation`), and budgets.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import AccessibilityHub
from .registry import NationRegistry


FACILITY_TYPES: Tuple[str, ...] = (
    "spaceport",
    "mission_control",
    "ground_station",
    "research_hangar",
)

SATELLITE_MISSIONS: Tuple[str, ...] = (
    "weather",
    "telecom",
    "earth_observation",
)

SEVERE_WEATHER_CONDITIONS = frozenset(
    {
        "storm",
        "thunderstorm",
        "heavy_rain",
        "heavy_snow",
        "blizzard",
        "dust_storm",
        "hurricane",
        "tornado",
        "gale",
    }
)


@dataclass(slots=True)
class AerospaceFacility:
    facility_id: str
    region_id: str
    facility_type: str  # spaceport | mission_control | ground_station | research_hangar
    name_fa: str
    name_en: str
    launch_pads: int
    budget_musd: float
    active_launches: int = 0
    delayed_launches: int = 0
    weather_window_open: bool = True


@dataclass(slots=True)
class SatelliteMission:
    satellite_id: str
    region_id: str
    facility_id: str
    mission_type: str  # weather | telecom | earth_observation
    name_fa: str
    name_en: str
    payload_kg: float
    orbit_km: int
    status: str  # scheduled | delayed_weather | launched | operational
    health: float  # 0.0 .. 100.0
    scheduled_tick: int = 0
    launched_tick: Optional[int] = None


def is_weather_safe_for_launch(weather: Optional[Dict[str, object]]) -> Tuple[bool, str]:
    """Evaluate `weather_time/` telemetry for safe orbital launch window."""
    if not weather:
        return True, "clear"
    if bool(weather.get("severe", False)):
        return False, str(weather.get("condition", "severe_weather"))
    condition = str(weather.get("condition", "clear")).lower()
    if condition in SEVERE_WEATHER_CONDITIONS:
        return False, condition
    wind_kmh = float(weather.get("wind_kmh", 0.0))
    if wind_kmh >= 55.0:
        return False, "high_wind"
    visibility_km = float(weather.get("visibility_km", 10.0))
    if visibility_km < 3.0:
        return False, "low_visibility"
    return True, condition


class AerospaceSubsystem:
    """Nationwide aerospace bases, ground stations, and satellite missions."""

    def __init__(
        self,
        registry: NationRegistry,
        a11y: AccessibilityHub,
        seed: int = 42,
    ) -> None:
        self._registry = registry
        self._a11y = a11y
        self._seed = seed
        self._facilities: Dict[str, AerospaceFacility] = {}
        self._region_facility_map: Dict[str, str] = {}  # every region has direct coverage
        self._host_region_facilities: Dict[str, List[str]] = {}
        self._satellites: Dict[str, SatelliteMission] = {}
        self._sat_seq: int = 0
        self._dirty_facilities: set[str] = set()
        self._build_baseline()

    def _build_baseline(self) -> None:
        rng = random.Random(self._seed + 202)
        spaceport_ids: List[str] = []

        for spec in self._registry.regions:
            rid = spec.region_id
            # Spaceports every 20th region (50 major spaceports nationwide)
            if spec.index % 20 == 0:
                ftype = "spaceport"
                pads = rng.randint(2, 6)
                budget = round(rng.uniform(220.0, 950.0), 1)
                name_fa = f"پایگاه پرتاب فضایی {spec.name_fa}"
                name_en = f"Spaceport - {spec.name_en}"
            elif spec.index % 10 == 0:
                ftype = "mission_control"
                pads = 0
                budget = round(rng.uniform(90.0, 260.0), 1)
                name_fa = f"مرکز کنترل مأموریت {spec.name_fa}"
                name_en = f"Mission Control - {spec.name_en}"
            elif spec.index % 5 == 0:
                ftype = "research_hangar"
                pads = 0
                budget = round(rng.uniform(45.0, 140.0), 1)
                name_fa = f"آشیانه پژوهش هوافضا {spec.name_fa}"
                name_en = f"Aerospace Research Hangar - {spec.name_en}"
            else:
                ftype = "ground_station"
                pads = 0
                budget = round(rng.uniform(12.0, 55.0), 1)
                name_fa = f"ایستگاه زمینی ماهواره {spec.name_fa}"
                name_en = f"Satellite Ground Station - {spec.name_en}"

            fid = f"aero_{rid}"
            self._facilities[fid] = AerospaceFacility(
                facility_id=fid,
                region_id=rid,
                facility_type=ftype,
                name_fa=name_fa,
                name_en=name_en,
                launch_pads=pads,
                budget_musd=budget,
            )
            self._host_region_facilities[rid] = [fid]
            self._region_facility_map[rid] = fid
            if ftype == "spaceport":
                spaceport_ids.append(fid)

        # Seed initial operational national satellites
        for i in range(1, 31):
            sp_id = spaceport_ids[(i - 1) % len(spaceport_ids)]
            sp = self._facilities[sp_id]
            mission = SATELLITE_MISSIONS[(i - 1) % len(SATELLITE_MISSIONS)]
            sat_id = f"sat_{i:04d}"
            self._satellites[sat_id] = SatelliteMission(
                satellite_id=sat_id,
                region_id=sp.region_id,
                facility_id=sp_id,
                mission_type=mission,
                name_fa=f"ماهواره ملی {mission} شماره {i}",
                name_en=f"National {mission.replace('_', ' ').title()} Sat-{i}",
                payload_kg=round(rng.uniform(180.0, 1850.0), 1),
                orbit_km=rng.choice([450, 550, 680, 35786 if mission == "telecom" else 720]),
                status="operational",
                health=round(rng.uniform(86.0, 99.5), 1),
                scheduled_tick=0,
                launched_tick=0,
            )
        self._sat_seq = 30

    def get_facility(self, facility_id: str) -> Optional[AerospaceFacility]:
        return self._facilities.get(facility_id)

    def get_region_facility(self, region_id: str) -> Optional[AerospaceFacility]:
        fid = self._region_facility_map.get(region_id)
        return self._facilities.get(fid) if fid else None

    def get_spaceports(self) -> List[AerospaceFacility]:
        return [f for f in self._facilities.values() if f.facility_type == "spaceport"]

    def get_satellite(self, satellite_id: str) -> Optional[SatelliteMission]:
        return self._satellites.get(satellite_id)

    def schedule_launch(
        self,
        region_id: str,
        mission_type: str,
        *,
        name_fa: Optional[str] = None,
        name_en: Optional[str] = None,
        payload_kg: float = 420.0,
        orbit_km: int = 550,
        tick: int = 0,
    ) -> SatelliteMission:
        """Schedule a satellite launch at the region's facility (or nearest spaceport)."""
        if mission_type not in SATELLITE_MISSIONS:
            raise ValueError(f"Unsupported mission_type: {mission_type!r}")
        spec = self._registry.require(region_id)
        fac = self.get_region_facility(region_id)
        if fac is None or fac.launch_pads <= 0:
            # Find deterministic spaceport for launch
            spaceports = self.get_spaceports()
            fac = spaceports[(spec.index - 1) % len(spaceports)]

        self._sat_seq += 1
        sat_id = f"sat_{self._sat_seq:04d}"
        sat = SatelliteMission(
            satellite_id=sat_id,
            region_id=fac.region_id,
            facility_id=fac.facility_id,
            mission_type=mission_type,
            name_fa=name_fa or f"ماهواره {mission_type} شماره {self._sat_seq}",
            name_en=name_en or f"{mission_type.replace('_', ' ').title()} Sat-{self._sat_seq}",
            payload_kg=round(float(payload_kg), 1),
            orbit_km=int(orbit_km),
            status="scheduled",
            health=100.0,
            scheduled_tick=tick,
        )
        self._satellites[sat_id] = sat
        self._a11y.emit(
            message_fa=f"پرتاب {sat.name_fa} در {fac.name_fa} زمان‌بندی شد.",
            message_en=f"Launch of {sat.name_en} scheduled at {fac.name_en}.",
            aria_live="polite",
            sound_key="aerospace.launch.scheduled",
            category="aerospace",
            region_id=fac.region_id,
            tick=tick,
        )
        return sat

    def attempt_launch(
        self,
        satellite_id: str,
        *,
        weather: Optional[Dict[str, object]] = None,
        tick: int = 0,
    ) -> SatelliteMission:
        """Attempt launch, gating strictly on weather safety window."""
        sat = self._satellites[satellite_id]
        fac = self._facilities[sat.facility_id]
        safe, reason = is_weather_safe_for_launch(weather)
        fac.weather_window_open = safe
        self._dirty_facilities.add(fac.facility_id)

        if not safe:
            sat.status = "delayed_weather"
            fac.delayed_launches += 1
            self._a11y.emit(
                message_fa=(
                    f"پرتاب {sat.name_fa} در {fac.name_fa} به دلیل شرایط نامساعد جوی "
                    f"({reason}) به تعویق افتاد."
                ),
                message_en=(
                    f"Launch of {sat.name_en} at {fac.name_en} delayed due to "
                    f"severe weather ({reason})."
                ),
                aria_live="assertive",
                sound_key="aerospace.launch.delayed",
                category="aerospace",
                region_id=fac.region_id,
                tick=tick,
            )
            return sat

        sat.status = "launched"
        sat.launched_tick = tick
        fac.active_launches += 1
        self._a11y.emit(
            message_fa=(
                f"پرتاب موفق {sat.name_fa} از {fac.name_fa} با محموله "
                f"{sat.payload_kg:.1f} کیلوگرم انجام شد."
            ),
            message_en=(
                f"Successful launch of {sat.name_en} from {fac.name_en} "
                f"with {sat.payload_kg:.1f} kg payload."
            ),
            aria_live="polite",
            sound_key="aerospace.launch.success",
            category="aerospace",
            region_id=fac.region_id,
            tick=tick,
        )
        return sat

    def tick(
        self,
        *,
        weather_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        tick: int = 0,
    ) -> Dict[str, int]:
        launched = 0
        delayed = 0
        for sat in self._satellites.values():
            if sat.status == "launched":
                sat.status = "operational"
            elif sat.status in ("scheduled", "delayed_weather"):
                w = weather_by_region.get(sat.region_id) if weather_by_region else None
                res = self.attempt_launch(sat.satellite_id, weather=w, tick=tick)
                if res.status == "launched":
                    launched += 1
                else:
                    delayed += 1
        return {"launched": launched, "delayed": delayed}

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        fac = self.get_region_facility(region_id)
        if fac is None:
            return {}
        region_sats = [asdict(s) for s in self._satellites.values() if s.region_id == region_id]
        return {
            "facility": asdict(fac),
            "satellites_count": len(region_sats),
            "satellites": region_sats,
        }

    def get_summary(self) -> Dict[str, object]:
        by_type: Dict[str, int] = {}
        total_budget = 0.0
        total_pads = 0
        for f in self._facilities.values():
            by_type[f.facility_type] = by_type.get(f.facility_type, 0) + 1
            total_budget += f.budget_musd
            total_pads += f.launch_pads
        sat_status: Dict[str, int] = {}
        for s in self._satellites.values():
            sat_status[s.status] = sat_status.get(s.status, 0) + 1
        return {
            "total_facilities": len(self._facilities),
            "facilities_by_type": by_type,
            "total_launch_pads": total_pads,
            "total_budget_musd": round(total_budget, 1),
            "total_satellites": len(self._satellites),
            "satellites_by_status": sat_status,
        }

    def export_delta(self) -> Dict[str, object]:
        facs = {
            fid: {
                "active_launches": self._facilities[fid].active_launches,
                "delayed_launches": self._facilities[fid].delayed_launches,
                "weather_window_open": self._facilities[fid].weather_window_open,
                "budget_musd": self._facilities[fid].budget_musd,
            }
            for fid in sorted(self._dirty_facilities)
            if fid in self._facilities
        }
        return {
            "facilities": facs,
            "satellites": [asdict(s) for s in self._satellites.values()],
            "sat_seq": self._sat_seq,
        }

    def apply_delta(self, delta: Dict[str, object]) -> None:
        for fid, patch in dict(delta.get("facilities", {})).items():
            fac = self._facilities.get(fid)
            if fac is None:
                continue
            for key in ("active_launches", "delayed_launches", "weather_window_open", "budget_musd"):
                if key in patch:
                    setattr(fac, key, patch[key])
            self._dirty_facilities.add(fid)

        self._satellites.clear()
        for raw in delta.get("satellites", []):
            sat = SatelliteMission(**raw)
            self._satellites[sat.satellite_id] = sat
        self._sat_seq = int(delta.get("sat_seq", len(self._satellites)))
