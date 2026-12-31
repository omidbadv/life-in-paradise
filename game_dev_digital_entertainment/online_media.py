"""Section G: Online Content & Streaming Platform.

Fictional digital content platform, creator profiles, audio channels, live streams,
followers, ad revenue (Decimal), subscriptions (Decimal), audience analytics,
brand/ad contracts (Decimal), digital reputation, and linkage to gaming media.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .core import Character, D, d_from_str, d_to_str


@dataclass
class BrandContract:
    """Brand / advertising sponsorship contract for a content creator."""

    brand_name: str
    campaign_title: str
    payout: Decimal

    def __post_init__(self) -> None:
        self.payout = D(self.payout)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "brand_name": self.brand_name,
            "campaign_title": self.campaign_title,
            "payout": d_to_str(self.payout),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BrandContract":
        return cls(
            brand_name=data["brand_name"],
            campaign_title=data["campaign_title"],
            payout=d_from_str(data["payout"]),
        )


@dataclass
class StreamSession:
    """Record of a live stream or audio channel broadcast."""

    session_id: str
    title: str
    stream_type: str  # "live_stream" | "audio_channel"
    game_title: str
    peak_viewers: int
    duration_minutes: int
    ad_revenue: Decimal
    sub_revenue: Decimal
    new_followers: int

    def __post_init__(self) -> None:
        self.ad_revenue = D(self.ad_revenue)
        self.sub_revenue = D(self.sub_revenue)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "title": self.title,
            "stream_type": self.stream_type,
            "game_title": self.game_title,
            "peak_viewers": self.peak_viewers,
            "duration_minutes": self.duration_minutes,
            "ad_revenue": d_to_str(self.ad_revenue),
            "sub_revenue": d_to_str(self.sub_revenue),
            "new_followers": self.new_followers,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StreamSession":
        return cls(
            session_id=data["session_id"],
            title=data["title"],
            stream_type=data["stream_type"],
            game_title=data["game_title"],
            peak_viewers=int(data["peak_viewers"]),
            duration_minutes=int(data["duration_minutes"]),
            ad_revenue=d_from_str(data["ad_revenue"]),
            sub_revenue=d_from_str(data["sub_revenue"]),
            new_followers=int(data["new_followers"]),
        )


@dataclass
class CreatorProfile(Character):
    """Online gaming content creator (sighted by default: is_blind=False)."""

    handle: str = ""
    audio_channel_name: str = ""
    followers: int = 0
    paid_subscribers: int = 0
    sub_price_monthly: Decimal = field(default_factory=lambda: D("4.99"))
    ad_revenue_total: Decimal = field(default_factory=lambda: D("0.00"))
    sub_revenue_total: Decimal = field(default_factory=lambda: D("0.00"))
    brand_contracts: List[BrandContract] = field(default_factory=list)
    sessions: List[StreamSession] = field(default_factory=list)
    reputation_score: int = 50  # 0..100
    gaming_media_links: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.sub_price_monthly = D(self.sub_price_monthly)
        self.ad_revenue_total = D(self.ad_revenue_total)
        self.sub_revenue_total = D(self.sub_revenue_total)

    def total_brand_revenue(self) -> Decimal:
        total = Decimal("0.00")
        for contract in self.brand_contracts:
            total += contract.payout
        return D(total)

    def total_creator_revenue(self) -> Decimal:
        return D(self.ad_revenue_total + self.sub_revenue_total + self.total_brand_revenue())

    def audience_analytics(self) -> Dict[str, Any]:
        if not self.sessions:
            return {
                "total_sessions": 0,
                "avg_peak_viewers": 0,
                "total_minutes": 0,
                "followers": self.followers,
                "paid_subscribers": self.paid_subscribers,
                "reputation_score": self.reputation_score,
            }
        total_viewers = sum(s.peak_viewers for s in self.sessions)
        total_minutes = sum(s.duration_minutes for s in self.sessions)
        return {
            "total_sessions": len(self.sessions),
            "avg_peak_viewers": total_viewers // len(self.sessions),
            "total_minutes": total_minutes,
            "followers": self.followers,
            "paid_subscribers": self.paid_subscribers,
            "reputation_score": self.reputation_score,
        }

    def to_dict(self) -> Dict[str, Any]:
        base = super().to_dict()
        base.update(
            {
                "handle": self.handle,
                "audio_channel_name": self.audio_channel_name,
                "followers": self.followers,
                "paid_subscribers": self.paid_subscribers,
                "sub_price_monthly": d_to_str(self.sub_price_monthly),
                "ad_revenue_total": d_to_str(self.ad_revenue_total),
                "sub_revenue_total": d_to_str(self.sub_revenue_total),
                "brand_contracts": [b.to_dict() for b in self.brand_contracts],
                "sessions": [s.to_dict() for s in self.sessions],
                "reputation_score": self.reputation_score,
                "gaming_media_links": list(self.gaming_media_links),
            }
        )
        return base

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreatorProfile":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            accessibility_notes=data.get("accessibility_notes", ""),
            handle=data.get("handle", ""),
            audio_channel_name=data.get("audio_channel_name", ""),
            followers=int(data.get("followers", 0)),
            paid_subscribers=int(data.get("paid_subscribers", 0)),
            sub_price_monthly=d_from_str(data.get("sub_price_monthly", "4.99")),
            ad_revenue_total=d_from_str(data.get("ad_revenue_total", "0.00")),
            sub_revenue_total=d_from_str(data.get("sub_revenue_total", "0.00")),
            brand_contracts=[BrandContract.from_dict(b) for b in data.get("brand_contracts", [])],
            sessions=[StreamSession.from_dict(s) for s in data.get("sessions", [])],
            reputation_score=int(data.get("reputation_score", 50)),
            gaming_media_links=list(data.get("gaming_media_links", [])),
        )


@dataclass
class StreamingPlatform:
    """Fictional digital content & live streaming platform."""

    platform_id: str
    name: str
    ad_rpm: Decimal = field(default_factory=lambda: D("3.50"))  # Decimal per 1000 viewer-hours
    creator_sub_share: Decimal = field(default_factory=lambda: D("0.70"))
    creators: Dict[str, CreatorProfile] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.ad_rpm = D(self.ad_rpm)
        self.creator_sub_share = D(self.creator_sub_share)

    def register_creator(self, creator: CreatorProfile) -> CreatorProfile:
        self.creators[creator.character_id] = creator
        return creator

    def broadcast(
        self,
        creator_id: str,
        session_id: str,
        title: str,
        stream_type: str,
        game_title: str,
        peak_viewers: int,
        duration_minutes: int,
        new_followers: int = 0,
        new_paid_subs: int = 0,
        media_outlet_link: str = "",
    ) -> StreamSession:
        creator = self.creators[creator_id]
        viewer_hours = (Decimal(peak_viewers) * Decimal(duration_minutes)) / Decimal("60.00")
        ad_rev = D((viewer_hours / Decimal("1000.00")) * self.ad_rpm)
        sub_rev = D(Decimal(new_paid_subs) * creator.sub_price_monthly * self.creator_sub_share)

        creator.followers += new_followers
        creator.paid_subscribers += new_paid_subs
        creator.ad_revenue_total = D(creator.ad_revenue_total + ad_rev)
        creator.sub_revenue_total = D(creator.sub_revenue_total + sub_rev)
        creator.reputation_score = min(100, creator.reputation_score + 2)
        if media_outlet_link:
            creator.gaming_media_links.append(media_outlet_link)

        session = StreamSession(
            session_id=session_id,
            title=title,
            stream_type=stream_type,
            game_title=game_title,
            peak_viewers=peak_viewers,
            duration_minutes=duration_minutes,
            ad_revenue=ad_rev,
            sub_revenue=sub_rev,
            new_followers=new_followers,
        )
        creator.sessions.append(session)
        return session

    def sign_brand_contract(self, creator_id: str, contract: BrandContract) -> BrandContract:
        creator = self.creators[creator_id]
        creator.brand_contracts.append(contract)
        creator.reputation_score = min(100, creator.reputation_score + 3)
        return contract

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform_id": self.platform_id,
            "name": self.name,
            "ad_rpm": d_to_str(self.ad_rpm),
            "creator_sub_share": d_to_str(self.creator_sub_share),
            "creators": {cid: c.to_dict() for cid, c in self.creators.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StreamingPlatform":
        return cls(
            platform_id=data["platform_id"],
            name=data["name"],
            ad_rpm=d_from_str(data.get("ad_rpm", "3.50")),
            creator_sub_share=d_from_str(data.get("creator_sub_share", "0.70")),
            creators={
                cid: CreatorProfile.from_dict(c)
                for cid, c in data.get("creators", {}).items()
            },
        )
