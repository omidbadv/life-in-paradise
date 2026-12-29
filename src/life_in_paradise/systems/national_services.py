"""Game-facing facade that joins healthcare, insurance, aviation and emergencies."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from life_in_paradise.systems.aviation import build_national_aviation_network
from life_in_paradise.systems.clinical_simulation import ClinicalSimulation
from life_in_paradise.systems.emergency import dispatch_medical_emergency
from life_in_paradise.systems.healthcare import build_national_healthcare_network
from life_in_paradise.systems.insurance import calculate_insurance_claim, load_insurance_plans


class NationalServicesError(ValueError):
    """Raised when a game command refers to an unknown national service entity."""


class NationalServices:
    """Load national service networks once and expose game-ready interactions."""

    def __init__(self, repository_root: str | Path) -> None:
        self.repository_root = Path(repository_root).expanduser().resolve()
        self.healthcare = build_national_healthcare_network(self.repository_root)
        self.aviation = build_national_aviation_network(self.repository_root, self.healthcare)
        self.insurance_plans = load_insurance_plans(self.repository_root)
        self.clinical = ClinicalSimulation(self.repository_root, self.healthcare, self.insurance_plans)
        self.settlements = {item["id"]: item for item in self.healthcare["settlements"]}
        self.islands = {
            item["island_id"]: item
            for item in self.aviation["island_landing_nodes"]
        }
        self.facilities_by_settlement: dict[str, list[dict[str, Any]]] = {}
        for facility in self.healthcare["facilities"]:
            settlement_id = facility.get("settlement_id")
            if settlement_id:
                self.facilities_by_settlement.setdefault(settlement_id, []).append(facility)
        self.hospitals_by_id = {
            item["id"]: item for item in self.healthcare["hospitals"]
        }

    def summary(self) -> dict[str, int]:
        """Return concise counts suitable for a spoken or screen-reader status."""
        return {
            "settlements": int(self.healthcare["settlement_count"]),
            "hospitals": int(self.healthcare["hospital_count"]),
            "health_facilities": int(self.healthcare["facility_count"]),
            "airports": len(self.aviation["airports"]),
            "airlines": len(self.aviation["airlines"]),
            "air_routes": len(self.aviation["routes"]),
            "islands": len(self.aviation["island_landing_nodes"]),
            "insurance_plans": len(self.insurance_plans),
        }

    def resolve_location(self, reference: str) -> dict[str, Any]:
        """Resolve a stable settlement or island ID without ambiguous fuzzy matching."""
        key = reference.strip()
        if key in self.settlements:
            return dict(self.settlements[key])
        if key in self.islands:
            island = self.islands[key]
            return {
                "id": key,
                "name": island.get("name", key),
                "name_en": island.get("name", key),
                "kind": "island",
                "x": float(island["x"]),
                "y": float(island["y"]),
            }
        folded = key.casefold()
        matches = [
            item for item in self.settlements.values()
            if item.get("name", "").casefold() == folded
            or item.get("name_en", "").casefold() == folded
        ]
        if len(matches) == 1:
            return dict(matches[0])
        if len(matches) > 1:
            raise NationalServicesError(
                f"Location name is not unique; use a stable ID instead: {key}"
            )
        raise NationalServicesError(f"Unknown settlement or island: {key}")

    def care_at(self, location_reference: str) -> dict[str, Any]:
        """Return local care facilities and their planned hospital referral."""
        location = self.resolve_location(location_reference)
        facilities = self.facilities_by_settlement.get(location["id"], [])
        if location["kind"] == "island":
            facilities = [
                item for item in self.healthcare["facilities"]
                if item.get("settlement_id") == location["id"]
            ]
        referral_ids = {
            item.get("referral_hospital_id")
            for item in facilities
            if item.get("referral_hospital_id")
        }
        if location["kind"] == "major_city":
            referral_ids.update(
                item["id"] for item in facilities
                if item.get("facility_type") == "general_hospital"
            )
        referrals = [
            self.hospitals_by_id[item]
            for item in sorted(referral_ids)
            if item in self.hospitals_by_id
        ]
        return {
            "location": location,
            "facilities": facilities,
            "referral_hospitals": referrals,
        }

    def list_insurance_plans(self) -> list[dict[str, Any]]:
        """Return plans in a stable, presentation-friendly order."""
        return [
            self.insurance_plans[key]
            for key in sorted(self.insurance_plans)
        ]

    def quote_insurance(
        self,
        plan_id: str,
        service_code: str,
        gross_amount: float,
        *,
        annual_paid_so_far: float = 0.0,
        annual_deductible_paid_so_far: float = 0.0,
        in_network: bool = True,
        emergency: bool = False,
        immediate_threat: bool = False,
        medical_necessity_confirmed: bool = False,
    ) -> dict[str, Any]:
        """Calculate a claim using the selected plan and policy exceptions."""
        if plan_id not in self.insurance_plans:
            raise NationalServicesError(f"Unknown insurance plan: {plan_id}")
        return calculate_insurance_claim(
            self.insurance_plans[plan_id],
            service_code,
            gross_amount,
            annual_paid_so_far=annual_paid_so_far,
            annual_deductible_paid_so_far=annual_deductible_paid_so_far,
            in_network=in_network,
            emergency=emergency,
            immediate_threat=immediate_threat,
            medical_necessity_confirmed=medical_necessity_confirmed,
        )

    def emergency_at(
        self,
        location_reference: str,
        severity: str,
        *,
        weather_allows_flight: bool = True,
    ) -> dict[str, Any]:
        """Recommend a response mode and receiving hospital for a game incident."""
        location = self.resolve_location(location_reference)
        return dispatch_medical_emergency(
            float(location["x"]),
            float(location["y"]),
            severity,
            self.healthcare,
            self.aviation,
            remote_or_island=location["kind"] == "island",
            weather_allows_flight=weather_allows_flight,
        )


def default_repository_root() -> Path:
    """Resolve the repository root from this installed source module."""
    return Path(__file__).resolve().parents[3]
