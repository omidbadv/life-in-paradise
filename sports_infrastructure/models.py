"""Core data models, enums, Decimal helpers, and delta JSON serialization."""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
import json
import math
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION: int = 1
TWO_PLACES = Decimal("0.01")


def money(value: Any) -> Decimal:
    """Convert any numeric/string value to a quantized 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def parse_decimal(value: Any, default: str = "0.00") -> Decimal:
    """Safely parse a Decimal value from serialized JSON data."""
    if value is None:
        return money(default)
    return money(value)


def utc_now_iso() -> str:
    """Return current UTC timestamp as ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


class OrganizationType(str, Enum):
    NATIONAL_SPORTS_ORG = "national_sports_org"
    PROVINCIAL_SPORTS_DEPT = "provincial_sports_dept"
    CITY_SPORTS_OFFICE = "city_sports_office"
    FICTIONAL_FEDERATION = "fictional_federation"
    SPECIALIZED_ASSOCIATION = "specialized_association"
    COMPETITION_COMMITTEE = "competition_committee"
    REFEREE_COMMITTEE = "referee_committee"
    SCHOOL_SPORTS_ORG = "school_sports_org"
    UNIVERSITY_SPORTS_ORG = "university_sports_org"
    PUBLIC_MASS_SPORTS_ORG = "public_mass_sports_org"


class RegionKind(str, Enum):
    NATIONAL = "national"
    PROVINCE = "province"
    STATE = "state"
    PARADISE_PROVINCE = "paradise_province"
    CITY = "city"
    DISTRICT = "district"


class VenueType(str, Enum):
    FOOTBALL_STADIUM = "football_stadium"
    MULTIPURPOSE_COMPLEX = "multipurpose_complex"
    BASKETBALL_HALL = "basketball_hall"
    VOLLEYBALL_HALL = "volleyball_hall"
    HANDBALL_HALL = "handball_hall"
    FUTSAL_HALL = "futsal_hall"
    TENNIS_COURT = "tennis_court"
    BADMINTON_COURT = "badminton_court"
    TABLE_TENNIS_HALL = "table_tennis_hall"
    PUBLIC_SWIMMING_POOL = "public_swimming_pool"
    COMPETITION_POOL = "competition_pool"
    GYM_FITNESS_CLUB = "gym_fitness_club"
    MARTIAL_ARTS_HALL = "martial_arts_hall"
    ATHLETICS_TRACK = "athletics_track"
    CYCLING_TRACK = "cycling_track"
    SKATING_RINK = "skating_rink"
    EQUESTRIAN_CENTER = "equestrian_center"
    WATER_SPORTS_COMPLEX = "water_sports_complex"
    CLIMBING_CENTER = "climbing_center"
    BOWLING_ALLEY = "bowling_alley"
    LOCAL_NEIGHBORHOOD_FIELD = "local_neighborhood_field"


class MaintenanceStatus(str, Enum):
    OPERATIONAL = "operational"
    SCHEDULED_MAINTENANCE = "scheduled_maintenance"
    UNDER_REPAIR = "under_repair"
    CLOSED = "closed"


class ClubType(str, Enum):
    INDEPENDENT = "independent"
    PRIVATE = "private"
    PUBLIC = "public"
    PROFESSIONAL = "professional"
    LOCAL = "local"


class MembershipCycle(str, Enum):
    MONTHLY = "monthly"
    ANNUAL = "annual"


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class BookingKind(str, Enum):
    HALL = "hall"
    COURT_FIELD = "court_field"
    POOL = "pool"
    EQUIPMENT = "equipment"


class BookingStatus(str, Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


@dataclass
class CharacterProfile:
    """Represents a player or NPC. Characters are sighted by default."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: str = "en"
    location_lat: float = 35.6892
    location_lon: float = 51.3890

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "location_lat": self.location_lat,
            "location_lon": self.location_lon,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=data.get("preferred_lang", "en"),
            location_lat=float(data.get("location_lat", 35.6892)),
            location_lon=float(data.get("location_lon", 51.3890)),
        )


@dataclass
class Coordinates:
    latitude: float
    longitude: float

    def distance_to_km(self, other: "Coordinates") -> float:
        return haversine_km(self.latitude, self.longitude, other.latitude, other.longitude)

    def to_dict(self) -> Dict[str, float]:
        return {"latitude": self.latitude, "longitude": self.longitude}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Coordinates":
        return cls(latitude=float(data["latitude"]), longitude=float(data["longitude"]))


@dataclass
class OperatingHours:
    open_hour: int  # 0..23
    close_hour: int  # 1..24
    days: List[str] = field(
        default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    )
    peak_start_hour: int = 17
    peak_end_hour: int = 21

    def is_open_at(self, hour: int, day: Optional[str] = None) -> bool:
        if day is not None and day not in self.days:
            return False
        return self.open_hour <= hour < self.close_hour

    def is_peak_hour(self, hour: int) -> bool:
        return self.peak_start_hour <= hour < self.peak_end_hour

    def format_text(self) -> str:
        return f"{self.open_hour:02d}:00-{self.close_hour:02d}:00"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "open_hour": self.open_hour,
            "close_hour": self.close_hour,
            "days": list(self.days),
            "peak_start_hour": self.peak_start_hour,
            "peak_end_hour": self.peak_end_hour,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OperatingHours":
        return cls(
            open_hour=int(data["open_hour"]),
            close_hour=int(data["close_hour"]),
            days=list(data.get("days", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])),
            peak_start_hour=int(data.get("peak_start_hour", 17)),
            peak_end_hour=int(data.get("peak_end_hour", 21)),
        )


@dataclass
class AmbientAudioProfile:
    """Text/metadata descriptor for a venue's ambient soundscape (no forced TTS)."""

    profile_id: str
    description_en: str
    description_fa: str
    intensity: str = "moderate"  # low, moderate, high
    acoustics: str = "indoor_echo"
    sound_tags: List[str] = field(default_factory=list)

    def describe(self, lang: str = "en") -> str:
        return self.description_fa if lang == "fa" else self.description_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
            "intensity": self.intensity,
            "acoustics": self.acoustics,
            "sound_tags": list(self.sound_tags),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AmbientAudioProfile":
        return cls(
            profile_id=data["profile_id"],
            description_en=data["description_en"],
            description_fa=data["description_fa"],
            intensity=data.get("intensity", "moderate"),
            acoustics=data.get("acoustics", "indoor_echo"),
            sound_tags=list(data.get("sound_tags", [])),
        )


@dataclass
class EquipmentItem:
    item_id: str
    name: str
    quantity_total: int
    quantity_reserved: int = 0
    rental_fee: Decimal = field(default_factory=lambda: money("0.00"))
    condition: str = "good"

    @property
    def quantity_available(self) -> int:
        return max(0, self.quantity_total - self.quantity_reserved)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "quantity_total": self.quantity_total,
            "quantity_reserved": self.quantity_reserved,
            "rental_fee": str(money(self.rental_fee)),
            "condition": self.condition,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquipmentItem":
        return cls(
            item_id=data["item_id"],
            name=data["name"],
            quantity_total=int(data["quantity_total"]),
            quantity_reserved=int(data.get("quantity_reserved", 0)),
            rental_fee=parse_decimal(data.get("rental_fee", "0.00")),
            condition=data.get("condition", "good"),
        )


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: str  # director, manager, coach, referee, maintenance, receptionist, etc.
    salary: Decimal = field(default_factory=lambda: money("0.00"))
    is_blind: bool = False
    assigned_unit_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "staff_id": self.staff_id,
            "name": self.name,
            "role": self.role,
            "salary": str(money(self.salary)),
            "is_blind": self.is_blind,
            "assigned_unit_id": self.assigned_unit_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffMember":
        return cls(
            staff_id=data["staff_id"],
            name=data["name"],
            role=data["role"],
            salary=parse_decimal(data.get("salary", "0.00")),
            is_blind=bool(data.get("is_blind", False)),
            assigned_unit_id=data.get("assigned_unit_id"),
        )


@dataclass
class ActiveEvent:
    event_id: str
    title: str
    sport_type: str
    start_date: str
    end_date: str
    expected_attendees: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "title": self.title,
            "sport_type": self.sport_type,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "expected_attendees": self.expected_attendees,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ActiveEvent":
        return cls(
            event_id=data["event_id"],
            title=data["title"],
            sport_type=data["sport_type"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            expected_attendees=int(data.get("expected_attendees", 0)),
        )


@dataclass
class BookingRecord:
    booking_id: str
    venue_id: str
    character_id: str
    booking_kind: BookingKind
    date: str  # YYYY-MM-DD
    start_hour: int
    end_hour: int
    athletes_count: int = 1
    spectators_count: int = 0
    equipment_reserved: Dict[str, int] = field(default_factory=dict)
    is_peak: bool = False
    base_fee: Decimal = field(default_factory=lambda: money("0.00"))
    peak_surcharge: Decimal = field(default_factory=lambda: money("0.00"))
    equipment_fee: Decimal = field(default_factory=lambda: money("0.00"))
    total_fee: Decimal = field(default_factory=lambda: money("0.00"))
    status: BookingStatus = BookingStatus.CONFIRMED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "booking_id": self.booking_id,
            "venue_id": self.venue_id,
            "character_id": self.character_id,
            "booking_kind": self.booking_kind.value,
            "date": self.date,
            "start_hour": self.start_hour,
            "end_hour": self.end_hour,
            "athletes_count": self.athletes_count,
            "spectators_count": self.spectators_count,
            "equipment_reserved": dict(self.equipment_reserved),
            "is_peak": self.is_peak,
            "base_fee": str(money(self.base_fee)),
            "peak_surcharge": str(money(self.peak_surcharge)),
            "equipment_fee": str(money(self.equipment_fee)),
            "total_fee": str(money(self.total_fee)),
            "status": self.status.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BookingRecord":
        return cls(
            booking_id=data["booking_id"],
            venue_id=data["venue_id"],
            character_id=data["character_id"],
            booking_kind=BookingKind(data["booking_kind"]),
            date=data["date"],
            start_hour=int(data["start_hour"]),
            end_hour=int(data["end_hour"]),
            athletes_count=int(data.get("athletes_count", 1)),
            spectators_count=int(data.get("spectators_count", 0)),
            equipment_reserved={k: int(v) for k, v in data.get("equipment_reserved", {}).items()},
            is_peak=bool(data.get("is_peak", False)),
            base_fee=parse_decimal(data.get("base_fee", "0.00")),
            peak_surcharge=parse_decimal(data.get("peak_surcharge", "0.00")),
            equipment_fee=parse_decimal(data.get("equipment_fee", "0.00")),
            total_fee=parse_decimal(data.get("total_fee", "0.00")),
            status=BookingStatus(data.get("status", BookingStatus.CONFIRMED.value)),
        )


@dataclass
class MaintenanceLog:
    log_id: str
    venue_id: str
    date: str
    description: str
    cost: Decimal
    status_after: MaintenanceStatus = MaintenanceStatus.OPERATIONAL
    performed_by: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log_id": self.log_id,
            "venue_id": self.venue_id,
            "date": self.date,
            "description": self.description,
            "cost": str(money(self.cost)),
            "status_after": self.status_after.value,
            "performed_by": self.performed_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceLog":
        return cls(
            log_id=data["log_id"],
            venue_id=data["venue_id"],
            date=data["date"],
            description=data["description"],
            cost=parse_decimal(data["cost"]),
            status_after=MaintenanceStatus(data.get("status_after", MaintenanceStatus.OPERATIONAL.value)),
            performed_by=data.get("performed_by", ""),
        )


@dataclass
class StaffShift:
    shift_id: str
    venue_id: str
    staff_id: str
    date: str
    start_hour: int
    end_hour: int
    duty: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shift_id": self.shift_id,
            "venue_id": self.venue_id,
            "staff_id": self.staff_id,
            "date": self.date,
            "start_hour": self.start_hour,
            "end_hour": self.end_hour,
            "duty": self.duty,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StaffShift":
        return cls(
            shift_id=data["shift_id"],
            venue_id=data["venue_id"],
            staff_id=data["staff_id"],
            date=data["date"],
            start_hour=int(data["start_hour"]),
            end_hour=int(data["end_hour"]),
            duty=data["duty"],
        )


@dataclass
class SurveyResponse:
    survey_id: str
    venue_id: str
    character_id: str
    rating: int  # 1..5
    comment: str = ""
    date: str = ""

    def __post_init__(self) -> None:
        if not 1 <= self.rating <= 5:
            raise ValueError(f"Survey rating must be between 1 and 5, got {self.rating}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "survey_id": self.survey_id,
            "venue_id": self.venue_id,
            "character_id": self.character_id,
            "rating": self.rating,
            "comment": self.comment,
            "date": self.date,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SurveyResponse":
        return cls(
            survey_id=data["survey_id"],
            venue_id=data["venue_id"],
            character_id=data["character_id"],
            rating=int(data["rating"]),
            comment=data.get("comment", ""),
            date=data.get("date", ""),
        )


@dataclass
class CalendarEvent:
    event_id: str
    org_id: str
    title: str
    sport_type: str
    date: str
    location: str = ""
    budget_allocated: Decimal = field(default_factory=lambda: money("0.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "org_id": self.org_id,
            "title": self.title,
            "sport_type": self.sport_type,
            "date": self.date,
            "location": self.location,
            "budget_allocated": str(money(self.budget_allocated)),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CalendarEvent":
        return cls(
            event_id=data["event_id"],
            org_id=data["org_id"],
            title=data["title"],
            sport_type=data["sport_type"],
            date=data["date"],
            location=data.get("location", ""),
            budget_allocated=parse_decimal(data.get("budget_allocated", "0.00")),
        )


@dataclass
class PerformanceReport:
    report_id: str
    org_id: str
    period: str
    events_delivered: int
    budget_spent: Decimal
    budget_remaining: Decimal
    participation_count: int
    summary: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "org_id": self.org_id,
            "period": self.period,
            "events_delivered": self.events_delivered,
            "budget_spent": str(money(self.budget_spent)),
            "budget_remaining": str(money(self.budget_remaining)),
            "participation_count": self.participation_count,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PerformanceReport":
        return cls(
            report_id=data["report_id"],
            org_id=data["org_id"],
            period=data["period"],
            events_delivered=int(data["events_delivered"]),
            budget_spent=parse_decimal(data["budget_spent"]),
            budget_remaining=parse_decimal(data["budget_remaining"]),
            participation_count=int(data["participation_count"]),
            summary=data["summary"],
        )


# ---------------------------------------------------------------------------
# Delta JSON Save / Load helpers (schema_version = 1)
# ---------------------------------------------------------------------------

def _sentinel_deleted() -> Dict[str, bool]:
    return {"__deleted__": True}


def compute_delta(base: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive JSON delta from base snapshot to current snapshot."""
    diff: Dict[str, Any] = {}
    base_keys = set(base.keys())
    curr_keys = set(current.keys())

    for key in curr_keys - base_keys:
        diff[key] = current[key]

    for key in base_keys - curr_keys:
        diff[key] = _sentinel_deleted()

    for key in base_keys & curr_keys:
        bval = base[key]
        cval = current[key]
        if bval == cval:
            continue
        if isinstance(bval, dict) and isinstance(cval, dict):
            nested = compute_delta(bval, cval)
            if nested:
                diff[key] = nested
        else:
            diff[key] = cval

    return diff


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by compute_delta onto a deep copy of base."""
    result: Dict[str, Any] = json.loads(json.dumps(base))
    for key, dval in delta.items():
        if isinstance(dval, dict) and dval.get("__deleted__") is True and len(dval) == 1:
            result.pop(key, None)
        elif isinstance(dval, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], dval)
        else:
            result[key] = json.loads(json.dumps(dval))
    return result


def wrap_delta_envelope(delta: Dict[str, Any], base_version: int = SCHEMA_VERSION) -> Dict[str, Any]:
    """Wrap a delta dict with schema version metadata."""
    return {
        "schema_version": SCHEMA_VERSION,
        "base_schema_version": base_version,
        "kind": "delta",
        "timestamp": utc_now_iso(),
        "delta": delta,
    }
