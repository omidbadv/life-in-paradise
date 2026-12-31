"""Unified persistent state container with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter, ConstructionAdapter, ZoningAdapter
from .brokerages import BrokerageManager
from .financing import FinancingManager
from .investments import InvestmentManager
from .models import SCHEMA_VERSION, apply_delta, compute_delta
from .npcs import NPCMarketEngine
from .pricing import DynamicPricingEngine
from .registry import PropertyRegistry
from .rentals import RentalMarket
from .sales import SalesMarket


class RealEstateMarketState:
    """Aggregates all real_estate_market subsystems with full & delta JSON serialization."""

    def __init__(self, schema_version: int = SCHEMA_VERSION) -> None:
        self.schema_version = schema_version
        self.zoning = ZoningAdapter()
        self.construction = ConstructionAdapter()
        self.ledger = BankingLedgerAdapter()
        self.registry = PropertyRegistry()
        self.pricing = DynamicPricingEngine()
        self.sales = SalesMarket(self.registry, self.ledger, self.construction, self.pricing)
        self.rentals = RentalMarket(self.registry, self.ledger)
        self.brokerages = BrokerageManager(self.ledger)
        self.investments = InvestmentManager(self.registry, self.ledger)
        self.financing = FinancingManager(self.registry, self.ledger)
        self.npcs = NPCMarketEngine(self.registry, self.ledger, self.sales, self.pricing)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "zoning": self.zoning.to_dict(),
            "construction": self.construction.to_dict(),
            "ledger": self.ledger.to_dict(),
            "registry": self.registry.to_dict(),
            "pricing": self.pricing.to_dict(),
            "sales": self.sales.to_dict(),
            "rentals": self.rentals.to_dict(),
            "brokerages": self.brokerages.to_dict(),
            "investments": self.investments.to_dict(),
            "financing": self.financing.to_dict(),
            "npcs": self.npcs.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RealEstateMarketState":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        state = cls(schema_version=version)
        state.zoning = ZoningAdapter.from_dict(data.get("zoning", {}))
        state.construction = ConstructionAdapter.from_dict(data.get("construction", {}))
        state.ledger = BankingLedgerAdapter.from_dict(data.get("ledger", {}))
        state.registry = PropertyRegistry.from_dict(data.get("registry", {}))
        state.pricing = DynamicPricingEngine.from_dict(data.get("pricing", {}))
        state.sales = SalesMarket(state.registry, state.ledger, state.construction, state.pricing)
        state.sales.load_dict(data.get("sales", {}))
        state.rentals = RentalMarket(state.registry, state.ledger)
        state.rentals.load_dict(data.get("rentals", {}))
        state.brokerages = BrokerageManager(state.ledger)
        state.brokerages.load_dict(data.get("brokerages", {}))
        state.investments = InvestmentManager(state.registry, state.ledger)
        state.investments.load_dict(data.get("investments", {}))
        state.financing = FinancingManager(state.registry, state.ledger)
        state.financing.load_dict(data.get("financing", {}))
        state.npcs = NPCMarketEngine(state.registry, state.ledger, state.sales, state.pricing)
        state.npcs.load_dict(data.get("npcs", {}))
        return state

    def compute_delta_from(self, baseline: Mapping[str, Any]) -> dict[str, Any]:
        return compute_delta(baseline, self.to_dict())

    @classmethod
    def from_delta(cls, baseline: Mapping[str, Any], delta: Mapping[str, Any]) -> "RealEstateMarketState":
        merged = apply_delta(baseline, delta)
        return cls.from_dict(merged)

    def save_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: str | Path) -> "RealEstateMarketState":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
