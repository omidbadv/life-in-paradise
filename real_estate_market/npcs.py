"""Section I: Independent Market NPCs (sighted by default, autonomous NPC-to-NPC trades, market index updates)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter
from .models import decimal_to_str, quantize_money
from .pricing import DynamicPricingEngine
from .registry import PropertyRegistry
from .sales import SalesMarket


class NPCRole(str, Enum):
    SELLER = "seller"
    BUYER = "buyer"
    TENANT = "tenant"
    LANDLORD = "landlord"
    INVESTOR = "investor"
    BROKER = "broker"


@dataclass
class MarketNPC:
    npc_id: str
    name: str
    role: NPCRole
    budget: Decimal
    preferred_district: str
    housing_need: str = "residential"
    current_property_id: str | None = None
    is_blind: bool = False  # sighted by default per project rule
    relocation_history: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = NPCRole(self.role)
        self.budget = quantize_money(self.budget)

    def relocate_to(self, property_id: str) -> None:
        if self.current_property_id and self.current_property_id != property_id:
            self.relocation_history.append(self.current_property_id)
        self.current_property_id = property_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "role": self.role.value,
            "budget": decimal_to_str(self.budget),
            "preferred_district": self.preferred_district,
            "housing_need": self.housing_need,
            "current_property_id": self.current_property_id,
            "is_blind": self.is_blind,
            "relocation_history": list(self.relocation_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MarketNPC":
        return cls(
            npc_id=str(data["npc_id"]),
            name=str(data["name"]),
            role=NPCRole(str(data["role"])),
            budget=quantize_money(data["budget"]),
            preferred_district=str(data["preferred_district"]),
            housing_need=str(data.get("housing_need", "residential")),
            current_property_id=data.get("current_property_id"),
            is_blind=bool(data.get("is_blind", False)),
            relocation_history=list(data.get("relocation_history", [])),
        )


class NPCMarketEngine:
    """Drives autonomous NPC-to-NPC property transactions and updates the market index."""

    def __init__(
        self,
        registry: PropertyRegistry,
        ledger: BankingLedgerAdapter,
        sales: SalesMarket,
        pricing: DynamicPricingEngine,
    ) -> None:
        self.registry = registry
        self.ledger = ledger
        self.sales = sales
        self.pricing = pricing
        self.npcs: dict[str, MarketNPC] = {}
        self.autonomous_trades: list[dict[str, str]] = []

    def register_npc(self, npc: MarketNPC) -> MarketNPC:
        self.npcs[npc.npc_id] = npc
        self.ledger.ensure_account(npc.npc_id, npc.budget)
        return npc

    def run_autonomous_tick(self, max_trades: int = 3) -> list[dict[str, str]]:
        """Execute up to max_trades autonomous NPC-to-NPC transactions."""
        executed: list[dict[str, str]] = []
        buyers = [
            n for n in self.npcs.values() if n.role in (NPCRole.BUYER, NPCRole.INVESTOR)
        ]
        listings = self.registry.search(only_for_sale=True)

        for buyer in buyers:
            if len(executed) >= max_trades:
                break
            buyer_balance = self.ledger.get_balance(buyer.npc_id)
            effective_budget = min(buyer.budget, buyer_balance)
            # Match affordable property owned by another NPC
            candidates = [
                p
                for p in listings
                if p.listed_for_sale
                and p.owner_id != buyer.npc_id
                and p.owner_id in self.npcs
                and p.sale_price <= effective_budget
            ]
            # Prefer matching district first
            candidates.sort(
                key=lambda p: (
                    0 if p.district.lower() == buyer.preferred_district.lower() else 1,
                    p.sale_price,
                )
            )
            if not candidates:
                continue

            prop = candidates[0]
            seller = self.npcs[prop.owner_id]
            # Offer 97% of asking price (bounded cleanly)
            agreed_price = quantize_money(prop.sale_price * Decimal("0.97"))
            # Ensure buyer can cover tax + closing fee too
            total_needed = quantize_money(agreed_price * Decimal("1.04"))
            if total_needed > effective_budget:
                continue

            offer = self.sales.submit_offer(
                property_id=prop.property_id,
                buyer_id=buyer.npc_id,
                offered_price=agreed_price,
                notes="Autonomous NPC purchase offer",
            )
            self.sales.accept_offer(offer.offer_id, actor_id=seller.npc_id)
            contract = self.sales.sign_and_settle(offer.offer_id, reason="npc_autonomous_sale")
            buyer.relocate_to(prop.property_id)

            trade_info = {
                "contract_id": contract.contract_id,
                "property_id": prop.property_id,
                "seller_id": seller.npc_id,
                "buyer_id": buyer.npc_id,
                "sale_price": decimal_to_str(contract.sale_price),
                "market_index": str(self.pricing.market_index),
            }
            executed.append(trade_info)
            self.autonomous_trades.append(trade_info)

        return executed

    def to_dict(self) -> dict[str, Any]:
        return {
            "npcs": {k: v.to_dict() for k, v in self.npcs.items()},
            "autonomous_trades": list(self.autonomous_trades),
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.npcs = {k: MarketNPC.from_dict(v) for k, v in data.get("npcs", {}).items()}
        self.autonomous_trades = list(data.get("autonomous_trades", []))
