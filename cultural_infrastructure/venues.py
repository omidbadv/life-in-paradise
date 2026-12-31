"""Section B: Cultural Buildings & Venues — All 20 Canonical Types.

Each venue tracks capacity, operating hours, staff, amenities, Decimal service
pricing, scheduled event IDs, and ambient audio cue metadata ready for
`audio_sfx_engine`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List

from .audio_cues import AmbientAudioCue
from .i18n import LocalizedText
from .serialization import SCHEMA_VERSION, decimal_to_str, money, to_decimal


class VenueType(str, Enum):
    """Exact 20 canonical cultural building and venue types."""

    CONCERT_HALL = "concert_hall"
    MUSIC_HALL = "music_hall"
    THEATER = "theater"
    AMPHITHEATER = "amphitheater"
    CINEMA = "cinema"
    ART_GALLERY = "art_gallery"
    MUSEUM = "museum"
    CULTURE_CENTER = "culture_center"  # فرهنگسرا
    ART_SCHOOL = "art_school"
    MUSIC_SCHOOL = "music_school"
    RECORDING_STUDIO = "recording_studio"
    FILM_STUDIO = "film_studio"
    TV_STUDIO = "tv_studio"
    AUDIO_CONTENT_CENTER = "audio_content_center"
    ART_LIBRARY = "art_library"
    HANDICRAFTS_CENTER = "handicrafts_center"
    PERMANENT_EXHIBITION = "permanent_exhibition"
    TEMPORARY_EXHIBITION = "temporary_exhibition"
    HOUSE_OF_ARTISTS = "house_of_artists"
    CULTURAL_PARK = "cultural_park"


VENUE_TYPE_METADATA: Dict[VenueType, Dict[str, Any]] = {
    VenueType.CONCERT_HALL: {
        "label": LocalizedText(en="Concert Hall", fa="تالار کنسرت"),
        "cue": AmbientAudioCue(
            cue_id="amb_concert_hall",
            description=LocalizedText(en="Warm acoustic tuning and hushed hall murmur", fa="طنین گرم کوک سازها و زمزمه آرام تالار"),
            spatial_layers=("orchestra_warmup", "tiered_crowd_murmur", "hall_reverb"),
            reverb_profile="grand_concert_hall",
        ),
    },
    VenueType.MUSIC_HALL: {
        "label": LocalizedText(en="Music Hall", fa="سالن موسیقی"),
        "cue": AmbientAudioCue(
            cue_id="amb_music_hall",
            description=LocalizedText(en="Intimate chamber strings and wooden floor resonance", fa="پژواک صمیمی سازهای زهی و کف چوبی"),
            spatial_layers=("soft_strings", "wood_resonance"),
            reverb_profile="chamber_hall",
        ),
    },
    VenueType.THEATER: {
        "label": LocalizedText(en="Theater", fa="تئاتر"),
        "cue": AmbientAudioCue(
            cue_id="amb_theater",
            description=LocalizedText(en="Velvet curtain rustle and stage rigging creak", fa="خش‌خش پرده مخمل و صدای آرام صحنه"),
            spatial_layers=("curtain_rustle", "audience_settle"),
            reverb_profile="proscenium_stage",
        ),
    },
    VenueType.AMPHITHEATER: {
        "label": LocalizedText(en="Amphitheater", fa="آمفی‌تئاتر"),
        "cue": AmbientAudioCue(
            cue_id="amb_amphitheater",
            description=LocalizedText(en="Open-air stone echo with evening breeze", fa="پژواک سنگ فضای باز همراه نسیم شامگاهی"),
            spatial_layers=("open_air_breeze", "stone_echo", "distant_applause"),
            reverb_profile="outdoor_amphitheater",
        ),
    },
    VenueType.CINEMA: {
        "label": LocalizedText(en="Cinema", fa="سینما"),
        "cue": AmbientAudioCue(
            cue_id="amb_cinema",
            description=LocalizedText(en="Projector hum and plush auditorium stillness", fa="وزوز آرام آپارات و سکوت سالن نمایش"),
            spatial_layers=("projector_hum", "carpeted_quiet"),
            reverb_profile="dampened_cinema",
        ),
    },
    VenueType.ART_GALLERY: {
        "label": LocalizedText(en="Art Gallery", fa="نگارخانه"),
        "cue": AmbientAudioCue(
            cue_id="amb_art_gallery",
            description=LocalizedText(en="Quiet footsteps on stone and soft hushed voices", fa="صدای گام‌های آرام روی سنگ و نجوای بازدیدکنندگان"),
            spatial_layers=("stone_footsteps", "soft_whisper"),
            reverb_profile="high_ceiling_gallery",
        ),
    },
    VenueType.MUSEUM: {
        "label": LocalizedText(en="Museum", fa="موزه"),
        "cue": AmbientAudioCue(
            cue_id="amb_museum",
            description=LocalizedText(en="Echoing marble atrium and gentle audio-guide murmur", fa="طنین تالار مرمر و زمزمه راهنمای صوتی"),
            spatial_layers=("marble_atrium", "climate_hum"),
            reverb_profile="vaulted_museum",
        ),
    },
    VenueType.CULTURE_CENTER: {
        "label": LocalizedText(en="Culture Center (Farhangsara)", fa="فرهنگسرا"),
        "cue": AmbientAudioCue(
            cue_id="amb_culture_center",
            description=LocalizedText(en="Lively courtyard chatter and distant rehearsal melody", fa="همهمه پرنشاط حیاط و نغمه تمرین دوردست"),
            spatial_layers=("courtyard_fountain", "community_chatter", "distant_music"),
            reverb_profile="open_courtyard",
        ),
    },
    VenueType.ART_SCHOOL: {
        "label": LocalizedText(en="Art School", fa="هنرستان هنر"),
        "cue": AmbientAudioCue(
            cue_id="amb_art_school",
            description=LocalizedText(en="Brushstrokes, charcoal sketching, and studio banter", fa="صدای قلم‌مو، طراحی با زغال و گفت‌وگوی کارگاهی"),
            spatial_layers=("paper_sketch", "studio_murmur"),
            reverb_profile="bright_atelier",
        ),
    },
    VenueType.MUSIC_SCHOOL: {
        "label": LocalizedText(en="Music School", fa="هنرستان موسیقی"),
        "cue": AmbientAudioCue(
            cue_id="amb_music_school",
            description=LocalizedText(en="Layered practice scales from adjoining classrooms", fa="تمرین گام‌های موسیقیایی از کلاس‌های مجاور"),
            spatial_layers=("practice_scales", "metronome_tick"),
            reverb_profile="practice_corridor",
        ),
    },
    VenueType.RECORDING_STUDIO: {
        "label": LocalizedText(en="Recording Studio", fa="استودیو ضبط"),
        "cue": AmbientAudioCue(
            cue_id="amb_recording_studio",
            description=LocalizedText(en="Ultra-quiet acoustically treated booth tone", fa="سکوت آکوستیک اتاقک ضبط با صدای نرم تجهیزات"),
            spatial_layers=("treated_room_tone", "rack_fan_soft"),
            reverb_profile="dead_booth",
        ),
    },
    VenueType.FILM_STUDIO: {
        "label": LocalizedText(en="Film Studio", fa="استودیو فیلم‌سازی"),
        "cue": AmbientAudioCue(
            cue_id="amb_film_studio",
            description=LocalizedText(en="Soundstage footsteps, dolly wheels, and clapboard snap", fa="حرکت ریل دوربین، گام روی صحنه و صدای کلاکت"),
            spatial_layers=("soundstage_hum", "equipment_roll"),
            reverb_profile="large_soundstage",
        ),
    },
    VenueType.TV_STUDIO: {
        "label": LocalizedText(en="TV Studio", fa="استودیو تلویزیونی"),
        "cue": AmbientAudioCue(
            cue_id="amb_tv_studio",
            description=LocalizedText(en="Broadcast lighting buzz and subtle control-room cues", fa="وزوز آرام نورهای پخش و تپش اتاق فرمان"),
            spatial_layers=("lighting_hum", "control_room_soft"),
            reverb_profile="broadcast_floor",
        ),
    },
    VenueType.AUDIO_CONTENT_CENTER: {
        "label": LocalizedText(en="Audio Content Production Center", fa="مرکز تولید محتوای صوتی"),
        "cue": AmbientAudioCue(
            cue_id="amb_audio_content_center",
            description=LocalizedText(en="Clean voice-over booth silence and soft fader clicks", fa="سکوت شفاف اتاق صدا و کلیک نرم میکسر"),
            spatial_layers=("booth_tone", "console_click"),
            reverb_profile="nearfield_dry",
        ),
    },
    VenueType.ART_LIBRARY: {
        "label": LocalizedText(en="Art Library", fa="کتابخانه هنر"),
        "cue": AmbientAudioCue(
            cue_id="amb_art_library",
            description=LocalizedText(en="Turning heavy folio pages and warm wooden silence", fa="ورق زدن کتاب‌های مصور و سکوت گرم چوبی"),
            spatial_layers=("page_turns", "quiet_air"),
            reverb_profile="wood_reading_room",
        ),
    },
    VenueType.HANDICRAFTS_CENTER: {
        "label": LocalizedText(en="Handicrafts Center", fa="مرکز صنایع دستی"),
        "cue": AmbientAudioCue(
            cue_id="amb_handicrafts_center",
            description=LocalizedText(en="Clay wheel spin, loom shuttle, and fine chisel taps", fa="چرخش چرخ سفالگری، ماکو و ضربه‌های ظریف مغار"),
            spatial_layers=("pottery_wheel", "loom_rhythm", "chisel_tap"),
            reverb_profile="vaulted_workshop",
        ),
    },
    VenueType.PERMANENT_EXHIBITION: {
        "label": LocalizedText(en="Permanent Exhibition", fa="نمایشگاه دائمی"),
        "cue": AmbientAudioCue(
            cue_id="amb_permanent_exhibition",
            description=LocalizedText(en="Steady curated hall ambiance and soft footsteps", fa="فضای آرام نمایشگاه دائمی و گام‌های نرم"),
            spatial_layers=("steady_hall_tone", "slow_footsteps"),
            reverb_profile="gallery_hall",
        ),
    },
    VenueType.TEMPORARY_EXHIBITION: {
        "label": LocalizedText(en="Temporary Exhibition", fa="نمایشگاه موقت"),
        "cue": AmbientAudioCue(
            cue_id="amb_temporary_exhibition",
            description=LocalizedText(en="Curious visitor buzz around seasonal installations", fa="همهمه کنجکاو بازدیدکنندگان پیرامون چیدمان‌های فصلی"),
            spatial_layers=("curious_chatter", "camera_shutter_soft"),
            reverb_profile="open_pavilion",
        ),
    },
    VenueType.HOUSE_OF_ARTISTS: {
        "label": LocalizedText(en="House of Artists", fa="خانه هنرمندان"),
        "cue": AmbientAudioCue(
            cue_id="amb_house_of_artists",
            description=LocalizedText(en="Warm café espresso steam, creative debate, and courtyard birds", fa="صدای آرام کافه، گفت‌وگوی هنری و پرندگان حیاط"),
            spatial_layers=("cafe_cups", "creative_discussion", "garden_birds"),
            reverb_profile="warm_salon",
        ),
    },
    VenueType.CULTURAL_PARK: {
        "label": LocalizedText(en="Cultural Park", fa="بوستان فرهنگی"),
        "cue": AmbientAudioCue(
            cue_id="amb_cultural_park",
            description=LocalizedText(en="Rustling plane trees, stone fountain, and acoustic busking", fa="خش‌خش درختان چنار، فواره سنگی و ساز خیابانی"),
            spatial_layers=("tree_wind", "fountain_splash", "distant_busker"),
            reverb_profile="outdoor_park",
        ),
    },
}


def default_ambient_cue_for_type(venue_type: VenueType) -> AmbientAudioCue:
    """Return the default AmbientAudioCue metadata for a venue type."""
    return VENUE_TYPE_METADATA[venue_type]["cue"]


@dataclass
class CulturalVenue:
    """A cultural building or venue in the city simulation."""

    venue_id: str
    name: LocalizedText
    venue_type: VenueType
    district_id: str
    capacity: int
    operating_hours: str  # e.g. "09:00-22:00"
    service_price: Decimal  # Default ticket or entry/rental price
    staff_ids: List[str] = field(default_factory=list)
    amenities: List[str] = field(default_factory=list)
    event_ids: List[str] = field(default_factory=list)
    ambient_cue: AmbientAudioCue = field(default_factory=lambda: default_ambient_cue_for_type(VenueType.CULTURE_CENTER))
    is_flagship: bool = False
    accessibility_features: List[str] = field(
        default_factory=lambda: ["step_free_entry", "tactile_guidance", "screen_reader_signage"]
    )

    def __post_init__(self) -> None:
        if self.capacity <= 0:
            raise ValueError("Venue capacity must be positive.")
        self.service_price = money(self.service_price)
        if self.service_price < Decimal("0.00"):
            raise ValueError("Service price cannot be negative.")

    def type_label(self, lang: str = "en") -> str:
        return VENUE_TYPE_METADATA[self.venue_type]["label"].get(lang)

    def spatial_summary(self, lang: str = "en") -> str:
        name = self.name.get(lang)
        label = self.type_label(lang)
        cue_text = self.ambient_cue.format_readout(lang)
        if lang == "fa":
            return f"{name} ({label}) | ظرفیت: {self.capacity} | ساعت کاری: {self.operating_hours} | {cue_text}"
        return f"{name} ({label}) | capacity: {self.capacity} | hours: {self.operating_hours} | {cue_text}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "venue_id": self.venue_id,
            "name": self.name.to_dict(),
            "venue_type": self.venue_type.value,
            "district_id": self.district_id,
            "capacity": self.capacity,
            "operating_hours": self.operating_hours,
            "service_price": decimal_to_str(self.service_price),
            "staff_ids": list(self.staff_ids),
            "amenities": list(self.amenities),
            "event_ids": list(self.event_ids),
            "ambient_cue": self.ambient_cue.to_dict(),
            "is_flagship": self.is_flagship,
            "accessibility_features": list(self.accessibility_features),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulturalVenue":
        vtype = VenueType(data["venue_type"])
        cue_data = data.get("ambient_cue")
        cue = AmbientAudioCue.from_dict(cue_data) if cue_data else default_ambient_cue_for_type(vtype)
        return cls(
            venue_id=data["venue_id"],
            name=LocalizedText.from_dict(data["name"]),
            venue_type=vtype,
            district_id=data["district_id"],
            capacity=int(data["capacity"]),
            operating_hours=data.get("operating_hours", "09:00-21:00"),
            service_price=to_decimal(data.get("service_price", "0.00")),
            staff_ids=list(data.get("staff_ids", [])),
            amenities=list(data.get("amenities", [])),
            event_ids=list(data.get("event_ids", [])),
            ambient_cue=cue,
            is_flagship=bool(data.get("is_flagship", False)),
            accessibility_features=list(data.get("accessibility_features", [])),
        )


def create_venue(
    venue_id: str,
    name: LocalizedText,
    venue_type: VenueType,
    district_id: str,
    capacity: int,
    service_price: Decimal | int | str,
    operating_hours: str = "09:00-22:00",
    amenities: List[str] | None = None,
    is_flagship: bool = False,
) -> CulturalVenue:
    """Factory that attaches the canonical ambient audio cue for `venue_type`."""
    return CulturalVenue(
        venue_id=venue_id,
        name=name,
        venue_type=venue_type,
        district_id=district_id,
        capacity=capacity,
        operating_hours=operating_hours,
        service_price=money(service_price),
        amenities=list(amenities or []),
        ambient_cue=default_ambient_cue_for_type(venue_type),
        is_flagship=is_flagship,
    )
