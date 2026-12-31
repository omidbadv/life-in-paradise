"""film_theatre_media — Life in Paradise Package 03.

Unified simulation package covering Film Industry, Film Production Lifecycle,
Cinema Network (with 100% non-visual accessible seat reservation), Theatre &
Performing Arts, Television Networks, and Radio/Podcasts/Audiobooks.
"""

from __future__ import annotations

from typing import Any, Dict

from .cinemas import CinemaNetworkManager
from .core import (
    AccessibilityEmitter,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    get_direction,
    money,
    t,
)
from .film_industry import FilmIndustryManager
from .film_production import FilmGenre, FilmProductionManager
from .radio_podcasts import RadioMusicStudioCompat, RadioPodcastManager
from .television import TelevisionManager
from .theatre import TheatreManager

__version__ = "1.0.0"


class FilmTheatreMediaWorld:
    """Top-level interconnected world container supporting delta JSON save/load."""

    def __init__(self, lang: str = "en") -> None:
        self.emitter = AccessibilityEmitter(lang=lang)
        self.industry = FilmIndustryManager()
        self.production = FilmProductionManager(self.industry)
        self.cinemas = CinemaNetworkManager(emitter=self.emitter)
        self.theatre = TheatreManager()
        self.television = TelevisionManager()
        self.audio = RadioPodcastManager()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "lang": self.emitter.lang,
            "text_dir": self.emitter.text_dir,
            "industry": self.industry.to_dict(),
            "production": self.production.to_dict(),
            "cinemas": self.cinemas.to_dict(),
            "theatre": self.theatre.to_dict(),
            "television": self.television.to_dict(),
            "audio": self.audio.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FilmTheatreMediaWorld":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        world = cls(lang=data.get("lang", "en"))
        world.industry = FilmIndustryManager.from_dict(data.get("industry", {}))
        world.production = FilmProductionManager.from_dict(data.get("production", {}), world.industry)
        world.cinemas = CinemaNetworkManager.from_dict(data.get("cinemas", {}), emitter=world.emitter)
        world.theatre = TheatreManager.from_dict(data.get("theatre", {}))
        world.television = TelevisionManager.from_dict(data.get("television", {}))
        world.audio = RadioPodcastManager.from_dict(data.get("audio", {}))
        return world

    def diff_from(self, previous_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(previous_snapshot, self.to_dict())

    @classmethod
    def from_delta(cls, base_snapshot: Dict[str, Any], delta: Dict[str, Any]) -> "FilmTheatreMediaWorld":
        merged = apply_delta(base_snapshot, delta)
        return cls.from_dict(merged)


__all__ = [
    "SCHEMA_VERSION",
    "__version__",
    "AccessibilityEmitter",
    "CinemaNetworkManager",
    "FilmGenre",
    "FilmIndustryManager",
    "FilmProductionManager",
    "FilmTheatreMediaWorld",
    "RadioMusicStudioCompat",
    "RadioPodcastManager",
    "TelevisionManager",
    "TheatreManager",
    "apply_delta",
    "compute_delta",
    "get_direction",
    "money",
    "t",
]
