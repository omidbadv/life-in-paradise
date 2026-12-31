"""Section D: Equestrian — stables, horses, ownership, rentals, training, trails & upkeep."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .core import BilingualText, money, fmt_money


@dataclass
class Horse:
    horse_id: str
    name: str
    breed: str
    age: int
    stamina: int
    traits: List[str]
    owner_id: Optional[str]  # None => center-owned for rental
    daily_upkeep_cost: Decimal
    rental_rate_per_session: Decimal
    purchase_price: Decimal

    def __post_init__(self) -> None:
        self.daily_upkeep_cost = money(self.daily_upkeep_cost)
        self.rental_rate_per_session = money(self.rental_rate_per_session)
        self.purchase_price = money(self.purchase_price)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "horse_id": self.horse_id,
            "name": self.name,
            "breed": self.breed,
            "age": self.age,
            "stamina": self.stamina,
            "traits": list(self.traits),
            "owner_id": self.owner_id,
            "daily_upkeep_cost": fmt_money(self.daily_upkeep_cost),
            "rental_rate_per_session": fmt_money(self.rental_rate_per_session),
            "purchase_price": fmt_money(self.purchase_price),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Horse":
        return cls(
            horse_id=str(data["horse_id"]),
            name=str(data["name"]),
            breed=str(data["breed"]),
            age=int(data["age"]),
            stamina=int(data["stamina"]),
            traits=[str(t) for t in data.get("traits", [])],
            owner_id=data.get("owner_id"),
            daily_upkeep_cost=money(data["daily_upkeep_cost"]),
            rental_rate_per_session=money(data["rental_rate_per_session"]),
            purchase_price=money(data["purchase_price"]),
        )


@dataclass
class EquestrianCenter:
    center_id: str
    name: BilingualText
    region_id: str
    stables_count: int
    tourism_bundle_id: str
    riding_trails: List[str]
    boarding_fee_daily: Decimal

    def __post_init__(self) -> None:
        self.boarding_fee_daily = money(self.boarding_fee_daily)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "center_id": self.center_id,
            "name": self.name.to_dict(),
            "region_id": self.region_id,
            "stables_count": self.stables_count,
            "tourism_bundle_id": self.tourism_bundle_id,
            "riding_trails": list(self.riding_trails),
            "boarding_fee_daily": fmt_money(self.boarding_fee_daily),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EquestrianCenter":
        return cls(
            center_id=str(data["center_id"]),
            name=BilingualText.from_dict(data["name"]),
            region_id=str(data["region_id"]),
            stables_count=int(data["stables_count"]),
            tourism_bundle_id=str(data["tourism_bundle_id"]),
            riding_trails=[str(t) for t in data["riding_trails"]],
            boarding_fee_daily=money(data["boarding_fee_daily"]),
        )


@dataclass
class RidingInstructor:
    instructor_id: str
    name: str
    level: str  # beginner | advanced
    session_fee: Decimal

    def __post_init__(self) -> None:
        self.session_fee = money(self.session_fee)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instructor_id": self.instructor_id,
            "name": self.name,
            "level": self.level,
            "session_fee": fmt_money(self.session_fee),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RidingInstructor":
        return cls(
            instructor_id=str(data["instructor_id"]),
            name=str(data["name"]),
            level=str(data["level"]),
            session_fee=money(data["session_fee"]),
        )


def _default_centers() -> Dict[str, EquestrianCenter]:
    return {
        "golden_valley_stables": EquestrianCenter(
            "golden_valley_stables",
            BilingualText("Golden Valley Equestrian Center", "مرکز سوارکاری دره طلایی"),
            "golden_valley",
            18,
            "valley_heritage_ride",
            ["meadow_loop", "olive_ridge_trail", "heritage_river_path"],
            money("22.00"),
        )
    }


def _default_horses() -> Dict[str, Horse]:
    return {
        "horse_sahra": Horse("horse_sahra", "Sahra", "Arabian", 6, 92, ["agile", "calm"], None, money("18.00"), money("32.00"), money("4200.00")),
        "horse_rahad": Horse("horse_rahad", "Rahad", "Turkoman", 7, 96, ["fast", "endurance"], None, money("20.00"), money("38.00"), money("5100.00")),
        "horse_clover": Horse("horse_clover", "Clover", "Warmblood", 9, 84, ["steady", "beginner_friendly"], None, money("16.00"), money("26.00"), money("3300.00")),
    }


def _default_instructors() -> Dict[str, RidingInstructor]:
    return {
        "inst_nasrin": RidingInstructor("inst_nasrin", "Nasrin Hakimi", "beginner", money("28.00")),
        "inst_oliver": RidingInstructor("inst_oliver", "Oliver Grant", "advanced", money("48.00")),
    }


@dataclass
class EquestrianModule:
    """Manages stables, horses, ownership, classes, trails, care, gear & upkeep."""

    centers: Dict[str, EquestrianCenter] = field(default_factory=_default_centers)
    horses: Dict[str, Horse] = field(default_factory=_default_horses)
    instructors: Dict[str, RidingInstructor] = field(default_factory=_default_instructors)
    riding_gear_catalog: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "riding_helmet": money("12.00"),
            "leather_boots": money("15.00"),
            "saddle_pad": money("10.00"),
        }
    )
    care_service_prices: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "grooming": money("18.00"),
            "vet_checkup": money("55.00"),
            "shoeing": money("40.00"),
        }
    )
    activity_log: List[Dict[str, Any]] = field(default_factory=list)
    competition_results: List[Dict[str, Any]] = field(default_factory=list)

    def purchase_horse(self, horse_id: str, character_id: str) -> Decimal:
        horse = self.horses[horse_id]
        if horse.owner_id is not None:
            raise ValueError(f"Horse {horse_id} is already owned by {horse.owner_id}.")
        horse.owner_id = character_id
        self.activity_log.append(
            {"type": "purchase", "horse_id": horse_id, "owner_id": character_id, "price": fmt_money(horse.purchase_price)}
        )
        return horse.purchase_price

    def calculate_daily_upkeep(self, horse_id: str, center_id: str = "golden_valley_stables") -> Decimal:
        horse = self.horses[horse_id]
        center = self.centers[center_id]
        return money(horse.daily_upkeep_cost + center.boarding_fee_daily)

    def book_care_service(self, horse_id: str, service_name: str) -> Dict[str, Any]:
        if service_name not in self.care_service_prices:
            raise KeyError(f"Unknown horse care service: {service_name}")
        horse = self.horses[horse_id]
        price = self.care_service_prices[service_name]
        horse.stamina = min(100, horse.stamina + 8)
        entry = {"type": "care", "horse_id": horse_id, "service": service_name, "cost": fmt_money(price), "new_stamina": horse.stamina}
        self.activity_log.append(entry)
        return entry

    def run_riding_session(
        self,
        horse_id: str,
        character_id: str,
        session_type: str = "trail",  # beginner_class | advanced_class | daily_training | trail | competition
        center_id: str = "golden_valley_stables",
        instructor_id: Optional[str] = None,
        rent_gear: bool = True,
    ) -> Dict[str, Any]:
        horse = self.horses[horse_id]
        center = self.centers[center_id]
        cost = Decimal("0.00")
        if horse.owner_id != character_id:
            cost += horse.rental_rate_per_session
        if instructor_id and instructor_id in self.instructors:
            cost += self.instructors[instructor_id].session_fee
        if rent_gear:
            cost += sum(self.riding_gear_catalog.values(), Decimal("0.00"))
        if session_type == "competition":
            cost += money("30.00")

        horse.stamina = max(20, horse.stamina - 10)
        score = min(100, 50 + horse.stamina // 2 + (10 if instructor_id else 0))
        prize = money("180.00") if session_type == "competition" and score >= 80 else money("0.00")
        record = {
            "type": session_type,
            "horse_id": horse_id,
            "character_id": character_id,
            "center_id": center.center_id,
            "region_id": center.region_id,
            "tourism_bundle_id": center.tourism_bundle_id,
            "score": score,
            "cost": fmt_money(money(cost)),
            "prize_awarded": fmt_money(prize),
            "horse_stamina_after": horse.stamina,
        }
        self.activity_log.append(record)
        if session_type == "competition":
            self.competition_results.append(record)
        return record

    def to_dict(self) -> Dict[str, Any]:
        return {
            "centers": {k: v.to_dict() for k, v in self.centers.items()},
            "horses": {k: v.to_dict() for k, v in self.horses.items()},
            "instructors": {k: v.to_dict() for k, v in self.instructors.items()},
            "riding_gear_catalog": {k: fmt_money(v) for k, v in self.riding_gear_catalog.items()},
            "care_service_prices": {k: fmt_money(v) for k, v in self.care_service_prices.items()},
            "activity_log": list(self.activity_log),
            "competition_results": list(self.competition_results),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EquestrianModule":
        return cls(
            centers={k: EquestrianCenter.from_dict(v) for k, v in data.get("centers", {}).items()} or _default_centers(),
            horses={k: Horse.from_dict(v) for k, v in data.get("horses", {}).items()} or _default_horses(),
            instructors={k: RidingInstructor.from_dict(v) for k, v in data.get("instructors", {}).items()} or _default_instructors(),
            riding_gear_catalog={k: money(v) for k, v in data.get("riding_gear_catalog", {}).items()} or {
                "riding_helmet": money("12.00"),
                "leather_boots": money("15.00"),
                "saddle_pad": money("10.00"),
            },
            care_service_prices={k: money(v) for k, v in data.get("care_service_prices", {}).items()} or {
                "grooming": money("18.00"),
                "vet_checkup": money("55.00"),
                "shoeing": money("40.00"),
            },
            activity_log=list(data.get("activity_log", [])),
            competition_results=list(data.get("competition_results", [])),
        )
