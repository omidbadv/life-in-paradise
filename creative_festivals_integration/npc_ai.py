"""Section D — Artist & Audience AI: autonomous goals, taste, fame, collaborations & offline ticks.

All characters are sighted by default (`is_blind=False`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import random
from typing import Any

from .events import CityEvent
from .festival_manager import Festival
from .models import d_to_str, money


@dataclass(slots=True)
class ArtistNPC:
    """Autonomous artist with independent career goals and schedule."""

    artist_id: str
    name: str
    discipline: str
    goal: str
    fame: Decimal = Decimal("10.00")
    earnings: Decimal = Decimal("0.00")
    is_blind: bool = False  # Sighted by default per project specification
    schedule: list[str] = field(default_factory=list)
    collaborators: list[str] = field(default_factory=list)
    group_id: str | None = None
    works_completed: int = 0

    def __post_init__(self) -> None:
        self.fame = money(self.fame)
        self.earnings = money(self.earnings)

    def perform(self, fee: Decimal, fame_gain: Decimal) -> None:
        self.earnings = money(self.earnings + money(fee))
        self.fame = min(Decimal("100.00"), money(self.fame + money(fame_gain)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "artist_id": self.artist_id,
            "name": self.name,
            "discipline": self.discipline,
            "goal": self.goal,
            "fame": d_to_str(self.fame),
            "earnings": d_to_str(self.earnings),
            "is_blind": self.is_blind,
            "schedule": list(self.schedule),
            "collaborators": list(self.collaborators),
            "group_id": self.group_id,
            "works_completed": self.works_completed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ArtistNPC":
        return cls(
            artist_id=data["artist_id"],
            name=data["name"],
            discipline=data["discipline"],
            goal=data.get("goal", "create_signature_work"),
            fame=money(data.get("fame", "10.00")),
            earnings=money(data.get("earnings", "0.00")),
            is_blind=bool(data.get("is_blind", False)),
            schedule=list(data.get("schedule", [])),
            collaborators=list(data.get("collaborators", [])),
            group_id=data.get("group_id"),
            works_completed=int(data.get("works_completed", 0)),
        )


@dataclass(slots=True)
class AudienceNPC:
    """Autonomous audience member with artistic interests, budget, and reviews."""

    npc_id: str
    name: str
    interests: list[str]
    taste_profile: dict[str, Decimal] = field(default_factory=dict)
    wallet_budget: Decimal = Decimal("300.00")
    is_blind: bool = False  # Sighted by default per project specification
    attended_events: list[str] = field(default_factory=list)
    reviews: list[dict[str, Any]] = field(default_factory=list)
    social_connections: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.wallet_budget = money(self.wallet_budget)
        self.taste_profile = {k: money(v) for k, v in self.taste_profile.items()}

    def affinity_for(self, event: CityEvent) -> Decimal:
        score = Decimal("0.00")
        for tag in event.tags:
            if tag in self.interests:
                score += Decimal("2.00")
            score += self.taste_profile.get(tag, Decimal("0.25"))
        if event.event_type.value in self.interests:
            score += Decimal("3.00")
        return money(score)

    def to_dict(self) -> dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "interests": list(self.interests),
            "taste_profile": {k: d_to_str(v) for k, v in self.taste_profile.items()},
            "wallet_budget": d_to_str(self.wallet_budget),
            "is_blind": self.is_blind,
            "attended_events": list(self.attended_events),
            "reviews": list(self.reviews),
            "social_connections": list(self.social_connections),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AudienceNPC":
        return cls(
            npc_id=data["npc_id"],
            name=data["name"],
            interests=list(data.get("interests", [])),
            taste_profile={k: money(v) for k, v in data.get("taste_profile", {}).items()},
            wallet_budget=money(data.get("wallet_budget", "300.00")),
            is_blind=bool(data.get("is_blind", False)),
            attended_events=list(data.get("attended_events", [])),
            reviews=list(data.get("reviews", [])),
            social_connections=list(data.get("social_connections", [])),
        )


@dataclass(slots=True)
class ArtGroup:
    """Collaborative artist collective formed autonomously or manually."""

    group_id: str
    name: str
    member_ids: list[str]
    specialty: str
    formed_on: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "group_id": self.group_id,
            "name": self.name,
            "member_ids": list(self.member_ids),
            "specialty": self.specialty,
            "formed_on": self.formed_on,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ArtGroup":
        return cls(
            group_id=data["group_id"],
            name=data["name"],
            member_ids=list(data.get("member_ids", [])),
            specialty=data.get("specialty", "multidisciplinary"),
            formed_on=data.get("formed_on", "2026-11-01"),
        )


class NPCSimulationEngine:
    """Coordinates autonomous artist and audience behavior plus offline cultural ticks."""

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self.artists: dict[str, ArtistNPC] = {}
        self.audiences: dict[str, AudienceNPC] = {}
        self.art_groups: dict[str, ArtGroup] = {}
        self.activity_log: list[dict[str, Any]] = []

    def add_artist(self, artist: ArtistNPC) -> None:
        self.artists[artist.artist_id] = artist

    def add_audience(self, audience: AudienceNPC) -> None:
        self.audiences[audience.npc_id] = audience

    def form_art_group(self, group_id: str, name: str, member_ids: list[str], specialty: str, formed_on: str) -> ArtGroup:
        group = ArtGroup(group_id, name, list(member_ids), specialty, formed_on)
        self.art_groups[group_id] = group
        for aid in member_ids:
            artist = self.artists.get(aid)
            if artist:
                artist.group_id = group_id
                for other in member_ids:
                    if other != aid and other not in artist.collaborators:
                        artist.collaborators.append(other)
        self.activity_log.append({"type": "art_group_formed", "group_id": group_id, "members": member_ids})
        return group

    def autonomous_ticket_and_attendance(
        self,
        events: list[CityEvent],
        festival: Festival,
        purchased_on: str = "2026-11-10",
    ) -> dict[str, Any]:
        tickets_bought = 0
        reviews_written = 0
        interactions = 0
        attendee_pool: list[AudienceNPC] = []

        for npc in self.audiences.values():
            ranked = sorted(events, key=lambda e: npc.affinity_for(e), reverse=True)
            if not ranked:
                continue
            choice = ranked[0]
            if choice.ticket_price <= npc.wallet_budget and festival.remaining_capacity > 0:
                tid = f"tkt_{festival.festival_id}_{npc.npc_id}_{len(npc.attended_events) + 1}"
                festival.sell_ticket(
                    ticket_id=tid,
                    event_id=choice.event_id,
                    buyer_npc_id=npc.npc_id,
                    unit_price=choice.ticket_price,
                    quantity=1,
                    purchased_on=purchased_on,
                )
                npc.wallet_budget = money(npc.wallet_budget - choice.ticket_price)
                npc.attended_events.append(choice.event_id)
                tickets_bought += 1
                attendee_pool.append(npc)

                rating = round(min(5.0, max(3.0, 3.4 + float(npc.affinity_for(choice)) * 0.18 + self._rng.uniform(-0.2, 0.3))), 2)
                npc.reviews.append(
                    {
                        "event_id": choice.event_id,
                        "rating": rating,
                        "comment": f"Memorable accessible experience at {choice.title.en}.",
                    }
                )
                reviews_written += 1

        # Pairwise social interaction among attendees
        for i in range(len(attendee_pool) - 1):
            a, b = attendee_pool[i], attendee_pool[i + 1]
            if b.npc_id not in a.social_connections:
                a.social_connections.append(b.npc_id)
            if a.npc_id not in b.social_connections:
                b.social_connections.append(a.npc_id)
            interactions += 1

        # Artist fame boost from audience turnout
        if tickets_bought > 0:
            gain = money(Decimal(tickets_bought) * Decimal("0.35"))
            for artist in self.artists.values():
                if any(c.artist_id == artist.artist_id for c in festival.contracts):
                    artist.perform(fee=Decimal("0.00"), fame_gain=gain)

        summary = {
            "tickets_bought": tickets_bought,
            "reviews_written": reviews_written,
            "social_interactions": interactions,
        }
        self.activity_log.append({"type": "festival_attendance", "festival_id": festival.festival_id, **summary})
        return summary

    def offline_tick(self, ticks: int = 1) -> dict[str, Any]:
        """Advance independent cultural work schedules and fame drift while offline."""
        completed_works = 0
        fame_updates = 0
        for _ in range(max(1, ticks)):
            for artist in self.artists.values():
                artist.works_completed += 1
                artist.fame = min(Decimal("100.00"), money(artist.fame + Decimal("0.45")))
                artist.schedule.append(f"offline_studio_session_{artist.works_completed}")
                completed_works += 1
                fame_updates += 1
        result = {"ticks": ticks, "completed_works": completed_works, "fame_updates": fame_updates}
        self.activity_log.append({"type": "offline_tick", **result})
        return result

    def to_dict(self) -> dict[str, Any]:
        return {
            "artists": {k: v.to_dict() for k, v in self.artists.items()},
            "audiences": {k: v.to_dict() for k, v in self.audiences.items()},
            "art_groups": {k: v.to_dict() for k, v in self.art_groups.items()},
            "activity_log": list(self.activity_log),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NPCSimulationEngine":
        eng = cls()
        for aid, adata in data.get("artists", {}).items():
            eng.artists[aid] = ArtistNPC.from_dict(adata)
        for nid, ndata in data.get("audiences", {}).items():
            eng.audiences[nid] = AudienceNPC.from_dict(ndata)
        for gid, gdata in data.get("art_groups", {}).items():
            eng.art_groups[gid] = ArtGroup.from_dict(gdata)
        eng.activity_log = list(data.get("activity_log", []))
        return eng
