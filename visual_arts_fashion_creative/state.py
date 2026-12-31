"""Unified state container with `schema_version = 1` and delta JSON save/load."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .adapters import CreativeAdapters
from .art_market import ArtMarketSystem
from .creative_design import CreativeDesignSystem
from .culinary_arts import CulinaryArtsSystem
from .fashion import FashionSystem
from .handicrafts import HandicraftsSystem
from .models import (
    SCHEMA_VERSION,
    CharacterProfile,
    apply_delta,
    compute_delta,
    dumps_json,
    loads_json,
)
from .museums_galleries import MuseumsAndGalleriesSystem
from .visual_arts import VisualArtsSystem


@dataclass
class CreativeCivilizationState:
    """Root state object tying together Sections A–G with delta JSON persistence."""

    schema_version: int = SCHEMA_VERSION
    language: str = "en"
    player: CharacterProfile = field(
        default_factory=lambda: CharacterProfile(character_id="player_01", name="Ramin", is_blind=False)
    )
    adapters: CreativeAdapters = field(default_factory=CreativeAdapters)
    visual_arts: VisualArtsSystem = field(default_factory=VisualArtsSystem)
    museums_galleries: MuseumsAndGalleriesSystem = field(default_factory=MuseumsAndGalleriesSystem)
    art_market: ArtMarketSystem = field(default_factory=ArtMarketSystem)
    fashion: FashionSystem = field(default_factory=FashionSystem)
    handicrafts: HandicraftsSystem = field(default_factory=HandicraftsSystem)
    creative_design: CreativeDesignSystem = field(default_factory=CreativeDesignSystem)
    culinary_arts: CulinaryArtsSystem = field(default_factory=CulinaryArtsSystem)

    def __post_init__(self) -> None:
        if self.museums_galleries.cultural_adapter is None:
            self.museums_galleries.cultural_adapter = self.adapters.cultural_infrastructure
        if self.handicrafts.trade_adapter is None:
            self.handicrafts.trade_adapter = self.adapters.global_trade_customs
        if self.creative_design.arch_adapter is None:
            self.creative_design.arch_adapter = self.adapters.architecture_interior_home

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "language": self.language,
            "player": self.player.to_dict(),
            "visual_arts": self.visual_arts.to_dict(),
            "museums_galleries": self.museums_galleries.to_dict(),
            "art_market": self.art_market.to_dict(),
            "fashion": self.fashion.to_dict(),
            "handicrafts": self.handicrafts.to_dict(),
            "creative_design": self.creative_design.to_dict(),
            "culinary_arts": self.culinary_arts.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], adapters: Optional[CreativeAdapters] = None) -> "CreativeCivilizationState":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version {version}; expected {SCHEMA_VERSION}")
        bound_adapters = adapters or CreativeAdapters()
        mg = MuseumsAndGalleriesSystem.from_dict(data.get("museums_galleries", {}))
        mg.cultural_adapter = bound_adapters.cultural_infrastructure
        hc = HandicraftsSystem.from_dict(data.get("handicrafts", {}))
        hc.trade_adapter = bound_adapters.global_trade_customs
        cd = CreativeDesignSystem.from_dict(data.get("creative_design", {}))
        cd.arch_adapter = bound_adapters.architecture_interior_home
        return cls(
            schema_version=SCHEMA_VERSION,
            language=data.get("language", "en"),
            player=CharacterProfile.from_dict(data["player"]),
            adapters=bound_adapters,
            visual_arts=VisualArtsSystem.from_dict(data.get("visual_arts", {})),
            museums_galleries=mg,
            art_market=ArtMarketSystem.from_dict(data.get("art_market", {})),
            fashion=FashionSystem.from_dict(data.get("fashion", {})),
            handicrafts=hc,
            creative_design=cd,
            culinary_arts=CulinaryArtsSystem.from_dict(data.get("culinary_arts", {})),
        )

    def to_json(self) -> str:
        return dumps_json(self.to_dict())

    @classmethod
    def from_json(cls, raw: str, adapters: Optional[CreativeAdapters] = None) -> "CreativeCivilizationState":
        return cls.from_dict(loads_json(raw), adapters=adapters)

    def diff_from(self, baseline: Dict[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON dict from a baseline snapshot to current state."""
        return compute_delta(baseline, self.to_dict())

    @classmethod
    def from_delta(
        cls,
        baseline: Dict[str, Any],
        delta: Dict[str, Any],
        adapters: Optional[CreativeAdapters] = None,
    ) -> "CreativeCivilizationState":
        """Reconstruct state by applying a delta patch to a baseline snapshot."""
        merged = apply_delta(baseline, delta)
        return cls.from_dict(merged, adapters=adapters)
