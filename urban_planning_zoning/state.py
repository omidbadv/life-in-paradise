"""Unified district state container with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from .geography import GeographyRegistry
from .models import SCHEMA_VERSION, apply_delta, compute_delta
from .neighborhoods import Neighborhood
from .parcels import Parcel
from .permits import PermitOffice
from .regulations import RegulationsEngine
from .street_network import StreetNetwork
from .zoning import ZoningSystem


@dataclass
class UrbanDistrictState:
    """Complete serializable state of an urban district."""

    district_id: str
    geography: GeographyRegistry = field(default_factory=GeographyRegistry)
    parcels: Dict[str, Parcel] = field(default_factory=dict)
    buildings: Dict[str, str] = field(default_factory=dict)  # building_id -> parcel_id
    street_network: StreetNetwork = field(default_factory=StreetNetwork)
    neighborhoods: Dict[str, Neighborhood] = field(default_factory=dict)
    permit_office: PermitOffice = field(default_factory=PermitOffice)
    zoning: ZoningSystem = field(default_factory=ZoningSystem)
    regulations: RegulationsEngine = field(default_factory=RegulationsEngine)
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "district_id": self.district_id,
            "geography": self.geography.to_dict(),
            "parcels": {k: v.to_dict() for k, v in self.parcels.items()},
            "buildings": dict(self.buildings),
            "street_network": self.street_network.to_dict(),
            "neighborhoods": {k: v.to_dict() for k, v in self.neighborhoods.items()},
            "permits": self.permit_office.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UrbanDistrictState":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        geo = GeographyRegistry()
        geo.load_extra(data.get("geography"))
        regs = RegulationsEngine()
        return cls(
            district_id=data["district_id"],
            geography=geo,
            parcels={k: Parcel.from_dict(v) for k, v in data.get("parcels", {}).items()},
            buildings=dict(data.get("buildings", {})),
            street_network=StreetNetwork.from_dict(data.get("street_network", {})),
            neighborhoods={k: Neighborhood.from_dict(v) for k, v in data.get("neighborhoods", {}).items()},
            permit_office=PermitOffice.from_dict(data.get("permits", {}), regulations=regs),
            zoning=ZoningSystem(),
            regulations=regs,
            schema_version=version,
        )

    def diff_from(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def from_delta(cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]) -> "UrbanDistrictState":
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)

    def list_purchasable_parcels(self) -> List[Parcel]:
        return [
            p for p in self.parcels.values()
            if p.ownership_status.value == "for_sale"
        ]
