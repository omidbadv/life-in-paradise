"""Unified CityExpansionState with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Dict, Union

from .impacts import ImpactAnalyzer
from .master_plan import MasterPlan
from .municipality import Municipality
from .npc_developers import NPCDeveloperEngine
from .public_spaces import PublicSpaceManager
from .renewal import UrbanRenewalManager
from .timeline import DevelopmentTimeline
from .types import (
    CharacterProfile,
    ResourcePool,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
)


@dataclass
class CityExpansionState:
    """Top-level persistent state for Package 05 (`city_expansion_municipal`)."""

    master_plan: MasterPlan
    municipality: Municipality
    renewal: UrbanRenewalManager
    public_spaces: PublicSpaceManager
    impacts: ImpactAnalyzer
    npc_developers: NPCDeveloperEngine
    timeline: DevelopmentTimeline
    resources: ResourcePool
    player: CharacterProfile
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "player": self.player.to_dict(),
            "resources": self.resources.to_dict(),
            "master_plan": self.master_plan.to_dict(),
            "municipality": self.municipality.to_dict(),
            "renewal": self.renewal.to_dict(),
            "public_spaces": self.public_spaces.to_dict(),
            "impacts": self.impacts.to_dict(),
            "npc_developers": self.npc_developers.to_dict(),
            "timeline": self.timeline.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CityExpansionState":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        return cls(
            schema_version=version,
            player=CharacterProfile.from_dict(data["player"]),
            resources=ResourcePool.from_dict(data["resources"]),
            master_plan=MasterPlan.from_dict(data["master_plan"]),
            municipality=Municipality.from_dict(data["municipality"]),
            renewal=UrbanRenewalManager.from_dict(data["renewal"]),
            public_spaces=PublicSpaceManager.from_dict(data["public_spaces"]),
            impacts=ImpactAnalyzer.from_dict(data["impacts"]),
            npc_developers=NPCDeveloperEngine.from_dict(data["npc_developers"]),
            timeline=DevelopmentTimeline.from_dict(data["timeline"]),
        )

    def diff_from(self, baseline: Dict[str, Any]) -> Dict[str, Any]:
        """Return a minimal delta dict from `baseline` snapshot to current state."""
        return compute_delta(baseline, self.to_dict())

    @classmethod
    def from_delta(cls, baseline: Dict[str, Any], delta: Dict[str, Any]) -> "CityExpansionState":
        """Reconstruct a full CityExpansionState by applying a delta to `baseline`."""
        merged = apply_delta(baseline, delta)
        return cls.from_dict(merged)

    def save_json(self, path: Union[str, Path]) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    @classmethod
    def load_json(cls, path: Union[str, Path]) -> "CityExpansionState":
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)
