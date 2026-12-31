"""Unified simulation state with schema_version = 1 and delta JSON persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping

from .competition import CompetitionEngine
from .core import SCHEMA_VERSION, CharacterAccessibilityProfile, apply_delta, compute_delta
from .corporations import MNCRegistry
from .fdi import FDIManager
from .intercompany import InterCompanyManager
from .intl_finance import IntlFinanceMarket
from .intl_hiring import IntlHiringManager
from .stock_market import FictionalStockExchange


@dataclass
class GlobalFinanceWorld:
    """Top-level container tying together Sections A through H."""

    schema_version: int = SCHEMA_VERSION
    mnc_registry: MNCRegistry = field(default_factory=MNCRegistry)
    fdi: FDIManager = field(default_factory=FDIManager)
    hiring: IntlHiringManager = field(default_factory=IntlHiringManager)
    fx_market: IntlFinanceMarket = field(default_factory=IntlFinanceMarket)
    stock_exchange: FictionalStockExchange = field(default_factory=FictionalStockExchange)
    intercompany: InterCompanyManager = field(default_factory=InterCompanyManager)
    competition: CompetitionEngine = field(default_factory=CompetitionEngine)
    characters: Dict[str, CharacterAccessibilityProfile] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "mnc_registry": self.mnc_registry.to_dict(),
            "fdi": self.fdi.to_dict(),
            "hiring": self.hiring.to_dict(),
            "fx_market": self.fx_market.to_dict(),
            "stock_exchange": self.stock_exchange.to_dict(),
            "intercompany": self.intercompany.to_dict(),
            "competition": self.competition.to_dict(),
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GlobalFinanceWorld":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        world = cls(
            schema_version=version,
            mnc_registry=MNCRegistry.from_dict(data.get("mnc_registry", {})),
            fdi=FDIManager.from_dict(data.get("fdi", {})),
            hiring=IntlHiringManager.from_dict(data.get("hiring", {})),
            fx_market=IntlFinanceMarket.from_dict(data.get("fx_market", {})),
            stock_exchange=FictionalStockExchange.from_dict(data.get("stock_exchange", {})),
            intercompany=InterCompanyManager.from_dict(data.get("intercompany", {})),
            competition=CompetitionEngine.from_dict(data.get("competition", {})),
        )
        for cid, cdata in data.get("characters", {}).items():
            world.characters[cid] = CharacterAccessibilityProfile.from_dict(cdata)
        return world

    def delta_from(self, previous_snapshot: Mapping[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON patch between a previous full snapshot and current state."""
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def load_with_delta(
        cls,
        base_snapshot: Mapping[str, Any],
        delta: Mapping[str, Any],
    ) -> "GlobalFinanceWorld":
        """Reconstruct a GlobalFinanceWorld by applying a delta patch onto base_snapshot."""
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)
