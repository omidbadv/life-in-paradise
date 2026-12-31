"""Unified simulation state container with schema_version = 1 and delta JSON persistence."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict

from .audio_adapter import AudioEngineAdapter
from .daily_music import DailyMusicWorld
from .education import MusicSchool
from .instruments_bands import InstrumentBandRegistry
from .live_performance import LivePerformanceSystem
from .models import MusicCharacter, SCHEMA_VERSION, apply_delta, compute_delta
from .studio_production import StudioProductionSystem


@dataclass
class MusicIndustryState:
    """Top-level interconnected state for Package 02: music_industry."""

    schema_version: int = SCHEMA_VERSION
    characters: Dict[str, MusicCharacter] = field(default_factory=dict)
    school: MusicSchool = field(default_factory=MusicSchool)
    instruments_bands: InstrumentBandRegistry = field(default_factory=InstrumentBandRegistry)
    studio: StudioProductionSystem = field(default_factory=StudioProductionSystem)
    live: LivePerformanceSystem = field(default_factory=LivePerformanceSystem)
    daily: DailyMusicWorld = field(default_factory=DailyMusicWorld)
    audio: AudioEngineAdapter = field(default_factory=AudioEngineAdapter)

    def add_character(self, character: MusicCharacter) -> MusicCharacter:
        self.characters[character.character_id] = character
        return character

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "school": self.school.to_dict(),
            "instruments_bands": self.instruments_bands.to_dict(),
            "studio": self.studio.to_dict(),
            "live": self.live.to_dict(),
            "daily": self.daily.to_dict(),
            "audio": self.audio.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MusicIndustryState":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        return cls(
            schema_version=version,
            characters={
                k: MusicCharacter.from_dict(v)
                for k, v in data.get("characters", {}).items()
            },
            school=MusicSchool.from_dict(data.get("school", {})),
            instruments_bands=InstrumentBandRegistry.from_dict(
                data.get("instruments_bands", {})
            ),
            studio=StudioProductionSystem.from_dict(data.get("studio", {})),
            live=LivePerformanceSystem.from_dict(data.get("live", {})),
            daily=DailyMusicWorld.from_dict(data.get("daily", {})),
            audio=AudioEngineAdapter.from_dict(data.get("audio", {})),
        )

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: str) -> "MusicIndustryState":
        return cls.from_dict(json.loads(raw))

    def diff_from(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Compute delta JSON dict from a previous snapshot to current state."""
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def restore_with_delta(
        cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]
    ) -> "MusicIndustryState":
        """Apply delta diff on top of base_snapshot and deserialize state."""
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)
