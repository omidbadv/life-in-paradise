"""Public API for the Life in Paradise driving simulator package."""

from .announcements import announce_alerts, announce_telemetry, announce_turn_by_turn, live_cue
from .environment import RoadConditions, RoadHazard, TrafficSignal, compute_road_conditions
from .engine import SCHEMA_VERSION, DrivingSimulator
from .vehicles import VEHICLE_SPECS, VehicleClass, VehicleSpec, VehicleState, get_vehicle_spec

__all__ = [
    "DrivingSimulator",
    "RoadConditions",
    "RoadHazard",
    "SCHEMA_VERSION",
    "TrafficSignal",
    "VEHICLE_SPECS",
    "VehicleClass",
    "VehicleSpec",
    "VehicleState",
    "announce_alerts",
    "announce_telemetry",
    "announce_turn_by_turn",
    "compute_road_conditions",
    "get_vehicle_spec",
    "live_cue",
]
