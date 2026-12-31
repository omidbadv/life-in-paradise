"""Geographic hierarchy preserving 500 provinces + 500 states + Paradise Province (64 districts)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

PROVINCE_COUNT = 500
STATE_COUNT = 500
PARADISE_PROVINCE_ID = "PROV-PARADISE"
PARADISE_DISTRICT_COUNT = 64


@dataclass(frozen=True)
class GeoHierarchyRef:
    """Reference link tying a parcel or neighborhood to the world geography hierarchy."""

    country_id: str
    state_id: str
    province_id: str
    city_id: str
    district_id: str
    neighborhood_id: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "country_id": self.country_id,
            "state_id": self.state_id,
            "province_id": self.province_id,
            "city_id": self.city_id,
            "district_id": self.district_id,
            "neighborhood_id": self.neighborhood_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "GeoHierarchyRef":
        return cls(
            country_id=data["country_id"],
            state_id=data["state_id"],
            province_id=data["province_id"],
            city_id=data["city_id"],
            district_id=data["district_id"],
            neighborhood_id=data["neighborhood_id"],
        )


class GeographyRegistry:
    """Lightweight registry validating the 500 provinces, 500 states, and 64 Paradise districts."""

    def __init__(self) -> None:
        self.provinces: Dict[str, str] = {
            f"PROV-{i:03d}": f"Province {i:03d}" for i in range(1, PROVINCE_COUNT + 1)
        }
        # Preserve Paradise Province alias as PROV-001 canonical mapping
        self.provinces[PARADISE_PROVINCE_ID] = "Paradise Province"
        self.states: Dict[str, str] = {
            f"STATE-{i:03d}": f"State {i:03d}" for i in range(1, STATE_COUNT + 1)
        }
        self.paradise_districts: Dict[str, str] = {
            f"PARADISE-P01-D{i:02d}": f"Paradise District {i:02d}"
            for i in range(1, PARADISE_DISTRICT_COUNT + 1)
        }
        self.paradise_districts["PARADISE-P01-D01"] = "Paradise District 01 — Central Harbor"
        self.cities: Dict[str, str] = {"CITY-PARADISE": "Paradise City"}
        self.neighborhoods: Dict[str, str] = {}

    def register_city(self, city_id: str, name: str) -> None:
        self.cities[city_id] = name

    def register_neighborhood(self, neighborhood_id: str, name: str) -> None:
        self.neighborhoods[neighborhood_id] = name

    def validate_ref(self, ref: GeoHierarchyRef) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        if ref.state_id not in self.states:
            errors.append(f"unknown_state:{ref.state_id}")
        if ref.province_id not in self.provinces:
            errors.append(f"unknown_province:{ref.province_id}")
        if ref.city_id not in self.cities:
            errors.append(f"unknown_city:{ref.city_id}")
        if (
            ref.province_id in (PARADISE_PROVINCE_ID, "PROV-001")
            and ref.district_id not in self.paradise_districts
        ):
            errors.append(f"unknown_paradise_district:{ref.district_id}")
        if self.neighborhoods and ref.neighborhood_id not in self.neighborhoods:
            errors.append(f"unknown_neighborhood:{ref.neighborhood_id}")
        return (len(errors) == 0, errors)

    def stats(self) -> Dict[str, int]:
        return {
            "provinces_numbered": PROVINCE_COUNT,
            "states_numbered": STATE_COUNT,
            "paradise_districts": len(self.paradise_districts),
            "cities_registered": len(self.cities),
            "neighborhoods_registered": len(self.neighborhoods),
        }

    def to_dict(self) -> Dict[str, Dict[str, str]]:
        return {
            "cities": dict(self.cities),
            "neighborhoods": dict(self.neighborhoods),
        }

    def load_extra(self, data: Optional[Dict[str, Dict[str, str]]]) -> None:
        if not data:
            return
        self.cities.update(data.get("cities", {}))
        self.neighborhoods.update(data.get("neighborhoods", {}))
