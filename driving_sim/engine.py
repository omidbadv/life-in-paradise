"""Accessible car, motorcycle, and bicycle driving simulator engine."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .announcements import announce_alerts, announce_telemetry, announce_turn_by_turn, live_cue
from .environment import RoadConditions, RoadHazard, TrafficSignal, compute_road_conditions
from .vehicles import VehicleClass, VehicleSpec, VehicleState, get_vehicle_spec

SCHEMA_VERSION = 1


class DrivingSimulator:
    """Physics-lite, screen-reader-ready driving simulator for Paradise roads."""

    def __init__(
        self,
        vehicle_class: VehicleClass | str = VehicleClass.CAR,
        seed: Optional[int] = None,
        zone_id: str = "urban_core",
    ) -> None:
        self._rng = random.Random(seed)
        self.spec: VehicleSpec = get_vehicle_spec(vehicle_class)
        self.state = VehicleState(
            vehicle_class=self.spec.vehicle_class,
            rpm_or_cadence=self.spec.idle_rpm,
        )
        self.zone_id = zone_id
        self.signal: TrafficSignal = TrafficSignal.GREEN
        self._signal_timer_s: float = 0.0
        self.hazards: List[RoadHazard] = []
        self.collisions: int = 0
        self.red_light_violations: int = 0

    def switch_vehicle(self, vehicle_class: VehicleClass | str) -> Dict[str, Any]:
        self.spec = get_vehicle_spec(vehicle_class)
        self.state = VehicleState(
            vehicle_class=self.spec.vehicle_class,
            rpm_or_cadence=self.spec.idle_rpm,
        )
        return {
            "vehicle_class": self.spec.vehicle_class.value,
            "sound_event": self.spec.sound_engine_preset,
        }

    def shift_gear(self, delta: int) -> int:
        new_gear = max(1, min(self.spec.max_gear, self.state.gear + delta))
        self.state.gear = new_gear
        return self.state.gear

    def set_turn_signal(self, direction: str) -> str:
        if not self.spec.has_turn_signals:
            self.state.turn_signal = "off"
            return "off"
        if direction not in ("off", "left", "right"):
            raise ValueError("direction must be 'off', 'left', or 'right'")
        self.state.turn_signal = direction
        return direction

    def toggle_headlights(self, enabled: Optional[bool] = None) -> bool:
        self.state.headlights_on = (not self.state.headlights_on) if enabled is None else bool(enabled)
        return self.state.headlights_on

    def change_lane(self, delta: int, lang: str = "fa") -> Dict[str, Any]:
        old_lane = self.state.lane
        self.state.lane = max(0, min(2, self.state.lane + delta))
        moved = self.state.lane != old_lane
        self.state.steering_angle_deg = -15.0 if delta < 0 else (15.0 if delta > 0 else 0.0)
        msg = (
            f"تغییر خط به {['چپ', 'وسط', 'راست'][self.state.lane]}."
            if lang == "fa"
            else f"Moved to {['left', 'center', 'right'][self.state.lane]} lane."
        )
        return {
            "moved": moved,
            "lane": self.state.lane,
            "announcement": live_cue(msg, lang=lang, sound_event="turn_signal_click" if moved else ""),
        }

    def honk_or_bell(self, lang: str = "fa") -> Dict[str, Any]:
        if self.spec.has_bell:
            msg = "زنگ دوچرخه زده شد." if lang == "fa" else "Bicycle bell rung."
            return {"sound_event": "bicycle_bell", "announcement": live_cue(msg, lang=lang)}
        msg = "بوق زده شد." if lang == "fa" else "Horn sounded."
        return {"sound_event": "car_horn", "announcement": live_cue(msg, lang=lang)}

    def spawn_hazard(self, hazard: RoadHazard) -> None:
        self.hazards.append(hazard)

    def refuel_or_rest(self) -> None:
        self.state.fuel_pct = 100.0
        self.state.stamina_pct = 100.0

    def _update_rpm_or_cadence(self, throttle: float) -> None:
        low_band = self.spec.gear_speed_bands[max(0, self.state.gear - 1)]
        high_band = self.spec.gear_speed_bands[min(len(self.spec.gear_speed_bands) - 1, self.state.gear)]
        span = max(1.0, high_band - low_band)
        ratio = max(0.0, min(1.3, (self.state.speed_kmh - low_band) / span))
        if self.spec.vehicle_class == VehicleClass.BICYCLE:
            self.state.rpm_or_cadence = round(
                min(self.spec.max_rpm, ratio * 85.0 + throttle * 20.0), 1
            )
        else:
            rpm = self.spec.idle_rpm + ratio * (self.spec.max_rpm - self.spec.idle_rpm)
            self.state.rpm_or_cadence = round(min(self.spec.max_rpm, max(self.spec.idle_rpm, rpm)), 1)

    def step(
        self,
        dt_seconds: float = 1.0,
        throttle: float = 0.0,
        brake: float = 0.0,
        steering_deg: float = 0.0,
        weather_time: Optional[Any] = None,
        lang: str = "fa",
    ) -> Dict[str, Any]:
        if dt_seconds <= 0:
            raise ValueError("dt_seconds must be > 0")

        throttle = max(0.0, min(1.0, float(throttle)))
        brake = max(0.0, min(1.0, float(brake)))
        self.state.steering_angle_deg = max(-35.0, min(35.0, float(steering_deg)))

        conds: RoadConditions = compute_road_conditions(weather_time, zone_id=self.zone_id)
        sound_events: List[str] = []

        # Energy / fuel gating
        if self.spec.uses_fuel and self.state.fuel_pct <= 0.0:
            throttle = 0.0
        if self.spec.vehicle_class == VehicleClass.BICYCLE and self.state.stamina_pct <= 0.0:
            throttle = 0.0

        # Acceleration and grip-affected braking
        max_allowed = self.spec.max_speed_kmh * (0.65 + 0.35 * conds.grip_factor)
        accel = throttle * self.spec.acceleration_kmh_s * (0.6 + 0.4 * conds.grip_factor)
        decel = brake * self.spec.braking_kmh_s * conds.grip_factor
        drag = 1.6 if self.spec.vehicle_class == VehicleClass.BICYCLE else 1.2

        prev_speed = self.state.speed_kmh
        new_speed = prev_speed + (accel - decel - drag) * dt_seconds
        self.state.speed_kmh = max(0.0, min(max_allowed, new_speed))

        if brake > 0.65 and prev_speed > 25.0:
            sound_events.append("brake_screech")
        if throttle > 0.05 and self.state.speed_kmh > 1.0:
            sound_events.append(self.spec.sound_engine_preset)

        # Auto-advance distance, fuel, stamina, and tire wear
        dist_km = (self.state.speed_kmh / 3600.0) * dt_seconds
        dist_m = dist_km * 1000.0
        self.state.odometer_km += dist_km
        if self.spec.uses_fuel:
            self.state.fuel_pct = max(0.0, self.state.fuel_pct - dist_km * self.spec.fuel_burn_per_km)
        self.state.stamina_pct = max(0.0, self.state.stamina_pct - dist_km * self.spec.stamina_burn_per_km)
        self.state.tire_health_pct = max(0.0, self.state.tire_health_pct - dist_km * self.spec.tire_wear_per_km)

        # Update RPM or cadence
        self._update_rpm_or_cadence(throttle)

        # Cycle traffic signal every ~20s
        self._signal_timer_s += dt_seconds
        if self._signal_timer_s >= 20.0:
            self._signal_timer_s = 0.0
            cycle = {
                TrafficSignal.GREEN: TrafficSignal.YELLOW,
                TrafficSignal.YELLOW: TrafficSignal.RED,
                TrafficSignal.RED: TrafficSignal.GREEN,
            }
            self.signal = cycle[self.signal]

        if self.signal == TrafficSignal.RED and self.state.speed_kmh > 15.0 and throttle > 0.2:
            self.red_light_violations += 1

        # Move hazards closer and detect collisions
        remaining: List[RoadHazard] = []
        for hz in self.hazards:
            nd = hz.distance_m - dist_m
            if nd <= 0.0:
                if hz.lane == self.state.lane and self.state.speed_kmh > 5.0:
                    self.collisions += 1
                    sound_events.append("error_tone")
                continue
            remaining.append(
                RoadHazard(hz.hazard_type, hz.lane, nd, hz.description_fa, hz.description_en)
            )
        self.hazards = remaining

        alert_cues = announce_alerts(self.signal, self.hazards, conds, self.state, lang=lang)

        return {
            "vehicle": self.state.to_dict(),
            "conditions": conds.to_dict(),
            "signal": self.signal.value,
            "hazards": [h.to_dict() for h in self.hazards],
            "collisions": self.collisions,
            "red_light_violations": self.red_light_violations,
            "sound_events": sound_events,
            "telemetry": announce_telemetry(self.state, lang=lang),
            "alerts": alert_cues,
        }

    def navigation_cue(self, instruction: str, distance_m: float, lang: str = "fa") -> Dict[str, Any]:
        return announce_turn_by_turn(instruction, distance_m, lang=lang)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "zone_id": self.zone_id,
            "state": self.state.to_dict(),
            "signal": self.signal.value,
            "signal_timer_s": self._signal_timer_s,
            "hazards": [h.to_dict() for h in self.hazards],
            "collisions": self.collisions,
            "red_light_violations": self.red_light_violations,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DrivingSimulator":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Unsupported driving_sim schema_version: {data.get('schema_version')!r}")
        st = VehicleState.from_dict(data["state"])
        sim = cls(vehicle_class=st.vehicle_class, zone_id=str(data.get("zone_id", "urban_core")))
        sim.state = st
        sim.signal = TrafficSignal(str(data.get("signal", "green")))
        sim._signal_timer_s = float(data.get("signal_timer_s", 0.0))
        sim.hazards = [
            RoadHazard(
                h["hazard_type"],
                int(h["lane"]),
                float(h["distance_m"]),
                str(h["description_fa"]),
                str(h["description_en"]),
            )
            for h in data.get("hazards", [])
        ]
        sim.collisions = int(data.get("collisions", 0))
        sim.red_light_violations = int(data.get("red_light_violations", 0))
        return sim

    def save_to_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_from_json(cls, path: Union[str, Path]) -> "DrivingSimulator":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
