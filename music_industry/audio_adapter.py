"""Section G: Audio Engine Adapter — licensed metadata, ambient cues, independent volumes & ducking."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .models import AccessibilityMessage, clamp_int

SUPPORTED_AUDIO_FORMATS = ("WAV", "MP3", "OGG", "FLAC")


@dataclass
class AudioTrackMetadata:
    """Metadata record for an original or licensed audio file (WAV/MP3/OGG/FLAC)."""

    track_id: str
    title: str
    artist: str
    audio_format: str
    duration_seconds: int
    license_status: str = "original_fictional"
    file_path_hint: str = ""
    sample_rate_hz: int = 44100

    def __post_init__(self) -> None:
        fmt = self.audio_format.upper()
        if fmt not in SUPPORTED_AUDIO_FORMATS:
            raise ValueError(
                f"Unsupported audio format '{self.audio_format}'. Expected one of {SUPPORTED_AUDIO_FORMATS}"
            )
        self.audio_format = fmt
        if self.license_status not in ("original_fictional", "licensed_cc", "licensed_commercial"):
            raise ValueError(
                f"Unauthorized or unknown license_status: '{self.license_status}'"
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_id": self.track_id,
            "title": self.title,
            "artist": self.artist,
            "audio_format": self.audio_format,
            "duration_seconds": self.duration_seconds,
            "license_status": self.license_status,
            "file_path_hint": self.file_path_hint,
            "sample_rate_hz": self.sample_rate_hz,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioTrackMetadata":
        return cls(
            track_id=str(data["track_id"]),
            title=str(data["title"]),
            artist=str(data["artist"]),
            audio_format=str(data["audio_format"]),
            duration_seconds=int(data["duration_seconds"]),
            license_status=str(data.get("license_status", "original_fictional")),
            file_path_hint=str(data.get("file_path_hint", "")),
            sample_rate_hz=int(data.get("sample_rate_hz", 44100)),
        )


AMBIENT_CUES: Dict[str, Dict[str, Any]] = {
    "studio": {"cue_id": "amb_studio", "reverb_ms": 180, "crowd_noise": 0, "description": "Dry treated recording studio acoustics"},
    "rehearsal": {"cue_id": "amb_rehearsal", "reverb_ms": 340, "crowd_noise": 5, "description": "Warm lively rehearsal room ambience"},
    "live": {"cue_id": "amb_live", "reverb_ms": 950, "crowd_noise": 75, "description": "Energetic live stage with audience cheer"},
    "hall_acoustics": {"cue_id": "amb_hall", "reverb_ms": 1450, "crowd_noise": 20, "description": "Rich concert hall natural decay"},
    "audience": {"cue_id": "amb_audience", "reverb_ms": 600, "crowd_noise": 85, "description": "Applauding and murmuring audience ambience"},
}


@dataclass
class AudioEngineAdapter:
    """Adapter managing licensed track metadata, ambient cues, and NVDA-safe ducking.

    Does NOT force any custom TTS engine; exposes independent music/speech volume
    metadata and ducking flags so system screen readers remain clear.
    """

    registry: Dict[str, AudioTrackMetadata] = field(default_factory=dict)
    music_volume: int = 65
    speech_volume: int = 90
    ducking_enabled: bool = True
    ducking_target_volume: int = 20
    ducking_active: bool = False
    active_ambient_cue: str = "studio"
    current_track_id: Optional[str] = None
    event_log: List[Dict[str, Any]] = field(default_factory=list)
    use_custom_tts_engine: bool = False

    def __post_init__(self) -> None:
        self.music_volume = clamp_int(self.music_volume, 0, 100)
        self.speech_volume = clamp_int(self.speech_volume, 0, 100)
        self.ducking_target_volume = clamp_int(self.ducking_target_volume, 0, 100)
        self.use_custom_tts_engine = False

    def register_track(self, metadata: AudioTrackMetadata) -> None:
        self.registry[metadata.track_id] = metadata

    def set_music_volume(self, level: int) -> int:
        self.music_volume = clamp_int(level, 0, 100)
        return self.music_volume

    def set_speech_volume(self, level: int) -> int:
        self.speech_volume = clamp_int(level, 0, 100)
        return self.speech_volume

    def effective_music_volume(self) -> int:
        """Return actual music volume accounting for active ducking."""
        if self.ducking_active and self.ducking_enabled:
            return min(self.music_volume, self.ducking_target_volume)
        return self.music_volume

    def set_ambient_cue(self, cue_name: str) -> Dict[str, Any]:
        if cue_name not in AMBIENT_CUES:
            raise KeyError(f"Unknown ambient cue: {cue_name}")
        self.active_ambient_cue = cue_name
        cue = dict(AMBIENT_CUES[cue_name])
        self.event_log.append({"event": "ambient_cue", **cue})
        return cue

    def dispatch_announcement(self, message: AccessibilityMessage) -> Dict[str, Any]:
        """Priority guard: duck music automatically on critical/assertive announcements."""
        should_duck = self.ducking_enabled and (
            message.aria_live == "assertive" or message.requires_ducking
        )
        self.ducking_active = should_duck
        payload = {
            "event": "announcement",
            "aria_live": message.aria_live,
            "dir": message.direction,
            "lang": message.lang,
            "text": message.text,
            "ducking_active": self.ducking_active,
            "music_volume_raw": self.music_volume,
            "music_volume_effective": self.effective_music_volume(),
            "speech_volume": self.speech_volume,
            "custom_tts_forced": False,
        }
        self.event_log.append(payload)
        return payload

    def release_ducking(self) -> int:
        """Restore music volume after a critical announcement finishes."""
        self.ducking_active = False
        return self.effective_music_volume()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "registry": {k: v.to_dict() for k, v in self.registry.items()},
            "music_volume": self.music_volume,
            "speech_volume": self.speech_volume,
            "ducking_enabled": self.ducking_enabled,
            "ducking_target_volume": self.ducking_target_volume,
            "ducking_active": self.ducking_active,
            "active_ambient_cue": self.active_ambient_cue,
            "current_track_id": self.current_track_id,
            "event_log": list(self.event_log),
            "use_custom_tts_engine": False,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioEngineAdapter":
        return cls(
            registry={
                k: AudioTrackMetadata.from_dict(v)
                for k, v in data.get("registry", {}).items()
            },
            music_volume=int(data.get("music_volume", 65)),
            speech_volume=int(data.get("speech_volume", 90)),
            ducking_enabled=bool(data.get("ducking_enabled", True)),
            ducking_target_volume=int(data.get("ducking_target_volume", 20)),
            ducking_active=bool(data.get("ducking_active", False)),
            active_ambient_cue=str(data.get("active_ambient_cue", "studio")),
            current_track_id=data.get("current_track_id"),
            event_log=list(data.get("event_log", [])),
            use_custom_tts_engine=False,
        )
