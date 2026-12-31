"""Section C: Equipment Market, Supply Contracts, Used Gear, Rentals, Repairs & Shipping."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping
import uuid

from .ledger import AccountType, AccountingLedger, LedgerLine, ZERO, money
from .manufacturing import ManufacturingEngine


class SalesChannel(str, Enum):
    SPECIALTY_STORE = "specialty_store"
    ONLINE = "online"
    WHOLESALE_BULK = "wholesale_bulk"
    CLUB_SUPPLY = "club_supply"


class ShippingStatus(str, Enum):
    PENDING = "pending"
    PACKED = "packed"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass
class Order:
    order_id: str
    seller_id: str
    buyer_id: str
    sku: str
    quantity: int
    channel: SalesChannel
    unit_price: Decimal
    discount_pct: Decimal
    total_amount: Decimal
    cogs_amount: Decimal
    is_used: bool = False
    shipping_status: ShippingStatus = ShippingStatus.PENDING
    contract_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "order_id": self.order_id,
            "seller_id": self.seller_id,
            "buyer_id": self.buyer_id,
            "sku": self.sku,
            "quantity": self.quantity,
            "channel": self.channel.value,
            "unit_price": str(self.unit_price),
            "discount_pct": str(self.discount_pct),
            "total_amount": str(self.total_amount),
            "cogs_amount": str(self.cogs_amount),
            "is_used": self.is_used,
            "shipping_status": self.shipping_status.value,
            "contract_id": self.contract_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Order:
        return cls(
            order_id=str(data["order_id"]),
            seller_id=str(data["seller_id"]),
            buyer_id=str(data["buyer_id"]),
            sku=str(data["sku"]),
            quantity=int(data["quantity"]),
            channel=SalesChannel(data["channel"]),
            unit_price=money(data["unit_price"]),
            discount_pct=money(data["discount_pct"]),
            total_amount=money(data["total_amount"]),
            cogs_amount=money(data["cogs_amount"]),
            is_used=bool(data.get("is_used", False)),
            shipping_status=ShippingStatus(data.get("shipping_status", "pending")),
            contract_id=str(data.get("contract_id", "")),
        )


@dataclass
class SupplyContract:
    contract_id: str
    supplier_id: str
    club_id: str
    sku: str
    agreed_unit_price: Decimal
    annual_commitment_units: int
    fulfilled_units: int = 0
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "supplier_id": self.supplier_id,
            "club_id": self.club_id,
            "sku": self.sku,
            "agreed_unit_price": str(self.agreed_unit_price),
            "annual_commitment_units": self.annual_commitment_units,
            "fulfilled_units": self.fulfilled_units,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SupplyContract:
        return cls(
            contract_id=str(data["contract_id"]),
            supplier_id=str(data["supplier_id"]),
            club_id=str(data["club_id"]),
            sku=str(data["sku"]),
            agreed_unit_price=money(data["agreed_unit_price"]),
            annual_commitment_units=int(data["annual_commitment_units"]),
            fulfilled_units=int(data.get("fulfilled_units", 0)),
            active=bool(data.get("active", True)),
        )


@dataclass
class RentalContract:
    rental_id: str
    business_id: str
    customer_id: str
    sku: str
    quantity: int
    days: int
    daily_rate: Decimal
    deposit: Decimal
    total_fee: Decimal
    returned: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "rental_id": self.rental_id,
            "business_id": self.business_id,
            "customer_id": self.customer_id,
            "sku": self.sku,
            "quantity": self.quantity,
            "days": self.days,
            "daily_rate": str(self.daily_rate),
            "deposit": str(self.deposit),
            "total_fee": str(self.total_fee),
            "returned": self.returned,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RentalContract:
        return cls(
            rental_id=str(data["rental_id"]),
            business_id=str(data["business_id"]),
            customer_id=str(data["customer_id"]),
            sku=str(data["sku"]),
            quantity=int(data["quantity"]),
            days=int(data["days"]),
            daily_rate=money(data["daily_rate"]),
            deposit=money(data["deposit"]),
            total_fee=money(data["total_fee"]),
            returned=bool(data.get("returned", False)),
        )


@dataclass
class RepairTicket:
    ticket_id: str
    business_id: str
    customer_id: str
    sku: str
    issue_description: str
    parts_cost: Decimal
    labor_fee: Decimal
    total_charge: Decimal
    completed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticket_id": self.ticket_id,
            "business_id": self.business_id,
            "customer_id": self.customer_id,
            "sku": self.sku,
            "issue_description": self.issue_description,
            "parts_cost": str(self.parts_cost),
            "labor_fee": str(self.labor_fee),
            "total_charge": str(self.total_charge),
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RepairTicket:
        return cls(
            ticket_id=str(data["ticket_id"]),
            business_id=str(data["business_id"]),
            customer_id=str(data["customer_id"]),
            sku=str(data["sku"]),
            issue_description=str(data["issue_description"]),
            parts_cost=money(data["parts_cost"]),
            labor_fee=money(data["labor_fee"]),
            total_charge=money(data["total_charge"]),
            completed=bool(data.get("completed", False)),
        )


class MarketplaceEngine:
    """Handles retail, online, wholesale, supply orders, discounts, used gear, rentals, repairs, and shipping."""

    def __init__(self, ledger: AccountingLedger, manufacturing: ManufacturingEngine) -> None:
        self.ledger = ledger
        self.manufacturing = manufacturing
        self.warehouse_inventory: dict[str, int] = {}
        self.used_inventory: dict[str, int] = {}
        self.orders: dict[str, Order] = {}
        self.supply_contracts: dict[str, SupplyContract] = {}
        self.rentals: dict[str, RentalContract] = {}
        self.repairs: dict[str, RepairTicket] = {}

    def sync_from_manufacturing(self, sku: str, quantity: int) -> int:
        product = self.manufacturing.products[sku]
        if quantity > product.stock_inventory:
            raise ValueError(
                f"Not enough factory stock for {sku}: requested={quantity}, available={product.stock_inventory}"
            )
        product.stock_inventory -= quantity
        self.warehouse_inventory[sku] = self.warehouse_inventory.get(sku, 0) + quantity
        return self.warehouse_inventory[sku]

    def add_used_stock(self, sku: str, quantity: int) -> int:
        if quantity <= 0:
            raise ValueError("Used stock quantity must be positive.")
        self.used_inventory[sku] = self.used_inventory.get(sku, 0) + quantity
        return self.used_inventory[sku]

    def create_supply_contract(
        self,
        *,
        supplier_id: str,
        club_id: str,
        sku: str,
        agreed_unit_price: Any,
        annual_commitment_units: int,
    ) -> SupplyContract:
        cid = f"SUP-{uuid.uuid4().hex[:8].upper()}"
        contract = SupplyContract(
            contract_id=cid,
            supplier_id=supplier_id,
            club_id=club_id,
            sku=sku,
            agreed_unit_price=money(agreed_unit_price),
            annual_commitment_units=annual_commitment_units,
        )
        self.supply_contracts[cid] = contract
        return contract

    def place_order(
        self,
        *,
        seller_id: str,
        buyer_id: str,
        sku: str,
        quantity: int,
        channel: SalesChannel,
        seasonal_discount_pct: Any = "0.00",
        is_used: bool = False,
        contract_id: str = "",
        record_buyer_expense: bool = False,
        buyer_expense_account: str = "equipment_expense",
    ) -> Order:
        if quantity <= 0:
            raise ValueError("Order quantity must be positive.")
        product = self.manufacturing.products[sku]

        # Deduct from appropriate stock pool
        if is_used:
            avail = self.used_inventory.get(sku, 0)
            if avail < quantity:
                raise ValueError(f"Insufficient used inventory for {sku}: {avail} < {quantity}")
            self.used_inventory[sku] = avail - quantity
            base_unit_price = money(product.retail_price * Decimal("0.55"))
            unit_cogs = money(product.production_cost * Decimal("0.40"))
        else:
            wh_avail = self.warehouse_inventory.get(sku, 0)
            if wh_avail >= quantity:
                self.warehouse_inventory[sku] = wh_avail - quantity
            elif product.stock_inventory >= quantity:
                product.stock_inventory -= quantity
            else:
                raise ValueError(
                    f"Insufficient inventory for {sku}: warehouse={wh_avail}, factory={product.stock_inventory}"
                )
            base_unit_price = product.retail_price
            unit_cogs = product.production_cost

        discount = money(seasonal_discount_pct)
        if contract_id:
            contract = self.supply_contracts[contract_id]
            base_unit_price = contract.agreed_unit_price
            contract.fulfilled_units += quantity
        elif channel == SalesChannel.WHOLESALE_BULK and discount == ZERO:
            discount = Decimal("15.00")

        multiplier = (Decimal("100.00") - discount) / Decimal("100.00")
        effective_unit_price = money(base_unit_price * multiplier)
        total = money(effective_unit_price * quantity)
        cogs = money(unit_cogs * quantity)

        oid = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        order = Order(
            order_id=oid,
            seller_id=seller_id,
            buyer_id=buyer_id,
            sku=sku,
            quantity=quantity,
            channel=channel,
            unit_price=effective_unit_price,
            discount_pct=discount,
            total_amount=total,
            cogs_amount=cogs,
            is_used=is_used,
            shipping_status=ShippingStatus.PENDING,
            contract_id=contract_id,
        )
        self.orders[oid] = order

        # Double-entry posting for seller
        rev_account = f"sales_{channel.value}_revenue" if not is_used else "used_gear_sales_revenue"
        self.ledger.record_cash_revenue(
            entity_id=seller_id,
            revenue_account=rev_account,
            amount=total,
            description=f"Order {oid}: {quantity}x {product.name}",
            reference_id=oid,
            category="marketplace_sale",
        )
        self.ledger.post(
            entity_id=seller_id,
            description=f"COGS for order {oid}",
            reference_id=oid,
            category="cogs",
            lines=[
                LedgerLine("cost_of_goods_sold", AccountType.EXPENSE, debit=cogs, memo=sku),
                LedgerLine("inventory_finished_goods", AccountType.ASSET, credit=cogs, memo=sku),
            ],
        )

        if record_buyer_expense:
            self.ledger.record_cash_expense(
                entity_id=buyer_id,
                expense_account=buyer_expense_account,
                amount=total,
                description=f"Equipment purchase {oid}: {quantity}x {product.name}",
                reference_id=oid,
                category="equipment_purchase",
            )
        return order

    def update_shipping_status(self, order_id: str, status: ShippingStatus) -> Order:
        order = self.orders[order_id]
        order.shipping_status = status
        return order

    def rent_equipment(
        self,
        *,
        business_id: str,
        customer_id: str,
        sku: str,
        quantity: int,
        days: int,
        daily_rate: Any,
        deposit: Any = "0.00",
    ) -> RentalContract:
        if quantity <= 0 or days <= 0:
            raise ValueError("Rental quantity and days must be positive.")
        rate = money(daily_rate)
        dep = money(deposit)
        total_fee = money(rate * quantity * days)
        rid = f"RNT-{uuid.uuid4().hex[:8].upper()}"
        rental = RentalContract(
            rental_id=rid,
            business_id=business_id,
            customer_id=customer_id,
            sku=sku,
            quantity=quantity,
            days=days,
            daily_rate=rate,
            deposit=dep,
            total_fee=total_fee,
        )
        self.rentals[rid] = rental
        self.ledger.record_cash_revenue(
            entity_id=business_id,
            revenue_account="equipment_rental_revenue",
            amount=total_fee,
            description=f"Rental {rid}: {quantity}x {sku} for {days} days",
            reference_id=rid,
            category="rental",
        )
        if dep > ZERO:
            self.ledger.post(
                entity_id=business_id,
                description=f"Rental security deposit {rid}",
                reference_id=rid,
                category="rental_deposit",
                lines=[
                    LedgerLine("cash", AccountType.ASSET, debit=dep, memo="Deposit held"),
                    LedgerLine("customer_deposits_liability", AccountType.LIABILITY, credit=dep, memo="Refundable"),
                ],
            )
        return rental

    def return_rental(self, rental_id: str) -> RentalContract:
        rental = self.rentals[rental_id]
        if rental.returned:
            return rental
        rental.returned = True
        if rental.deposit > ZERO:
            self.ledger.post(
                entity_id=rental.business_id,
                description=f"Refund rental deposit {rental_id}",
                reference_id=rental_id,
                category="rental_deposit_refund",
                lines=[
                    LedgerLine("customer_deposits_liability", AccountType.LIABILITY, debit=rental.deposit, memo="Deposit refund"),
                    LedgerLine("cash", AccountType.ASSET, credit=rental.deposit, memo="Cash returned"),
                ],
            )
        return rental

    def create_repair_ticket(
        self,
        *,
        business_id: str,
        customer_id: str,
        sku: str,
        issue_description: str,
        parts_cost: Any,
        labor_fee: Any,
    ) -> RepairTicket:
        parts = money(parts_cost)
        labor = money(labor_fee)
        total = money(parts + labor)
        tid = f"REP-{uuid.uuid4().hex[:8].upper()}"
        ticket = RepairTicket(
            ticket_id=tid,
            business_id=business_id,
            customer_id=customer_id,
            sku=sku,
            issue_description=issue_description,
            parts_cost=parts,
            labor_fee=labor,
            total_charge=total,
            completed=True,
        )
        self.repairs[tid] = ticket
        self.ledger.record_cash_revenue(
            entity_id=business_id,
            revenue_account="equipment_repair_revenue",
            amount=total,
            description=f"Repair service {tid}: {issue_description}",
            reference_id=tid,
            category="repair",
        )
        if parts > ZERO:
            self.ledger.record_cash_expense(
                entity_id=business_id,
                expense_account="repair_parts_expense",
                amount=parts,
                description=f"Replacement parts for {tid}",
                reference_id=tid,
                category="repair_parts",
            )
        return ticket

    def to_dict(self) -> dict[str, Any]:
        return {
            "warehouse_inventory": dict(self.warehouse_inventory),
            "used_inventory": dict(self.used_inventory),
            "orders": {k: v.to_dict() for k, v in self.orders.items()},
            "supply_contracts": {k: v.to_dict() for k, v in self.supply_contracts.items()},
            "rentals": {k: v.to_dict() for k, v in self.rentals.items()},
            "repairs": {k: v.to_dict() for k, v in self.repairs.items()},
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.warehouse_inventory = {str(k): int(v) for k, v in data.get("warehouse_inventory", {}).items()}
        self.used_inventory = {str(k): int(v) for k, v in data.get("used_inventory", {}).items()}
        self.orders = {k: Order.from_dict(v) for k, v in data.get("orders", {}).items()}
        self.supply_contracts = {k: SupplyContract.from_dict(v) for k, v in data.get("supply_contracts", {}).items()}
        self.rentals = {k: RentalContract.from_dict(v) for k, v in data.get("rentals", {}).items()}
        self.repairs = {k: RepairTicket.from_dict(v) for k, v in data.get("repairs", {}).items()}
