"""Section E: Television Networks & Broadcasting module.

Covers fictional TV networks (local, entertainment, educational, cultural,
sports, news), TV studio, host, reporter, show producer, broadcast schedule,
fictional live show, TV game show, talk show, fictional TV series,
advertising revenue (Decimal), and content production contracts (Decimal).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import CharacterProfile, SCHEMA_VERSION, decimal_str, money, parse_decimal


class TVNetworkType(str, Enum):
    LOCAL = "local"
    ENTERTAINMENT = "entertainment"
    EDUCATIONAL = "educational"
    CULTURAL = "cultural"
    SPORTS = "sports"
    NEWS = "news"


class TVShowFormat(str, Enum):
    LIVE_SHOW = "live_show"
    GAME_SHOW = "game_show"
    TALK_SHOW = "talk_show"
    SERIES = "series"
    DOCUMENTARY = "documentary"
    NEWS_BULLETIN = "news_bulletin"


@dataclass
class TVNetwork:
    network_id: str
    name: str
    network_type: str
    channel_number: int
    reach_households: int = 100000

    def to_dict(self) -> Dict[str, Any]:
        return {
            "network_id": self.network_id,
            "name": self.name,
            "network_type": self.network_type,
            "channel_number": self.channel_number,
            "reach_households": self.reach_households,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TVNetwork":
        return cls(
            network_id=data["network_id"],
            name=data["name"],
            network_type=data["network_type"],
            channel_number=int(data["channel_number"]),
            reach_households=int(data.get("reach_households", 100000)),
        )


@dataclass
class TVStudio:
    studio_id: str
    name: str
    stage_count: int
    supports_live: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "studio_id": self.studio_id,
            "name": self.name,
            "stage_count": self.stage_count,
            "supports_live": self.supports_live,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TVStudio":
        return cls(
            studio_id=data["studio_id"],
            name=data["name"],
            stage_count=int(data["stage_count"]),
            supports_live=bool(data.get("supports_live", True)),
        )


@dataclass
class TVStaff(CharacterProfile):
    """TV host, reporter, or show producer. Sighted by default (is_blind=False)."""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TVStaff":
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
class TVShow:
    show_id: str
    title: str
    show_format: str
    network_id: str
    studio_id: str
    producer_id: str
    host_id: Optional[str] = None
    reporter_id: Optional[str] = None
    episodes_aired: int = 0
    total_viewers: int = 0
    ad_rate_per_spot: Decimal = field(default_factory=lambda: Decimal("500.00"))
    ad_revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "show_id": self.show_id,
            "title": self.title,
            "show_format": self.show_format,
            "network_id": self.network_id,
            "studio_id": self.studio_id,
            "producer_id": self.producer_id,
            "host_id": self.host_id,
            "reporter_id": self.reporter_id,
            "episodes_aired": self.episodes_aired,
            "total_viewers": self.total_viewers,
            "ad_rate_per_spot": decimal_str(self.ad_rate_per_spot),
            "ad_revenue": decimal_str(self.ad_revenue),
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TVShow":
        return cls(
            show_id=data["show_id"],
            title=data["title"],
            show_format=data["show_format"],
            network_id=data["network_id"],
            studio_id=data["studio_id"],
            producer_id=data["producer_id"],
            host_id=data.get("host_id"),
            reporter_id=data.get("reporter_id"),
            episodes_aired=int(data.get("episodes_aired", 0)),
            total_viewers=int(data.get("total_viewers", 0)),
            ad_rate_per_spot=parse_decimal(data.get("ad_rate_per_spot", "500.00")),
            ad_revenue=parse_decimal(data.get("ad_revenue", "0.00")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


@dataclass
class BroadcastSlot:
    slot_id: str
    network_id: str
    show_id: str
    day_of_week: str
    start_time: str
    duration_minutes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slot_id": self.slot_id,
            "network_id": self.network_id,
            "show_id": self.show_id,
            "day_of_week": self.day_of_week,
            "start_time": self.start_time,
            "duration_minutes": self.duration_minutes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BroadcastSlot":
        return cls(
            slot_id=data["slot_id"],
            network_id=data["network_id"],
            show_id=data["show_id"],
            day_of_week=data["day_of_week"],
            start_time=data["start_time"],
            duration_minutes=int(data["duration_minutes"]),
        )


@dataclass
class ContentProductionContract:
    contract_id: str
    network_id: str
    show_id: str
    vendor_name: str
    contract_value: Decimal
    episode_count: int
    status: str = "active"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "network_id": self.network_id,
            "show_id": self.show_id,
            "vendor_name": self.vendor_name,
            "contract_value": decimal_str(self.contract_value),
            "episode_count": self.episode_count,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContentProductionContract":
        return cls(
            contract_id=data["contract_id"],
            network_id=data["network_id"],
            show_id=data["show_id"],
            vendor_name=data["vendor_name"],
            contract_value=parse_decimal(data["contract_value"]),
            episode_count=int(data["episode_count"]),
            status=data.get("status", "active"),
        )


class TelevisionManager:
    """Manages Section E TV networks, studios, staff, shows, schedules, and ads."""

    def __init__(self) -> None:
        self.networks: Dict[str, TVNetwork] = {}
        self.studios: Dict[str, TVStudio] = {}
        self.staff: Dict[str, TVStaff] = {}
        self.shows: Dict[str, TVShow] = {}
        self.schedule: List[BroadcastSlot] = []
        self.contracts: Dict[str, ContentProductionContract] = {}

    def register_network(self, network: TVNetwork) -> TVNetwork:
        valid = {n.value for n in TVNetworkType}
        if network.network_type not in valid:
            raise ValueError(f"Unsupported TV network type: {network.network_type}")
        self.networks[network.network_id] = network
        return network

    def register_studio(self, studio: TVStudio) -> TVStudio:
        self.studios[studio.studio_id] = studio
        return studio

    def register_staff(self, staff_member: TVStaff) -> TVStaff:
        self.staff[staff_member.character_id] = staff_member
        return staff_member

    def create_show(self, show: TVShow) -> TVShow:
        valid = {f.value for f in TVShowFormat}
        if show.show_format not in valid:
            raise ValueError(f"Unsupported TV show format: {show.show_format}")
        if show.network_id not in self.networks:
            raise KeyError(f"Unknown TV network: {show.network_id}")
        self.shows[show.show_id] = show
        return show

    def schedule_slot(self, slot: BroadcastSlot) -> BroadcastSlot:
        self.schedule.append(slot)
        return slot

    def air_episode(self, show_id: str, viewers: int, ad_spots: int) -> Decimal:
        show = self.shows[show_id]
        show.episodes_aired += 1
        show.total_viewers += viewers
        earned = money(show.ad_rate_per_spot * Decimal(str(ad_spots)))
        show.ad_revenue = money(show.ad_revenue + earned)
        return earned

    def sign_production_contract(self, contract: ContentProductionContract) -> ContentProductionContract:
        contract.contract_value = money(contract.contract_value)
        self.contracts[contract.contract_id] = contract
        return contract

    def total_ad_revenue(self, network_id: Optional[str] = None) -> Decimal:
        total = Decimal("0.00")
        for show in self.shows.values():
            if network_id is None or show.network_id == network_id:
                total += show.ad_revenue
        return money(total)

    def total_contract_spend(self) -> Decimal:
        return money(sum((c.contract_value for c in self.contracts.values()), Decimal("0.00")))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "networks": {k: v.to_dict() for k, v in self.networks.items()},
            "studios": {k: v.to_dict() for k, v in self.studios.items()},
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
            "shows": {k: v.to_dict() for k, v in self.shows.items()},
            "schedule": [s.to_dict() for s in self.schedule],
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TelevisionManager":
        mgr = cls()
        mgr.networks = {k: TVNetwork.from_dict(v) for k, v in data.get("networks", {}).items()}
        mgr.studios = {k: TVStudio.from_dict(v) for k, v in data.get("studios", {}).items()}
        mgr.staff = {k: TVStaff.from_dict(v) for k, v in data.get("staff", {}).items()}
        mgr.shows = {k: TVShow.from_dict(v) for k, v in data.get("shows", {}).items()}
        mgr.schedule = [BroadcastSlot.from_dict(s) for s in data.get("schedule", [])]
        mgr.contracts = {
            k: ContentProductionContract.from_dict(v) for k, v in data.get("contracts", {}).items()
        }
        return mgr
