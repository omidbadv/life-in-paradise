"""Section E: Property Asset Portfolio Management.

Tracks player & company property lists, rental income (Decimal), maintenance
cost (Decimal), taxes (Decimal), appraised value (Decimal), active contracts,
upcoming payment due dates, repair requests, profitability report (Decimal),
expiring-contract alerts, asset sale, management delegation, and investment
expansion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


@dataclass
class RepairRequest:
    request_id: str
    description: str
    estimated_cost: Decimal
    status: str = "open"  # open, resolved

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "description": self.description,
            "estimated_cost": self.estimated_cost,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RepairRequest":
        return cls(
            request_id=data["request_id"],
            description=data["description"],
            estimated_cost=quantize_money(data["estimated_cost"]),
            status=data.get("status", "open"),
        )


@dataclass
class PropertyAsset:
    asset_id: str
    parcel_id: str
    name: str
    property_type: str  # residential, commercial, office, mall, hotel, industrial, land
    owner_id: str
    appraised_value: Decimal
    monthly_rental_income: Decimal = Decimal("0.00")
    monthly_maintenance_cost: Decimal = Decimal("0.00")
    annual_tax_rate_pct: Decimal = Decimal("1.50")
    contract_id: Optional[str] = None
    contract_end_date: Optional[str] = None  # ISO YYYY-MM-DD
    next_payment_due_date: Optional[str] = None  # ISO YYYY-MM-DD
    delegated_manager_id: Optional[str] = None
    repair_requests: List[RepairRequest] = field(default_factory=list)
    active: bool = True

    def __post_init__(self) -> None:
        self.appraised_value = quantize_money(self.appraised_value)
        self.monthly_rental_income = quantize_money(self.monthly_rental_income)
        self.monthly_maintenance_cost = quantize_money(self.monthly_maintenance_cost)
        self.annual_tax_rate_pct = to_decimal(self.annual_tax_rate_pct, "0.01")

    @property
    def monthly_tax(self) -> Decimal:
        annual_tax = self.appraised_value * self.annual_tax_rate_pct / Decimal("100")
        return quantize_money(annual_tax / Decimal("12"))

    @property
    def monthly_net_profit(self) -> Decimal:
        return quantize_money(self.monthly_rental_income - self.monthly_maintenance_cost - self.monthly_tax)

    def add_repair_request(self, request_id: str, description: str, estimated_cost: Decimal) -> RepairRequest:
        req = RepairRequest(request_id=request_id, description=description, estimated_cost=quantize_money(estimated_cost))
        self.repair_requests.append(req)
        return req

    def resolve_repair(self, request_id: str) -> Decimal:
        for req in self.repair_requests:
            if req.request_id == request_id and req.status == "open":
                req.status = "resolved"
                self.monthly_maintenance_cost = quantize_money(self.monthly_maintenance_cost + req.estimated_cost)
                return req.estimated_cost
        raise KeyError(f"Open repair request not found: {request_id}")

    def delegate_management(self, manager_id: str) -> None:
        self.delegated_manager_id = manager_id

    def is_contract_expiring_within(self, reference_date: str, days_threshold: int = 30) -> bool:
        if not self.contract_end_date:
            return False
        ref = date.fromisoformat(reference_date)
        end = date.fromisoformat(self.contract_end_date)
        delta = (end - ref).days
        return 0 <= delta <= days_threshold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "asset_id": self.asset_id,
            "parcel_id": self.parcel_id,
            "name": self.name,
            "property_type": self.property_type,
            "owner_id": self.owner_id,
            "appraised_value": self.appraised_value,
            "monthly_rental_income": self.monthly_rental_income,
            "monthly_maintenance_cost": self.monthly_maintenance_cost,
            "annual_tax_rate_pct": self.annual_tax_rate_pct,
            "contract_id": self.contract_id,
            "contract_end_date": self.contract_end_date,
            "next_payment_due_date": self.next_payment_due_date,
            "delegated_manager_id": self.delegated_manager_id,
            "repair_requests": [r.to_dict() for r in self.repair_requests],
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PropertyAsset":
        return cls(
            asset_id=data["asset_id"],
            parcel_id=data["parcel_id"],
            name=data["name"],
            property_type=data["property_type"],
            owner_id=data["owner_id"],
            appraised_value=quantize_money(data["appraised_value"]),
            monthly_rental_income=quantize_money(data.get("monthly_rental_income", "0.00")),
            monthly_maintenance_cost=quantize_money(data.get("monthly_maintenance_cost", "0.00")),
            annual_tax_rate_pct=to_decimal(data.get("annual_tax_rate_pct", "1.50"), "0.01"),
            contract_id=data.get("contract_id"),
            contract_end_date=data.get("contract_end_date"),
            next_payment_due_date=data.get("next_payment_due_date"),
            delegated_manager_id=data.get("delegated_manager_id"),
            repair_requests=[RepairRequest.from_dict(r) for r in data.get("repair_requests", [])],
            active=bool(data.get("active", True)),
        )


@dataclass
class AssetPortfolio:
    """Manages player and company property assets."""

    assets: Dict[str, PropertyAsset] = field(default_factory=dict)

    def add_asset(self, asset: PropertyAsset) -> None:
        self.assets[asset.asset_id] = asset

    def list_by_owner(self, owner_id: str) -> List[PropertyAsset]:
        return [a for a in self.assets.values() if a.owner_id == owner_id and a.active]

    def sell_asset(self, asset_id: str, new_owner_id: str, sale_price: Decimal) -> Decimal:
        asset = self.assets[asset_id]
        price = quantize_money(sale_price)
        asset.owner_id = new_owner_id
        asset.appraised_value = price
        return price

    def expand_investment(self, asset: PropertyAsset) -> None:
        self.add_asset(asset)

    def expiring_contract_alerts(self, reference_date: str, days_threshold: int = 30) -> List[Dict[str, str]]:
        alerts: List[Dict[str, str]] = []
        for asset in self.assets.values():
            if asset.active and asset.is_contract_expiring_within(reference_date, days_threshold):
                alerts.append({
                    "asset_id": asset.asset_id,
                    "name": asset.name,
                    "contract_id": asset.contract_id or "",
                    "contract_end_date": asset.contract_end_date or "",
                })
        return alerts

    def upcoming_payments(self) -> List[Dict[str, Any]]:
        result: List[Dict[str, Any]] = []
        for asset in self.assets.values():
            if asset.active and asset.next_payment_due_date:
                result.append({
                    "asset_id": asset.asset_id,
                    "name": asset.name,
                    "due_date": asset.next_payment_due_date,
                    "amount": quantize_money(asset.monthly_maintenance_cost + asset.monthly_tax),
                })
        result.sort(key=lambda item: item["due_date"])
        return result

    def profitability_report(self, owner_id: Optional[str] = None) -> Dict[str, Any]:
        pool = [
            a for a in self.assets.values()
            if a.active and (owner_id is None or a.owner_id == owner_id)
        ]
        total_value = quantize_money(sum((a.appraised_value for a in pool), Decimal("0.00")))
        total_rent = quantize_money(sum((a.monthly_rental_income for a in pool), Decimal("0.00")))
        total_maint = quantize_money(sum((a.monthly_maintenance_cost for a in pool), Decimal("0.00")))
        total_tax = quantize_money(sum((a.monthly_tax for a in pool), Decimal("0.00")))
        net_profit = quantize_money(total_rent - total_maint - total_tax)
        open_repairs = sum(
            1 for a in pool for r in a.repair_requests if r.status == "open"
        )
        return {
            "asset_count": len(pool),
            "total_appraised_value": total_value,
            "monthly_rental_income": total_rent,
            "monthly_maintenance_cost": total_maint,
            "monthly_taxes": total_tax,
            "monthly_net_profit": net_profit,
            "open_repairs": open_repairs,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "assets": {k: v.to_dict() for k, v in self.assets.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AssetPortfolio":
        return cls(assets={k: PropertyAsset.from_dict(v) for k, v in data.get("assets", {}).items()})
