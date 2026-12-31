"""Section C: Mountain & Nature Activities — guides, centers, rentals & seasonal events."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping

from .core import BilingualText, money, fmt_money


@dataclass
class NatureCenter:
    center_id: str
    name: BilingualText
    region_id: str
    capacity: int
    tourism_bundle_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "region_id": self.region_id,
            "capacity": self.capacity,
            "tourism_bundle_id": self.tourism_bundle_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NatureCenter":
        return cls(
            center_id=str(data["center_id"]),
            name=BilingualText.from_dict(data["name"]),
            region_id=str(data["region_id"]),
            capacity=int(data["capacity"]),
            tourism_bundle_id=str(data["tourism_bundle_id"]),
        )


@dataclass
class NatureGuide:
    guide_id: str
    name: str
    specialty: str
    daily_fee: Decimal
    languages: List[str]

    def __post_init__(self) -> None:
        self.daily_fee = money(self.daily_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "guide_id": self.guide_id,
            "name": self.name,
            "specialty": self.specialty,
            "daily_fee": fmt_money(self.daily_fee),
            "languages": list(self.languages),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NatureGuide":
        return cls(
            guide_id=str(data["guide_id"]),
            name=str(data["name"]),
            specialty=str(data["specialty"]),
            daily_fee=money(data["daily_fee"]),
            languages=[str(l) for l in data.get("languages", ["en"])],
        )


@dataclass
class NatureActivity:
    activity_id: str
    name: BilingualText
    center_id: str
    seasons: List[str]
    equipment: List[str]
    base_fee: Decimal
    equipment_rental_fee: Decimal
    difficulty: str
    weather_blocked_by: List[str]

    def __post_init__(self) -> None:
        self.base_fee = money(self.base_fee)
        self.equipment_rental_fee = money(self.equipment_rental_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "activity_id": self.activity_id,
            "name": self.name.to_dict(),
            "center_id": self.center_id,
            "seasons": list(self.seasons),
            "equipment": list(self.equipment),
            "base_fee": fmt_money(self.base_fee),
            "equipment_rental_fee": fmt_money(self.equipment_rental_fee),
            "difficulty": self.difficulty,
            "weather_blocked_by": list(self.weather_blocked_by),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "NatureActivity":
        return cls(
            activity_id=str(data["activity_id"]),
            name=BilingualText.from_dict(data["name"]),
            center_id=str(data["center_id"]),
            seasons=[str(s) for s in data["seasons"]],
            equipment=[str(e) for e in data["equipment"]],
            base_fee=money(data["base_fee"]),
            equipment_rental_fee=money(data["equipment_rental_fee"]),
            difficulty=str(data["difficulty"]),
            weather_blocked_by=[str(w) for w in data.get("weather_blocked_by", [])],
        )


@dataclass
class SeasonalNatureEvent:
    event_id: str
    title: BilingualText
    activity_id: str
    season: str
    ticket_fee: Decimal
    max_participants: int

    def __post_init__(self) -> None:
        self.ticket_fee = money(self.ticket_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title.to_dict(),
            "activity_id": self.activity_id,
            "season": self.season,
            "ticket_fee": fmt_money(self.ticket_fee),
            "max_participants": self.max_participants,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SeasonalNatureEvent":
        return cls(
            event_id=str(data["event_id"]),
            title=BilingualText.from_dict(data["title"]),
            activity_id=str(data["activity_id"]),
            season=str(data["season"]),
            ticket_fee=money(data["ticket_fee"]),
            max_participants=int(data["max_participants"]),
        )


def _default_centers() -> Dict[str, NatureCenter]:
    return {
        "silver_peaks_basecamp": NatureCenter(
            "silver_peaks_basecamp",
            BilingualText("Silver Peaks Basecamp", "کمپ اصلی قله‌های نقره‌ای"),
            "silver_peaks",
            60,
            "peaks_adventure_pass",
        ),
        "whispering_forest_hub": NatureCenter(
            "whispering_forest_hub",
            BilingualText("Whispering Forest Eco Hub", "مرکز اکوتوریسم جنگل زمزمه‌گر"),
            "golden_valley",
            50,
            "valley_heritage_ride",
        ),
    }


def _default_guides() -> Dict[str, NatureGuide]:
    return {
        "guide_arash": NatureGuide("guide_arash", "Arash Kiani", "mountaineering", money("55.00"), ["fa", "en"]),
        "guide_maya": NatureGuide("guide_maya", "Maya Patel", "group_ecotourism", money("40.00"), ["en"]),
        "guide_tobi": NatureGuide("guide_tobi", "Tobi Lind", "skiing", money("60.00"), ["en", "fa"]),
    }


def _default_activities() -> Dict[str, NatureActivity]:
    items = [
        NatureActivity("mountaineering", BilingualText("Mountaineering", "کوهنوردی"), "silver_peaks_basecamp", ["spring", "summer", "autumn"], ["boots", "backpack", "jacket"], money("35.00"), money("25.00"), "elite", ["storm", "snow"]),
        NatureActivity("hiking", BilingualText("Hiking", "کوهپیمایی"), "whispering_forest_hub", ["spring", "summer", "autumn"], ["trail_boots", "daypack"], money("15.00"), money("10.00"), "beginner", ["storm"]),
        NatureActivity("forest_trails", BilingualText("Forest Trails", "مسیرهای جنگلی"), "whispering_forest_hub", ["spring", "summer", "autumn"], ["trail_shoes", "compass"], money("12.00"), money("6.00"), "beginner", ["storm"]),
        NatureActivity("camping", BilingualText("Camping", "کمپینگ"), "whispering_forest_hub", ["spring", "summer", "autumn"], ["tent", "sleeping_bag", "lantern"], money("28.00"), money("22.00"), "intermediate", ["storm"]),
        NatureActivity("group_ecotourism", BilingualText("Group Ecotourism", "اکوتوریسم گروهی"), "whispering_forest_hub", ["spring", "summer", "autumn", "winter"], ["binoculars", "eco_map"], money("22.00"), money("8.00"), "beginner", ["storm"]),
        NatureActivity("skiing", BilingualText("Skiing", "اسکی"), "silver_peaks_basecamp", ["winter"], ["skis", "poles", "helmet"], money("45.00"), money("32.00"), "intermediate", ["storm"]),
        NatureActivity("snowboarding", BilingualText("Snowboarding", "اسنوبرد"), "silver_peaks_basecamp", ["winter"], ["snowboard", "boots", "helmet"], money("45.00"), money("30.00"), "intermediate", ["storm"]),
        NatureActivity("mountain_biking", BilingualText("Mountain Biking", "دوچرخه‌سواری کوهستان"), "silver_peaks_basecamp", ["spring", "summer", "autumn"], ["mtb_bike", "helmet", "gloves"], money("30.00"), money("24.00"), "advanced", ["storm", "snow"]),
        NatureActivity("rock_climbing", BilingualText("Rock Climbing", "سنگ‌نوردی"), "silver_peaks_basecamp", ["spring", "summer", "autumn"], ["climbing_shoes", "helmet", "harness"], money("38.00"), money("26.00"), "advanced", ["storm", "wind"]),
        NatureActivity("adventure_trails", BilingualText("Adventure Trails", "مسیرهای ماجراجویی"), "silver_peaks_basecamp", ["spring", "summer", "autumn"], ["trail_pack", "boots"], money("25.00"), money("15.00"), "intermediate", ["storm"]),
    ]
    return {a.activity_id: a for a in items}


def _default_events() -> Dict[str, SeasonalNatureEvent]:
    return {
        "spring_bloom_trek": SeasonalNatureEvent(
            "spring_bloom_trek",
            BilingualText("Spring Bloom Eco Trek", "پیاده‌روی اکوتوریسم شکوفه‌های بهاری"),
            "group_ecotourism",
            "spring",
            money("35.00"),
            40,
        ),
        "winter_peaks_cup": SeasonalNatureEvent(
            "winter_peaks_cup",
            BilingualText("Winter Peaks Ski Festival", "جشنواره اسکی قله‌های زمستانی"),
            "skiing",
            "winter",
            money("65.00"),
            50,
        ),
    }


@dataclass
class MountainNatureModule:
    """Manages mountain/nature activities, guides, rentals, and seasonal events."""

    centers: Dict[str, NatureCenter] = field(default_factory=_default_centers)
    guides: Dict[str, NatureGuide] = field(default_factory=_default_guides)
    activities: Dict[str, NatureActivity] = field(default_factory=_default_activities)
    seasonal_events: Dict[str, SeasonalNatureEvent] = field(default_factory=_default_events)
    expedition_log: List[Dict[str, Any]] = field(default_factory=list)

    def get_activity(self, activity_id: str) -> NatureActivity:
        if activity_id not in self.activities:
            raise KeyError(f"Unknown mountain/nature activity: {activity_id}")
        return self.activities[activity_id]

    def calculate_cost(
        self,
        activity_id: str,
        rent_equipment: bool = True,
        guide_id: str | None = None,
        group_size: int = 1,
    ) -> Decimal:
        act = self.get_activity(activity_id)
        total = act.base_fee * max(1, group_size)
        if rent_equipment:
            total += act.equipment_rental_fee * max(1, group_size)
        if guide_id and guide_id in self.guides:
            total += self.guides[guide_id].daily_fee
        return money(total)

    def run_expedition(
        self,
        activity_id: str,
        character_id: str,
        season: str,
        rent_equipment: bool = True,
        guide_id: str | None = None,
        group_size: int = 1,
    ) -> Dict[str, Any]:
        act = self.get_activity(activity_id)
        center = self.centers[act.center_id]
        in_season = season in act.seasons
        cost = self.calculate_cost(activity_id, rent_equipment, guide_id, group_size)
        guide_bonus = 12 if guide_id and guide_id in self.guides else 0
        record = {
            "activity_id": activity_id,
            "character_id": character_id,
            "center_id": center.center_id,
            "region_id": center.region_id,
            "tourism_bundle_id": center.tourism_bundle_id,
            "season": season,
            "in_season": in_season,
            "group_size": group_size,
            "guide_id": guide_id,
            "cost": fmt_money(cost),
            "eco_score": min(100, 65 + guide_bonus + (10 if in_season else -10)),
        }
        self.expedition_log.append(record)
        return record

    def to_dict(self) -> Dict[str, Any]:
        return {
            "centers": {k: v.to_dict() for k, v in self.centers.items()},
            "guides": {k: v.to_dict() for k, v in self.guides.items()},
            "activities": {k: v.to_dict() for k, v in self.activities.items()},
            "seasonal_events": {k: v.to_dict() for k, v in self.seasonal_events.items()},
            "expedition_log": list(self.expedition_log),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MountainNatureModule":
        return cls(
            centers={k: NatureCenter.from_dict(v) for k, v in data.get("centers", {}).items()} or _default_centers(),
            guides={k: NatureGuide.from_dict(v) for k, v in data.get("guides", {}).items()} or _default_guides(),
            activities={k: NatureActivity.from_dict(v) for k, v in data.get("activities", {}).items()} or _default_activities(),
            seasonal_events={k: SeasonalNatureEvent.from_dict(v) for k, v in data.get("seasonal_events", {}).items()} or _default_events(),
            expedition_log=list(data.get("expedition_log", [])),
        )
