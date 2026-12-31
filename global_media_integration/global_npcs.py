"""Section E: International NPC Lifecycle.

All characters are sighted by default (is_blind=False).
Preserves full identity across study abroad, foreign work history, multiple trips,
migration, international friendships, multicultural families, cross-border business,
and global contact networks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import validate_id


@dataclass
class TripEntry:
    from_country: str
    to_country: str
    purpose: str  # "tourism", "business", "study", "work_migration", "family"
    tick: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_country": self.from_country,
            "to_country": self.to_country,
            "purpose": self.purpose,
            "tick": self.tick,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TripEntry":
        return cls(
            from_country=str(data["from_country"]),
            to_country=str(data["to_country"]),
            purpose=str(data["purpose"]),
            tick=int(data["tick"]),
        )


@dataclass
class GlobalNPC:
    npc_id: str
    full_name: str
    birth_country: str
    upbringing_country: str
    current_country: str
    current_city: str
    citizenships: list[str]
    learned_languages: list[str]
    is_blind: bool = False  # Sighted by default per user rule
    study_abroad_history: list[str] = field(default_factory=list)
    foreign_work_history: list[dict[str, str]] = field(default_factory=list)
    travel_history: list[TripEntry] = field(default_factory=list)
    migration_count: int = 0
    international_friends: list[str] = field(default_factory=list)
    multicultural_family_ids: list[str] = field(default_factory=list)
    cross_border_businesses: list[str] = field(default_factory=list)
    global_contacts: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_id(self.npc_id, field_name="npc_id")

    def learn_language(self, language_code: str) -> None:
        lang = language_code.lower()
        if lang not in self.learned_languages:
            self.learned_languages.append(lang)

    def add_citizenship(self, country_code: str) -> None:
        cc = country_code.upper()
        if cc not in self.citizenships:
            self.citizenships.append(cc)

    def study_abroad(self, country_code: str, institution: str, tick: int) -> None:
        cc = country_code.upper()
        self.study_abroad_history.append(f"{cc}:{institution}@{tick}")
        self.travel_history.append(TripEntry(self.current_country, cc, "study", tick))

    def record_trip(self, to_country: str, purpose: str, tick: int) -> TripEntry:
        entry = TripEntry(self.current_country, to_country.upper(), purpose, tick)
        self.travel_history.append(entry)
        return entry

    def migrate_for_work(
        self,
        *,
        to_country: str,
        to_city: str,
        employer_company_id: str,
        role: str,
        tick: int,
        new_language: str | None = None,
    ) -> None:
        """Relocate while preserving complete identity, birth country, citizenships, and histories."""
        cc = to_country.upper()
        origin = self.current_country
        self.travel_history.append(TripEntry(origin, cc, "work_migration", tick))
        self.foreign_work_history.append(
            {
                "country": cc,
                "city": to_city,
                "company_id": employer_company_id,
                "role": role,
                "tick": str(tick),
            }
        )
        self.current_country = cc
        self.current_city = to_city
        self.migration_count += 1
        if new_language:
            self.learn_language(new_language)

    def connect_friend(self, other_npc_id: str) -> None:
        validate_id(other_npc_id, field_name="other_npc_id")
        if other_npc_id != self.npc_id and other_npc_id not in self.international_friends:
            self.international_friends.append(other_npc_id)
        if other_npc_id != self.npc_id and other_npc_id not in self.global_contacts:
            self.global_contacts.append(other_npc_id)

    def add_family_member(self, member_npc_id: str) -> None:
        validate_id(member_npc_id, field_name="member_npc_id")
        if member_npc_id not in self.multicultural_family_ids:
            self.multicultural_family_ids.append(member_npc_id)

    def add_cross_border_business(self, company_id: str) -> None:
        validate_id(company_id, field_name="company_id")
        if company_id not in self.cross_border_businesses:
            self.cross_border_businesses.append(company_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "full_name": self.full_name,
            "birth_country": self.birth_country,
            "upbringing_country": self.upbringing_country,
            "current_country": self.current_country,
            "current_city": self.current_city,
            "citizenships": list(self.citizenships),
            "learned_languages": list(self.learned_languages),
            "is_blind": self.is_blind,
            "study_abroad_history": list(self.study_abroad_history),
            "foreign_work_history": list(self.foreign_work_history),
            "travel_history": [t.to_dict() for t in self.travel_history],
            "migration_count": self.migration_count,
            "international_friends": list(self.international_friends),
            "multicultural_family_ids": list(self.multicultural_family_ids),
            "cross_border_businesses": list(self.cross_border_businesses),
            "global_contacts": list(self.global_contacts),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GlobalNPC":
        return cls(
            npc_id=str(data["npc_id"]),
            full_name=str(data["full_name"]),
            birth_country=str(data["birth_country"]),
            upbringing_country=str(data["upbringing_country"]),
            current_country=str(data["current_country"]),
            current_city=str(data["current_city"]),
            citizenships=list(data.get("citizenships", [])),
            learned_languages=list(data.get("learned_languages", [])),
            is_blind=bool(data.get("is_blind", False)),
            study_abroad_history=list(data.get("study_abroad_history", [])),
            foreign_work_history=list(data.get("foreign_work_history", [])),
            travel_history=[TripEntry.from_dict(t) for t in data.get("travel_history", [])],
            migration_count=int(data.get("migration_count", 0)),
            international_friends=list(data.get("international_friends", [])),
            multicultural_family_ids=list(data.get("multicultural_family_ids", [])),
            cross_border_businesses=list(data.get("cross_border_businesses", [])),
            global_contacts=list(data.get("global_contacts", [])),
        )


class GlobalNPCLifecycleManager:
    """Registry managing global NPC profiles, migrations, and cross-border networks."""

    def __init__(self) -> None:
        self.npcs: dict[str, GlobalNPC] = {}

    def register(self, npc: GlobalNPC) -> GlobalNPC:
        self.npcs[npc.npc_id] = npc
        return npc

    def get(self, npc_id: str) -> GlobalNPC | None:
        return self.npcs.get(npc_id)

    def create_bulk_npcs(self, count: int, countries: list[str]) -> int:
        """Create lightweight multicultural NPCs for multi-scale benchmarking."""
        created = 0
        for i in range(count):
            cc = countries[i % len(countries)]
            nid = f"NPC-BULK-{i:06d}"
            if nid in self.npcs:
                continue
            self.npcs[nid] = GlobalNPC(
                npc_id=nid,
                full_name=f"Citizen {i}",
                birth_country=cc,
                upbringing_country=cc,
                current_country=cc,
                current_city="Capital",
                citizenships=[cc],
                learned_languages=["en", "fa"] if i % 2 == 0 else ["en"],
                is_blind=False,
            )
            created += 1
        return created

    def to_dict(self) -> dict[str, Any]:
        return {"npcs": [n.to_dict() for n in self.npcs.values()]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GlobalNPCLifecycleManager":
        mgr = cls()
        for raw in data.get("npcs", []):
            mgr.register(GlobalNPC.from_dict(raw))
        return mgr
