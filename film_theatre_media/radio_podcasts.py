"""Section F: Radio, Podcasts & Audiobooks module.

Covers radio networks, morning/night/cultural/music/talk shows, radio drama,
fictional podcasts, fictional audiobooks, podcast studios, narrator, host,
audio writer, audio producer, episode publishing, listener statistics,
and ad + subscription revenue (Decimal).

Includes clean compatibility hook for PR #31 text-first broadcasting /
`radio_music_studio`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import CharacterProfile, SCHEMA_VERSION, decimal_str, money, parse_decimal


class AudioMedium(str, Enum):
    RADIO_SHOW = "radio_show"
    PODCAST = "podcast"
    AUDIOBOOK = "audiobook"


class RadioShowType(str, Enum):
    MORNING = "morning"
    NIGHT = "night"
    CULTURAL = "cultural"
    MUSIC = "music"
    TALK = "talk"
    RADIO_DRAMA = "radio_drama"


@dataclass
class RadioNetwork:
    network_id: str
    name: str
    frequency: str
    city: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "network_id": self.network_id,
            "name": self.name,
            "frequency": self.frequency,
            "city": self.city,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RadioNetwork":
        return cls(
            network_id=data["network_id"],
            name=data["name"],
            frequency=data["frequency"],
            city=data["city"],
        )


@dataclass
class PodcastStudio:
    studio_id: str
    name: str
    mic_count: int
    acoustic_rating: Decimal = field(default_factory=lambda: Decimal("90.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "studio_id": self.studio_id,
            "name": self.name,
            "mic_count": self.mic_count,
            "acoustic_rating": decimal_str(self.acoustic_rating),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PodcastStudio":
        return cls(
            studio_id=data["studio_id"],
            name=data["name"],
            mic_count=int(data["mic_count"]),
            acoustic_rating=parse_decimal(data.get("acoustic_rating", "90.00")),
        )


@dataclass
class AudioCreator(CharacterProfile):
    """Narrator, host, audio writer, or audio producer. Sighted by default."""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioCreator":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            role=data["role"],
            is_blind=bool(data.get("is_blind", False)),
            fame=parse_decimal(data.get("fame", "0.00")),
            earnings=parse_decimal(data.get("earnings", "0.00")),
            skills=list(data.get("skills", [])),
        )


@dataclass
class AudioEpisode:
    episode_id: str
    title: str
    duration_minutes: int
    published_date: str
    listeners: int = 0
    ad_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    subscription_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    transcript_available: bool = True

    @property
    def total_revenue(self) -> Decimal:
        return money(self.ad_revenue + self.subscription_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "episode_id": self.episode_id,
            "title": self.title,
            "duration_minutes": self.duration_minutes,
            "published_date": self.published_date,
            "listeners": self.listeners,
            "ad_revenue": decimal_str(self.ad_revenue),
            "subscription_revenue": decimal_str(self.subscription_revenue),
            "transcript_available": self.transcript_available,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioEpisode":
        return cls(
            episode_id=data["episode_id"],
            title=data["title"],
            duration_minutes=int(data["duration_minutes"]),
            published_date=data["published_date"],
            listeners=int(data.get("listeners", 0)),
            ad_revenue=parse_decimal(data.get("ad_revenue", "0.00")),
            subscription_revenue=parse_decimal(data.get("subscription_revenue", "0.00")),
            transcript_available=bool(data.get("transcript_available", True)),
        )


@dataclass
class AudioSeries:
    series_id: str
    title: str
    medium: str  # radio_show, podcast, audiobook
    show_type: str  # morning, night, cultural, music, talk, radio_drama
    studio_id: str
    creator_ids: List[str] = field(default_factory=list)
    network_id: Optional[str] = None
    schedule_slot: Optional[str] = None
    subscribers: int = 0
    monthly_subscription_fee: Decimal = field(default_factory=lambda: Decimal("0.00"))
    ad_cpm: Decimal = field(default_factory=lambda: Decimal("18.00"))
    episodes: List[AudioEpisode] = field(default_factory=list)
    is_fictional: bool = True

    @property
    def total_listeners(self) -> int:
        return sum(ep.listeners for ep in self.episodes)

    @property
    def total_ad_revenue(self) -> Decimal:
        return money(sum((ep.ad_revenue for ep in self.episodes), Decimal("0.00")))

    @property
    def total_subscription_revenue(self) -> Decimal:
        return money(sum((ep.subscription_revenue for ep in self.episodes), Decimal("0.00")))

    @property
    def total_revenue(self) -> Decimal:
        return money(self.total_ad_revenue + self.total_subscription_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "series_id": self.series_id,
            "title": self.title,
            "medium": self.medium,
            "show_type": self.show_type,
            "studio_id": self.studio_id,
            "creator_ids": list(self.creator_ids),
            "network_id": self.network_id,
            "schedule_slot": self.schedule_slot,
            "subscribers": self.subscribers,
            "monthly_subscription_fee": decimal_str(self.monthly_subscription_fee),
            "ad_cpm": decimal_str(self.ad_cpm),
            "episodes": [ep.to_dict() for ep in self.episodes],
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioSeries":
        return cls(
            series_id=data["series_id"],
            title=data["title"],
            medium=data["medium"],
            show_type=data["show_type"],
            studio_id=data["studio_id"],
            creator_ids=list(data.get("creator_ids", [])),
            network_id=data.get("network_id"),
            schedule_slot=data.get("schedule_slot"),
            subscribers=int(data.get("subscribers", 0)),
            monthly_subscription_fee=parse_decimal(data.get("monthly_subscription_fee", "0.00")),
            ad_cpm=parse_decimal(data.get("ad_cpm", "18.00")),
            episodes=[AudioEpisode.from_dict(ep) for ep in data.get("episodes", [])],
            is_fictional=bool(data.get("is_fictional", True)),
        )


class RadioMusicStudioCompat:
    """Clean compatibility adapter for PR #31 text-first broadcasting / radio_music_studio."""

    COMPAT_CONTRACT = "pr31_radio_music_studio_v1"

    def __init__(self, manager: "RadioPodcastManager") -> None:
        self.manager = manager

    def export_broadcast_payload(self, series_id: str) -> Dict[str, Any]:
        """Export a text-first broadcasting payload compatible with radio_music_studio."""
        series = self.manager.series[series_id]
        network = self.manager.networks.get(series.network_id) if series.network_id else None
        return {
            "compat_contract": self.COMPAT_CONTRACT,
            "source_module": "film_theatre_media.radio_podcasts",
            "series_id": series.series_id,
            "title": series.title,
            "medium": series.medium,
            "show_type": series.show_type,
            "network_name": network.name if network else "Independent",
            "frequency": network.frequency if network else "Online",
            "schedule_slot": series.schedule_slot or "On-Demand",
            "episode_count": len(series.episodes),
            "total_listeners": series.total_listeners,
            "total_revenue": decimal_str(series.total_revenue),
            "text_first_ready": True,
            "requires_custom_tts": False,
        }

    def get_text_first_schedule(self) -> List[Dict[str, str]]:
        """Return a screen-reader-friendly broadcast schedule list."""
        entries: List[Dict[str, str]] = []
        for s in self.manager.series.values():
            entries.append(
                {
                    "series_id": s.series_id,
                    "title": s.title,
                    "medium": s.medium,
                    "slot": s.schedule_slot or "On-Demand",
                    "episodes": str(len(s.episodes)),
                }
            )
        return entries


class RadioPodcastManager:
    """Manages Section F radio networks, podcasts, audiobooks, episodes, and revenue."""

    def __init__(self) -> None:
        self.networks: Dict[str, RadioNetwork] = {}
        self.studios: Dict[str, PodcastStudio] = {}
        self.creators: Dict[str, AudioCreator] = {}
        self.series: Dict[str, AudioSeries] = {}
        self.compat = RadioMusicStudioCompat(self)

    def register_network(self, network: RadioNetwork) -> RadioNetwork:
        self.networks[network.network_id] = network
        return network

    def register_studio(self, studio: PodcastStudio) -> PodcastStudio:
        self.studios[studio.studio_id] = studio
        return studio

    def register_creator(self, creator: AudioCreator) -> AudioCreator:
        self.creators[creator.character_id] = creator
        return creator

    def create_series(self, series: AudioSeries) -> AudioSeries:
        if series.medium not in {m.value for m in AudioMedium}:
            raise ValueError(f"Unsupported audio medium: {series.medium}")
        if series.show_type not in {t.value for t in RadioShowType}:
            raise ValueError(f"Unsupported show type: {series.show_type}")
        self.series[series.series_id] = series
        return series

    def publish_episode(
        self,
        series_id: str,
        episode_id: str,
        title: str,
        duration_minutes: int,
        published_date: str,
        listeners: int,
        new_subscribers: int = 0,
        transcript_available: bool = True,
    ) -> AudioEpisode:
        s = self.series[series_id]
        s.subscribers += max(0, new_subscribers)
        ad_rev = money((Decimal(str(listeners)) / Decimal("1000.00")) * s.ad_cpm)
        sub_rev = money(Decimal(str(s.subscribers)) * s.monthly_subscription_fee)
        ep = AudioEpisode(
            episode_id=episode_id,
            title=title,
            duration_minutes=duration_minutes,
            published_date=published_date,
            listeners=listeners,
            ad_revenue=ad_rev,
            subscription_revenue=sub_rev,
            transcript_available=transcript_available,
        )
        s.episodes.append(ep)
        return ep

    def total_audio_revenue(self) -> Dict[str, Decimal]:
        ad = sum((s.total_ad_revenue for s in self.series.values()), Decimal("0.00"))
        sub = sum((s.total_subscription_revenue for s in self.series.values()), Decimal("0.00"))
        return {
            "ad_revenue": money(ad),
            "subscription_revenue": money(sub),
            "total_revenue": money(ad + sub),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "networks": {k: v.to_dict() for k, v in self.networks.items()},
            "studios": {k: v.to_dict() for k, v in self.studios.items()},
            "creators": {k: v.to_dict() for k, v in self.creators.items()},
            "series": {k: v.to_dict() for k, v in self.series.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RadioPodcastManager":
        mgr = cls()
        mgr.networks = {k: RadioNetwork.from_dict(v) for k, v in data.get("networks", {}).items()}
        mgr.studios = {k: PodcastStudio.from_dict(v) for k, v in data.get("studios", {}).items()}
        mgr.creators = {k: AudioCreator.from_dict(v) for k, v in data.get("creators", {}).items()}
        mgr.series = {k: AudioSeries.from_dict(v) for k, v in data.get("series", {}).items()}
        return mgr
