"""Section F: Recreational Activities — family outings, clubs, game rooms & safe arenas."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping

from .core import BilingualText, money, fmt_money


@dataclass
class RecreationalActivity:
    activity_id: str
    name: BilingualText
    venue_id: str
    category: str  # indoor | outdoor | club | arcade
    equipment: List[str]
    price_per_person: Decimal
    equipment_rental_fee: Decimal
    family_friendly: bool
    max_group_size: int
    safe_game_note: str = ""

    def __post_init__(self) -> None:
        self.price_per_person = money(self.price_per_person)
        self.equipment_rental_fee = money(self.equipment_rental_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "activity_id": self.activity_id,
            "name": self.name.to_dict(),
            "venue_id": self.venue_id,
            "category": self.category,
            "equipment": list(self.equipment),
            "price_per_person": fmt_money(self.price_per_person),
            "equipment_rental_fee": fmt_money(self.equipment_rental_fee),
            "family_friendly": self.family_friendly,
            "max_group_size": self.max_group_size,
            "safe_game_note": self.safe_game_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RecreationalActivity":
        return cls(
            activity_id=str(data["activity_id"]),
            name=BilingualText.from_dict(data["name"]),
            venue_id=str(data["venue_id"]),
            category=str(data["category"]),
            equipment=[str(e) for e in data["equipment"]],
            price_per_person=money(data["price_per_person"]),
            equipment_rental_fee=money(data["equipment_rental_fee"]),
            family_friendly=bool(data.get("family_friendly", True)),
            max_group_size=int(data.get("max_group_size", 10)),
            safe_game_note=str(data.get("safe_game_note", "")),
        )


def _default_recreation_activities() -> Dict[str, RecreationalActivity]:
    items = [
        RecreationalActivity("bowling", BilingualText("Bowling", "بولینگ"), "paradise_bowl_lounge", "indoor", ["bowling_shoes", "bowling_ball"], money("14.00"), money("5.00"), True, 8),
        RecreationalActivity("billiards", BilingualText("Billiards", "بیلیارد"), "paradise_ent_club", "club", ["cue_stick", "chalk"], money("12.00"), money("4.00"), True, 4),
        RecreationalActivity("darts", BilingualText("Darts", "دارت"), "paradise_ent_club", "club", ["soft_tip_darts"], money("8.00"), money("3.00"), True, 6),
        RecreationalActivity("mini_golf", BilingualText("Mini-Golf", "مینی‌گلف"), "emerald_mini_golf", "outdoor", ["putter", "golf_ball"], money("11.00"), money("4.50"), True, 8),
        RecreationalActivity("paintball", BilingualText("Safe Recreational Color-Tag Arena", "عرصه رنگ‌بازی تفریحی ایمن"), "adventure_park_zone", "outdoor", ["foam_mask", "color_tag_marker"], money("26.00"), money("12.00"), False, 12, safe_game_note="Safe fictional color-tag scoring arena only; zero real-world weapon instructions."),
        RecreationalActivity("adventure_park", BilingualText("Adventure Park", "پارک ماجراجویی"), "adventure_park_zone", "outdoor", ["safety_vest", "helmet"], money("28.00"), money("10.00"), True, 16),
        RecreationalActivity("game_room", BilingualText("Game Room & Arcade", "اتاق بازی و آرکید"), "paradise_game_room", "arcade", ["arcade_card"], money("10.00"), money("0.00"), True, 20),
        RecreationalActivity("entertainment_club", BilingualText("Entertainment Club Night", "باشگاه سرگرمی"), "paradise_ent_club", "club", ["club_pass"], money("18.00"), money("0.00"), True, 25),
    ]
    return {a.activity_id: a for a in items}


@dataclass
class RecreationModule:
    """Manages recreational activities, friendly matches, group & family outings."""

    activities: Dict[str, RecreationalActivity] = field(default_factory=_default_recreation_activities)
    outings_log: List[Dict[str, Any]] = field(default_factory=list)

    def get_activity(self, activity_id: str) -> RecreationalActivity:
        if activity_id not in self.activities:
            raise KeyError(f"Unknown recreational activity: {activity_id}")
        return self.activities[activity_id]

    def calculate_outing_cost(
        self,
        activity_id: str,
        group_size: int,
        rent_equipment: bool = True,
        family_discount: bool = False,
    ) -> Decimal:
        act = self.get_activity(activity_id)
        size = max(1, min(group_size, act.max_group_size))
        total = act.price_per_person * size
        if rent_equipment:
            total += act.equipment_rental_fee * size
        if family_discount and act.family_friendly and size >= 3:
            total *= Decimal("0.90")
        return money(total)

    def run_outing(
        self,
        activity_id: str,
        host_character_id: str,
        group_size: int = 4,
        rent_equipment: bool = True,
        family_activity: bool = True,
        friendly_match: bool = True,
    ) -> Dict[str, Any]:
        act = self.get_activity(activity_id)
        cost = self.calculate_outing_cost(
            activity_id, group_size, rent_equipment, family_discount=family_activity
        )
        record = {
            "activity_id": activity_id,
            "host_character_id": host_character_id,
            "venue_id": act.venue_id,
            "group_size": min(group_size, act.max_group_size),
            "family_activity": family_activity and act.family_friendly,
            "friendly_match": friendly_match,
            "cost": fmt_money(cost),
            "fun_score": min(100, 72 + min(group_size, 8) * 3),
        }
        self.outings_log.append(record)
        return record

    def to_dict(self) -> Dict[str, Any]:
        return {
            "activities": {k: v.to_dict() for k, v in self.activities.items()},
            "outings_log": list(self.outings_log),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RecreationModule":
        return cls(
            activities={
                k: RecreationalActivity.from_dict(v)
                for k, v in data.get("activities", {}).items()
            } or _default_recreation_activities(),
            outings_log=list(data.get("outings_log", [])),
        )
