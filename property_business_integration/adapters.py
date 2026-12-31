"""Clean typed adapter bridges for Urban Packages 01–05:
- 01: urban_planning_zoning
- 02: construction_industry
- 03: real_estate_market
- 04: architecture_interior_home
- 05: city_expansion_municipal

All bridges define typing Protocols plus lightweight in-memory reference
adapters so Package 06 operates cleanly standalone or wired into Packages 01–05.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


@dataclass
class ParcelRecord:
    parcel_id: str
    district: str
    zone_type: str  # residential, commercial, mixed_use, hospitality, industrial, public
    area_sqm: Decimal
    appraised_value: Decimal
    owner_id: Optional[str] = None
    has_permit: bool = False
    permit_id: Optional[str] = None
    has_occupancy_cert: bool = False
    deed_id: Optional[str] = None
    development_tier: str = "standard"  # underserved, developing, standard, advanced

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parcel_id": self.parcel_id,
            "district": self.district,
            "zone_type": self.zone_type,
            "area_sqm": self.area_sqm,
            "appraised_value": self.appraised_value,
            "owner_id": self.owner_id,
            "has_permit": self.has_permit,
            "permit_id": self.permit_id,
            "has_occupancy_cert": self.has_occupancy_cert,
            "deed_id": self.deed_id,
            "development_tier": self.development_tier,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ParcelRecord":
        return cls(
            parcel_id=data["parcel_id"],
            district=data["district"],
            zone_type=data["zone_type"],
            area_sqm=to_decimal(data["area_sqm"]),
            appraised_value=quantize_money(data["appraised_value"]),
            owner_id=data.get("owner_id"),
            has_permit=bool(data.get("has_permit", False)),
            permit_id=data.get("permit_id"),
            has_occupancy_cert=bool(data.get("has_occupancy_cert", False)),
            deed_id=data.get("deed_id"),
            development_tier=data.get("development_tier", "standard"),
        )


# ---------------------------------------------------------------------------
# Typed Protocols for Urban Packages 01–05
# ---------------------------------------------------------------------------

@runtime_checkable
class UrbanPlanningZoningBridge(Protocol):
    def get_parcel(self, parcel_id: str) -> Optional[ParcelRecord]: ...
    def list_parcels(self, zone_type: Optional[str] = None, district: Optional[str] = None) -> List[ParcelRecord]: ...
    def list_zones(self) -> List[str]: ...
    def issue_permit(self, parcel_id: str, owner_id: str) -> str: ...
    def upgrade_district_tier(self, district: str, new_tier: str) -> int: ...


@runtime_checkable
class ConstructionIndustryBridge(Protocol):
    def procure_materials(self, project_id: str, bundle: Dict[str, int], unit_cost: Decimal) -> Decimal: ...
    def get_material_stock(self, project_id: str) -> Dict[str, int]: ...
    def register_project(self, project_id: str, parcel_id: str, contractor_id: str, budget: Decimal) -> Dict[str, Any]: ...
    def update_project_progress(self, project_id: str, progress_pct: Decimal) -> Decimal: ...


@runtime_checkable
class RealEstateMarketBridge(Protocol):
    def transfer_ownership(self, parcel_id: str, seller_id: Optional[str], buyer_id: str, price: Decimal) -> str: ...
    def record_listing(self, parcel_id: str, owner_id: str, asking_price: Decimal, listing_type: str) -> str: ...
    def get_market_price_index(self, zone_type: str) -> Decimal: ...
    def count_activities(self) -> int: ...


@runtime_checkable
class ArchitectureInteriorHomeBridge(Protocol):
    def commission_design(self, parcel_id: str, architect_id: str, fee: Decimal, style: str) -> Dict[str, Any]: ...
    def renovate_building(self, parcel_id: str, cost: Decimal, value_boost_pct: Decimal) -> Decimal: ...


@runtime_checkable
class CityExpansionMunicipalBridge(Protocol):
    def issue_occupancy_certificate(self, parcel_id: str, project_id: str) -> str: ...
    def register_utility_load(self, building_id: str, power_kw: Decimal, water_m3: Decimal) -> None: ...
    def register_population_transit_impact(self, complex_id: str, residents: int, transit_demand: int) -> None: ...
    def get_city_totals(self) -> Dict[str, Any]: ...


# ---------------------------------------------------------------------------
# Reference In-Memory Adapter Implementations (Standalone / Testing / Default)
# ---------------------------------------------------------------------------

class ReferenceUrbanPlanningAdapter:
    """In-memory adapter for Package 01: `urban_planning_zoning`."""

    def __init__(self, parcels: Optional[Dict[str, ParcelRecord]] = None) -> None:
        self.parcels: Dict[str, ParcelRecord] = parcels or {}
        self.zones: List[str] = [
            "residential",
            "commercial",
            "mixed_use",
            "hospitality",
            "industrial",
            "public",
        ]
        self._permit_seq = 0

    def register_parcel(self, parcel: ParcelRecord) -> None:
        self.parcels[parcel.parcel_id] = parcel

    def get_parcel(self, parcel_id: str) -> Optional[ParcelRecord]:
        return self.parcels.get(parcel_id)

    def list_parcels(self, zone_type: Optional[str] = None, district: Optional[str] = None) -> List[ParcelRecord]:
        result = list(self.parcels.values())
        if zone_type is not None:
            result = [p for p in result if p.zone_type == zone_type]
        if district is not None:
            result = [p for p in result if p.district == district]
        return result

    def list_zones(self) -> List[str]:
        return list(self.zones)

    def issue_permit(self, parcel_id: str, owner_id: str) -> str:
        parcel = self.parcels.get(parcel_id)
        if parcel is None:
            raise KeyError(f"Unknown parcel: {parcel_id}")
        if parcel.owner_id != owner_id:
            raise PermissionError(f"Owner mismatch for permit on {parcel_id}")
        if not parcel.has_permit:
            self._permit_seq += 1
            parcel.has_permit = True
            parcel.permit_id = f"PRM-{self._permit_seq:05d}"
        return parcel.permit_id or ""

    def upgrade_district_tier(self, district: str, new_tier: str) -> int:
        count = 0
        for parcel in self.parcels.values():
            if parcel.district == district:
                parcel.development_tier = new_tier
                count += 1
        return count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "parcels": {k: v.to_dict() for k, v in self.parcels.items()},
            "zones": list(self.zones),
            "permit_seq": self._permit_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReferenceUrbanPlanningAdapter":
        adapter = cls()
        adapter.parcels = {k: ParcelRecord.from_dict(v) for k, v in data.get("parcels", {}).items()}
        adapter.zones = list(data.get("zones", adapter.zones))
        adapter._permit_seq = int(data.get("permit_seq", 0))
        return adapter


class ReferenceConstructionAdapter:
    """In-memory adapter for Package 02: `construction_industry`."""

    def __init__(self) -> None:
        self.projects: Dict[str, Dict[str, Any]] = {}
        self.material_stocks: Dict[str, Dict[str, int]] = {}
        self.total_material_spend: Decimal = Decimal("0.00")

    def register_project(self, project_id: str, parcel_id: str, contractor_id: str, budget: Decimal) -> Dict[str, Any]:
        record = {
            "project_id": project_id,
            "parcel_id": parcel_id,
            "contractor_id": contractor_id,
            "budget": quantize_money(budget),
            "progress_pct": Decimal("0.00"),
            "status": "active",
        }
        self.projects[project_id] = record
        self.material_stocks.setdefault(project_id, {})
        return record

    def procure_materials(self, project_id: str, bundle: Dict[str, int], unit_cost: Decimal) -> Decimal:
        stock = self.material_stocks.setdefault(project_id, {})
        total_qty = 0
        for name, qty in bundle.items():
            if qty < 0:
                raise ValueError(f"Negative material quantity for {name}")
            stock[name] = stock.get(name, 0) + qty
            total_qty += qty
        cost = quantize_money(to_decimal(total_qty) * to_decimal(unit_cost))
        self.total_material_spend = quantize_money(self.total_material_spend + cost)
        return cost

    def get_material_stock(self, project_id: str) -> Dict[str, int]:
        return dict(self.material_stocks.get(project_id, {}))

    def update_project_progress(self, project_id: str, progress_pct: Decimal) -> Decimal:
        proj = self.projects[project_id]
        clamped = min(Decimal("100.00"), max(Decimal("0.00"), to_decimal(progress_pct, "0.01")))
        proj["progress_pct"] = clamped
        if clamped >= Decimal("100.00"):
            proj["status"] = "completed"
        return clamped

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "projects": self.projects,
            "material_stocks": self.material_stocks,
            "total_material_spend": self.total_material_spend,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReferenceConstructionAdapter":
        adapter = cls()
        adapter.projects = {
            k: {
                **v,
                "budget": quantize_money(v["budget"]),
                "progress_pct": to_decimal(v["progress_pct"], "0.01"),
            }
            for k, v in data.get("projects", {}).items()
        }
        adapter.material_stocks = {k: dict(v) for k, v in data.get("material_stocks", {}).items()}
        adapter.total_material_spend = quantize_money(data.get("total_material_spend", "0.00"))
        return adapter


class ReferenceRealEstateMarketAdapter:
    """In-memory adapter for Package 03: `real_estate_market`."""

    def __init__(self, planning: ReferenceUrbanPlanningAdapter) -> None:
        self.planning = planning
        self.listings: Dict[str, Dict[str, Any]] = {}
        self.transactions: List[Dict[str, Any]] = []
        self.price_indices: Dict[str, Decimal] = {
            "residential": Decimal("1.00"),
            "commercial": Decimal("1.25"),
            "mixed_use": Decimal("1.18"),
            "hospitality": Decimal("1.35"),
            "industrial": Decimal("0.92"),
            "public": Decimal("1.00"),
        }
        self._deed_seq = 0
        self._listing_seq = 0

    def record_listing(self, parcel_id: str, owner_id: str, asking_price: Decimal, listing_type: str = "sale") -> str:
        self._listing_seq += 1
        listing_id = f"LST-{self._listing_seq:05d}"
        self.listings[listing_id] = {
            "listing_id": listing_id,
            "parcel_id": parcel_id,
            "owner_id": owner_id,
            "asking_price": quantize_money(asking_price),
            "listing_type": listing_type,
            "active": True,
        }
        return listing_id

    def transfer_ownership(self, parcel_id: str, seller_id: Optional[str], buyer_id: str, price: Decimal) -> str:
        parcel = self.planning.get_parcel(parcel_id)
        if parcel is None:
            raise KeyError(f"Unknown parcel: {parcel_id}")
        if parcel.owner_id != seller_id:
            raise PermissionError(
                f"Contradictory ownership on {parcel_id}: expected {seller_id}, found {parcel.owner_id}"
            )
        self._deed_seq += 1
        deed_id = f"DEED-{self._deed_seq:05d}"
        parcel.owner_id = buyer_id
        parcel.deed_id = deed_id
        parcel.appraised_value = quantize_money(price)
        self.transactions.append({
            "deed_id": deed_id,
            "parcel_id": parcel_id,
            "seller_id": seller_id,
            "buyer_id": buyer_id,
            "price": quantize_money(price),
        })
        return deed_id

    def get_market_price_index(self, zone_type: str) -> Decimal:
        return self.price_indices.get(zone_type, Decimal("1.00"))

    def count_activities(self) -> int:
        return len(self.listings) + len(self.transactions)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "listings": self.listings,
            "transactions": self.transactions,
            "price_indices": self.price_indices,
            "deed_seq": self._deed_seq,
            "listing_seq": self._listing_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], planning: ReferenceUrbanPlanningAdapter) -> "ReferenceRealEstateMarketAdapter":
        adapter = cls(planning)
        adapter.listings = {
            k: {**v, "asking_price": quantize_money(v["asking_price"])}
            for k, v in data.get("listings", {}).items()
        }
        adapter.transactions = [
            {**tx, "price": quantize_money(tx["price"])} for tx in data.get("transactions", [])
        ]
        adapter.price_indices = {k: to_decimal(v, "0.01") for k, v in data.get("price_indices", adapter.price_indices).items()}
        adapter._deed_seq = int(data.get("deed_seq", 0))
        adapter._listing_seq = int(data.get("listing_seq", 0))
        return adapter


class ReferenceArchitectureAdapter:
    """In-memory adapter for Package 04: `architecture_interior_home`."""

    def __init__(self, planning: ReferenceUrbanPlanningAdapter) -> None:
        self.planning = planning
        self.designs: Dict[str, Dict[str, Any]] = {}
        self.renovations: List[Dict[str, Any]] = []

    def commission_design(self, parcel_id: str, architect_id: str, fee: Decimal, style: str = "contemporary") -> Dict[str, Any]:
        design = {
            "parcel_id": parcel_id,
            "architect_id": architect_id,
            "fee": quantize_money(fee),
            "style": style,
            "approved": True,
        }
        self.designs[parcel_id] = design
        return design

    def renovate_building(self, parcel_id: str, cost: Decimal, value_boost_pct: Decimal) -> Decimal:
        parcel = self.planning.get_parcel(parcel_id)
        if parcel is None:
            raise KeyError(f"Unknown parcel: {parcel_id}")
        boost = to_decimal(value_boost_pct)
        new_value = quantize_money(parcel.appraised_value * (Decimal("1.00") + boost / Decimal("100")))
        parcel.appraised_value = new_value
        self.renovations.append({
            "parcel_id": parcel_id,
            "cost": quantize_money(cost),
            "value_boost_pct": boost,
            "new_value": new_value,
        })
        return new_value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "designs": self.designs,
            "renovations": self.renovations,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], planning: ReferenceUrbanPlanningAdapter) -> "ReferenceArchitectureAdapter":
        adapter = cls(planning)
        adapter.designs = {
            k: {**v, "fee": quantize_money(v["fee"])} for k, v in data.get("designs", {}).items()
        }
        adapter.renovations = [
            {
                **r,
                "cost": quantize_money(r["cost"]),
                "value_boost_pct": to_decimal(r["value_boost_pct"]),
                "new_value": quantize_money(r["new_value"]),
            }
            for r in data.get("renovations", [])
        ]
        return adapter


class ReferenceMunicipalAdapter:
    """In-memory adapter for Package 05: `city_expansion_municipal`."""

    def __init__(self, planning: ReferenceUrbanPlanningAdapter) -> None:
        self.planning = planning
        self.occupancy_certs: Dict[str, str] = {}
        self.utility_loads: Dict[str, Dict[str, Decimal]] = {}
        self.population_transit: Dict[str, Dict[str, int]] = {}
        self._cert_seq = 0

    def issue_occupancy_certificate(self, parcel_id: str, project_id: str) -> str:
        parcel = self.planning.get_parcel(parcel_id)
        if parcel is None:
            raise KeyError(f"Unknown parcel: {parcel_id}")
        if not parcel.has_permit:
            raise ValueError(f"Cannot issue occupancy certificate without building permit on {parcel_id}")
        self._cert_seq += 1
        cert_id = f"OCC-{self._cert_seq:05d}"
        parcel.has_occupancy_cert = True
        self.occupancy_certs[parcel_id] = cert_id
        return cert_id

    def register_utility_load(self, building_id: str, power_kw: Decimal, water_m3: Decimal) -> None:
        self.utility_loads[building_id] = {
            "power_kw": to_decimal(power_kw, "0.01"),
            "water_m3": to_decimal(water_m3, "0.01"),
        }

    def register_population_transit_impact(self, complex_id: str, residents: int, transit_demand: int) -> None:
        self.population_transit[complex_id] = {
            "residents": int(residents),
            "transit_demand": int(transit_demand),
        }

    def get_city_totals(self) -> Dict[str, Any]:
        total_power = sum((v["power_kw"] for v in self.utility_loads.values()), Decimal("0.00"))
        total_water = sum((v["water_m3"] for v in self.utility_loads.values()), Decimal("0.00"))
        total_residents = sum(v["residents"] for v in self.population_transit.values())
        total_transit = sum(v["transit_demand"] for v in self.population_transit.values())
        return {
            "occupancy_certificates": len(self.occupancy_certs),
            "utility_buildings": len(self.utility_loads),
            "total_power_kw": total_power,
            "total_water_m3": total_water,
            "total_residents": total_residents,
            "total_transit_demand": total_transit,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "occupancy_certs": dict(self.occupancy_certs),
            "utility_loads": self.utility_loads,
            "population_transit": self.population_transit,
            "cert_seq": self._cert_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], planning: ReferenceUrbanPlanningAdapter) -> "ReferenceMunicipalAdapter":
        adapter = cls(planning)
        adapter.occupancy_certs = dict(data.get("occupancy_certs", {}))
        adapter.utility_loads = {
            k: {"power_kw": to_decimal(v["power_kw"], "0.01"), "water_m3": to_decimal(v["water_m3"], "0.01")}
            for k, v in data.get("utility_loads", {}).items()
        }
        adapter.population_transit = {k: dict(v) for k, v in data.get("population_transit", {}).items()}
        adapter._cert_seq = int(data.get("cert_seq", 0))
        return adapter


@dataclass
class UrbanPlatformAdapters:
    """Unified container linking all five Urban Package bridges."""

    planning: ReferenceUrbanPlanningAdapter = field(default_factory=ReferenceUrbanPlanningAdapter)
    construction: ReferenceConstructionAdapter = field(default_factory=ReferenceConstructionAdapter)
    market: Optional[ReferenceRealEstateMarketAdapter] = None
    architecture: Optional[ReferenceArchitectureAdapter] = None
    municipal: Optional[ReferenceMunicipalAdapter] = None

    def __post_init__(self) -> None:
        if self.market is None:
            self.market = ReferenceRealEstateMarketAdapter(self.planning)
        if self.architecture is None:
            self.architecture = ReferenceArchitectureAdapter(self.planning)
        if self.municipal is None:
            self.municipal = ReferenceMunicipalAdapter(self.planning)

    def to_dict(self) -> Dict[str, Any]:
        assert self.market and self.architecture and self.municipal
        return {
            "schema_version": SCHEMA_VERSION,
            "planning": self.planning.to_dict(),
            "construction": self.construction.to_dict(),
            "market": self.market.to_dict(),
            "architecture": self.architecture.to_dict(),
            "municipal": self.municipal.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UrbanPlatformAdapters":
        planning = ReferenceUrbanPlanningAdapter.from_dict(data["planning"])
        construction = ReferenceConstructionAdapter.from_dict(data["construction"])
        market = ReferenceRealEstateMarketAdapter.from_dict(data["market"], planning)
        architecture = ReferenceArchitectureAdapter.from_dict(data["architecture"], planning)
        municipal = ReferenceMunicipalAdapter.from_dict(data["municipal"], planning)
        return cls(
            planning=planning,
            construction=construction,
            market=market,
            architecture=architecture,
            municipal=municipal,
        )
