"""Section C: Public Sports & Recreation with real character health, energy, and stress impact."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal

from .models import CharacterState

ActivityType = Literal[
    "walking",
    "running",
    "cycling",
    "swimming",
    "group_workout",
    "family_sports",
    "neighborhood_tournament",
    "public_class",
    "school_sports_program",
    "university_sports_program",
    "city_sports_event",
]

ACTIVITY_EFFECTS: Dict[ActivityType, tuple[int, int, int]] = {
    # (health_delta, energy_delta, stress_delta)
    "walking": (2, -3, -6),
    "running": (5, -10, -9),
    "cycling": (4, -8, -8),
    "swimming": (6, -9, -12),
    "group_workout": (5, -11, -10),
    "family_sports": (3, -6, -11),
    "neighborhood_tournament": (4, -12, -7),
    "public_class": (4, -7, -8),
    "school_sports_program": (4, -6, -5),
    "university_sports_program": (5, -8, -9),
    "city_sports_event": (4, -10, -10),
}


@dataclass
class ActivityLogEntry:
    entry_id: str
    character_id: str
    activity_type: ActivityType
    duration_minutes: int
    health_delta: int
    energy_delta: int
    stress_delta: int
    location: str = "public_park"

    def to_dict(self) -> dict:
        return {
            "entry_id": self.entry_id,
            "character_id": self.character_id,
            "activity_type": self.activity_type,
            "duration_minutes": self.duration_minutes,
            "health_delta": self.health_delta,
            "energy_delta": self.energy_delta,
            "stress_delta": self.stress_delta,
            "location": self.location,
        }


class PublicRecreationManager:
    """Logs public/family/school/university sports activities and applies real vitals effects."""

    def __init__(self) -> None:
        self.activity_logs: List[ActivityLogEntry] = []
        self.city_events: List[dict] = []
        self._seq = 0

    def log_activity(
        self,
        character: CharacterState,
        activity_type: ActivityType,
        duration_minutes: int = 45,
        location: str = "public_sports_center",
    ) -> ActivityLogEntry:
        if activity_type not in ACTIVITY_EFFECTS:
            raise ValueError(f"Unsupported activity type: {activity_type}")
        base_h, base_e, base_s = ACTIVITY_EFFECTS[activity_type]
        scale = max(0.5, min(2.0, duration_minutes / 45.0))
        dh = max(1, round(base_h * scale))
        de = round(base_e * scale)
        ds = round(base_s * scale)

        character.health += dh
        character.energy += de
        character.stress += ds
        character.clamp_vitals()

        self._seq += 1
        entry = ActivityLogEntry(
            entry_id=f"act_{self._seq:05d}",
            character_id=character.character_id,
            activity_type=activity_type,
            duration_minutes=duration_minutes,
            health_delta=dh,
            energy_delta=de,
            stress_delta=ds,
            location=location,
        )
        self.activity_logs.append(entry)
        character.sports_activities.append(entry.to_dict())
        return entry

    def schedule_city_event(self, title_en: str, title_fa: str, activity_type: ActivityType, participants: int = 0) -> dict:
        event = {
            "event_id": f"ev_{len(self.city_events) + 1:03d}",
            "title_en": title_en,
            "title_fa": title_fa,
            "activity_type": activity_type,
            "participants": participants,
        }
        self.city_events.append(event)
        return event

    def summary(self) -> dict:
        return {
            "total_activities_logged": len(self.activity_logs),
            "activity_types_supported": len(ACTIVITY_EFFECTS),
            "total_minutes_exercised": sum(a.duration_minutes for a in self.activity_logs),
            "city_events_count": len(self.city_events),
        }
