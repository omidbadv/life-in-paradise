"""Unified ScienceWorld container with schema_version=1 and delta JSON save/load."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from .companies import TechCompanyRegistry
from .core import (
    Character,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    validate_schema,
)
from .economy_bridge import EconomyJobsBridge
from .fields import ScientificFieldRegistry
from .infrastructure import NationalResearchOrganization
from .innovation import InnovationEcosystem
from .ip_patents import IPAndInnovationOffice
from .libraries_publishing import LibraryAndPublishingSystem
from .publications import PublicationSystem
from .research_lifecycle import ResearchManager
from .technologies import TechnologyRegistry


class ScienceWorld:
    """Top-level simulation state uniting Sections A–J."""

    def __init__(self, populate_defaults: bool = True) -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.characters: Dict[str, Character] = {}
        self.nro: NationalResearchOrganization = NationalResearchOrganization()
        self.fields: ScientificFieldRegistry = ScientificFieldRegistry(populate_defaults=populate_defaults)
        self.research: ResearchManager = ResearchManager()
        self.publications: PublicationSystem = PublicationSystem()
        self.libraries: LibraryAndPublishingSystem = LibraryAndPublishingSystem()
        self.innovation: InnovationEcosystem = InnovationEcosystem()
        self.companies: TechCompanyRegistry = TechCompanyRegistry()
        self.technologies: TechnologyRegistry = TechnologyRegistry(populate_defaults=populate_defaults)
        self.ip_office: IPAndInnovationOffice = IPAndInnovationOffice()
        self.economy: EconomyJobsBridge = EconomyJobsBridge()

    def add_character(self, character: Character) -> Character:
        self.characters[character.character_id] = character
        return character

    def sync_economy_bridge(self) -> Dict[str, Any]:
        self.economy.sync_valuations(
            publisher_revenue=self.libraries.total_publisher_revenue(),
            book_market_value=self.libraries.book_market_valuation(),
            tech_economic_value=self.technologies.total_economic_value(),
        )
        return self.economy.summary()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "is_fictional_simulation": True,
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "nro": self.nro.to_dict(),
            "fields": self.fields.to_dict(),
            "research": self.research.to_dict(),
            "publications": self.publications.to_dict(),
            "libraries": self.libraries.to_dict(),
            "innovation": self.innovation.to_dict(),
            "companies": self.companies.to_dict(),
            "technologies": self.technologies.to_dict(),
            "ip_office": self.ip_office.to_dict(),
            "economy": self.economy.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScienceWorld":
        ok, msg = validate_schema(data)
        if not ok:
            raise ValueError(msg)
        world = cls(populate_defaults=False)
        world.schema_version = int(data["schema_version"])
        world.characters = {
            k: Character.from_dict(v) for k, v in data.get("characters", {}).items()
        }
        world.nro = NationalResearchOrganization.from_dict(data["nro"])
        world.fields = ScientificFieldRegistry.from_dict(data.get("fields", {}))
        world.research = ResearchManager.from_dict(data.get("research", {}))
        world.publications = PublicationSystem.from_dict(data.get("publications", {}))
        world.libraries = LibraryAndPublishingSystem.from_dict(data.get("libraries", {}))
        world.innovation = InnovationEcosystem.from_dict(data.get("innovation", {}))
        world.companies = TechCompanyRegistry.from_dict(data.get("companies", {}))
        world.technologies = TechnologyRegistry.from_dict(data.get("technologies", {}))
        world.ip_office = IPAndInnovationOffice.from_dict(data.get("ip_office", {}))
        world.economy = EconomyJobsBridge.from_dict(data.get("economy", {}))
        return world

    def diff_from(self, baseline_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON dict between a prior snapshot and current world."""
        return {
            "schema_version": self.schema_version,
            "is_delta": True,
            "changes": compute_delta(baseline_snapshot, self.to_dict()),
        }

    @classmethod
    def from_delta(cls, baseline_snapshot: Dict[str, Any], delta_payload: Dict[str, Any]) -> "ScienceWorld":
        """Reconstruct a ScienceWorld by applying a delta payload onto a baseline snapshot."""
        ok, msg = validate_schema(delta_payload)
        if not ok:
            raise ValueError(msg)
        merged = apply_delta(baseline_snapshot, delta_payload.get("changes", {}))
        return cls.from_dict(merged)

    def save_json(self, path: str | Path) -> Path:
        p = Path(path)
        p.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def load_json(cls, path: str | Path) -> "ScienceWorld":
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    def save_delta(self, baseline_snapshot: Dict[str, Any], path: str | Path) -> Path:
        p = Path(path)
        p.write_text(json.dumps(self.diff_from(baseline_snapshot), indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def load_delta(cls, baseline_snapshot: Dict[str, Any], path: str | Path) -> "ScienceWorld":
        p = Path(path)
        delta_payload = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_delta(baseline_snapshot, delta_payload)
