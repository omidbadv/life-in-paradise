"""Section F: Music in Daily World Life — cultural center, radio hook, home practice, NPC tastes."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .live_performance import LivePerformanceSystem
from .models import MusicCharacter, q_money


@dataclass
class NPCMusicProfile:
    """Represents an NPC's musical tastes and concert-going preferences."""

    npc_id: str
    name: str
    favorite_genres: List[str]
    favorite_instruments: List[str]
    preferred_mood: str = "uplifting"
    concert_interest: int = 60  # 0..100
    is_blind: bool = False

    def affinity_for_genre(self, genre: str) -> int:
        g = genre.lower().strip()
        if g in [fg.lower() for fg in self.favorite_genres]:
            return min(100, self.concert_interest + 30)
        return max(10, self.concert_interest - 20)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "favorite_genres": list(self.favorite_genres),
            "favorite_instruments": list(self.favorite_instruments),
            "preferred_mood": self.preferred_mood,
            "concert_interest": self.concert_interest,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCMusicProfile":
        return cls(
            npc_id=str(data["npc_id"]),
            name=str(data["name"]),
            favorite_genres=[str(g) for g in data.get("favorite_genres", [])],
            favorite_instruments=[str(i) for i in data.get("favorite_instruments", [])],
            preferred_mood=str(data.get("preferred_mood", "uplifting")),
            concert_interest=int(data.get("concert_interest", 60)),
            is_blind=bool(data.get("is_blind", False)),
        )


def _default_npcs() -> Dict[str, NPCMusicProfile]:
    return {
        "npc_sara": NPCMusicProfile(
            "npc_sara", "Sara N.", ["persian_folk", "classical"], ["tar", "santur"], "reflective", 80
        ),
        "npc_darius": NPCMusicProfile(
            "npc_darius", "Darius K.", ["jazz", "pop"], ["saxophone", "piano"], "energetic", 75
        ),
        "npc_nina": NPCMusicProfile(
            "npc_nina", "Nina M.", ["electronic", "pop"], ["electronic_instruments", "drums"], "uplifting", 68
        ),
    }


@dataclass
class DailyMusicWorld:
    """Hooks connecting music industry to daily world life and radio_music_studio."""

    npc_profiles: Dict[str, NPCMusicProfile] = field(default_factory=_default_npcs)
    activity_log: List[Dict[str, Any]] = field(default_factory=list)
    active_cultural_center_track_id: str = ""
    active_radio_show: Dict[str, Any] = field(default_factory=dict)

    def set_cultural_center_ambient(self, track_id: str, mood: str = "calm") -> Dict[str, Any]:
        """Hook for cultural center ambient background music."""
        self.active_cultural_center_track_id = track_id
        payload = {"hook": "cultural_center_ambient", "track_id": track_id, "mood": mood}
        self.activity_log.append(payload)
        return payload

    def broadcast_radio_music_show(
        self, show_title: str, host_name: str, track_ids: List[str]
    ) -> Dict[str, Any]:
        """Hook compatible with radio_music_studio for music show broadcasts."""
        self.active_radio_show = {
            "source_module": "radio_music_studio",
            "show_title": show_title,
            "host_name": host_name,
            "track_ids": list(track_ids),
            "license_verified": True,
        }
        self.activity_log.append({"hook": "radio_music_show", **self.active_radio_show})
        return dict(self.active_radio_show)

    def home_practice(
        self, character: MusicCharacter, skill_name: str = "instrument_performance", minutes: int = 45
    ) -> Dict[str, Any]:
        gain = max(1, minutes // 15)
        new_level = character.train_skill(skill_name, gain)
        entry = {
            "activity": "home_practice",
            "character_id": character.character_id,
            "skill_name": skill_name,
            "minutes": minutes,
            "new_level": new_level,
        }
        self.activity_log.append(entry)
        return entry

    def attend_music_school_day(self, character: MusicCharacter, class_id: str) -> Dict[str, Any]:
        entry = {
            "activity": "attend_music_school",
            "character_id": character.character_id,
            "class_id": class_id,
        }
        self.activity_log.append(entry)
        return entry

    def group_jam(self, band_id: str, participants: List[str]) -> Dict[str, Any]:
        entry = {
            "activity": "group_jam",
            "band_id": band_id,
            "participants": list(participants),
        }
        self.activity_log.append(entry)
        return entry

    def buy_concert_ticket(
        self,
        buyer: MusicCharacter,
        live_system: LivePerformanceSystem,
        concert_id: str,
        quantity: int = 1,
    ) -> Decimal:
        concert = live_system.concerts[concert_id]
        cost = q_money(concert.ticket_price * Decimal(quantity))
        buyer.debit(cost)
        live_system.sell_tickets(concert_id, quantity)
        self.activity_log.append(
            {
                "activity": "buy_ticket",
                "character_id": buyer.character_id,
                "concert_id": concert_id,
                "quantity": quantity,
                "cost": str(cost),
            }
        )
        return cost

    def attend_concert_and_interact(
        self,
        attendee: MusicCharacter,
        concert_id: str,
        npc_id: str,
        reaction: str = "applause",
    ) -> Dict[str, Any]:
        npc = self.npc_profiles.get(npc_id)
        mood_boost = 5 if reaction in ("applause", "encore", "cheer") else 1
        entry = {
            "activity": "concert_attendance_interaction",
            "character_id": attendee.character_id,
            "concert_id": concert_id,
            "npc_id": npc_id,
            "npc_name": npc.name if npc else npc_id,
            "reaction": reaction,
            "mood_boost": mood_boost,
        }
        self.activity_log.append(entry)
        return entry

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_profiles": {k: v.to_dict() for k, v in self.npc_profiles.items()},
            "activity_log": list(self.activity_log),
            "active_cultural_center_track_id": self.active_cultural_center_track_id,
            "active_radio_show": dict(self.active_radio_show),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DailyMusicWorld":
        return cls(
            npc_profiles={
                k: NPCMusicProfile.from_dict(v)
                for k, v in data.get("npc_profiles", _default_npcs()).items()
            },
            activity_log=list(data.get("activity_log", [])),
            active_cultural_center_track_id=str(data.get("active_cultural_center_track_id", "")),
            active_radio_show=dict(data.get("active_radio_show", {})),
        )
