"""Data models and JSON serialization for NPC profiles (schema_version = 1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SCHEMA_VERSION: int = 1

VALID_VEHICLES = ("none", "bicycle", "motorcycle", "car")
VALID_MOODS = ("happy", "calm", "neutral", "tired", "anxious", "stressed", "excited", "sad")
VALID_ACTIVITIES = (
    "idle",
    "working",
    "eating",
    "sleeping",
    "commuting",
    "socializing",
    "shopping",
    "seeking_shelter",
    "helping_citizens",
    "leisure",
)

PRONOUN_LABELS: Dict[str, Dict[str, str]] = {
    "he/him": {"en": "he/him", "fa": "او (مذکر)"},
    "she/her": {"en": "she/her", "fa": "او (مؤنث)"},
    "they/them": {"en": "they/them", "fa": "او (خنثی)"},
}

ACTIVITY_LABELS: Dict[str, Dict[str, str]] = {
    "idle": {"en": "idle", "fa": "بیکار"},
    "working": {"en": "working", "fa": "در حال کار"},
    "eating": {"en": "eating", "fa": "در حال غذا خوردن"},
    "sleeping": {"en": "sleeping/resting", "fa": "در حال استراحت و خواب"},
    "commuting": {"en": "commuting", "fa": "در حال رفت‌وآمد"},
    "socializing": {"en": "socializing", "fa": "در حال معاشرت"},
    "shopping": {"en": "shopping", "fa": "در حال خرید"},
    "seeking_shelter": {"en": "seeking shelter", "fa": "در حال پناه گرفتن"},
    "helping_citizens": {"en": "helping citizens", "fa": "در حال کمک به شهروندان"},
    "leisure": {"en": "enjoying leisure time", "fa": "در حال استراحت و تفریح"},
}

MOOD_LABELS: Dict[str, Dict[str, str]] = {
    "happy": {"en": "happy", "fa": "خوشحال"},
    "calm": {"en": "calm", "fa": "آرام"},
    "neutral": {"en": "neutral", "fa": "معمولی"},
    "tired": {"en": "tired", "fa": "خسته"},
    "anxious": {"en": "anxious", "fa": "نگران"},
    "stressed": {"en": "stressed", "fa": "تحت فشار"},
    "excited": {"en": "excited", "fa": "هیجان‌زده"},
    "sad": {"en": "sad", "fa": "ناراحت"},
}


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, float(value)))


def validate_schema_version(data: Dict[str, Any], expected: int = SCHEMA_VERSION) -> None:
    version = data.get("schema_version")
    if version != expected:
        raise ValueError(
            f"Unsupported schema_version: {version!r}. Expected {expected}."
        )


@dataclass
class LocationRef:
    """Location reference compatible with country_map/."""

    province_id: str
    province_name_fa: str
    province_name_en: str
    city_id: str
    city_name_fa: str
    city_name_en: str
    district_id: str
    district_name_fa: str
    district_name_en: str

    def format_name(self, lang: str = "fa") -> str:
        if lang == "en":
            return f"{self.district_name_en}, {self.city_name_en}, {self.province_name_en}"
        return f"{self.district_name_fa}، {self.city_name_fa}، {self.province_name_fa}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "province_id": self.province_id,
            "province_name_fa": self.province_name_fa,
            "province_name_en": self.province_name_en,
            "city_id": self.city_id,
            "city_name_fa": self.city_name_fa,
            "city_name_en": self.city_name_en,
            "district_id": self.district_id,
            "district_name_fa": self.district_name_fa,
            "district_name_en": self.district_name_en,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocationRef":
        return cls(**data)


@dataclass
class Needs:
    """Core NPC needs scaled from 0 (critical/empty) to 100 (fully satisfied)."""

    hunger: float = 75.0
    energy: float = 80.0
    social: float = 65.0
    safety: float = 90.0
    money: float = 60.0
    fun: float = 65.0

    def clamp_all(self) -> None:
        self.hunger = clamp(self.hunger)
        self.energy = clamp(self.energy)
        self.social = clamp(self.social)
        self.safety = clamp(self.safety)
        self.money = clamp(self.money)
        self.fun = clamp(self.fun)

    def apply_delta(self, **deltas: float) -> None:
        for key, delta in deltas.items():
            if hasattr(self, key):
                setattr(self, key, clamp(getattr(self, key) + delta))

    def most_urgent(self) -> tuple[str, float]:
        pairs = [
            ("safety", self.safety),
            ("hunger", self.hunger),
            ("energy", self.energy),
            ("money", self.money),
            ("social", self.social),
            ("fun", self.fun),
        ]
        return min(pairs, key=lambda item: item[1])

    def to_dict(self) -> Dict[str, float]:
        return {
            "hunger": round(self.hunger, 2),
            "energy": round(self.energy, 2),
            "social": round(self.social, 2),
            "safety": round(self.safety, 2),
            "money": round(self.money, 2),
            "fun": round(self.fun, 2),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Needs":
        obj = cls(
            hunger=float(data.get("hunger", 75.0)),
            energy=float(data.get("energy", 80.0)),
            social=float(data.get("social", 65.0)),
            safety=float(data.get("safety", 90.0)),
            money=float(data.get("money", 60.0)),
            fun=float(data.get("fun", 65.0)),
        )
        obj.clamp_all()
        return obj


@dataclass
class ScheduleSlot:
    """Hourly schedule block for an NPC's normal day."""

    start_hour: int
    end_hour: int
    activity: str
    location_type: str  # "home", "work", "city", "market"

    def contains(self, hour: float) -> bool:
        h = hour % 24.0
        if self.start_hour < self.end_hour:
            return self.start_hour <= h < self.end_hour
        return h >= self.start_hour or h < self.end_hour

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start_hour": self.start_hour,
            "end_hour": self.end_hour,
            "activity": self.activity,
            "location_type": self.location_type,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScheduleSlot":
        return cls(
            start_hour=int(data["start_hour"]),
            end_hour=int(data["end_hour"]),
            activity=str(data["activity"]),
            location_type=str(data.get("location_type", "city")),
        )


@dataclass
class RelationshipState:
    """Trust and familiarity toward the player or another NPC."""

    target_id: str
    trust: float = 0.0  # -100 to 100
    familiarity: float = 0.0  # 0 to 100
    last_interaction_hour: Optional[float] = None
    interaction_count: int = 0

    def update(self, trust_delta: float, familiarity_delta: float, hour: Optional[float] = None) -> None:
        self.trust = clamp(self.trust + trust_delta, -100.0, 100.0)
        self.familiarity = clamp(self.familiarity + familiarity_delta, 0.0, 100.0)
        self.interaction_count += 1
        if hour is not None:
            self.last_interaction_hour = hour

    def tier(self) -> str:
        if self.trust <= -30:
            return "wary"
        if self.familiarity < 10:
            return "stranger"
        if self.trust >= 60:
            return "close_friend"
        if self.trust >= 25:
            return "friend"
        return "acquaintance"

    def tier_label(self, lang: str = "fa") -> str:
        labels = {
            "wary": {"en": "wary", "fa": "محتاط و بی‌اعتماد"},
            "stranger": {"en": "stranger", "fa": "غریبه"},
            "acquaintance": {"en": "acquaintance", "fa": "آشنا"},
            "friend": {"en": "friend", "fa": "دوست"},
            "close_friend": {"en": "close friend", "fa": "دوست صمیمی"},
        }
        return labels[self.tier()].get(lang, labels[self.tier()]["en"])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": self.target_id,
            "trust": round(self.trust, 2),
            "familiarity": round(self.familiarity, 2),
            "last_interaction_hour": self.last_interaction_hour,
            "interaction_count": self.interaction_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RelationshipState":
        return cls(
            target_id=str(data["target_id"]),
            trust=float(data.get("trust", 0.0)),
            familiarity=float(data.get("familiarity", 0.0)),
            last_interaction_hour=data.get("last_interaction_hour"),
            interaction_count=int(data.get("interaction_count", 0)),
        )


@dataclass
class ActivityLogEntry:
    """Human-readable record of an autonomous decision or executed action."""

    hour: float
    action: str
    reason_fa: str
    reason_en: str
    aria_live: str = "polite"
    sound_event: Optional[str] = None

    def format_message(self, lang: str = "fa") -> str:
        return self.reason_fa if lang == "fa" else self.reason_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hour": round(self.hour, 2),
            "action": self.action,
            "reason_fa": self.reason_fa,
            "reason_en": self.reason_en,
            "aria_live": self.aria_live,
            "sound_event": self.sound_event,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ActivityLogEntry":
        return cls(
            hour=float(data["hour"]),
            action=str(data["action"]),
            reason_fa=str(data["reason_fa"]),
            reason_en=str(data["reason_en"]),
            aria_live=str(data.get("aria_live", "polite")),
            sound_event=data.get("sound_event"),
        )


@dataclass
class NPCProfile:
    """Complete bilingual NPC profile compatible with life-in-paradise modules."""

    npc_id: str
    full_name_fa: str
    full_name_en: str
    first_name_fa: str
    first_name_en: str
    last_name_fa: str
    last_name_en: str
    age: int
    pronouns: str
    home_location: LocationRef
    current_location: LocationRef
    work_location: LocationRef
    job_id: str
    job_title_fa: str
    job_title_en: str
    work_shift: Dict[str, int]
    personality: Dict[str, float]
    personality_tags: List[str]
    mood: str
    mood_score: float
    skills: Dict[str, int]
    daily_schedule: List[ScheduleSlot]
    finances: Dict[str, float]
    inventory: List[Dict[str, Any]]
    needs: Needs
    goals: List[Dict[str, str]]
    relationships: Dict[str, RelationshipState] = field(default_factory=dict)
    preferred_vehicle: str = "none"
    current_activity: str = "idle"
    current_action_remaining_hours: float = 0.0
    current_action_reason_fa: str = ""
    current_action_reason_en: str = ""
    activity_log: List[ActivityLogEntry] = field(default_factory=list)
    is_available: bool = True
    is_emergency_worker: bool = False
    schema_version: int = SCHEMA_VERSION

    def name(self, lang: str = "fa") -> str:
        return self.full_name_fa if lang == "fa" else self.full_name_en

    def job_title(self, lang: str = "fa") -> str:
        return self.job_title_fa if lang == "fa" else self.job_title_en

    def mood_label(self, lang: str = "fa") -> str:
        return MOOD_LABELS.get(self.mood, {"en": self.mood, "fa": self.mood}).get(lang, self.mood)

    def activity_label(self, lang: str = "fa") -> str:
        return ACTIVITY_LABELS.get(
            self.current_activity, {"en": self.current_activity, "fa": self.current_activity}
        ).get(lang, self.current_activity)

    def pronoun_label(self, lang: str = "fa") -> str:
        return PRONOUN_LABELS.get(self.pronouns, {"en": self.pronouns, "fa": self.pronouns}).get(lang, self.pronouns)

    def get_relationship(self, target_id: str) -> RelationshipState:
        if target_id not in self.relationships:
            self.relationships[target_id] = RelationshipState(target_id=target_id)
        return self.relationships[target_id]

    def get_scheduled_slot(self, hour: float) -> Optional[ScheduleSlot]:
        for slot in self.daily_schedule:
            if slot.contains(hour):
                return slot
        return None

    def update_mood_from_needs(self) -> None:
        avg_need = (
            self.needs.hunger * 0.22
            + self.needs.energy * 0.22
            + self.needs.safety * 0.24
            + self.needs.social * 0.12
            + self.needs.money * 0.10
            + self.needs.fun * 0.10
        )
        self.mood_score = clamp((avg_need - 50.0) * 2.0, -100.0, 100.0)
        if self.needs.safety < 35:
            self.mood = "anxious"
        elif self.needs.energy < 25:
            self.mood = "tired"
        elif self.mood_score >= 45:
            self.mood = "happy" if self.needs.fun >= 65 else "calm"
        elif self.mood_score >= 15:
            self.mood = "calm" if self.personality.get("calm", 0.5) >= 0.55 else "neutral"
        elif self.mood_score >= -15:
            self.mood = "neutral"
        elif self.mood_score >= -45:
            self.mood = "stressed"
        else:
            self.mood = "sad"

    def log_activity(
        self,
        hour: float,
        action: str,
        reason_fa: str,
        reason_en: str,
        aria_live: str = "polite",
        sound_event: Optional[str] = None,
        max_entries: int = 25,
    ) -> ActivityLogEntry:
        entry = ActivityLogEntry(
            hour=hour,
            action=action,
            reason_fa=reason_fa,
            reason_en=reason_en,
            aria_live=aria_live,
            sound_event=sound_event,
        )
        self.activity_log.append(entry)
        if len(self.activity_log) > max_entries:
            self.activity_log = self.activity_log[-max_entries:]
        return entry

    def inventory_count(self, category: str) -> int:
        return sum(int(item.get("qty", 0)) for item in self.inventory if item.get("category") == category)

    def consume_inventory_category(self, category: str, qty: int = 1) -> bool:
        for item in self.inventory:
            if item.get("category") == category and int(item.get("qty", 0)) >= qty:
                item["qty"] = int(item["qty"]) - qty
                if item["qty"] <= 0:
                    self.inventory.remove(item)
                return True
        return False

    def add_inventory_item(
        self, item_id: str, name_fa: str, name_en: str, qty: int = 1, category: str = "general"
    ) -> None:
        for item in self.inventory:
            if item.get("item_id") == item_id:
                item["qty"] = int(item.get("qty", 0)) + qty
                return
        self.inventory.append(
            {
                "item_id": item_id,
                "name_fa": name_fa,
                "name_en": name_en,
                "qty": qty,
                "category": category,
            }
        )

    def announce(self, lang: str = "fa") -> Dict[str, Any]:
        """Return a screen-reader-ready status announcement."""
        if lang == "en":
            text = (
                f"{self.full_name_en}, age {self.age}, {self.job_title_en} in "
                f"{self.current_location.format_name('en')}. "
                f"Currently {self.activity_label('en')} and feeling {self.mood_label('en')}."
            )
        else:
            text = (
                f"{self.full_name_fa}، {self.age} ساله، {self.job_title_fa} در "
                f"{self.current_location.format_name('fa')}. "
                f"در حال حاضر {self.activity_label('fa')} است و حال‌وهوایش {self.mood_label('fa')} است."
            )
        return {
            "text": text,
            "aria_live": "assertive" if self.current_activity in ("seeking_shelter", "helping_citizens") else "polite",
            "npc_id": self.npc_id,
            "lang": lang,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "npc_id": self.npc_id,
            "full_name_fa": self.full_name_fa,
            "full_name_en": self.full_name_en,
            "first_name_fa": self.first_name_fa,
            "first_name_en": self.first_name_en,
            "last_name_fa": self.last_name_fa,
            "last_name_en": self.last_name_en,
            "age": self.age,
            "pronouns": self.pronouns,
            "home_location": self.home_location.to_dict(),
            "current_location": self.current_location.to_dict(),
            "work_location": self.work_location.to_dict(),
            "job_id": self.job_id,
            "job_title_fa": self.job_title_fa,
            "job_title_en": self.job_title_en,
            "work_shift": dict(self.work_shift),
            "personality": {k: round(v, 3) for k, v in self.personality.items()},
            "personality_tags": list(self.personality_tags),
            "mood": self.mood,
            "mood_score": round(self.mood_score, 2),
            "skills": dict(self.skills),
            "daily_schedule": [slot.to_dict() for slot in self.daily_schedule],
            "finances": {k: round(float(v), 2) for k, v in self.finances.items()},
            "inventory": [dict(item) for item in self.inventory],
            "needs": self.needs.to_dict(),
            "goals": [dict(g) for g in self.goals],
            "relationships": {k: v.to_dict() for k, v in self.relationships.items()},
            "preferred_vehicle": self.preferred_vehicle,
            "current_activity": self.current_activity,
            "current_action_remaining_hours": round(self.current_action_remaining_hours, 2),
            "current_action_reason_fa": self.current_action_reason_fa,
            "current_action_reason_en": self.current_action_reason_en,
            "activity_log": [entry.to_dict() for entry in self.activity_log],
            "is_available": self.is_available,
            "is_emergency_worker": self.is_emergency_worker,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCProfile":
        validate_schema_version(data, SCHEMA_VERSION)
        relationships = {
            k: RelationshipState.from_dict(v)
            for k, v in data.get("relationships", {}).items()
        }
        return cls(
            npc_id=str(data["npc_id"]),
            full_name_fa=str(data["full_name_fa"]),
            full_name_en=str(data["full_name_en"]),
            first_name_fa=str(data["first_name_fa"]),
            first_name_en=str(data["first_name_en"]),
            last_name_fa=str(data["last_name_fa"]),
            last_name_en=str(data["last_name_en"]),
            age=int(data["age"]),
            pronouns=str(data["pronouns"]),
            home_location=LocationRef.from_dict(data["home_location"]),
            current_location=LocationRef.from_dict(data["current_location"]),
            work_location=LocationRef.from_dict(data["work_location"]),
            job_id=str(data["job_id"]),
            job_title_fa=str(data["job_title_fa"]),
            job_title_en=str(data["job_title_en"]),
            work_shift=dict(data["work_shift"]),
            personality={k: float(v) for k, v in data["personality"].items()},
            personality_tags=list(data.get("personality_tags", [])),
            mood=str(data.get("mood", "neutral")),
            mood_score=float(data.get("mood_score", 0.0)),
            skills={k: int(v) for k, v in data.get("skills", {}).items()},
            daily_schedule=[ScheduleSlot.from_dict(s) for s in data.get("daily_schedule", [])],
            finances={k: float(v) for k, v in data.get("finances", {}).items()},
            inventory=[dict(item) for item in data.get("inventory", [])],
            needs=Needs.from_dict(data.get("needs", {})),
            goals=[dict(g) for g in data.get("goals", [])],
            relationships=relationships,
            preferred_vehicle=str(data.get("preferred_vehicle", "none")),
            current_activity=str(data.get("current_activity", "idle")),
            current_action_remaining_hours=float(data.get("current_action_remaining_hours", 0.0)),
            current_action_reason_fa=str(data.get("current_action_reason_fa", "")),
            current_action_reason_en=str(data.get("current_action_reason_en", "")),
            activity_log=[ActivityLogEntry.from_dict(e) for e in data.get("activity_log", [])],
            is_available=bool(data.get("is_available", True)),
            is_emergency_worker=bool(data.get("is_emergency_worker", False)),
            schema_version=SCHEMA_VERSION,
        )
