"""Section G: Inter-Company Trade.

Covers multi-country contracts, foreign raw material purchases, inter-branch
sales/transfer pricing (Decimal), international distribution, cross-border
supply chain, foreign warehouse management, inter-branch inventory transfers,
logistics costs (Decimal), regional profitability, and multi-currency handling.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DefaultTradeCustomsAdapter, TradeCustomsAdapter
from .core import D, dec_str, money


@dataclass
class ForeignWarehouse:
    warehouse_id: str
    branch_id: str
    country_code: str
    capacity_units: int
    inventory: Dict[str, int] = field(default_factory=dict)

    def current_load(self) -> int:
        return sum(self.inventory.values())

    def add_stock(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("Stock quantity must be positive")
        if self.current_load() + qty > self.capacity_units:
            raise ValueError(f"Warehouse {self.warehouse_id} capacity exceeded")
        self.inventory[sku] = self.inventory.get(sku, 0) + qty

    def remove_stock(self, sku: str, qty: int) -> None:
        have = self.inventory.get(sku, 0)
        if qty <= 0 or qty > have:
            raise ValueError(f"Insufficient inventory for {sku}: have {have}, need {qty}")
        self.inventory[sku] = have - qty

    def to_dict(self) -> Dict[str, Any]:
        return {
            "warehouse_id": self.warehouse_id,
            "branch_id": self.branch_id,
            "country_code": self.country_code,
            "capacity_units": self.capacity_units,
            "inventory": dict(self.inventory),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ForeignWarehouse":
        return cls(
            warehouse_id=str(data["warehouse_id"]),
            branch_id=str(data["branch_id"]),
            country_code=str(data["country_code"]),
            capacity_units=int(data["capacity_units"]),
            inventory={k: int(v) for k, v in data.get("inventory", {}).items()},
        )


@dataclass
class InterCompanyContract:
    contract_id: str
    seller_branch_id: str
    buyer_branch_id: str
    origin_country: str
    destination_country: str
    sku: str
    quantity: int
    unit_transfer_price: Decimal
    currency: str
    logistics_cost: Decimal
    status: str = "completed"

    def goods_value(self) -> Decimal:
        return money(self.unit_transfer_price * Decimal(self.quantity))

    def total_landed_cost(self) -> Decimal:
        return money(self.goods_value() + self.logistics_cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "seller_branch_id": self.seller_branch_id,
            "buyer_branch_id": self.buyer_branch_id,
            "origin_country": self.origin_country,
            "destination_country": self.destination_country,
            "sku": self.sku,
            "quantity": self.quantity,
            "unit_transfer_price": dec_str(self.unit_transfer_price),
            "currency": self.currency,
            "logistics_cost": dec_str(self.logistics_cost),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InterCompanyContract":
        return cls(
            contract_id=str(data["contract_id"]),
            seller_branch_id=str(data["seller_branch_id"]),
            buyer_branch_id=str(data["buyer_branch_id"]),
            origin_country=str(data["origin_country"]),
            destination_country=str(data["destination_country"]),
            sku=str(data["sku"]),
            quantity=int(data["quantity"]),
            unit_transfer_price=money(data["unit_transfer_price"]),
            currency=str(data["currency"]),
            logistics_cost=money(data["logistics_cost"]),
            status=str(data.get("status", "completed")),
        )


@dataclass
class InterCompanyManager:
    warehouses: Dict[str, ForeignWarehouse] = field(default_factory=dict)
    contracts: List[InterCompanyContract] = field(default_factory=list)
    raw_material_purchases: List[Dict[str, Any]] = field(default_factory=list)
    regional_profit_usd: Dict[str, Decimal] = field(default_factory=dict)

    def register_warehouse(self, warehouse: ForeignWarehouse) -> None:
        self.warehouses[warehouse.warehouse_id] = warehouse

    def purchase_raw_materials(
        self,
        purchase_id: str,
        warehouse_id: str,
        supplier_country: str,
        sku: str,
        quantity: int,
        unit_price: Any,
        currency: str,
        trade_adapter: Optional[TradeCustomsAdapter] = None,
    ) -> Dict[str, Any]:
        wh = self.warehouses[warehouse_id]
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        goods_val = money(money(unit_price) * Decimal(quantity))
        fx_to_usd = trade.get_fx_rate(currency, "USD")
        logistics_usd = trade.estimate_logistics_and_tariff(
            supplier_country,
            wh.country_code,
            money(goods_val * fx_to_usd),
        )
        wh.add_stock(sku, quantity)
        record = {
            "purchase_id": purchase_id,
            "warehouse_id": warehouse_id,
            "supplier_country": supplier_country.upper(),
            "destination_country": wh.country_code,
            "sku": sku,
            "quantity": quantity,
            "unit_price": dec_str(money(unit_price)),
            "currency": currency.upper(),
            "goods_value": dec_str(goods_val),
            "logistics_usd": dec_str(logistics_usd),
        }
        self.raw_material_purchases.append(record)
        self.regional_profit_usd[wh.country_code] = money(
            self.regional_profit_usd.get(wh.country_code, Decimal("0.00"))
            - money(goods_val * fx_to_usd)
            - logistics_usd
        )
        return record

    def transfer_between_branches(
        self,
        contract_id: str,
        from_warehouse_id: str,
        to_warehouse_id: str,
        sku: str,
        quantity: int,
        unit_transfer_price: Any,
        currency: str,
        trade_adapter: Optional[TradeCustomsAdapter] = None,
    ) -> InterCompanyContract:
        src = self.warehouses[from_warehouse_id]
        dst = self.warehouses[to_warehouse_id]
        trade = trade_adapter or DefaultTradeCustomsAdapter()
        src.remove_stock(sku, quantity)
        dst.add_stock(sku, quantity)
        unit_p = money(unit_transfer_price)
        goods_val = money(unit_p * Decimal(quantity))
        fx_to_usd = trade.get_fx_rate(currency, "USD")
        goods_usd = money(goods_val * fx_to_usd)
        logistics_usd = trade.estimate_logistics_and_tariff(
            src.country_code,
            dst.country_code,
            goods_usd,
        )
        contract = InterCompanyContract(
            contract_id=contract_id,
            seller_branch_id=src.branch_id,
            buyer_branch_id=dst.branch_id,
            origin_country=src.country_code,
            destination_country=dst.country_code,
            sku=sku,
            quantity=quantity,
            unit_transfer_price=unit_p,
            currency=currency.upper(),
            logistics_cost=logistics_usd,
        )
        self.contracts.append(contract)
        # Seller earns transfer revenue; buyer incurs transfer cost + logistics
        self.regional_profit_usd[src.country_code] = money(
            self.regional_profit_usd.get(src.country_code, Decimal("0.00")) + goods_usd
        )
        self.regional_profit_usd[dst.country_code] = money(
            self.regional_profit_usd.get(dst.country_code, Decimal("0.00")) - goods_usd - logistics_usd
        )
        return contract

    def profitability_report(self) -> Dict[str, Any]:
        total_logistics = sum((c.logistics_cost for c in self.contracts), Decimal("0.00"))
        total_logistics = money(
            total_logistics + sum((D(p["logistics_usd"]) for p in self.raw_material_purchases), Decimal("0.00"))
        )
        return {
            "contract_count": len(self.contracts),
            "raw_material_purchase_count": len(self.raw_material_purchases),
            "total_logistics_cost_usd": dec_str(total_logistics),
            "regional_profit_usd": {k: dec_str(v) for k, v in self.regional_profit_usd.items()},
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "warehouses": {k: v.to_dict() for k, v in self.warehouses.items()},
            "contracts": [c.to_dict() for c in self.contracts],
            "raw_material_purchases": list(self.raw_material_purchases),
            "regional_profit_usd": {k: dec_str(v) for k, v in self.regional_profit_usd.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InterCompanyManager":
        mgr = cls()
        for k, v in data.get("warehouses", {}).items():
            mgr.warehouses[k] = ForeignWarehouse.from_dict(v)
        mgr.contracts = [InterCompanyContract.from_dict(x) for x in data.get("contracts", [])]
        mgr.raw_material_purchases = list(data.get("raw_material_purchases", []))
        mgr.regional_profit_usd = {k: money(v) for k, v in data.get("regional_profit_usd", {}).items()}
        return mgr
