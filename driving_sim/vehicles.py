"""Vehicle specifications and mutable state for car, motorcycle, and bicycle."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Tuple


class VehicleClass(str, Enum):
    CAR = "car"
    MOTORCYCLE = "motorcycle"
    BICYCLE = "bicycle"

    @property
    def label_fa(self) -> str:
        return {
            VehicleClass.CAR: "ماشین",
            VehicleClass.MOTORCYCLE: "موتورسیکلت",
            VehicleClass.BICYCLE: "دوچرخه",
        }[self]

    @property
    def label_en(self) -> str:
        return self.value.capitalize()


@dataclass(frozen=True)
class VehicleSpec:
    vehicle_class: VehicleClass
    max_speed_kmh: float
    acceleration_kmh_s: float
    braking_kmh_s: float
    max_gear: int
    idle_rpm: float
    max_rpm: float
    gear_speed_bands: Tuple[float, ...]
    fuel_burn_per_km: float  # % of tank/battery per km (0 for standard bike stamina)
    stamina_burn_per_km: float  # % rider stamina per km
    tire_wear_per_km: float
    uses_fuel: bool
    has_horn: bool
    has_bell: bool
    has_turn_signals: bool
    sound_engine_preset: str
    sound_alert_preset: str


VEHICLE_SPECS: Dict[VehicleClass, VehicleSpec] = {
    VehicleClass.CAR: VehicleSpec(
        vehicle_class=VehicleClass.CAR,
        max_speed_kmh=140.0,
        acceleration_kmh_s=11.0,
        braking_kmh_s=22.0,
        max_gear=5,
        idle_rpm=850.0,
        max_rpm=6200.0,
        gear_speed_bands=(0.0, 22.0, 44.0, 68.0, 96.0, 140.0),
        fuel_burn_per_km=0.95,
        stamina_burn_per_km=0.05,
        tire_wear_per_km=0.12,
        uses_fuel=True,
        has_horn=True,
        has_bell=False,
        has_turn_signals=True,
        sound_engine_preset="car_engine_loop",
        sound_alert_preset="car_horn",
    ),
    VehicleClass.MOTORCYCLE: VehicleSpec(
        vehicle_class=VehicleClass.MOTORCYCLE,
        max_speed_kmh=160.0,
        acceleration_kmh_s=16.5,
        braking_kmh_s=24.0,
        max_gear=6,
        idle_rpm=1200.0,
        max_rpm=9500.0,
        gear_speed_bands=(0.0, 20.0, 42.0, 68.0, 95.0, 125.0, 160.0),
        fuel_burn_per_km=0.65,
        stamina_burn_per_km=0.18,
        tire_wear_per_km=0.22,
        uses_fuel=True,
        has_horn=True,
        has_bell=False,
        has_turn_signals=True,
        sound_engine_preset="motorcycle_rev",
        sound_alert_preset="car_horn",
    ),
    VehicleClass.BICYCLE: VehicleSpec(
        vehicle_class=VehicleClass.BICYCLE,
        max_speed_kmh=34.0,
        acceleration_kmh_s=4.5,
        braking_kmh_s=10.5,
        max_gear=7,
        idle_rpm=0.0,
        max_rpm=110.0,  # interpreted as pedaling cadence (RPM)
        gear_speed_bands=(0.0, 6.0, 11.0, 16.0, 20.0, 24.0, 29.0, 34.0),
        fuel_burn_per_km=0.0,
        stamina_burn_per_km=3.2,
        tire_wear_per_km=0.08,
        uses_fuel=False,
        has_horn=False,
        has_bell=True,
        has_turn_signals=False,
        sound_engine_preset="bicycle_pedaling",
        sound_alert_preset="bicycle_bell",
    ),
}


@dataclass
class VehicleState:
    vehicle_class: VehicleClass
    speed_kmh: float = 0.0
    gear: int = 1
    rpm_or_cadence: float = 0.0
    lane: int = 1  # 0=left, 1=center, 2=right
    steering_angle_deg: float = 0.0  # -35..+35
    fuel_pct: float = 100.0
    stamina_pct: float = 100.0
    tire_health_pct: float = 100.0
    odometer_km: float = 0.0
    turn_signal: str = "off"  # off | left | right
    headlights_on: bool = False
    engine_on: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "vehicle_class": self.vehicle_class.value,
            "speed_kmh": round(self.speed_kmh, 2),
            "gear": self.gear,
            "rpm_or_cadence": round(self.rpm_or_cadence, 1),
            "lane": self.lane,
            "steering_angle_deg": round(self.steering_angle_deg, 1),
            "fuel_pct": round(self.fuel_pct, 2),
            "stamina_pct": round(self.stamina_pct, 2),
            "tire_health_pct": round(self.tire_health_pct, 2),
            "odometer_km": round(self.odometer_km, 3),
            "turn_signal": self.turn_signal,
            "headlights_on": self.headlights_on,
            "engine_on": self.engine_on,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VehicleState":
        return cls(
            vehicle_class=VehicleClass(str(data["vehicle_class"])),
            speed_kmh=float(data.get("speed_kmh", 0.0)),
            gear=int(data.get("gear", 1)),
            rpm_or_cadence=float(data.get("rpm_or_cadence", 0.0)),
            lane=int(data.get("lane", 1)),
            steering_angle_deg=float(data.get("steering_angle_deg", 0.0)),
            fuel_pct=float(data.get("fuel_pct", 100.0)),
            stamina_pct=float(data.get("stamina_pct", 100.0)),
            tire_health_pct=float(data.get("tire_health_pct", 100.0)),
            odometer_km=float(data.get("odometer_km", 0.0)),
            turn_signal=str(data.get("turn_signal", "off")),
            headlights_on=bool(data.get("headlights_on", False)),
            engine_on=bool(data.get("engine_on", True)),
        )


def get_vehicle_spec(vehicle_class: VehicleClass | str) -> VehicleSpec:
    vc = vehicle_class if isinstance(vehicle_class, VehicleClass) else VehicleClass(vehicle_class.strip().lower())
    return VEHICLE_SPECS[vc]
