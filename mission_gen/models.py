"""Core data models for Life in Paradise Procedural Mission Generator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

SCHEMA_VERSION: int = 1

Language = Literal["fa", "en"]
AriaPoliteness = Literal["polite", "assertive"]


class MissionCategory(str, Enum):
    DELIVERY = "delivery"
    TRANSIT_SHIFT = "transit_shift"
    EMERGENCY = "emergency"
    CAREER_TASK = "career_task"
    EXPLORATION = "exploration"
    DRIVING_CHALLENGE = "driving_challenge"
    SOCIAL_HELP = "social_help"
    WEATHER_RESPONSE = "weather_response"


class MissionStatus(str, Enum):
    AVAILABLE = "available"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass
class MissionAnnouncement:
    """Screen-reader-ready aria-live payload with sound_gen event key."""

    text: str
    lang: Language = "fa"
    politeness: AriaPoliteness = "polite"
    role: str = "status"
    sound_key: Optional[str] = None
    mission_id: Optional[str] = None
    event_type: str = "update"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionAnnouncement":
        return cls(
            text=str(data["text"]),
            lang=data.get("lang", "fa"),
            politeness=data.get("politeness", "polite"),
            role=str(data.get("role", "status")),
            sound_key=data.get("sound_key"),
            mission_id=data.get("mission_id"),
            event_type=str(data.get("event_type", "update")),
        )


@dataclass
class WorldContext:
    """Unified context adapter populated from character_creator, country_map, weather_time, jobs_sim, driving_sim."""

    character_id: str = "guest"
    character_level: int = 1
    career_id: str = "courier"
    vehicle_type: str = "none"
    skills: Dict[str, int] = field(default_factory=dict)
    province_id: str = "central"
    city_id: str = "paradise_capital"
    city_name_fa: str = "بهشت‌شهر"
    city_name_en: str = "Paradise Capital"
    climate_zone: str = "temperate"
    time_of_day: str = "morning"  # morning | afternoon | evening | night
    weather_condition: str = "clear"  # clear | rain | storm | snow | heatwave | fog | dust
    weather_alert: bool = False
    day_index: int = 1
    language: Language = "fa"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorldContext":
        return cls(
            character_id=str(data.get("character_id", "guest")),
            character_level=int(data.get("character_level", 1)),
            career_id=str(data.get("career_id", "courier")),
            vehicle_type=str(data.get("vehicle_type", "none")),
            skills={str(k): int(v) for k, v in data.get("skills", {}).items()},
            province_id=str(data.get("province_id", "central")),
            city_id=str(data.get("city_id", "paradise_capital")),
            city_name_fa=str(data.get("city_name_fa", "بهشت‌شهر")),
            city_name_en=str(data.get("city_name_en", "Paradise Capital")),
            climate_zone=str(data.get("climate_zone", "temperate")),
            time_of_day=str(data.get("time_of_day", "morning")),
            weather_condition=str(data.get("weather_condition", "clear")),
            weather_alert=bool(data.get("weather_alert", False)),
            day_index=int(data.get("day_index", 1)),
            language=data.get("language", "fa"),
        )


@dataclass
class Objective:
    """Single step within a multi-step mission."""

    objective_id: str
    title_fa: str
    title_en: str
    target_count: int = 1
    current_count: int = 0
    optional: bool = False
    completed: bool = False
    sound_key: str = "objective_step"

    def title(self, lang: Language = "fa") -> str:
        return self.title_fa if lang == "fa" else self.title_en

    def advance(self, amount: int = 1) -> bool:
        """Advance progress; return True if this call newly completed the objective."""
        if self.completed:
            return False
        self.current_count = min(self.target_count, self.current_count + max(1, int(amount)))
        if self.current_count >= self.target_count:
            self.completed = True
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Objective":
        return cls(
            objective_id=str(data["objective_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            target_count=int(data.get("target_count", 1)),
            current_count=int(data.get("current_count", 0)),
            optional=bool(data.get("optional", False)),
            completed=bool(data.get("completed", False)),
            sound_key=str(data.get("sound_key", "objective_step")),
        )


@dataclass
class RewardBundle:
    """Base or bonus mission rewards."""

    xp: int = 0
    money: int = 0
    reputation: int = 0

    def add(self, other: "RewardBundle") -> "RewardBundle":
        return RewardBundle(
            xp=self.xp + other.xp,
            money=self.money + other.money,
            reputation=self.reputation + other.reputation,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RewardBundle":
        return cls(
            xp=int(data.get("xp", 0)),
            money=int(data.get("money", 0)),
            reputation=int(data.get("reputation", 0)),
        )


@dataclass
class BranchBonus:
    """Conditional branching bonus reward triggered during or at completion of a mission."""

    bonus_id: str
    trigger_key: str  # e.g., "time_remaining_half", "no_damage", "all_optional"
    label_fa: str
    label_en: str
    reward: RewardBundle
    unlocked: bool = False

    def label(self, lang: Language = "fa") -> str:
        return self.label_fa if lang == "fa" else self.label_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bonus_id": self.bonus_id,
            "trigger_key": self.trigger_key,
            "label_fa": self.label_fa,
            "label_en": self.label_en,
            "reward": self.reward.to_dict(),
            "unlocked": self.unlocked,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BranchBonus":
        return cls(
            bonus_id=str(data["bonus_id"]),
            trigger_key=str(data["trigger_key"]),
            label_fa=str(data["label_fa"]),
            label_en=str(data["label_en"]),
            reward=RewardBundle.from_dict(data["reward"]),
            unlocked=bool(data.get("unlocked", False)),
        )


@dataclass
class FailureCondition:
    """Failure or expiry rule for a mission."""

    condition_id: str
    rule_type: str  # "timer_expired" | "too_many_mistakes" | "vehicle_disabled" | "stress_overload"
    threshold: int
    description_fa: str
    description_en: str

    def description(self, lang: Language = "fa") -> str:
        return self.description_fa if lang == "fa" else self.description_en

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FailureCondition":
        return cls(
            condition_id=str(data["condition_id"]),
            rule_type=str(data["rule_type"]),
            threshold=int(data.get("threshold", 1)),
            description_fa=str(data["description_fa"]),
            description_en=str(data["description_en"]),
        )


@dataclass
class Mission:
    """Procedural mission instance with full bilingual accessibility metadata."""

    mission_id: str
    category: MissionCategory
    title_fa: str
    title_en: str
    briefing_fa: str
    briefing_en: str
    province_id: str
    city_id: str
    city_name_fa: str
    city_name_en: str
    difficulty: int  # 1..5
    recommended_skill: str
    required_vehicle: str  # "none" | "bicycle" | "motorcycle" | "car" | "any"
    time_of_day: str
    weather_condition: str
    time_limit_minutes: int
    elapsed_minutes: int = 0
    mistakes: int = 0
    status: MissionStatus = MissionStatus.AVAILABLE
    objectives: List[Objective] = field(default_factory=list)
    rewards: RewardBundle = field(default_factory=RewardBundle)
    branch_bonuses: List[BranchBonus] = field(default_factory=list)
    failure_conditions: List[FailureCondition] = field(default_factory=list)
    sound_keys: Dict[str, str] = field(default_factory=dict)
    arc_id: Optional[str] = None
    arc_step: Optional[int] = None
    next_mission_id: Optional[str] = None
    seed: int = 0
    schema_version: int = SCHEMA_VERSION

    def title(self, lang: Language = "fa") -> str:
        return self.title_fa if lang == "fa" else self.title_en

    def briefing(self, lang: Language = "fa") -> str:
        return self.briefing_fa if lang == "fa" else self.briefing_en

    def remaining_minutes(self) -> int:
        return max(0, self.time_limit_minutes - self.elapsed_minutes)

    def required_objectives_done(self) -> bool:
        req = [o for o in self.objectives if not o.optional]
        return all(o.completed for o in req) if req else True

    def optional_objectives_done(self) -> bool:
        opt = [o for o in self.objectives if o.optional]
        return bool(opt) and all(o.completed for o in opt)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "mission_id": self.mission_id,
            "category": self.category.value,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "briefing_fa": self.briefing_fa,
            "briefing_en": self.briefing_en,
            "province_id": self.province_id,
            "city_id": self.city_id,
            "city_name_fa": self.city_name_fa,
            "city_name_en": self.city_name_en,
            "difficulty": self.difficulty,
            "recommended_skill": self.recommended_skill,
            "required_vehicle": self.required_vehicle,
            "time_of_day": self.time_of_day,
            "weather_condition": self.weather_condition,
            "time_limit_minutes": self.time_limit_minutes,
            "elapsed_minutes": self.elapsed_minutes,
            "mistakes": self.mistakes,
            "status": self.status.value,
            "objectives": [o.to_dict() for o in self.objectives],
            "rewards": self.rewards.to_dict(),
            "branch_bonuses": [b.to_dict() for b in self.branch_bonuses],
            "failure_conditions": [f.to_dict() for f in self.failure_conditions],
            "sound_keys": dict(self.sound_keys),
            "arc_id": self.arc_id,
            "arc_step": self.arc_step,
            "next_mission_id": self.next_mission_id,
            "seed": self.seed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Mission":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported mission schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        return cls(
            mission_id=str(data["mission_id"]),
            category=MissionCategory(data["category"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            briefing_fa=str(data["briefing_fa"]),
            briefing_en=str(data["briefing_en"]),
            province_id=str(data["province_id"]),
            city_id=str(data["city_id"]),
            city_name_fa=str(data["city_name_fa"]),
            city_name_en=str(data["city_name_en"]),
            difficulty=int(data["difficulty"]),
            recommended_skill=str(data["recommended_skill"]),
            required_vehicle=str(data.get("required_vehicle", "any")),
            time_of_day=str(data.get("time_of_day", "morning")),
            weather_condition=str(data.get("weather_condition", "clear")),
            time_limit_minutes=int(data.get("time_limit_minutes", 30)),
            elapsed_minutes=int(data.get("elapsed_minutes", 0)),
            mistakes=int(data.get("mistakes", 0)),
            status=MissionStatus(data.get("status", "available")),
            objectives=[Objective.from_dict(o) for o in data.get("objectives", [])],
            rewards=RewardBundle.from_dict(data.get("rewards", {})),
            branch_bonuses=[BranchBonus.from_dict(b) for b in data.get("branch_bonuses", [])],
            failure_conditions=[FailureCondition.from_dict(f) for f in data.get("failure_conditions", [])],
            sound_keys={str(k): str(v) for k, v in data.get("sound_keys", {}).items()},
            arc_id=data.get("arc_id"),
            arc_step=data.get("arc_step"),
            next_mission_id=data.get("next_mission_id"),
            seed=int(data.get("seed", 0)),
            schema_version=version,
        )


@dataclass
class StoryArc:
    """Chained multi-mission story arc."""

    arc_id: str
    title_fa: str
    title_en: str
    description_fa: str
    description_en: str
    missions: List[Mission] = field(default_factory=list)
    current_step_index: int = 0
    completed: bool = False
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "arc_id": self.arc_id,
            "title_fa": self.title_fa,
            "title_en": self.title_en,
            "description_fa": self.description_fa,
            "description_en": self.description_en,
            "missions": [m.to_dict() for m in self.missions],
            "current_step_index": self.current_step_index,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryArc":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported story_arc schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        return cls(
            arc_id=str(data["arc_id"]),
            title_fa=str(data["title_fa"]),
            title_en=str(data["title_en"]),
            description_fa=str(data["description_fa"]),
            description_en=str(data["description_en"]),
            missions=[Mission.from_dict(m) for m in data.get("missions", [])],
            current_step_index=int(data.get("current_step_index", 0)),
            completed=bool(data.get("completed", False)),
            schema_version=version,
        )


@dataclass
class DailyMissionBoard:
    """Daily generated board of missions tailored to a player's current day and city."""

    board_id: str
    day_index: int
    city_id: str
    seed: int
    missions: List[Mission] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "board_id": self.board_id,
            "day_index": self.day_index,
            "city_id": self.city_id,
            "seed": self.seed,
            "missions": [m.to_dict() for m in self.missions],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DailyMissionBoard":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported daily_board schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        return cls(
            board_id=str(data["board_id"]),
            day_index=int(data["day_index"]),
            city_id=str(data["city_id"]),
            seed=int(data["seed"]),
            missions=[Mission.from_dict(m) for m in data.get("missions", [])],
            schema_version=version,
        )
