"""Section B: Water Sports — coastal centers, coaches, rentals, lessons & races."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping

from .core import BilingualText, money, fmt_money


@dataclass
class CoastalCenter:
    center_id: str
    name: BilingualText
    region_id: str
    capacity: int
    available_activities: List[str]
    tourism_bundle_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "region_id": self.region_id,
            "capacity": self.capacity,
            "available_activities": list(self.available_activities),
            "tourism_bundle_id": self.tourism_bundle_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CoastalCenter":
        return cls(
            center_id=str(data["center_id"]),
            name=BilingualText.from_dict(data["name"]),
            region_id=str(data["region_id"]),
            capacity=int(data["capacity"]),
            available_activities=[str(a) for a in data["available_activities"]],
            tourism_bundle_id=str(data["tourism_bundle_id"]),
        )


@dataclass
class WaterCoach:
    coach_id: str
    name: str
    specialty: str
    hourly_rate: Decimal
    rating: int

    def __post_init__(self) -> None:
        self.hourly_rate = money(self.hourly_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "coach_id": self.coach_id,
            "name": self.name,
            "specialty": self.specialty,
            "hourly_rate": fmt_money(self.hourly_rate),
            "rating": self.rating,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WaterCoach":
        return cls(
            coach_id=str(data["coach_id"]),
            name=str(data["name"]),
            specialty=str(data["specialty"]),
            hourly_rate=money(data["hourly_rate"]),
            rating=int(data["rating"]),
        )


@dataclass
class WaterActivity:
    activity_id: str
    name: BilingualText
    activity_type: str  # recreation | competition | lesson | race
    center_id: str
    equipment: List[str]
    session_fee: Decimal
    equipment_rental_fee: Decimal
    weather_blocked_by: List[str]
    safe_game_note: str = ""

    def __post_init__(self) -> None:
        self.session_fee = money(self.session_fee)
        self.equipment_rental_fee = money(self.equipment_rental_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "activity_id": self.activity_id,
            "name": self.name.to_dict(),
            "activity_type": self.activity_type,
            "center_id": self.center_id,
            "equipment": list(self.equipment),
            "session_fee": fmt_money(self.session_fee),
            "equipment_rental_fee": fmt_money(self.equipment_rental_fee),
            "weather_blocked_by": list(self.weather_blocked_by),
            "safe_game_note": self.safe_game_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WaterActivity":
        return cls(
            activity_id=str(data["activity_id"]),
            name=BilingualText.from_dict(data["name"]),
            activity_type=str(data["activity_type"]),
            center_id=str(data["center_id"]),
            equipment=[str(e) for e in data["equipment"]],
            session_fee=money(data["session_fee"]),
            equipment_rental_fee=money(data["equipment_rental_fee"]),
            weather_blocked_by=[str(w) for w in data.get("weather_blocked_by", [])],
            safe_game_note=str(data.get("safe_game_note", "")),
        )


def _default_centers() -> Dict[str, CoastalCenter]:
    return {
        "emerald_bay_center": CoastalCenter(
            center_id="emerald_bay_center",
            name=BilingualText("Emerald Bay Coastal Center", "مرکز ساحلی خلیج زمرد"),
            region_id="emerald_coast",
            capacity=45,
            available_activities=[
                "recreational_swimming", "competitive_swimming", "water_polo",
                "rowing", "kayaking", "sailing", "surfing",
                "recreational_diving", "water_skiing", "paddling",
                "boating_races", "water_sports_instruction",
            ],
            tourism_bundle_id="eco_coast_day",
        ),
        "azure_lagoon_marina": CoastalCenter(
            center_id="azure_lagoon_marina",
            name=BilingualText("Azure Lagoon Marina", "مارینای تالاب لاجوردی"),
            region_id="emerald_coast",
            capacity=30,
            available_activities=["sailing", "kayaking", "paddling", "boating_races"],
            tourism_bundle_id="eco_coast_day",
        ),
    }


def _default_coaches() -> Dict[str, WaterCoach]:
    return {
        "coach_darya": WaterCoach("coach_darya", "Darya Moradi", "kayaking", money("35.00"), 92),
        "coach_lucas": WaterCoach("coach_lucas", "Lucas Rivera", "sailing", money("45.00"), 95),
        "coach_sara": WaterCoach("coach_sara", "Sara Nouri", "surfing", money("40.00"), 89),
    }


def _default_activities() -> Dict[str, WaterActivity]:
    items = [
        WaterActivity("recreational_swimming", BilingualText("Recreational Swimming", "شنای تفریحی"), "recreation", "emerald_bay_center", ["swimsuit", "goggles"], money("10.00"), money("5.00"), ["storm"]),
        WaterActivity("competitive_swimming", BilingualText("Competitive Swimming", "شنای رقابتی"), "competition", "emerald_bay_center", ["racing_suit", "goggles", "cap"], money("22.00"), money("8.00"), ["storm"]),
        WaterActivity("water_polo", BilingualText("Water Polo", "واترپلو"), "competition", "emerald_bay_center", ["polo_cap", "water_ball"], money("24.00"), money("9.00"), ["storm"]),
        WaterActivity("rowing", BilingualText("Rowing", "قایقرانی روئینگ"), "competition", "emerald_bay_center", ["oar_set", "life_vest", "shell_boat"], money("28.00"), money("18.00"), ["storm", "wind"]),
        WaterActivity("kayaking", BilingualText("Kayaking", "کایاک‌سواری"), "recreation", "emerald_bay_center", ["kayak", "paddle", "life_vest"], money("26.00"), money("20.00"), ["storm", "wind"]),
        WaterActivity("sailing", BilingualText("Sailing", "بادبانی"), "recreation", "azure_lagoon_marina", ["sailboat", "life_vest", "harness"], money("40.00"), money("35.00"), ["storm", "wind"]),
        WaterActivity("surfing", BilingualText("Surfing", "موج‌سواری"), "recreation", "emerald_bay_center", ["surfboard", "rash_guard"], money("25.00"), money("22.00"), ["storm"]),
        WaterActivity("recreational_diving", BilingualText("Recreational Reef Diving (Game)", "غواصی تفریحی صخره مرجانی"), "recreation", "emerald_bay_center", ["game_snorkel_kit", "fins"], money("45.00"), money("28.00"), ["storm", "wind"], safe_game_note="Fictional shallow reef score-collection rules only; zero real-world diving instructions."),
        WaterActivity("water_skiing", BilingualText("Water Skiing", "اسکی روی آب"), "recreation", "emerald_bay_center", ["water_skis", "tow_vest"], money("38.00"), money("24.00"), ["storm", "wind"]),
        WaterActivity("paddling", BilingualText("Stand-Up Paddling", "پدل‌بورد"), "recreation", "azure_lagoon_marina", ["paddle_board", "paddle", "life_vest"], money("20.00"), money("16.00"), ["storm", "wind"]),
        WaterActivity("boating_races", BilingualText("Boating Races", "مسابقات قایقرانی"), "race", "azure_lagoon_marina", ["race_boat", "life_vest"], money("50.00"), money("30.00"), ["storm", "wind"]),
        WaterActivity("water_sports_instruction", BilingualText("Water Sports Instruction", "آموزش ورزش‌های آبی"), "lesson", "emerald_bay_center", ["training_kit", "life_vest"], money("32.00"), money("12.00"), ["storm"]),
    ]
    return {a.activity_id: a for a in items}


@dataclass
class WaterSportsModule:
    """Manages water sports, coastal centers, specialist coaches, and rentals."""

    centers: Dict[str, CoastalCenter] = field(default_factory=_default_centers)
    coaches: Dict[str, WaterCoach] = field(default_factory=_default_coaches)
    activities: Dict[str, WaterActivity] = field(default_factory=_default_activities)
    rental_log: List[Dict[str, Any]] = field(default_factory=list)
    session_log: List[Dict[str, Any]] = field(default_factory=list)

    def get_activity(self, activity_id: str) -> WaterActivity:
        if activity_id not in self.activities:
            raise KeyError(f"Unknown water activity: {activity_id}")
        return self.activities[activity_id]

    def calculate_cost(
        self,
        activity_id: str,
        rent_equipment: bool = True,
        coach_id: str | None = None,
        hours: int = 1,
    ) -> Decimal:
        act = self.get_activity(activity_id)
        total = act.session_fee * hours
        if rent_equipment:
            total += act.equipment_rental_fee
        if coach_id and coach_id in self.coaches:
            total += self.coaches[coach_id].hourly_rate * hours
        return money(total)

    def record_rental(self, character_id: str, activity_id: str, hours: int = 1) -> Dict[str, Any]:
        act = self.get_activity(activity_id)
        cost = money(act.equipment_rental_fee * max(1, hours))
        entry = {
            "character_id": character_id,
            "activity_id": activity_id,
            "equipment": list(act.equipment),
            "hours": hours,
            "rental_cost": fmt_money(cost),
        }
        self.rental_log.append(entry)
        return entry

    def run_session(
        self,
        activity_id: str,
        character_id: str,
        skill_level: int,
        rent_equipment: bool = True,
        coach_id: str | None = None,
        hours: int = 1,
    ) -> Dict[str, Any]:
        act = self.get_activity(activity_id)
        center = self.centers[act.center_id]
        cost = self.calculate_cost(activity_id, rent_equipment, coach_id, hours)
        coach_bonus = 10 if coach_id and coach_id in self.coaches else 0
        performance_score = min(100, int(skill_level * 0.8 + coach_bonus + hours * 4))
        result = {
            "activity_id": activity_id,
            "character_id": character_id,
            "center_id": center.center_id,
            "region_id": center.region_id,
            "tourism_bundle_id": center.tourism_bundle_id,
            "performance_score": performance_score,
            "cost": fmt_money(cost),
            "xp_earned": 18 + (coach_bonus // 2),
        }
        if rent_equipment:
            self.record_rental(character_id, activity_id, hours)
        self.session_log.append(result)
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "centers": {k: v.to_dict() for k, v in self.centers.items()},
            "coaches": {k: v.to_dict() for k, v in self.coaches.items()},
            "activities": {k: v.to_dict() for k, v in self.activities.items()},
            "rental_log": list(self.rental_log),
            "session_log": list(self.session_log),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WaterSportsModule":
        return cls(
            centers={k: CoastalCenter.from_dict(v) for k, v in data.get("centers", {}).items()} or _default_centers(),
            coaches={k: WaterCoach.from_dict(v) for k, v in data.get("coaches", {}).items()} or _default_coaches(),
            activities={k: WaterActivity.from_dict(v) for k, v in data.get("activities", {}).items()} or _default_activities(),
            rental_log=list(data.get("rental_log", [])),
            session_log=list(data.get("session_log", [])),
        )
