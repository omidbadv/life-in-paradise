"""Section B: Interior Space Types — 19 Room Types with spatial acoustic profiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import AudioCueDescriptor, localize


class RoomType(str, Enum):
    """All 19 supported residential interior & semi-outdoor space types."""

    LIVING_ROOM = "living_room"
    RECEPTION = "reception"
    BEDROOM = "bedroom"
    KITCHEN = "kitchen"
    BATHROOM = "bathroom"
    WC = "wc"
    HOME_OFFICE = "home_office"
    STUDY_ROOM = "study_room"
    MUSIC_ROOM = "music_room"
    GAME_ROOM = "game_room"
    STORAGE_ROOM = "storage_room"
    PARKING = "parking"
    BALCONY = "balcony"
    TERRACE = "terrace"
    COURTYARD = "courtyard"
    WARDROBE = "wardrobe"
    GUEST_ROOM = "guest_room"
    HOME_GYM = "home_gym"
    UTILITY_ROOM = "utility_room"


@dataclass
class RoomAcousticProfile:
    """Room-specific acoustic descriptors for spatial navigation (zero graphics)."""

    profile_id: str
    reverb_descriptor_en: str
    reverb_descriptor_fa: str
    echo_level: str  # "very_low", "low", "moderate", "high"
    is_enclosed: bool
    ambient_cues: List[AudioCueDescriptor] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "reverb_descriptor_en": self.reverb_descriptor_en,
            "reverb_descriptor_fa": self.reverb_descriptor_fa,
            "echo_level": self.echo_level,
            "is_enclosed": self.is_enclosed,
            "ambient_cues": [c.to_dict() for c in self.ambient_cues],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RoomAcousticProfile":
        return cls(
            profile_id=data["profile_id"],
            reverb_descriptor_en=data.get("reverb_descriptor_en", ""),
            reverb_descriptor_fa=data.get("reverb_descriptor_fa", ""),
            echo_level=data.get("echo_level", "low"),
            is_enclosed=bool(data.get("is_enclosed", True)),
            ambient_cues=[
                AudioCueDescriptor.from_dict(c) for c in data.get("ambient_cues", [])
            ],
        )


@dataclass
class RoomTypeSpec:
    """Static metadata template for each of the 19 room types."""

    room_type: RoomType
    name_en: str
    name_fa: str
    default_area_sqm: float
    is_outdoor: bool
    reverb_preset: str
    reverb_en: str
    reverb_fa: str
    echo_level: str
    cue_id: str
    cue_desc_en: str
    cue_desc_fa: str


ROOM_TYPE_SPECS: Dict[RoomType, RoomTypeSpec] = {
    RoomType.LIVING_ROOM: RoomTypeSpec(
        RoomType.LIVING_ROOM, "Living Room", "اتاق نشیمن", 28.0, False,
        "room_large_furnished",
        "warm damped resonance with soft upholstery absorption",
        "طنین گرم و ملایم با جذب صدا توسط مبلمان نرم",
        "low", "room.living_room.ambience",
        "soft room tone and faint clock ticking",
        "صدای آرام فضا و تیک‌تاک خفیف ساعت",
    ),
    RoomType.RECEPTION: RoomTypeSpec(
        RoomType.RECEPTION, "Reception Lounge", "پذیرایی / سالن مهمان", 34.0, False,
        "room_large_open",
        "spacious balanced acoustics with light reflection off walls",
        "آکوستیک باز و متوازن با بازتاب ملایم دیوارها",
        "moderate", "room.reception.ambience",
        "airy wide room tone and distant hallway footsteps",
        "فضای صوتی باز و صدای دور قدم‌ها در راهرو",
    ),
    RoomType.BEDROOM: RoomTypeSpec(
        RoomType.BEDROOM, "Bedroom", "اتاق خواب", 16.0, False,
        "room_small_soft",
        "very quiet, deeply absorbed acoustics with minimal echo",
        "فضای بسیار آرام با جذب صدای بالا و پژواک حداقلی",
        "very_low", "room.bedroom.ambience",
        "quiet muffled room tone and soft breeze at window",
        "سکوت ملایم و صدای آرام نسیم کنار پنجره",
    ),
    RoomType.KITCHEN: RoomTypeSpec(
        RoomType.KITCHEN, "Kitchen", "آشپزخانه", 14.0, False,
        "room_small_tiled",
        "bright crisp tile reflections with noticeable high-frequency slap",
        "بازتاب شفاف و تیز سرامیک و کاشی با طنین محسوس",
        "moderate", "room.kitchen.ambience",
        "subtle refrigerator hum and crisp tiled acoustics",
        "وزوز ملایم یخچال و آکوستیک شفاف سرامیکی",
    ),
    RoomType.BATHROOM: RoomTypeSpec(
        RoomType.BATHROOM, "Bathroom", "حمام", 8.0, False,
        "room_tiled_wet",
        "pronounced wet-tile echo and tight metallic reflection",
        "پژواک واضح کاشی خیس و بازتاب کوتاه در فضای بسته",
        "high", "room.bathroom.ambience",
        "crisp tile echo and faint pipe resonance",
        "پژواک تیز کاشی و طنین خفیف لوله‌کشی",
    ),
    RoomType.WC: RoomTypeSpec(
        RoomType.WC, "Restroom / WC", "سرویس بهداشتی", 4.0, False,
        "room_tiny_tiled",
        "tight enclosed tiled box with sharp short reflection",
        "فضای کوچک و بسته کاشی‌کاری‌شده با بازتاب کوتاه و تیز",
        "high", "room.wc.ambience",
        "compact enclosed echo and soft exhaust fan hum",
        "پژواک فضای کوچک و صدای آرام هواکش",
    ),
    RoomType.HOME_OFFICE: RoomTypeSpec(
        RoomType.HOME_OFFICE, "Home Office", "دفتر کار خانگی", 14.0, False,
        "room_medium_neutral",
        "clear focused mid-range acoustics suited for calls",
        "آکوستیک شفاف و متمرکز مناسب تماس و کار",
        "low", "room.home_office.ambience",
        "gentle computer fan hum and quiet desk environment",
        "صدای آرام فن رایانه و محیط بی‌سر‌وصدای میز کار",
    ),
    RoomType.STUDY_ROOM: RoomTypeSpec(
        RoomType.STUDY_ROOM, "Study Room", "اتاق مطالعه", 12.0, False,
        "room_small_bookshelf",
        "dry intimate acoustics softened by bookshelves",
        "آکوستیک خشک و آرام با جذب صدا توسط قفسه‌های کتاب",
        "very_low", "room.study_room.ambience",
        "deep hushed stillness with faint paper rustle",
        "سکوت عمیق همراه با صدای خفیف ورق زدن کتاب",
    ),
    RoomType.MUSIC_ROOM: RoomTypeSpec(
        RoomType.MUSIC_ROOM, "Music Room", "اتاق موسیقی", 18.0, False,
        "room_acoustic_treated",
        "controlled studio decay with clear harmonic presence",
        "آکوستیک کنترل‌شده شبیه استودیو با وضوح هارمونیک",
        "low", "room.music_room.ambience",
        "acoustically treated hush with clean decay",
        "فضای عایق صوتی با افت صدای تمیز و کنترل‌شده",
    ),
    RoomType.GAME_ROOM: RoomTypeSpec(
        RoomType.GAME_ROOM, "Game Room", "اتاق بازی", 20.0, False,
        "room_medium_lively",
        "energetic medium decay with subtle wall bounce",
        "طنین پرانرژی با بازتاب ملایم دیوارها",
        "moderate", "room.game_room.ambience",
        "subtle electronics hum and playful room resonance",
        "وزوز ملایم تجهیزات الکترونیکی و طنین فضای بازی",
    ),
    RoomType.STORAGE_ROOM: RoomTypeSpec(
        RoomType.STORAGE_ROOM, "Storage Room", "انباری", 9.0, False,
        "room_small_enclosed",
        "dense muffled enclosed acoustics from stored boxes",
        "آکوستیک خفه و بسته ناشی از چیدمان جعبه‌ها و وسایل",
        "very_low", "room.storage_room.ambience",
        "still dry enclosed air with hollow shelf thuds",
        "هوای ساکن و بسته با صدای توخالی قفسه‌ها",
    ),
    RoomType.PARKING: RoomTypeSpec(
        RoomType.PARKING, "Parking / Garage", "پارکینگ", 24.0, False,
        "hallway_concrete_echo",
        "long hard concrete reverb with deep low-end slap",
        "پژواک بلند بتنی با بازتاب عمیق صدا",
        "high", "room.parking.ambience",
        "concrete garage echo and distant street rumble",
        "پژواک بتن پارکینگ و همهمه دور خیابان",
    ),
    RoomType.BALCONY: RoomTypeSpec(
        RoomType.BALCONY, "Balcony", "بالکن", 7.0, True,
        "outdoor_semi_open",
        "open-air breezy acoustics with one-sided wall reflection",
        "فضای نیمه‌باز با صدای نسیم و بازتاب یک‌طرفه دیوار",
        "very_low", "room.balcony.ambience",
        "light wind rush, distant birds, and soft city air",
        "وزش ملایم باد، صدای دور پرندگان و هوای شهر",
    ),
    RoomType.TERRACE: RoomTypeSpec(
        RoomType.TERRACE, "Terrace", "تراس", 18.0, True,
        "outdoor_open",
        "wide open rooftop acoustics with virtually no indoor echo",
        "فضای باز پشت‌بام بدون پژواک داخلی",
        "very_low", "room.terrace.ambience",
        "open sky breeze and distant neighborhood ambience",
        "نسیم آزاد فضای باز و صدای آرام محله",
    ),
    RoomType.COURTYARD: RoomTypeSpec(
        RoomType.COURTYARD, "Courtyard / Yard", "حیاط", 45.0, True,
        "outdoor_courtyard",
        "open courtyard air with faint perimeter wall reflections",
        "هوای باز حیاط با بازتاب خفیف دیوارهای پیرامونی",
        "low", "room.courtyard.ambience",
        "rustling leaves, birdsong, and gentle outdoor air",
        "خش‌خش برگ‌ها، آواز پرندگان و هوای ملایم حیاط",
    ),
    RoomType.WARDROBE: RoomTypeSpec(
        RoomType.WARDROBE, "Wardrobe / Dressing Room", "رختکن / کمد دیواری بزرگ", 8.0, False,
        "room_small_fabric",
        "heavily damped dead acoustics absorbed by hanging clothes",
        "جذب صدای بسیار بالا توسط لباس‌ها و پارچه‌ها",
        "very_low", "room.wardrobe.ambience",
        "soft fabric brush and hushed enclosed tone",
        "خش‌خش نرم پارچه در فضای آرام و بسته",
    ),
    RoomType.GUEST_ROOM: RoomTypeSpec(
        RoomType.GUEST_ROOM, "Guest Room", "اتاق مهمان", 15.0, False,
        "room_small_soft",
        "calm softly damped room suitable for restful sleep",
        "اتاق آرام با طنین نرم و مناسب استراحت مهمان",
        "low", "room.guest_room.ambience",
        "clean quiet room tone and faint hallway silence",
        "فضای آرام و تمیز با سکوت ملایم راهرو",
    ),
    RoomType.HOME_GYM: RoomTypeSpec(
        RoomType.HOME_GYM, "Home Gym", "باشگاه خانگی", 18.0, False,
        "room_medium_rubber",
        "firm rubber-floored acoustics with crisp upper reflection",
        "آکوستیک کفپوش لاستیکی با بازتاب کوتاه دیوارها",
        "moderate", "room.home_gym.ambience",
        "firm rubber floor step and ventilated workout room hum",
        "صدای گام روی کفپوش لاستیکی و صدای آرام تهویه",
    ),
    RoomType.UTILITY_ROOM: RoomTypeSpec(
        RoomType.UTILITY_ROOM, "Utility / Mechanical Room", "اتاق تاسیسات", 8.0, False,
        "room_small_mechanical",
        "compact hard-walled hum with noticeable machinery resonance",
        "طنین کوتاه دیوارهای سخت همراه با وزوز تجهیزات تاسیساتی",
        "moderate", "room.utility_room.ambience",
        "steady boiler and water-pipe hum inside enclosed space",
        "وزوز پیوسته موتورخانه و صدای جریان آب در لوله‌ها",
    ),
}


def build_default_acoustic_profile(room_type: RoomType) -> RoomAcousticProfile:
    """Create the default RoomAcousticProfile for a given RoomType."""
    spec = ROOM_TYPE_SPECS[room_type]
    cue = AudioCueDescriptor(
        cue_id=spec.cue_id,
        category="ambience",
        reverb_preset=spec.reverb_preset,
        volume_hint=0.45 if not spec.is_outdoor else 0.55,
        loop=True,
        description_en=spec.cue_desc_en,
        description_fa=spec.cue_desc_fa,
    )
    return RoomAcousticProfile(
        profile_id=f"acoustic_{room_type.value}",
        reverb_descriptor_en=spec.reverb_en,
        reverb_descriptor_fa=spec.reverb_fa,
        echo_level=spec.echo_level,
        is_enclosed=not spec.is_outdoor,
        ambient_cues=[cue],
    )


@dataclass
class Room:
    """Concrete room instance inside a building floor plan."""

    room_id: str
    room_type: RoomType
    floor: int = 1
    area_sqm: float = 16.0
    length_m: float = 4.0
    width_m: float = 4.0
    height_m: float = 2.8
    name_en: str = ""
    name_fa: str = ""
    accessible: bool = True
    cleanliness: float = 90.0  # 0.0 to 100.0
    condition: float = 90.0  # 0.0 to 100.0
    furniture_ids: List[str] = field(default_factory=list)
    appliance_ids: List[str] = field(default_factory=list)
    audio_profile: Optional[RoomAcousticProfile] = None

    def __post_init__(self) -> None:
        if isinstance(self.room_type, str):
            self.room_type = RoomType(self.room_type)
        spec = ROOM_TYPE_SPECS[self.room_type]
        if not self.name_en:
            self.name_en = spec.name_en
        if not self.name_fa:
            self.name_fa = spec.name_fa
        if self.audio_profile is None:
            self.audio_profile = build_default_acoustic_profile(self.room_type)

    def localized_name(self, lang: str = "en") -> str:
        return localize(self.name_en, self.name_fa, lang)

    def dirty(self, amount: float) -> None:
        self.cleanliness = max(0.0, round(self.cleanliness - amount, 2))

    def clean(self, amount: float = 35.0) -> None:
        self.cleanliness = min(100.0, round(self.cleanliness + amount, 2))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "room_id": self.room_id,
            "room_type": self.room_type.value,
            "floor": self.floor,
            "area_sqm": self.area_sqm,
            "length_m": self.length_m,
            "width_m": self.width_m,
            "height_m": self.height_m,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "accessible": self.accessible,
            "cleanliness": self.cleanliness,
            "condition": self.condition,
            "furniture_ids": list(self.furniture_ids),
            "appliance_ids": list(self.appliance_ids),
            "audio_profile": self.audio_profile.to_dict() if self.audio_profile else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Room":
        audio_raw = data.get("audio_profile")
        return cls(
            room_id=data["room_id"],
            room_type=RoomType(data["room_type"]),
            floor=int(data.get("floor", 1)),
            area_sqm=float(data.get("area_sqm", 16.0)),
            length_m=float(data.get("length_m", 4.0)),
            width_m=float(data.get("width_m", 4.0)),
            height_m=float(data.get("height_m", 2.8)),
            name_en=data.get("name_en", ""),
            name_fa=data.get("name_fa", ""),
            accessible=bool(data.get("accessible", True)),
            cleanliness=float(data.get("cleanliness", 90.0)),
            condition=float(data.get("condition", 90.0)),
            furniture_ids=list(data.get("furniture_ids", [])),
            appliance_ids=list(data.get("appliance_ids", [])),
            audio_profile=RoomAcousticProfile.from_dict(audio_raw) if audio_raw else None,
        )
