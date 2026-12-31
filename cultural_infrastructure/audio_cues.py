"""Ambient audio cue metadata ready for integration with `audio_sfx_engine`.

This module intentionally stores structured cue metadata only (no forced TTS).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from .i18n import LocalizedText
from .serialization import SCHEMA_VERSION


@dataclass(frozen=True)
class AmbientAudioCue:
    """Declarative ambient soundscape cue for a venue or district zone."""

    cue_id: str
    engine_channel: str = "audio_sfx_engine.ambient"
    sound_bank: str = "cultural_venues"
    description: LocalizedText = field(
        default_factory=lambda: LocalizedText(en="Soft ambient hall tone", fa="طنین آرام محیط سالن")
    )
    volume_db: float = -18.0
    spatial_layers: Tuple[str, ...] = ("room_tone",)
    reverb_profile: str = "medium_hall"
    loop: bool = True

    def format_readout(self, lang: str = "en") -> str:
        layers = ", ".join(self.spatial_layers)
        desc = self.description.get(lang)
        if lang == "fa":
            return f"نشانه‌صوتی {self.cue_id}: {desc} | لایه‌ها: {layers} | طنین: {self.reverb_profile}"
        return f"Cue {self.cue_id}: {desc} | layers: {layers} | reverb: {self.reverb_profile}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "cue_id": self.cue_id,
            "engine_channel": self.engine_channel,
            "sound_bank": self.sound_bank,
            "description": self.description.to_dict(),
            "volume_db": self.volume_db,
            "spatial_layers": list(self.spatial_layers),
            "reverb_profile": self.reverb_profile,
            "loop": self.loop,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AmbientAudioCue":
        return cls(
            cue_id=data["cue_id"],
            engine_channel=data.get("engine_channel", "audio_sfx_engine.ambient"),
            sound_bank=data.get("sound_bank", "cultural_venues"),
            description=LocalizedText.from_dict(data.get("description", "")),
            volume_db=float(data.get("volume_db", -18.0)),
            spatial_layers=tuple(data.get("spatial_layers", ["room_tone"])),
            reverb_profile=data.get("reverb_profile", "medium_hall"),
            loop=bool(data.get("loop", True)),
        )
