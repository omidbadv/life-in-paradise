"""Unified world container with schema_version = 1 and delta JSON save/load."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from .adapters import SportsAdapters
from .clubs import ClubRegistry
from .management import FacilityManager
from .models import (
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    wrap_delta_envelope,
)
from .organizations import OrganizationRegistry
from .venues import VenueRegistry


class SportsInfrastructureWorld:
    """Top-level container tying Sections A–F together with delta JSON persistence."""

    schema_version: int = SCHEMA_VERSION

    def __init__(
        self,
        adapters: Optional[SportsAdapters] = None,
        organizations: Optional[OrganizationRegistry] = None,
        venues: Optional[VenueRegistry] = None,
        clubs: Optional[ClubRegistry] = None,
        facility_manager: Optional[FacilityManager] = None,
    ) -> None:
        self.adapters = adapters or SportsAdapters.default()
        self.organizations = organizations or OrganizationRegistry(adapters=self.adapters)
        self.venues = venues or VenueRegistry(adapters=self.adapters)
        self.clubs = clubs or ClubRegistry(adapters=self.adapters)
        self.facility_manager = facility_manager or FacilityManager(
            venue_registry=self.venues,
            adapters=self.adapters,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "organizations": self.organizations.to_dict(),
            "venues": self.venues.to_dict(),
            "clubs": self.clubs.to_dict(),
            "facility_manager": self.facility_manager.to_dict(),
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        adapters: Optional[SportsAdapters] = None,
    ) -> "SportsInfrastructureWorld":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        adp = adapters or SportsAdapters.default()
        orgs = OrganizationRegistry.from_dict(data.get("organizations", {}), adapters=adp)
        venues = VenueRegistry.from_dict(data.get("venues", {}), adapters=adp)
        clubs = ClubRegistry.from_dict(data.get("clubs", {}), adapters=adp)
        mgr = FacilityManager.from_dict(
            data.get("facility_manager", {}), venue_registry=venues, adapters=adp
        )
        return cls(
            adapters=adp,
            organizations=orgs,
            venues=venues,
            clubs=clubs,
            facility_manager=mgr,
        )

    def compute_delta_from(self, base_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Compute schema-versioned delta envelope between base_snapshot and current world."""
        raw_delta = compute_delta(base_snapshot, self.to_dict())
        return wrap_delta_envelope(raw_delta, base_version=base_snapshot.get("schema_version", SCHEMA_VERSION))

    @classmethod
    def from_delta(
        cls,
        base_snapshot: Dict[str, Any],
        delta_envelope: Dict[str, Any],
        adapters: Optional[SportsAdapters] = None,
    ) -> "SportsInfrastructureWorld":
        """Reconstruct a full world by applying a delta envelope onto base_snapshot."""
        merged = apply_delta(base_snapshot, delta_envelope["delta"])
        return cls.from_dict(merged, adapters=adapters)

    def save_json(self, path: str | Path) -> Path:
        p = Path(path)
        p.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def load_json(cls, path: str | Path, adapters: Optional[SportsAdapters] = None) -> "SportsInfrastructureWorld":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data, adapters=adapters)
