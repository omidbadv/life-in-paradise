"""Unified `NationalSectorsManager` engine (`engine.py`).

Activates all 6 pillars (Defense, Aerospace, AI Hubs, Knowledge Companies,
Charities, NGOs) across ALL 500 independent provinces + 500 separate states
(1,000 administrative regions total) with:
- `schema_version = 1`
- Deterministic seed support
- Compact delta JSON save/load
- Fast O(1) regional queries
- Bilingual (`fa` / `en`) `aria-live` announcements
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Union

from .accessibility import AccessibilityHub, Announcement
from .aerospace import AerospaceSubsystem
from .ai_hubs import AIHubsSubsystem
from .charities_ngos import CharitiesNGOsSubsystem
from .defense import DefenseSubsystem
from .knowledge_companies import KnowledgeCompaniesSubsystem
from .registry import (
    NationRegistry,
    build_nation_registry,
    wrap_external_registry,
)

SCHEMA_VERSION = 1


class NationalSectorsManager:
    """Unified coordinator for nationwide strategic, tech, and civic sectors."""

    def __init__(
        self,
        *,
        seed: int = 42,
        registry: Optional[object] = None,
        max_announcements: int = 250,
    ) -> None:
        self.schema_version: int = SCHEMA_VERSION
        self.seed: int = seed
        self.tick_count: int = 0
        self.registry: NationRegistry = (
            wrap_external_registry(registry)
            if registry is not None
            else build_nation_registry(seed=seed)
        )
        self.a11y = AccessibilityHub(max_items=max_announcements)
        self.defense = DefenseSubsystem(self.registry, self.a11y, seed=seed)
        self.aerospace = AerospaceSubsystem(self.registry, self.a11y, seed=seed)
        self.ai_hubs = AIHubsSubsystem(self.registry, self.a11y, seed=seed)
        self.knowledge_companies = KnowledgeCompaniesSubsystem(
            self.registry, self.a11y, seed=seed
        )
        self.charities_ngos = CharitiesNGOsSubsystem(
            self.registry, self.a11y, seed=seed
        )

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        """O(1) full overview of all 6 pillars for any province or state."""
        spec = self.registry.require(region_id)
        return {
            "schema_version": self.schema_version,
            "tick": self.tick_count,
            "region": {
                "region_id": spec.region_id,
                "kind": spec.kind,
                "name_fa": spec.name_fa,
                "name_en": spec.name_en,
                "is_coastal": spec.is_coastal,
                "climate_zone": spec.climate_zone,
                "population": spec.population,
                "gdp_index": spec.gdp_index,
            },
            "defense": self.defense.get_region_overview(region_id),
            "aerospace": self.aerospace.get_region_overview(region_id),
            "ai_hubs": self.ai_hubs.get_region_overview(region_id),
            "knowledge_companies": self.knowledge_companies.get_region_overview(region_id),
            "charities_ngos": self.charities_ngos.get_region_overview(region_id),
        }

    def get_national_summary(self) -> Dict[str, object]:
        """Aggregated nationwide rollups across all 1,000 administrative regions."""
        return {
            "schema_version": self.schema_version,
            "seed": self.seed,
            "tick": self.tick_count,
            "regions": {
                "total": len(self.registry),
                "provinces": len(self.registry.provinces),
                "states": len(self.registry.states),
                "coastal": len(self.registry.coastal_regions),
            },
            "defense": self.defense.get_summary(),
            "aerospace": self.aerospace.get_summary(),
            "ai_hubs": self.ai_hubs.get_summary(),
            "knowledge_companies": self.knowledge_companies.get_summary(),
            "charities_ngos": self.charities_ngos.get_summary(),
        }

    def tick(
        self,
        *,
        weather_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        power_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        economy_signals: Optional[Dict[str, object]] = None,
        steps: int = 1,
    ) -> Dict[str, object]:
        """Advance simulation by `steps` ticks with cross-system interactions."""
        total_relief = 0
        total_launched = 0
        total_delayed = 0
        total_campaigns = 0
        throttled_hubs = 0

        for _ in range(max(1, steps)):
            self.tick_count += 1
            total_relief += self.defense.tick(
                weather_by_region=weather_by_region,
                power_by_region=power_by_region,
                tick=self.tick_count,
            )
            aero_res = self.aerospace.tick(
                weather_by_region=weather_by_region,
                tick=self.tick_count,
            )
            total_launched += aero_res["launched"]
            total_delayed += aero_res["delayed"]
            ai_res = self.ai_hubs.tick(
                power_by_region=power_by_region,
                tick=self.tick_count,
            )
            throttled_hubs = ai_res["throttled_hubs"]
            self.knowledge_companies.tick(economy_signals=economy_signals)
            total_campaigns += self.charities_ngos.tick(
                weather_by_region=weather_by_region,
                power_by_region=power_by_region,
                tick=self.tick_count,
            )

        return {
            "tick": self.tick_count,
            "new_relief_deployments": total_relief,
            "launches_completed": total_launched,
            "launches_delayed_weather": total_delayed,
            "throttled_ai_hubs": throttled_hubs,
            "new_crisis_campaigns": total_campaigns,
        }

    def get_announcements(
        self,
        *,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        aria_live: Optional[str] = None,
        category: Optional[str] = None,
        region_id: Optional[str] = None,
    ) -> List[Dict[str, object]]:
        items: List[Announcement] = self.a11y.list(
            lang=lang,
            limit=limit,
            aria_live=aria_live,
            category=category,
            region_id=region_id,
        )
        return [a.to_dict(lang=lang) for a in items]

    def export_delta(self) -> Dict[str, object]:
        """Export compact delta JSON dictionary (`schema_version = 1`)."""
        return {
            "schema_version": SCHEMA_VERSION,
            "seed": self.seed,
            "tick_count": self.tick_count,
            "defense": self.defense.export_delta(),
            "aerospace": self.aerospace.export_delta(),
            "ai_hubs": self.ai_hubs.export_delta(),
            "knowledge_companies": self.knowledge_companies.export_delta(),
            "charities_ngos": self.charities_ngos.export_delta(),
        }

    def save_delta_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:
            json.dump(self.export_delta(), fh, ensure_ascii=False, separators=(",", ":"))
        return target

    def apply_delta(self, data: Dict[str, object]) -> None:
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        self.tick_count = int(data.get("tick_count", 0))
        if "defense" in data:
            self.defense.apply_delta(dict(data["defense"]))
        if "aerospace" in data:
            self.aerospace.apply_delta(dict(data["aerospace"]))
        if "ai_hubs" in data:
            self.ai_hubs.apply_delta(dict(data["ai_hubs"]))
        if "knowledge_companies" in data:
            self.knowledge_companies.apply_delta(dict(data["knowledge_companies"]))
        if "charities_ngos" in data:
            self.charities_ngos.apply_delta(dict(data["charities_ngos"]))

    @classmethod
    def from_delta(cls, data: Dict[str, object]) -> "NationalSectorsManager":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        seed = int(data.get("seed", 42))
        mgr = cls(seed=seed)
        mgr.apply_delta(data)
        return mgr

    @classmethod
    def load_delta_json(cls, path: Union[str, Path]) -> "NationalSectorsManager":
        with Path(path).open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return cls.from_delta(data)
