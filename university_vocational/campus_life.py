"""Section D: Campus Life — dorms, dining, library, associations, publications, events, networking & alumni."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import AccessibilityManager, CharacterProfile, decimal_to_str, money
from .network import UniversityNetwork


@dataclass
class DormRoom:
    room_id: str
    dorm_name: str
    monthly_rent: Decimal
    capacity: int = 2
    occupants: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.monthly_rent = money(self.monthly_rent)

    @property
    def is_full(self) -> bool:
        return len(self.occupants) >= self.capacity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "room_id": self.room_id,
            "dorm_name": self.dorm_name,
            "monthly_rent": decimal_to_str(self.monthly_rent),
            "capacity": self.capacity,
            "occupants": list(self.occupants),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DormRoom":
        return cls(
            room_id=data["room_id"],
            dorm_name=data["dorm_name"],
            monthly_rent=money(data["monthly_rent"]),
            capacity=int(data.get("capacity", 2)),
            occupants=list(data.get("occupants", [])),
        )


@dataclass
class StudentAssociation:
    assoc_id: str
    name: str
    category: str  # scientific, cultural, sports
    members: List[str] = field(default_factory=list)
    events_hosted: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assoc_id": self.assoc_id,
            "name": self.name,
            "category": self.category,
            "members": list(self.members),
            "events_hosted": self.events_hosted,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StudentAssociation":
        return cls(
            assoc_id=data["assoc_id"],
            name=data["name"],
            category=data["category"],
            members=list(data.get("members", [])),
            events_hosted=int(data.get("events_hosted", 0)),
        )


@dataclass
class CampusEvent:
    event_id: str
    title: str
    event_type: str  # seminar, festival, sports, graduation_ceremony
    attendees: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "event_type": self.event_type,
            "attendees": list(self.attendees),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CampusEvent":
        return cls(
            event_id=data["event_id"],
            title=data["title"],
            event_type=data["event_type"],
            attendees=list(data.get("attendees", [])),
        )


class CampusLifeManager:
    """Manages residential, social, library, part-time work, internship & alumni systems."""

    def __init__(
        self,
        network: UniversityNetwork,
        accessibility: AccessibilityManager,
    ) -> None:
        self.network = network
        self.accessibility = accessibility
        self.dorm_rooms: Dict[str, DormRoom] = {
            "DORM-A-101": DormRoom("DORM-A-101", "Paradise North Dorm", money("350.00"), 2),
            "DORM-B-204": DormRoom("DORM-B-204", "Harbor Student Residence", money("450.00"), 1),
        }
        self.dining_menu: Dict[str, Decimal] = {
            "dining_hall_meal": money("6.50"),
            "cafe_coffee": money("3.25"),
            "cafe_sandwich": money("5.75"),
        }
        self.library_loans: Dict[str, List[str]] = {}
        self.study_hall_hours: Dict[str, int] = {}
        self.associations: Dict[str, StudentAssociation] = {
            "assoc_ai": StudentAssociation("assoc_ai", "Scientific Computing Society", "scientific"),
            "assoc_lit": StudentAssociation("assoc_lit", "Cultural & Literature Circle", "cultural"),
            "assoc_sport": StudentAssociation("assoc_sport", "Campus Athletics Club", "sports"),
        }
        self.publications: List[Dict[str, str]] = [
            {"title": "Paradise Student Chronicle", "issue": "Vol. 12", "author": "Editorial Board"}
        ]
        self.events: Dict[str, CampusEvent] = {
            "evt_orientation": CampusEvent("evt_orientation", "New Semester Orientation", "seminar"),
            "evt_grad": CampusEvent("evt_grad", "Annual Graduation Ceremony", "graduation_ceremony"),
        }
        self.study_groups: Dict[str, List[str]] = {}
        self.friendships: Dict[str, List[str]] = {}
        self.part_time_earnings: Dict[str, Decimal] = {}
        self.internships: Dict[str, List[Dict[str, str]]] = {}
        self.professor_network: Dict[str, List[str]] = {}
        self.alumni_network: List[Dict[str, str]] = []

    def assign_dorm_room(
        self, character: CharacterProfile, room_id: str, university_id: str
    ) -> DormRoom:
        room = self.dorm_rooms[room_id]
        if room.is_full:
            raise ValueError(f"Room {room_id} is full")
        character.charge(room.monthly_rent)
        self.network.get(university_id).collect_tuition(room.monthly_rent)
        room.occupants.append(character.character_id)
        self.accessibility.announce(
            f"Assigned dorm room {room.room_id} ({room.dorm_name}). Rent paid: ${room.monthly_rent}.",
            f"اتاق خوابگاه {room.room_id} تخصیص داده شد. اجاره پرداختی: {room.monthly_rent}.",
            aria_live="polite",
            audio_cue="confirm",
            category="campus_life",
        )
        return room

    def buy_meal(self, character: CharacterProfile, item_key: str) -> Decimal:
        price = self.dining_menu[item_key]
        character.charge(price)
        return price

    def borrow_book(self, character_id: str, book_title: str) -> None:
        self.library_loans.setdefault(character_id, []).append(book_title)

    def study_in_hall(self, character: CharacterProfile, hours: int, skill: str = "research") -> int:
        self.study_hall_hours[character.character_id] = (
            self.study_hall_hours.get(character.character_id, 0) + hours
        )
        return character.add_skill(skill, max(1, hours))

    def join_association(self, character_id: str, assoc_id: str) -> StudentAssociation:
        assoc = self.associations[assoc_id]
        if character_id not in assoc.members:
            assoc.members.append(character_id)
        return assoc

    def publish_article(self, title: str, author: str, issue: str = "Special") -> None:
        self.publications.append({"title": title, "issue": issue, "author": author})

    def attend_event(self, character_id: str, event_id: str) -> CampusEvent:
        ev = self.events[event_id]
        if character_id not in ev.attendees:
            ev.attendees.append(character_id)
        return ev

    def join_study_group(self, character_id: str, group_name: str) -> None:
        members = self.study_groups.setdefault(group_name, [])
        if character_id not in members:
            members.append(character_id)

    def add_friendship(self, character_id: str, friend_id: str) -> None:
        friends = self.friendships.setdefault(character_id, [])
        if friend_id not in friends:
            friends.append(friend_id)

    def work_part_time(
        self, character: CharacterProfile, role: str, hours: int, hourly_rate: Decimal
    ) -> Decimal:
        pay = money(money(hourly_rate) * Decimal(hours))
        character.credit(pay)
        prev = self.part_time_earnings.get(character.character_id, money("0.00"))
        self.part_time_earnings[character.character_id] = money(prev + pay)
        character.add_skill("communication", 2)
        return pay

    def complete_internship(
        self,
        character: CharacterProfile,
        company: str,
        role: str,
        skill_boost: str,
        points: int = 12,
    ) -> None:
        self.internships.setdefault(character.character_id, []).append(
            {"company": company, "role": role, "skill": skill_boost}
        )
        character.add_skill(skill_boost, points)

    def connect_professor(self, character_id: str, faculty_id: str) -> None:
        refs = self.professor_network.setdefault(character_id, [])
        if faculty_id not in refs:
            refs.append(faculty_id)

    def register_alumnus(self, character_id: str, name: str, major_id: str, diploma_id: str) -> None:
        self.alumni_network.append(
            {
                "character_id": character_id,
                "name": name,
                "major_id": major_id,
                "diploma_id": diploma_id,
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dorm_rooms": {k: v.to_dict() for k, v in self.dorm_rooms.items()},
            "dining_menu": {k: decimal_to_str(v) for k, v in self.dining_menu.items()},
            "library_loans": {k: list(v) for k, v in self.library_loans.items()},
            "study_hall_hours": dict(self.study_hall_hours),
            "associations": {k: v.to_dict() for k, v in self.associations.items()},
            "publications": list(self.publications),
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "study_groups": {k: list(v) for k, v in self.study_groups.items()},
            "friendships": {k: list(v) for k, v in self.friendships.items()},
            "part_time_earnings": {
                k: decimal_to_str(v) for k, v in self.part_time_earnings.items()
            },
            "internships": {k: list(v) for k, v in self.internships.items()},
            "professor_network": {k: list(v) for k, v in self.professor_network.items()},
            "alumni_network": list(self.alumni_network),
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        network: UniversityNetwork,
        accessibility: AccessibilityManager,
    ) -> "CampusLifeManager":
        mgr = cls(network=network, accessibility=accessibility)
        if "dorm_rooms" in data:
            mgr.dorm_rooms = {
                k: DormRoom.from_dict(v) for k, v in data["dorm_rooms"].items()
            }
        if "dining_menu" in data:
            mgr.dining_menu = {k: money(v) for k, v in data["dining_menu"].items()}
        mgr.library_loans = {k: list(v) for k, v in data.get("library_loans", {}).items()}
        mgr.study_hall_hours = dict(data.get("study_hall_hours", {}))
        if "associations" in data:
            mgr.associations = {
                k: StudentAssociation.from_dict(v)
                for k, v in data["associations"].items()
            }
        mgr.publications = list(data.get("publications", []))
        if "events" in data:
            mgr.events = {k: CampusEvent.from_dict(v) for k, v in data["events"].items()}
        mgr.study_groups = {k: list(v) for k, v in data.get("study_groups", {}).items()}
        mgr.friendships = {k: list(v) for k, v in data.get("friendships", {}).items()}
        mgr.part_time_earnings = {
            k: money(v) for k, v in data.get("part_time_earnings", {}).items()
        }
        mgr.internships = {k: list(v) for k, v in data.get("internships", {}).items()}
        mgr.professor_network = {
            k: list(v) for k, v in data.get("professor_network", {}).items()
        }
        mgr.alumni_network = list(data.get("alumni_network", []))
        return mgr
