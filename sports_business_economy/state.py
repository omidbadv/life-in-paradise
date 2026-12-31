"""Unified SportsBusinessWorld state with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from .adapters import AdapterHub
from .athlete_finance import AthleteFinanceEngine
from .businesses import BusinessRegistry
from .club_finance import ClubFinanceEngine
from .investments import InvestmentEngine
from .ledger import AccountingLedger, SCHEMA_VERSION, apply_delta, compute_delta
from .manufacturing import ManufacturingEngine
from .marketplace import MarketplaceEngine
from .sponsorship import SponsorshipEngine
from .sports_tourism import SportsTourismEngine


class SportsBusinessWorld:
    """Single interconnected simulation container covering Sections A through H."""

    def __init__(self, adapters: AdapterHub | None = None) -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.adapters = adapters or AdapterHub()
        self.ledger = AccountingLedger()
        self.businesses = BusinessRegistry(self.ledger)
        self.manufacturing = ManufacturingEngine(self.ledger, self.adapters.individual_outdoor)
        self.marketplace = MarketplaceEngine(self.ledger, self.manufacturing)
        self.sponsorships = SponsorshipEngine(self.ledger)
        self.clubs = ClubFinanceEngine(
            self.ledger, self.adapters.infrastructure, self.adapters.leagues_pro
        )
        self.athletes = AthleteFinanceEngine(
            self.ledger, self.adapters.athlete_dev, self.adapters.leagues_pro
        )
        self.tourism = SportsTourismEngine(self.ledger, self.adapters.individual_outdoor)
        self.investments = InvestmentEngine(
            self.ledger, self.adapters.infrastructure, self.adapters.athlete_dev
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "ledger": self.ledger.to_dict(),
            "businesses": self.businesses.to_dict(),
            "manufacturing": self.manufacturing.to_dict(),
            "marketplace": self.marketplace.to_dict(),
            "sponsorships": self.sponsorships.to_dict(),
            "clubs": self.clubs.to_dict(),
            "athletes": self.athletes.to_dict(),
            "tourism": self.tourism.to_dict(),
            "investments": self.investments.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], adapters: AdapterHub | None = None) -> SportsBusinessWorld:
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported SportsBusinessWorld schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        world = cls(adapters=adapters)
        world.ledger = AccountingLedger.from_dict(data["ledger"])
        # Re-bind all engines to the deserialized ledger instance
        world.businesses.ledger = world.ledger
        world.manufacturing.ledger = world.ledger
        world.marketplace.ledger = world.ledger
        world.sponsorships.ledger = world.ledger
        world.clubs.ledger = world.ledger
        world.athletes.ledger = world.ledger
        world.tourism.ledger = world.ledger
        world.investments.ledger = world.ledger

        world.businesses.load_dict(data.get("businesses", {}))
        world.manufacturing.load_dict(data.get("manufacturing", {}))
        world.marketplace.load_dict(data.get("marketplace", {}))
        world.sponsorships.load_dict(data.get("sponsorships", {}))
        world.clubs.load_dict(data.get("clubs", {}))
        world.athletes.load_dict(data.get("athletes", {}))
        world.tourism.load_dict(data.get("tourism", {}))
        world.investments.load_dict(data.get("investments", {}))
        return world

    def save_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: str | Path, adapters: AdapterHub | None = None) -> SportsBusinessWorld:
        target = Path(path)
        data = json.loads(target.read_text(encoding="utf-8"))
        return cls.from_dict(data, adapters=adapters)

    def save_delta_json(self, baseline_dict: Mapping[str, Any], path: str | Path) -> dict[str, Any]:
        delta = compute_delta(baseline_dict, self.to_dict())
        Path(path).write_text(json.dumps(delta, indent=2, ensure_ascii=False), encoding="utf-8")
        return delta

    @classmethod
    def load_with_delta_json(
        cls,
        baseline_dict: Mapping[str, Any],
        delta_path: str | Path,
        adapters: AdapterHub | None = None,
    ) -> SportsBusinessWorld:
        delta = json.loads(Path(delta_path).read_text(encoding="utf-8"))
        merged = apply_delta(baseline_dict, delta)
        return cls.from_dict(merged, adapters=adapters)
