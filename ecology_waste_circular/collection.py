"""Section B — Urban Collection System.

Implements the fictional Waste Authority, collection trucks with capacity limits,
neighborhood bins, drop-off centers, collection routes, daily schedules,
source separation tracking, commercial collection, municipal contracts (Decimal),
weight/volume logs, district performance reports, and special pickup requests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from .core import D, SCHEMA_VERSION, kg, money, pct, serialize_with_schema, validate_schema
from .waste_types import WasteCatalog


@dataclass
class CollectionTruck:
    truck_id: str
    district: str
    capacity_kg: Decimal
    capacity_m3: Decimal
    operating_cost_per_trip: Decimal
    assigned_route_id: str = ""
    current_load_kg: Decimal = Decimal("0.000")
    current_volume_m3: Decimal = Decimal("0.000")
    trips_completed: int = 0
    active: bool = True

    def remaining_kg(self) -> Decimal:
        return kg(max(Decimal("0.000"), self.capacity_kg - self.current_load_kg))

    def remaining_m3(self) -> Decimal:
        return kg(max(Decimal("0.000"), self.capacity_m3 - self.current_volume_m3))

    def reset_load(self) -> None:
        self.current_load_kg = Decimal("0.000")
        self.current_volume_m3 = Decimal("0.000")

    def to_dict(self) -> Dict[str, object]:
        return {
            "truck_id": self.truck_id,
            "district": self.district,
            "capacity_kg": str(self.capacity_kg),
            "capacity_m3": str(self.capacity_m3),
            "operating_cost_per_trip": str(self.operating_cost_per_trip),
            "assigned_route_id": self.assigned_route_id,
            "current_load_kg": str(self.current_load_kg),
            "current_volume_m3": str(self.current_volume_m3),
            "trips_completed": self.trips_completed,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CollectionTruck":
        return cls(
            truck_id=str(data["truck_id"]),
            district=str(data["district"]),
            capacity_kg=D(data["capacity_kg"]),
            capacity_m3=D(data["capacity_m3"]),
            operating_cost_per_trip=D(data["operating_cost_per_trip"]),
            assigned_route_id=str(data.get("assigned_route_id", "")),
            current_load_kg=D(data.get("current_load_kg", "0.000")),
            current_volume_m3=D(data.get("current_volume_m3", "0.000")),
            trips_completed=int(data.get("trips_completed", 0)),
            active=bool(data.get("active", True)),
        )


@dataclass
class NeighborhoodBin:
    bin_id: str
    district: str
    waste_code: str
    capacity_kg: Decimal
    current_kg: Decimal = Decimal("0.000")
    source_separated: bool = True

    def deposit(self, mass_kg: Decimal) -> Decimal:
        """Deposit waste up to capacity; returns actual deposited mass (kg)."""
        room = max(Decimal("0.000"), self.capacity_kg - self.current_kg)
        accepted = kg(min(D(mass_kg), room))
        self.current_kg = kg(self.current_kg + accepted)
        return accepted

    def overflow_kg(self, attempted_kg: Decimal) -> Decimal:
        room = max(Decimal("0.000"), self.capacity_kg - self.current_kg)
        return kg(max(Decimal("0.000"), D(attempted_kg) - room))

    def empty(self) -> Decimal:
        removed = self.current_kg
        self.current_kg = Decimal("0.000")
        return removed

    def to_dict(self) -> Dict[str, object]:
        return {
            "bin_id": self.bin_id,
            "district": self.district,
            "waste_code": self.waste_code,
            "capacity_kg": str(self.capacity_kg),
            "current_kg": str(self.current_kg),
            "source_separated": self.source_separated,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "NeighborhoodBin":
        return cls(
            bin_id=str(data["bin_id"]),
            district=str(data["district"]),
            waste_code=str(data["waste_code"]),
            capacity_kg=D(data["capacity_kg"]),
            current_kg=D(data.get("current_kg", "0.000")),
            source_separated=bool(data.get("source_separated", True)),
        )


@dataclass
class DropOffCenter:
    center_id: str
    name_en: str
    name_fa: str
    district: str
    accepted_codes: List[str]
    capacity_kg: Decimal
    stored_kg: Decimal = Decimal("0.000")

    def receive(self, waste_code: str, mass_kg: Decimal) -> Decimal:
        if waste_code not in self.accepted_codes:
            return Decimal("0.000")
        room = max(Decimal("0.000"), self.capacity_kg - self.stored_kg)
        accepted = kg(min(D(mass_kg), room))
        self.stored_kg = kg(self.stored_kg + accepted)
        return accepted

    def to_dict(self) -> Dict[str, object]:
        return {
            "center_id": self.center_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "district": self.district,
            "accepted_codes": list(self.accepted_codes),
            "capacity_kg": str(self.capacity_kg),
            "stored_kg": str(self.stored_kg),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "DropOffCenter":
        return cls(
            center_id=str(data["center_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            district=str(data["district"]),
            accepted_codes=list(data["accepted_codes"]),
            capacity_kg=D(data["capacity_kg"]),
            stored_kg=D(data.get("stored_kg", "0.000")),
        )


@dataclass
class CollectionRoute:
    route_id: str
    district: str
    stop_bin_ids: List[str]
    schedule_days: List[str]
    distance_km: Decimal
    commercial_stops: int = 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "route_id": self.route_id,
            "district": self.district,
            "stop_bin_ids": list(self.stop_bin_ids),
            "schedule_days": list(self.schedule_days),
            "distance_km": str(self.distance_km),
            "commercial_stops": self.commercial_stops,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CollectionRoute":
        return cls(
            route_id=str(data["route_id"]),
            district=str(data["district"]),
            stop_bin_ids=list(data["stop_bin_ids"]),
            schedule_days=list(data["schedule_days"]),
            distance_km=D(data["distance_km"]),
            commercial_stops=int(data.get("commercial_stops", 0)),
        )


@dataclass
class MunicipalContract:
    contract_id: str
    contractor_name: str
    district: str
    monthly_fee: Decimal
    sla_pickup_rate_pct: Decimal
    active: bool = True

    def to_dict(self) -> Dict[str, object]:
        return {
            "contract_id": self.contract_id,
            "contractor_name": self.contractor_name,
            "district": self.district,
            "monthly_fee": str(self.monthly_fee),
            "sla_pickup_rate_pct": str(self.sla_pickup_rate_pct),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "MunicipalContract":
        return cls(
            contract_id=str(data["contract_id"]),
            contractor_name=str(data["contractor_name"]),
            district=str(data["district"]),
            monthly_fee=D(data["monthly_fee"]),
            sla_pickup_rate_pct=D(data["sla_pickup_rate_pct"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class SpecialPickupRequest:
    request_id: str
    district: str
    waste_code: str
    mass_kg: Decimal
    service_fee: Decimal
    status: str = "pending"  # pending, completed, deferred

    def to_dict(self) -> Dict[str, object]:
        return {
            "request_id": self.request_id,
            "district": self.district,
            "waste_code": self.waste_code,
            "mass_kg": str(self.mass_kg),
            "service_fee": str(self.service_fee),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "SpecialPickupRequest":
        return cls(
            request_id=str(data["request_id"]),
            district=str(data["district"]),
            waste_code=str(data["waste_code"]),
            mass_kg=D(data["mass_kg"]),
            service_fee=D(data["service_fee"]),
            status=str(data.get("status", "pending")),
        )


@dataclass
class CollectionLogEntry:
    day: str
    district: str
    route_id: str
    truck_id: str
    waste_code: str
    collected_kg: Decimal
    volume_m3: Decimal
    collection_cost: Decimal
    source_separated: bool

    def to_dict(self) -> Dict[str, object]:
        return {
            "day": self.day,
            "district": self.district,
            "route_id": self.route_id,
            "truck_id": self.truck_id,
            "waste_code": self.waste_code,
            "collected_kg": str(self.collected_kg),
            "volume_m3": str(self.volume_m3),
            "collection_cost": str(self.collection_cost),
            "source_separated": self.source_separated,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CollectionLogEntry":
        return cls(
            day=str(data["day"]),
            district=str(data["district"]),
            route_id=str(data["route_id"]),
            truck_id=str(data["truck_id"]),
            waste_code=str(data["waste_code"]),
            collected_kg=D(data["collected_kg"]),
            volume_m3=D(data["volume_m3"]),
            collection_cost=D(data["collection_cost"]),
            source_separated=bool(data["source_separated"]),
        )


class WasteAuthority:
    """Municipal waste authority coordinating collection fleets, bins, routes, and contracts."""

    def __init__(self, authority_name: str = "Solstice Harbor Civic Waste Authority") -> None:
        self.authority_name = authority_name
        self.trucks: Dict[str, CollectionTruck] = {}
        self.bins: Dict[str, NeighborhoodBin] = {}
        self.dropoff_centers: Dict[str, DropOffCenter] = {}
        self.routes: Dict[str, CollectionRoute] = {}
        self.contracts: Dict[str, MunicipalContract] = {}
        self.special_pickups: Dict[str, SpecialPickupRequest] = {}
        self.logs: List[CollectionLogEntry] = []

    def add_truck(self, truck: CollectionTruck) -> None:
        self.trucks[truck.truck_id] = truck

    def add_bin(self, bin_obj: NeighborhoodBin) -> None:
        self.bins[bin_obj.bin_id] = bin_obj

    def add_dropoff_center(self, center: DropOffCenter) -> None:
        self.dropoff_centers[center.center_id] = center

    def add_route(self, route: CollectionRoute) -> None:
        self.routes[route.route_id] = route

    def add_contract(self, contract: MunicipalContract) -> None:
        self.contracts[contract.contract_id] = contract

    def request_special_pickup(self, request: SpecialPickupRequest) -> None:
        self.special_pickups[request.request_id] = request

    def collect_route(
        self,
        route_id: str,
        truck_id: str,
        day: str,
        catalog: WasteCatalog,
    ) -> Dict[str, object]:
        """Execute a scheduled route pickup enforcing truck weight and volume limits."""
        route = self.routes[route_id]
        truck = self.trucks[truck_id]
        if not truck.active or day not in route.schedule_days:
            return {
                "route_id": route_id,
                "truck_id": truck_id,
                "collected_kg": Decimal("0.000"),
                "left_behind_kg": Decimal("0.000"),
                "cost": Decimal("0.00"),
                "by_category": {},
                "executed": False,
            }

        truck.reset_load()
        total_collected = Decimal("0.000")
        total_left = Decimal("0.000")
        total_cost = money(truck.operating_cost_per_trip)
        by_category: Dict[str, Decimal] = {}

        for bin_id in route.stop_bin_ids:
            bin_obj = self.bins[bin_id]
            if bin_obj.current_kg <= 0:
                continue
            category = catalog.get(bin_obj.waste_code)
            rem_kg = truck.remaining_kg()
            rem_m3 = truck.remaining_m3()
            max_kg_by_vol = (
                kg(rem_m3 * category.density_kg_per_m3) if category.density_kg_per_m3 > 0 else rem_kg
            )
            take_kg = kg(min(bin_obj.current_kg, rem_kg, max_kg_by_vol))
            if take_kg > 0:
                bin_obj.current_kg = kg(bin_obj.current_kg - take_kg)
                vol_m3 = category.estimate_volume_m3(take_kg)
                truck.current_load_kg = kg(truck.current_load_kg + take_kg)
                truck.current_volume_m3 = kg(truck.current_volume_m3 + vol_m3)
                line_cost = category.estimate_collection_cost(take_kg)
                total_cost = money(total_cost + line_cost)
                total_collected = kg(total_collected + take_kg)
                by_category[category.code] = kg(by_category.get(category.code, Decimal("0.000")) + take_kg)
                self.logs.append(
                    CollectionLogEntry(
                        day=day,
                        district=route.district,
                        route_id=route_id,
                        truck_id=truck_id,
                        waste_code=category.code,
                        collected_kg=take_kg,
                        volume_m3=vol_m3,
                        collection_cost=line_cost,
                        source_separated=bin_obj.source_separated,
                    )
                )
            if bin_obj.current_kg > 0:
                total_left = kg(total_left + bin_obj.current_kg)

        truck.trips_completed += 1
        truck.assigned_route_id = route_id
        return {
            "route_id": route_id,
            "truck_id": truck_id,
            "collected_kg": total_collected,
            "left_behind_kg": total_left,
            "cost": total_cost,
            "by_category": by_category,
            "executed": True,
        }

    def fulfill_special_pickup(self, request_id: str, truck_id: str, day: str, catalog: WasteCatalog) -> Decimal:
        """Fulfill a special pickup request if truck capacity allows; returns collected kg."""
        req = self.special_pickups[request_id]
        truck = self.trucks[truck_id]
        if req.status == "completed" or not truck.active:
            return Decimal("0.000")
        category = catalog.get(req.waste_code)
        max_kg = min(truck.capacity_kg, kg(truck.capacity_m3 * category.density_kg_per_m3))
        if req.mass_kg <= max_kg:
            req.status = "completed"
            truck.trips_completed += 1
            vol_m3 = category.estimate_volume_m3(req.mass_kg)
            cost = money(category.estimate_collection_cost(req.mass_kg) + truck.operating_cost_per_trip)
            self.logs.append(
                CollectionLogEntry(
                    day=day,
                    district=req.district,
                    route_id="special_pickup",
                    truck_id=truck_id,
                    waste_code=req.waste_code,
                    collected_kg=req.mass_kg,
                    volume_m3=vol_m3,
                    collection_cost=cost,
                    source_separated=True,
                )
            )
            return req.mass_kg
        req.status = "deferred"
        return Decimal("0.000")

    def district_performance_report(self, district: str) -> Dict[str, object]:
        entries = [e for e in self.logs if e.district == district]
        total_kg = kg(sum((e.collected_kg for e in entries), Decimal("0.000")))
        sep_kg = kg(sum((e.collected_kg for e in entries if e.source_separated), Decimal("0.000")))
        total_cost = money(sum((e.collection_cost for e in entries), Decimal("0.00")))
        backlog_kg = kg(sum((b.current_kg for b in self.bins.values() if b.district == district), Decimal("0.000")))
        sep_rate = pct((sep_kg / total_kg) * Decimal("100")) if total_kg > 0 else Decimal("0.00")
        return {
            "district": district,
            "collected_kg": total_kg,
            "source_separated_kg": sep_kg,
            "source_separation_rate_pct": sep_rate,
            "collection_cost": total_cost,
            "backlog_kg": backlog_kg,
            "trips_logged": len(entries),
        }

    def total_monthly_contract_value(self) -> Decimal:
        return money(sum((c.monthly_fee for c in self.contracts.values() if c.active), Decimal("0.00")))

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "authority_name": self.authority_name,
                "trucks": [t.to_dict() for t in self.trucks.values()],
                "bins": [b.to_dict() for b in self.bins.values()],
                "dropoff_centers": [c.to_dict() for c in self.dropoff_centers.values()],
                "routes": [r.to_dict() for r in self.routes.values()],
                "contracts": [c.to_dict() for c in self.contracts.values()],
                "special_pickups": [p.to_dict() for p in self.special_pickups.values()],
                "logs": [l.to_dict() for l in self.logs],
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "WasteAuthority":
        validate_schema(data, SCHEMA_VERSION)
        auth = cls(authority_name=str(data["authority_name"]))
        for t in data.get("trucks", []):  # type: ignore[attr-defined]
            auth.add_truck(CollectionTruck.from_dict(t))
        for b in data.get("bins", []):  # type: ignore[attr-defined]
            auth.add_bin(NeighborhoodBin.from_dict(b))
        for c in data.get("dropoff_centers", []):  # type: ignore[attr-defined]
            auth.add_dropoff_center(DropOffCenter.from_dict(c))
        for r in data.get("routes", []):  # type: ignore[attr-defined]
            auth.add_route(CollectionRoute.from_dict(r))
        for c in data.get("contracts", []):  # type: ignore[attr-defined]
            auth.add_contract(MunicipalContract.from_dict(c))
        for p in data.get("special_pickups", []):  # type: ignore[attr-defined]
            auth.request_special_pickup(SpecialPickupRequest.from_dict(p))
        for l in data.get("logs", []):  # type: ignore[attr-defined]
            auth.logs.append(CollectionLogEntry.from_dict(l))
        return auth
