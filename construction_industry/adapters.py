"""Adapter interfaces compatible with Package 01 (urban_planning_zoning/)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from .core import dec_to_str, money, str_to_dec
from decimal import Decimal


@dataclass
class ParcelRef:
    """Reference to a land parcel defined in urban_planning_zoning."""

    parcel_id: str
    district: str
    zoning_type: str
    area_sqm: Decimal
    max_floors: int
    max_coverage_ratio: Decimal = Decimal("0.60")
    owner_id: str = ""
    land_value: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.area_sqm = money(self.area_sqm)
        self.max_coverage_ratio = money(self.max_coverage_ratio)
        self.land_value = money(self.land_value)

    def to_dict(self) -> dict:
        return {
            "parcel_id": self.parcel_id,
            "district": self.district,
            "zoning_type": self.zoning_type,
            "area_sqm": dec_to_str(self.area_sqm),
            "max_floors": self.max_floors,
            "max_coverage_ratio": dec_to_str(self.max_coverage_ratio),
            "owner_id": self.owner_id,
            "land_value": dec_to_str(self.land_value),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ParcelRef":
        return cls(
            parcel_id=data["parcel_id"],
            district=data["district"],
            zoning_type=data["zoning_type"],
            area_sqm=str_to_dec(data["area_sqm"]),
            max_floors=int(data["max_floors"]),
            max_coverage_ratio=str_to_dec(data.get("max_coverage_ratio", "0.60")),
            owner_id=data.get("owner_id", ""),
            land_value=str_to_dec(data.get("land_value", "0.00")),
        )


@dataclass
class ZoningPermitRef:
    """Building permit reference issued by urban_planning_zoning."""

    permit_id: str
    parcel_id: str
    zoning_type: str
    approved_use: str
    approved_floors: int
    approved_area_sqm: Decimal
    status: str = "approved"
    issued_on: str = ""
    conditions: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.approved_area_sqm = money(self.approved_area_sqm)

    @property
    def is_valid(self) -> bool:
        return self.status.lower() == "approved"

    def to_dict(self) -> dict:
        return {
            "permit_id": self.permit_id,
            "parcel_id": self.parcel_id,
            "zoning_type": self.zoning_type,
            "approved_use": self.approved_use,
            "approved_floors": self.approved_floors,
            "approved_area_sqm": dec_to_str(self.approved_area_sqm),
            "status": self.status,
            "issued_on": self.issued_on,
            "conditions": list(self.conditions),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ZoningPermitRef":
        return cls(
            permit_id=data["permit_id"],
            parcel_id=data["parcel_id"],
            zoning_type=data["zoning_type"],
            approved_use=data["approved_use"],
            approved_floors=int(data["approved_floors"]),
            approved_area_sqm=str_to_dec(data["approved_area_sqm"]),
            status=data.get("status", "approved"),
            issued_on=data.get("issued_on", ""),
            conditions=list(data.get("conditions", [])),
        )


class UrbanPlanningAdapter(Protocol):
    """Protocol implemented by any bridge to urban_planning_zoning/."""

    def get_parcel(self, parcel_id: str) -> ParcelRef | None: ...

    def get_permit(self, permit_id: str) -> ZoningPermitRef | None: ...

    def verify_zoning_compatibility(
        self, parcel_id: str, project_use: str, floor_count: int, target_area_sqm: Decimal
    ) -> tuple[bool, str]: ...

    def register_occupancy_and_deed(
        self, parcel_id: str, permit_id: str, deed_id: str, certificate_id: str
    ) -> dict: ...


class InMemoryUrbanPlanningAdapter:
    """Default adapter for standalone runs, tests, and demos."""

    ZONING_ALLOW_MAP: dict[str, set[str]] = {
        "residential": {"residential_complex", "residential_tower", "detached_villa", "parking_garage"},
        "commercial": {"shopping_mall", "office_building", "hotel", "parking_garage"},
        "mixed_use": {
            "residential_complex",
            "residential_tower",
            "shopping_mall",
            "office_building",
            "hotel",
            "parking_garage",
            "cultural_building",
        },
        "industrial": {"factory", "warehouse", "parking_garage"},
        "institutional": {"school", "university", "hospital", "cultural_building", "sports_center"},
        "infrastructure": {"transit_station", "road_construction", "parking_garage"},
    }

    def __init__(
        self,
        parcels: dict[str, ParcelRef] | None = None,
        permits: dict[str, ZoningPermitRef] | None = None,
    ) -> None:
        self.parcels: dict[str, ParcelRef] = parcels or {}
        self.permits: dict[str, ZoningPermitRef] = permits or {}
        self.deed_registry: dict[str, dict] = {}

    def register_parcel(self, parcel: ParcelRef) -> None:
        self.parcels[parcel.parcel_id] = parcel

    def register_permit(self, permit: ZoningPermitRef) -> None:
        self.permits[permit.permit_id] = permit

    def get_parcel(self, parcel_id: str) -> ParcelRef | None:
        return self.parcels.get(parcel_id)

    def get_permit(self, permit_id: str) -> ZoningPermitRef | None:
        return self.permits.get(permit_id)

    def verify_zoning_compatibility(
        self, parcel_id: str, project_use: str, floor_count: int, target_area_sqm: Decimal
    ) -> tuple[bool, str]:
        parcel = self.get_parcel(parcel_id)
        if parcel is None:
            return False, f"Parcel {parcel_id} not found"
        allowed = self.ZONING_ALLOW_MAP.get(parcel.zoning_type.lower(), set())
        if project_use.lower() not in allowed:
            return False, f"Use '{project_use}' is not allowed in zoning '{parcel.zoning_type}'"
        if floor_count > parcel.max_floors:
            return False, f"Floors {floor_count} exceed zoning max {parcel.max_floors}"
        max_total_area = money(parcel.area_sqm * parcel.max_coverage_ratio * Decimal(parcel.max_floors))
        if money(target_area_sqm) > max_total_area:
            return False, f"Target area {money(target_area_sqm)} exceeds max buildable {max_total_area}"
        return True, "Zoning compatible"

    def register_occupancy_and_deed(
        self, parcel_id: str, permit_id: str, deed_id: str, certificate_id: str
    ) -> dict:
        record = {
            "parcel_id": parcel_id,
            "permit_id": permit_id,
            "deed_id": deed_id,
            "certificate_id": certificate_id,
            "status": "registered",
        }
        self.deed_registry[deed_id] = record
        return record

    def to_dict(self) -> dict:
        return {
            "parcels": {k: v.to_dict() for k, v in self.parcels.items()},
            "permits": {k: v.to_dict() for k, v in self.permits.items()},
            "deed_registry": dict(self.deed_registry),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "InMemoryUrbanPlanningAdapter":
        adapter = cls(
            parcels={k: ParcelRef.from_dict(v) for k, v in data.get("parcels", {}).items()},
            permits={k: ZoningPermitRef.from_dict(v) for k, v in data.get("permits", {}).items()},
        )
        adapter.deed_registry = dict(data.get("deed_registry", {}))
        return adapter
