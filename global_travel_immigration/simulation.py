"""Unified simulation facade with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

import json
from typing import Any, Dict, Mapping, Optional

from .adapters import DiplomacyAdapter, WorldCountriesAdapter
from .careers import InternationalCareerSystem
from .expat_life import ExpatLifeSystem
from .immigration import ImmigrationSystem
from .intl_education import IntlEducationSystem
from .models import CitizenProfile, SCHEMA_VERSION, apply_delta, compute_delta
from .npc_migration import NPCMigrationSystem
from .permits import PermitSystem
from .travel import TravelSystem


class GlobalTravelImmigrationSystem:
    """Interconnected coordinator for Sections A through G."""

    def __init__(
        self,
        world: Optional[WorldCountriesAdapter] = None,
        diplomacy: Optional[DiplomacyAdapter] = None,
    ) -> None:
        self.schema_version = SCHEMA_VERSION
        self.world = world or WorldCountriesAdapter()
        self.diplomacy = diplomacy or DiplomacyAdapter()
        self.citizens: Dict[str, CitizenProfile] = {}
        self.travel = TravelSystem(self.world, self.diplomacy)
        self.permits = PermitSystem(self.world, self.diplomacy)
        self.immigration = ImmigrationSystem(self.world)
        self.npc_migration = NPCMigrationSystem(self.world, self.diplomacy)
        self.expat_life = ExpatLifeSystem(self.world)
        self.intl_education = IntlEducationSystem(self.world, self.diplomacy)
        self.careers = InternationalCareerSystem(self.world)
        self.current_day: int = 1

    def register_citizen(self, citizen: CitizenProfile) -> None:
        self.citizens[citizen.citizen_id] = citizen

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "current_day": self.current_day,
            "world": self.world.to_dict(),
            "diplomacy": self.diplomacy.to_dict(),
            "citizens": {k: v.to_dict() for k, v in self.citizens.items()},
            "travel": self.travel.to_dict(),
            "permits": self.permits.to_dict(),
            "immigration": self.immigration.to_dict(),
            "npc_migration": self.npc_migration.to_dict(),
            "expat_life": self.expat_life.to_dict(),
            "intl_education": self.intl_education.to_dict(),
            "careers": self.careers.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "GlobalTravelImmigrationSystem":
        version = int(data.get("schema_version", 1))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        world = WorldCountriesAdapter.from_dict(data.get("world", {}))
        diplomacy = DiplomacyAdapter.from_dict(data.get("diplomacy", {}))
        sys = cls(world=world, diplomacy=diplomacy)
        sys.current_day = int(data.get("current_day", 1))
        sys.citizens = {
            k: CitizenProfile.from_dict(v) for k, v in data.get("citizens", {}).items()
        }
        sys.travel = TravelSystem.from_dict(data.get("travel", {}), world, diplomacy)
        sys.permits = PermitSystem.from_dict(data.get("permits", {}), world, diplomacy)
        sys.immigration = ImmigrationSystem.from_dict(data.get("immigration", {}), world)
        sys.npc_migration = NPCMigrationSystem.from_dict(data.get("npc_migration", {}), world, diplomacy)
        sys.expat_life = ExpatLifeSystem.from_dict(data.get("expat_life", {}), world)
        sys.intl_education = IntlEducationSystem.from_dict(data.get("intl_education", {}), world, diplomacy)
        sys.careers = InternationalCareerSystem.from_dict(data.get("careers", {}), world)
        return sys

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, payload: str) -> "GlobalTravelImmigrationSystem":
        return cls.from_dict(json.loads(payload))

    def compute_delta_from(self, baseline_state: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "delta": compute_delta(baseline_state, self.to_dict()),
        }

    @classmethod
    def from_delta(
        cls,
        baseline_state: Mapping[str, Any],
        delta_envelope: Mapping[str, Any],
    ) -> "GlobalTravelImmigrationSystem":
        version = int(delta_envelope.get("schema_version", 1))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported delta schema_version: {version}")
        merged = apply_delta(baseline_state, delta_envelope.get("delta", {}))
        return cls.from_dict(merged)
