"""Section C: Large Complex Management.

Supports 6 complex types:
- residential_tower
- commercial_complex
- shopping_mall
- residential_township
- office_building
- hotel_resort_complex

Tracks complex manager, staff, independent units, tenants, owners,
shared expenses (Decimal), maintenance services, rental income (Decimal),
occupancy/capacity management, and financial reporting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal

COMPLEX_TYPES = (
    "residential_tower",
    "commercial_complex",
    "shopping_mall",
    "residential_township",
    "office_building",
    "hotel_resort_complex",
)


@dataclass
class ComplexUnit:
    unit_id: str
    unit_type: str  # apartment, shop, office, villa, suite
    area_sqm: Decimal
    monthly_rent: Decimal
    owner_id: Optional[str] = None
    tenant_id: Optional[str] = None
    occupied: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "unit_id": self.unit_id,
            "unit_type": self.unit_type,
            "area_sqm": self.area_sqm,
            "monthly_rent": self.monthly_rent,
            "owner_id": self.owner_id,
            "tenant_id": self.tenant_id,
            "occupied": self.occupied,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ComplexUnit":
        return cls(
            unit_id=data["unit_id"],
            unit_type=data["unit_type"],
            area_sqm=to_decimal(data["area_sqm"]),
            monthly_rent=quantize_money(data["monthly_rent"]),
            owner_id=data.get("owner_id"),
            tenant_id=data.get("tenant_id"),
            occupied=bool(data.get("occupied", False)),
        )


@dataclass
class LargeComplex:
    complex_id: str
    name: str
    complex_type: str
    district: str
    manager_id: str
    staff_ids: List[str] = field(default_factory=list)
    units: Dict[str, ComplexUnit] = field(default_factory=dict)
    shared_expenses: Decimal = Decimal("0.00")
    maintenance_cost: Decimal = Decimal("0.00")
    maintenance_services: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.complex_type not in COMPLEX_TYPES:
            raise ValueError(f"Unsupported complex_type: {self.complex_type}")
        self.shared_expenses = quantize_money(self.shared_expenses)
        self.maintenance_cost = quantize_money(self.maintenance_cost)

    def add_unit(self, unit: ComplexUnit) -> None:
        self.units[unit.unit_id] = unit

    def assign_tenant(self, unit_id: str, tenant_id: str) -> None:
        unit = self.units[unit_id]
        unit.tenant_id = tenant_id
        unit.occupied = True

    def vacate_unit(self, unit_id: str) -> None:
        unit = self.units[unit_id]
        unit.tenant_id = None
        unit.occupied = False

    def add_maintenance_service(self, service_name: str, cost: Decimal) -> None:
        self.maintenance_services.append(service_name)
        self.maintenance_cost = quantize_money(self.maintenance_cost + quantize_money(cost))

    def record_shared_expense(self, amount: Decimal) -> None:
        self.shared_expenses = quantize_money(self.shared_expenses + quantize_money(amount))

    @property
    def capacity(self) -> int:
        return len(self.units)

    @property
    def occupied_count(self) -> int:
        return sum(1 for u in self.units.values() if u.occupied)

    @property
    def occupancy_rate_pct(self) -> Decimal:
        if not self.units:
            return Decimal("0.00")
        return quantize_money(to_decimal(self.occupied_count) * Decimal("100") / to_decimal(len(self.units)))

    def monthly_rental_income(self) -> Decimal:
        return quantize_money(sum((u.monthly_rent for u in self.units.values() if u.occupied), Decimal("0.00")))

    def financial_report(self) -> Dict[str, Any]:
        income = self.monthly_rental_income()
        expenses = quantize_money(self.shared_expenses + self.maintenance_cost)
        net = quantize_money(income - expenses)
        owners = sorted({u.owner_id for u in self.units.values() if u.owner_id})
        tenants = sorted({u.tenant_id for u in self.units.values() if u.tenant_id})
        return {
            "complex_id": self.complex_id,
            "name": self.name,
            "complex_type": self.complex_type,
            "manager_id": self.manager_id,
            "staff_count": len(self.staff_ids),
            "capacity": self.capacity,
            "occupied_units": self.occupied_count,
            "occupancy_rate_pct": self.occupancy_rate_pct,
            "owners_count": len(owners),
            "tenants_count": len(tenants),
            "monthly_rental_income": income,
            "shared_expenses": self.shared_expenses,
            "maintenance_cost": self.maintenance_cost,
            "total_expenses": expenses,
            "net_operating_income": net,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "complex_id": self.complex_id,
            "name": self.name,
            "complex_type": self.complex_type,
            "district": self.district,
            "manager_id": self.manager_id,
            "staff_ids": list(self.staff_ids),
            "units": {k: v.to_dict() for k, v in self.units.items()},
            "shared_expenses": self.shared_expenses,
            "maintenance_cost": self.maintenance_cost,
            "maintenance_services": list(self.maintenance_services),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LargeComplex":
        comp = cls(
            complex_id=data["complex_id"],
            name=data["name"],
            complex_type=data["complex_type"],
            district=data["district"],
            manager_id=data["manager_id"],
            staff_ids=list(data.get("staff_ids", [])),
            shared_expenses=quantize_money(data.get("shared_expenses", "0.00")),
            maintenance_cost=quantize_money(data.get("maintenance_cost", "0.00")),
            maintenance_services=list(data.get("maintenance_services", [])),
        )
        comp.units = {k: ComplexUnit.from_dict(v) for k, v in data.get("units", {}).items()}
        return comp
