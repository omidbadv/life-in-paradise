"""Section G: Hospital Emergency Capacity, Surge Operations & Return-to-Normal Recovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional

from .models import clamp_score


@dataclass
class HospitalUnit:
    """Fictional hospital emergency operations unit."""

    hospital_id: str
    district_id: str
    base_capacity: int
    surge_capacity_added: int = 0
    occupied: int = 0
    staff_on_duty: int = 20
    ems_units_available: int = 4
    equipment_stock: Dict[str, int] = field(
        default_factory=lambda: {"mobility_kits": 30, "monitoring_units": 20, "supply_packs": 60}
    )

    @property
    def effective_capacity(self) -> int:
        return self.base_capacity + self.surge_capacity_added

    @property
    def occupancy_rate(self) -> float:
        if self.effective_capacity <= 0:
            return 100.0
        return round((self.occupied / self.effective_capacity) * 100.0, 2)

    @property
    def mode(self) -> str:
        if self.surge_capacity_added > 0:
            return "surge"
        if self.occupancy_rate >= 85.0:
            return "elevated"
        return "normal"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hospital_id": self.hospital_id,
            "district_id": self.district_id,
            "base_capacity": self.base_capacity,
            "surge_capacity_added": self.surge_capacity_added,
            "occupied": self.occupied,
            "staff_on_duty": self.staff_on_duty,
            "ems_units_available": self.ems_units_available,
            "equipment_stock": dict(self.equipment_stock),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HospitalUnit":
        return cls(
            hospital_id=str(data["hospital_id"]),
            district_id=str(data["district_id"]),
            base_capacity=int(data["base_capacity"]),
            surge_capacity_added=int(data.get("surge_capacity_added", 0)),
            occupied=int(data.get("occupied", 0)),
            staff_on_duty=int(data.get("staff_on_duty", 20)),
            ems_units_available=int(data.get("ems_units_available", 4)),
            equipment_stock={k: int(v) for k, v in data.get("equipment_stock", {}).items()},
        )


@dataclass
class RecoveryStep:
    """Action item in a return-to-normal-capacity recovery plan."""

    step_order: int
    hospital_id: str
    action: str
    target_value: int
    completed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_order": self.step_order,
            "hospital_id": self.hospital_id,
            "action": self.action,
            "target_value": self.target_value,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RecoveryStep":
        return cls(
            step_order=int(data["step_order"]),
            hospital_id=str(data["hospital_id"]),
            action=str(data["action"]),
            target_value=int(data["target_value"]),
            completed=bool(data.get("completed", False)),
        )


class EmergencyOpsCenter:
    """Coordinates hospital capacity, surge expansion, EMS, staffing, and recovery plans."""

    def __init__(self) -> None:
        self.hospitals: Dict[str, HospitalUnit] = {
            "hosp-central": HospitalUnit(
                hospital_id="hosp-central",
                district_id="central",
                base_capacity=50,
                occupied=32,
                staff_on_duty=28,
                ems_units_available=5,
            ),
            "hosp-harbor": HospitalUnit(
                hospital_id="hosp-harbor",
                district_id="harbor",
                base_capacity=35,
                occupied=19,
                staff_on_duty=18,
                ems_units_available=3,
            ),
        }
        self.active_scenarios: List[str] = []
        self.collaboration_log: List[str] = []
        self.recovery_plan: List[RecoveryStep] = []

    def activate_surge_capacity(self, hospital_id: str, extra_beds: int, extra_staff: int = 0) -> HospitalUnit:
        if extra_beds <= 0:
            raise ValueError("extra_beds must be positive")
        h = self.hospitals[hospital_id]
        h.surge_capacity_added += extra_beds
        h.staff_on_duty += extra_staff
        self.collaboration_log.append(
            f"Activated surge at {hospital_id}: +{extra_beds} beds, +{extra_staff} staff."
        )
        return h

    def reallocate_staff(self, source_id: str, target_id: str, count: int) -> None:
        src = self.hospitals[source_id]
        dst = self.hospitals[target_id]
        if count <= 0 or src.staff_on_duty < count:
            raise ValueError("Invalid staff reallocation count")
        src.staff_on_duty -= count
        dst.staff_on_duty += count
        self.collaboration_log.append(f"Reallocated {count} staff from {source_id} to {target_id}.")

    def coordinate_transfer(self, source_id: str, target_id: str, count: int) -> None:
        """Inter-hospital collaboration and EMS transfer."""
        src = self.hospitals[source_id]
        dst = self.hospitals[target_id]
        if count <= 0 or src.occupied < count:
            raise ValueError("Invalid transfer count")
        if dst.occupied + count > dst.effective_capacity:
            raise ValueError(f"Target hospital '{target_id}' lacks capacity for transfer of {count}")
        src.occupied -= count
        dst.occupied += count
        self.collaboration_log.append(f"EMS transferred {count} cases from {source_id} to {target_id}.")

    def update_equipment_stock(self, hospital_id: str, item_name: str, delta: int) -> int:
        h = self.hospitals[hospital_id]
        new_val = max(0, h.equipment_stock.get(item_name, 0) + delta)
        h.equipment_stock[item_name] = new_val
        return new_val

    def run_fictional_scenario(self, scenario_name: str, incoming_load: int, primary_hospital_id: str = "hosp-central") -> Dict[str, Any]:
        """Run a fictional city event scenario (e.g., Harbor Festival Crowd Surge)."""
        self.active_scenarios.append(scenario_name)
        h = self.hospitals[primary_hospital_id]
        h.occupied += incoming_load
        if h.occupied > h.effective_capacity:
            deficit = h.occupied - h.effective_capacity
            self.activate_surge_capacity(primary_hospital_id, extra_beds=deficit + 10, extra_staff=6)
        self.recovery_plan = self.build_recovery_plan(primary_hospital_id)
        return self.status_report()

    def build_recovery_plan(self, hospital_id: str) -> List[RecoveryStep]:
        h = self.hospitals[hospital_id]
        steps = [
            RecoveryStep(1, hospital_id, "step_down_occupancy", min(h.occupied, int(h.base_capacity * 0.75))),
            RecoveryStep(2, hospital_id, "release_surge_beds", 0),
            RecoveryStep(3, hospital_id, "restock_supply_packs", max(60, h.equipment_stock.get("supply_packs", 0))),
        ]
        return steps

    def execute_recovery_plan(self, hospital_id: str) -> HospitalUnit:
        """Execute return-to-normal-capacity recovery steps for a hospital."""
        h = self.hospitals[hospital_id]
        for step in self.recovery_plan:
            if step.hospital_id != hospital_id or step.completed:
                continue
            if step.action == "step_down_occupancy":
                h.occupied = min(h.occupied, step.target_value)
            elif step.action == "release_surge_beds":
                h.surge_capacity_added = step.target_value
            elif step.action == "restock_supply_packs":
                h.equipment_stock["supply_packs"] = max(h.equipment_stock.get("supply_packs", 0), step.target_value)
            step.completed = True
        self.collaboration_log.append(f"Completed return-to-normal recovery plan for {hospital_id}.")
        return h

    def status_report(self) -> Dict[str, Any]:
        return {
            "active_scenarios": list(self.active_scenarios),
            "hospitals": {
                hid: {
                    "effective_capacity": h.effective_capacity,
                    "base_capacity": h.base_capacity,
                    "surge_capacity_added": h.surge_capacity_added,
                    "occupied": h.occupied,
                    "occupancy_rate": h.occupancy_rate,
                    "mode": h.mode,
                    "staff_on_duty": h.staff_on_duty,
                    "ems_units_available": h.ems_units_available,
                    "equipment_stock": dict(h.equipment_stock),
                }
                for hid, h in self.hospitals.items()
            },
            "recovery_plan": [s.to_dict() for s in self.recovery_plan],
            "collaboration_log": list(self.collaboration_log),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hospitals": {k: v.to_dict() for k, v in self.hospitals.items()},
            "active_scenarios": list(self.active_scenarios),
            "collaboration_log": list(self.collaboration_log),
            "recovery_plan": [s.to_dict() for s in self.recovery_plan],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EmergencyOpsCenter":
        ops = cls()
        if data.get("hospitals"):
            ops.hospitals = {k: HospitalUnit.from_dict(v) for k, v in data["hospitals"].items()}
        ops.active_scenarios = list(data.get("active_scenarios", []))
        ops.collaboration_log = list(data.get("collaboration_log", []))
        ops.recovery_plan = [RecoveryStep.from_dict(s) for s in data.get("recovery_plan", [])]
        return ops
