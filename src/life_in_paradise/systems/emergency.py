"""Accessible-first emergency triage and medical transport dispatch decisions."""
from __future__ import annotations

import math
from typing import Any


class EmergencyDispatchError(ValueError):
    """Raised when an emergency request is incomplete or invalid."""


_TRIAGE_RANK = {"minor": 1, "moderate": 2, "urgent": 3, "critical": 4}


def dispatch_medical_emergency(
    x: float,
    y: float,
    severity: str,
    healthcare_network: dict[str, Any],
    aviation_network: dict[str, Any],
    *,
    remote_or_island: bool = False,
    weather_allows_flight: bool = True,
) -> dict[str, Any]:
    """Recommend a receiving hospital and response mode using planning distances.

    This is a dispatch decision model, not a live emergency service. Road travel
    time and aircraft availability must be supplied by later simulation adapters.
    """
    if severity not in _TRIAGE_RANK:
        raise EmergencyDispatchError(f"Unknown triage level: {severity}")
    hospitals = healthcare_network.get("hospitals", [])
    if not hospitals:
        raise EmergencyDispatchError("No receiving hospitals are available")
    location = {"x": float(x), "y": float(y)}
    nearest_hospital = min(
        hospitals,
        key=lambda item: math.hypot(location["x"] - float(item["x"]), location["y"] - float(item["y"]))
    )
    distance = math.hypot(
        location["x"] - float(nearest_hospital["x"]),
        location["y"] - float(nearest_hospital["y"])
    )
    policy_threshold = 80.0
    should_consider_air = (
        severity == "critical"
        or remote_or_island
        or (severity == "urgent" and distance >= policy_threshold)
    )
    has_air_base = bool(aviation_network.get("medical_air_bases"))
    if should_consider_air and has_air_base and weather_allows_flight:
        mode = "air_ambulance"
        dispatch_status = "air_dispatch_recommended_subject_to_unit_confirmation"
    else:
        mode = "ground_ambulance"
        dispatch_status = "ground_dispatch_recommended"
    return {
        "severity": severity,
        "response_mode": mode,
        "dispatch_status": dispatch_status,
        "receiving_hospital_id": nearest_hospital["id"],
        "receiving_hospital_name": nearest_hospital["name"],
        "estimated_straight_line_distance_km": round(distance, 2),
        "distance_basis": "fictional_atlas_euclidean_planning_estimate",
        "weather_allows_flight": bool(weather_allows_flight),
        "requires_hospital_capacity_confirmation": True,
        "requires_unit_availability_confirmation": True,
        "workflow": [
            "call_received", "location_confirmed", "triage_completed", "unit_selected",
            "receiving_hospital_confirmed", "dispatch_authorised", "patient_transferred",
            "hospital_handover", "insurance_claim_opened"
        ],
    }
