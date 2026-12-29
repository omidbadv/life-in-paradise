"""Core data models for Life in Paradise Character Creator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Literal, Optional

SCHEMA_VERSION: int = 1

Language = Literal["fa", "en"]
Verbosity = Literal["brief", "detailed"]
AudioCueLevel = Literal["off", "low", "normal", "high"]
PacePreference = Literal["relaxed", "standard", "brisk"]
VehicleType = Literal["none", "bicycle", "motorcycle", "car"]
AriaPoliteness = Literal["polite", "assertive"]

SKILL_KEYS: tuple[str, ...] = (
    "driving",
    "stamina",
    "communication",
    "medical",
    "engineering",
    "cooking",
    "coding",
    "navigation",
    "finance",
)


@dataclass
class AriaAnnouncement:
    """Structured screen-reader announcement compatible with aria-live regions."""

    text: str
    lang: Language = "fa"
    politeness: AriaPoliteness = "polite"
    role: str = "status"
    sound_key: Optional[str] = None
    category: str = "character_creator"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AriaAnnouncement":
        return cls(
            text=str(data["text"]),
            lang=data.get("lang", "fa"),
            politeness=data.get("politeness", "polite"),
            role=str(data.get("role", "status")),
            sound_key=data.get("sound_key"),
            category=str(data.get("category", "character_creator")),
        )


@dataclass
class ValidationErrorItem:
    """Localized validation error with machine-readable code and field target."""

    code: str
    field: str
    message_fa: str
    message_en: str

    def message(self, lang: Language = "fa") -> str:
        return self.message_fa if lang == "fa" else self.message_en

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AccessibilityProfile:
    """User accessibility preferences carried into gameplay and UI modules."""

    language: Language = "fa"
    verbosity: Verbosity = "detailed"
    audio_cue_level: AudioCueLevel = "normal"
    auto_navigation_hints: bool = True
    pace: PacePreference = "standard"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilityProfile":
        return cls(
            language=data.get("language", "fa"),
            verbosity=data.get("verbosity", "detailed"),
            audio_cue_level=data.get("audio_cue_level", "normal"),
            auto_navigation_hints=bool(data.get("auto_navigation_hints", True)),
            pace=data.get("pace", "standard"),
        )


@dataclass
class IdentityProfile:
    """Character identity details."""

    name: str = ""
    pronoun_id: str = "neutral"
    age: int = 24
    bio: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IdentityProfile":
        return cls(
            name=str(data.get("name", "")),
            pronoun_id=str(data.get("pronoun_id", "neutral")),
            age=int(data.get("age", 24)),
            bio=str(data.get("bio", "")),
        )


@dataclass
class LocationRef:
    """Starting location reference compatible with country_map/."""

    province_id: str
    province_name_fa: str
    province_name_en: str
    city_id: str
    city_name_fa: str
    city_name_en: str
    climate_zone: str

    def display_province(self, lang: Language = "fa") -> str:
        return self.province_name_fa if lang == "fa" else self.province_name_en

    def display_city(self, lang: Language = "fa") -> str:
        return self.city_name_fa if lang == "fa" else self.city_name_en

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocationRef":
        return cls(
            province_id=str(data["province_id"]),
            province_name_fa=str(data["province_name_fa"]),
            province_name_en=str(data["province_name_en"]),
            city_id=str(data["city_id"]),
            city_name_fa=str(data["city_name_fa"]),
            city_name_en=str(data["city_name_en"]),
            climate_zone=str(data.get("climate_zone", "temperate")),
        )


@dataclass
class VehicleChoice:
    """Starter vehicle selection compatible with driving_sim/."""

    vehicle_type: VehicleType
    model_id: str
    label_fa: str
    label_en: str
    cost: int
    speed_rating: int
    fuel_type: str
    license_required: bool = False

    def display_label(self, lang: Language = "fa") -> str:
        return self.label_fa if lang == "fa" else self.label_en

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VehicleChoice":
        return cls(
            vehicle_type=data["vehicle_type"],
            model_id=str(data.get("model_id", data["vehicle_type"])),
            label_fa=str(data.get("label_fa", data["vehicle_type"])),
            label_en=str(data.get("label_en", data["vehicle_type"])),
            cost=int(data.get("cost", 0)),
            speed_rating=int(data.get("speed_rating", 1)),
            fuel_type=str(data.get("fuel_type", "none")),
            license_required=bool(data.get("license_required", False)),
        )


@dataclass
class SkillSet:
    """Balanced attribute/skill allocation."""

    driving: int = 2
    stamina: int = 2
    communication: int = 2
    medical: int = 2
    engineering: int = 2
    cooking: int = 2
    coding: int = 2
    navigation: int = 2
    finance: int = 2

    def as_dict(self) -> Dict[str, int]:
        return {k: int(getattr(self, k)) for k in SKILL_KEYS}

    def total_points(self) -> int:
        return sum(self.as_dict().values())

    def get(self, key: str, default: int = 0) -> int:
        if key in SKILL_KEYS:
            return int(getattr(self, key))
        return default

    def set(self, key: str, value: int) -> None:
        if key not in SKILL_KEYS:
            raise KeyError(f"Unknown skill: {key}")
        setattr(self, key, int(value))

    def to_dict(self) -> Dict[str, Any]:
        return self.as_dict()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SkillSet":
        kwargs = {k: int(data.get(k, 2)) for k in SKILL_KEYS}
        return cls(**kwargs)


@dataclass
class VitalStats:
    """Character vital indicators (0–100)."""

    health: int = 100
    energy: int = 100
    stress: int = 10
    hunger: int = 15

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VitalStats":
        return cls(
            health=int(data.get("health", 100)),
            energy=int(data.get("energy", 100)),
            stress=int(data.get("stress", 10)),
            hunger=int(data.get("hunger", 15)),
        )


@dataclass
class InventoryItem:
    """Starter inventory entry."""

    item_id: str
    name_fa: str
    name_en: str
    quantity: int = 1
    category: str = "general"

    def display_name(self, lang: Language = "fa") -> str:
        return self.name_fa if lang == "fa" else self.name_en

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InventoryItem":
        return cls(
            item_id=str(data["item_id"]),
            name_fa=str(data.get("name_fa", data["item_id"])),
            name_en=str(data.get("name_en", data["item_id"])),
            quantity=int(data.get("quantity", 1)),
            category=str(data.get("category", "general")),
        )


@dataclass
class CharacterProfile:
    """Completed, validated character ready for Life in Paradise gameplay."""

    character_id: str
    identity: IdentityProfile
    location: LocationRef
    career_id: str
    career_name_fa: str
    career_name_en: str
    vehicle: VehicleChoice
    skills: SkillSet
    accessibility: AccessibilityProfile
    vitals: VitalStats
    inventory: List[InventoryItem] = field(default_factory=list)
    money: int = 1000
    reputation: int = 10
    level: int = 1
    xp: int = 0
    preset_id: Optional[str] = None
    seed: Optional[int] = None
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "character_id": self.character_id,
            "identity": self.identity.to_dict(),
            "location": self.location.to_dict(),
            "career_id": self.career_id,
            "career_name_fa": self.career_name_fa,
            "career_name_en": self.career_name_en,
            "vehicle": self.vehicle.to_dict(),
            "skills": self.skills.to_dict(),
            "accessibility": self.accessibility.to_dict(),
            "vitals": self.vitals.to_dict(),
            "inventory": [item.to_dict() for item in self.inventory],
            "money": self.money,
            "reputation": self.reputation,
            "level": self.level,
            "xp": self.xp,
            "preset_id": self.preset_id,
            "seed": self.seed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        version = int(data.get("schema_version", SCHEMA_VERSION))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported character schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        return cls(
            character_id=str(data["character_id"]),
            identity=IdentityProfile.from_dict(data["identity"]),
            location=LocationRef.from_dict(data["location"]),
            career_id=str(data["career_id"]),
            career_name_fa=str(data["career_name_fa"]),
            career_name_en=str(data["career_name_en"]),
            vehicle=VehicleChoice.from_dict(data["vehicle"]),
            skills=SkillSet.from_dict(data["skills"]),
            accessibility=AccessibilityProfile.from_dict(data["accessibility"]),
            vitals=VitalStats.from_dict(data.get("vitals", {})),
            inventory=[InventoryItem.from_dict(i) for i in data.get("inventory", [])],
            money=int(data.get("money", 1000)),
            reputation=int(data.get("reputation", 10)),
            level=int(data.get("level", 1)),
            xp=int(data.get("xp", 0)),
            preset_id=data.get("preset_id"),
            seed=data.get("seed"),
            schema_version=version,
        )


@dataclass
class CreationDraft:
    """Mutable draft used during step-by-step accessible character creation."""

    identity: IdentityProfile = field(default_factory=IdentityProfile)
    location: Optional[LocationRef] = None
    career_id: Optional[str] = None
    vehicle_type: VehicleType = "none"
    skills: SkillSet = field(default_factory=SkillSet)
    accessibility: AccessibilityProfile = field(default_factory=AccessibilityProfile)
    preset_id: Optional[str] = None
    seed: Optional[int] = None
    point_budget: int = 36
    min_skill: int = 1
    max_skill: int = 8

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity": self.identity.to_dict(),
            "location": self.location.to_dict() if self.location else None,
            "career_id": self.career_id,
            "vehicle_type": self.vehicle_type,
            "skills": self.skills.to_dict(),
            "accessibility": self.accessibility.to_dict(),
            "preset_id": self.preset_id,
            "seed": self.seed,
            "point_budget": self.point_budget,
            "min_skill": self.min_skill,
            "max_skill": self.max_skill,
        }
