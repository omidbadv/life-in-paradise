"""Section D — Circular Economy Cycle & Cross-Domain Adapter Hooks.

Models the full closed-loop flow:
intake -> sorting -> processing -> recycled feedstock output -> sales (Decimal)
-> factory reuse -> reduced virgin raw-material demand -> recycler revenue
-> supply contracts -> economic savings calculation (Decimal).

Also provides clean adapter hooks connecting to:
- supply_chain
- construction
- food_agriculture
- urban_cleanliness
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable, Dict, List, Optional

from .core import D, SCHEMA_VERSION, kg, money, serialize_with_schema, validate_schema
from .recycling_plants import RecyclingNetwork

# Fictional in-world reference prices per kg (Decimal)
DEFAULT_VIRGIN_PRICES: Dict[str, Decimal] = {
    "paper": Decimal("1.45"),
    "plastic": Decimal("1.90"),
    "glass": Decimal("0.95"),
    "metal": Decimal("3.60"),
    "ewaste": Decimal("9.50"),
    "organic_processing": Decimal("0.65"),
    "compost": Decimal("0.55"),
}

DEFAULT_RECYCLED_PRICES: Dict[str, Decimal] = {
    "paper": Decimal("0.92"),
    "plastic": Decimal("1.18"),
    "glass": Decimal("0.58"),
    "metal": Decimal("2.45"),
    "ewaste": Decimal("6.20"),
    "organic_processing": Decimal("0.38"),
    "compost": Decimal("0.30"),
}


@dataclass
class FeedstockSupplyContract:
    contract_id: str
    buyer_factory: str
    sector: str  # supply_chain, construction, food_agriculture
    material_type: str
    agreed_kg: Decimal
    unit_price: Decimal
    delivered_kg: Decimal = Decimal("0.000")
    active: bool = True

    def remaining_kg(self) -> Decimal:
        return kg(max(Decimal("0.000"), self.agreed_kg - self.delivered_kg))

    def to_dict(self) -> Dict[str, object]:
        return {
            "contract_id": self.contract_id,
            "buyer_factory": self.buyer_factory,
            "sector": self.sector,
            "material_type": self.material_type,
            "agreed_kg": str(self.agreed_kg),
            "unit_price": str(self.unit_price),
            "delivered_kg": str(self.delivered_kg),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "FeedstockSupplyContract":
        return cls(
            contract_id=str(data["contract_id"]),
            buyer_factory=str(data["buyer_factory"]),
            sector=str(data["sector"]),
            material_type=str(data["material_type"]),
            agreed_kg=D(data["agreed_kg"]),
            unit_price=D(data["unit_price"]),
            delivered_kg=D(data.get("delivered_kg", "0.000")),
            active=bool(data.get("active", True)),
        )


@dataclass
class CircularLedgerEntry:
    material_type: str
    intake_kg: Decimal
    sorted_kg: Decimal
    feedstock_output_kg: Decimal
    sold_kg: Decimal
    reused_in_factory_kg: Decimal
    virgin_demand_avoided_kg: Decimal
    recycler_revenue: Decimal
    virgin_baseline_cost: Decimal
    recycled_purchase_cost: Decimal
    economic_savings: Decimal
    sector: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "material_type": self.material_type,
            "intake_kg": str(self.intake_kg),
            "sorted_kg": str(self.sorted_kg),
            "feedstock_output_kg": str(self.feedstock_output_kg),
            "sold_kg": str(self.sold_kg),
            "reused_in_factory_kg": str(self.reused_in_factory_kg),
            "virgin_demand_avoided_kg": str(self.virgin_demand_avoided_kg),
            "recycler_revenue": str(self.recycler_revenue),
            "virgin_baseline_cost": str(self.virgin_baseline_cost),
            "recycled_purchase_cost": str(self.recycled_purchase_cost),
            "economic_savings": str(self.economic_savings),
            "sector": self.sector,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CircularLedgerEntry":
        return cls(
            material_type=str(data["material_type"]),
            intake_kg=D(data["intake_kg"]),
            sorted_kg=D(data["sorted_kg"]),
            feedstock_output_kg=D(data["feedstock_output_kg"]),
            sold_kg=D(data["sold_kg"]),
            reused_in_factory_kg=D(data["reused_in_factory_kg"]),
            virgin_demand_avoided_kg=D(data["virgin_demand_avoided_kg"]),
            recycler_revenue=D(data["recycler_revenue"]),
            virgin_baseline_cost=D(data["virgin_baseline_cost"]),
            recycled_purchase_cost=D(data["recycled_purchase_cost"]),
            economic_savings=D(data["economic_savings"]),
            sector=str(data["sector"]),
        )


AdapterHook = Callable[[Dict[str, object]], None]


class CircularEconomyEngine:
    """Executes end-to-end material recovery, resale, factory reuse, and adapter notifications."""

    def __init__(
        self,
        virgin_prices: Dict[str, Decimal] | None = None,
        recycled_prices: Dict[str, Decimal] | None = None,
    ) -> None:
        self.virgin_prices: Dict[str, Decimal] = dict(
            virgin_prices if virgin_prices is not None else DEFAULT_VIRGIN_PRICES
        )
        self.recycled_prices: Dict[str, Decimal] = dict(
            recycled_prices if recycled_prices is not None else DEFAULT_RECYCLED_PRICES
        )
        self.contracts: Dict[str, FeedstockSupplyContract] = {}
        self.ledger: List[CircularLedgerEntry] = []
        self._hooks: Dict[str, List[AdapterHook]] = {
            "supply_chain": [],
            "construction": [],
            "food_agriculture": [],
            "urban_cleanliness": [],
        }

    def register_hook(self, domain: str, callback: AdapterHook) -> None:
        if domain not in self._hooks:
            raise KeyError(f"Unknown adapter domain: {domain}")
        self._hooks[domain].append(callback)

    def emit_hook(self, domain: str, payload: Dict[str, object]) -> None:
        for callback in self._hooks.get(domain, []):
            callback(payload)

    def add_supply_contract(self, contract: FeedstockSupplyContract) -> None:
        self.contracts[contract.contract_id] = contract

    def run_cycle(
        self,
        network: RecyclingNetwork,
        material_type: str,
        intake_kg: Decimal,
        sorting_recovery_rate: Decimal,
        contract_id: Optional[str] = None,
        sector: str = "supply_chain",
    ) -> CircularLedgerEntry:
        """Run one complete circular loop:
        intake -> sorting -> plant processing -> warehouse -> sale -> factory reuse -> savings.
        """
        sorted_kg = kg(D(intake_kg) * D(sorting_recovery_rate))
        batch = network.process_into_warehouse(material_type, sorted_kg)
        feedstock_kg = batch["output_kg"]

        unit_sale_price = self.recycled_prices.get(material_type, Decimal("0.50"))
        target_sell_kg = feedstock_kg

        if contract_id and contract_id in self.contracts:
            contract = self.contracts[contract_id]
            if contract.active and contract.material_type == material_type:
                unit_sale_price = contract.unit_price
                sector = contract.sector
                target_sell_kg = kg(min(feedstock_kg, contract.remaining_kg()))
                contract.delivered_kg = kg(contract.delivered_kg + target_sell_kg)

        sold_kg = network.warehouse.withdraw(material_type, target_sell_kg)
        reused_kg = sold_kg
        virgin_avoided_kg = reused_kg

        virgin_price = self.virgin_prices.get(material_type, Decimal("1.00"))
        recycler_revenue = money(sold_kg * unit_sale_price)
        virgin_baseline_cost = money(virgin_avoided_kg * virgin_price)
        recycled_purchase_cost = recycler_revenue
        economic_savings = money(virgin_baseline_cost - recycled_purchase_cost)

        entry = CircularLedgerEntry(
            material_type=material_type,
            intake_kg=kg(intake_kg),
            sorted_kg=sorted_kg,
            feedstock_output_kg=feedstock_kg,
            sold_kg=sold_kg,
            reused_in_factory_kg=reused_kg,
            virgin_demand_avoided_kg=virgin_avoided_kg,
            recycler_revenue=recycler_revenue,
            virgin_baseline_cost=virgin_baseline_cost,
            recycled_purchase_cost=recycled_purchase_cost,
            economic_savings=economic_savings,
            sector=sector,
        )
        self.ledger.append(entry)

        payload: Dict[str, object] = {
            "material_type": material_type,
            "reused_in_factory_kg": str(reused_kg),
            "virgin_demand_avoided_kg": str(virgin_avoided_kg),
            "economic_savings": str(economic_savings),
            "recycler_revenue": str(recycler_revenue),
            "sector": sector,
        }
        self.emit_hook(sector, payload)
        if sector != "supply_chain":
            self.emit_hook("supply_chain", payload)

        return entry

    def totals(self) -> Dict[str, Decimal]:
        return {
            "total_intake_kg": kg(sum((e.intake_kg for e in self.ledger), Decimal("0.000"))),
            "total_reused_kg": kg(sum((e.reused_in_factory_kg for e in self.ledger), Decimal("0.000"))),
            "total_virgin_avoided_kg": kg(
                sum((e.virgin_demand_avoided_kg for e in self.ledger), Decimal("0.000"))
            ),
            "total_recycler_revenue": money(
                sum((e.recycler_revenue for e in self.ledger), Decimal("0.00"))
            ),
            "total_virgin_baseline_cost": money(
                sum((e.virgin_baseline_cost for e in self.ledger), Decimal("0.00"))
            ),
            "total_economic_savings": money(
                sum((e.economic_savings for e in self.ledger), Decimal("0.00"))
            ),
        }

    def export_adapter_snapshot(self, cleanliness_index: Decimal = Decimal("0.00")) -> Dict[str, object]:
        t = self.totals()
        snapshot = {
            "supply_chain_virgin_reduction_kg": str(t["total_virgin_avoided_kg"]),
            "construction_recycled_aggregate_kg": str(
                kg(
                    sum(
                        (e.reused_in_factory_kg for e in self.ledger if e.sector == "construction"),
                        Decimal("0.000"),
                    )
                )
            ),
            "food_agriculture_compost_kg": str(
                kg(
                    sum(
                        (e.reused_in_factory_kg for e in self.ledger if e.sector == "food_agriculture"),
                        Decimal("0.000"),
                    )
                )
            ),
            "urban_cleanliness_index": str(cleanliness_index),
            "total_economic_savings": str(t["total_economic_savings"]),
        }
        self.emit_hook("urban_cleanliness", snapshot)
        return snapshot

    def to_dict(self) -> Dict[str, object]:
        return serialize_with_schema(
            {
                "virgin_prices": {k: str(v) for k, v in self.virgin_prices.items()},
                "recycled_prices": {k: str(v) for k, v in self.recycled_prices.items()},
                "contracts": [c.to_dict() for c in self.contracts.values()],
                "ledger": [e.to_dict() for e in self.ledger],
            },
            SCHEMA_VERSION,
        )

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CircularEconomyEngine":
        validate_schema(data, SCHEMA_VERSION)
        engine = cls(
            virgin_prices={k: D(v) for k, v in data.get("virgin_prices", {}).items()},  # type: ignore[attr-defined]
            recycled_prices={k: D(v) for k, v in data.get("recycled_prices", {}).items()},  # type: ignore[attr-defined]
        )
        for c in data.get("contracts", []):  # type: ignore[attr-defined]
            engine.add_supply_contract(FeedstockSupplyContract.from_dict(c))
        for e in data.get("ledger", []):  # type: ignore[attr-defined]
            engine.ledger.append(CircularLedgerEntry.from_dict(e))
        return engine
