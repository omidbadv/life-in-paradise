"""Section B: Weather Events (11 types), environmental alerts, and history archive."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .climate import RegionalClimate
from .i18n import WEATHER_EVENT_LABELS
from .schema import AccessibleMessage, LocalizedText, ZERO, dec_str, to_decimal

WEATHER_EVENT_TYPES: tuple[str, ...] = (
    "normal_rain",
    "heavy_rain",
    "snow",
    "extreme_cold",
    "extreme_heat",
    "dense_fog",
    "strong_wind",
    "natural_storm",
    "drought",
    "flood",
    "sudden_weather_shift",
)


@dataclass
class WeatherEvent:
    """Active or archived weather event with severity (1-5) and duration."""

    event_id: str
    event_type: str
    region_id: str
    start_day: int
    duration_days: int
    severity: int  # 1 (mild) to 5 (extreme)
    remaining_days: int
    notes: LocalizedText = field(default_factory=lambda: LocalizedText(en="", fa=""))

    def __post_init__(self) -> None:
        if self.event_type not in WEATHER_EVENT_TYPES:
            raise ValueError(f"Unsupported weather event type: {self.event_type!r}")
        if not (1 <= self.severity <= 5):
            raise ValueError(f"Severity must be between 1 and 5, got {self.severity}")
        if self.duration_days < 1:
            raise ValueError(f"duration_days must be >= 1, got {self.duration_days}")

    @property
    def is_assertive(self) -> bool:
        return self.severity >= 3 or self.event_type in (
            "flood",
            "drought",
            "natural_storm",
            "extreme_heat",
            "extreme_cold",
            "sudden_weather_shift",
        )

    def to_alert(self, day: int) -> AccessibleMessage:
        label = WEATHER_EVENT_LABELS[self.event_type]
        aria = "assertive" if self.is_assertive else "polite"
        en = (
            f"Weather Alert ({label.en}) in {self.region_id}: severity {self.severity}/5, "
            f"{self.remaining_days} day(s) remaining. {self.notes.en}".strip()
        )
        fa = (
            f"هشدار هواشناسی ({label.fa}) در {self.region_id}: شدت {self.severity} از ۵، "
            f"{self.remaining_days} روز باقی‌مانده. {self.notes.fa}".strip()
        )
        return AccessibleMessage(
            message_id=f"alert-{self.event_id}-d{day}",
            text=LocalizedText(en=en, fa=fa),
            aria_live=aria,
            category="weather_alert",
            day=day,
        )

    def apply_to_climate(self, climate: RegionalClimate) -> None:
        sev = Decimal(str(self.severity))
        if self.event_type == "normal_rain":
            climate.apply_event_overrides(
                rainfall_override_mm=Decimal("6.0") + sev * Decimal("1.5"),
                humidity_delta_pct=Decimal("10.0"),
            )
        elif self.event_type == "heavy_rain":
            climate.apply_event_overrides(
                rainfall_override_mm=Decimal("22.0") + sev * Decimal("7.0"),
                humidity_delta_pct=Decimal("22.0"),
                wind_add_kmh=Decimal("8.0") + sev * Decimal("2.0"),
            )
        elif self.event_type == "snow":
            climate.apply_event_overrides(
                temp_delta_c=Decimal("-4.0") - sev,
                rainfall_override_mm=ZERO,
                snow_add_cm=Decimal("5.0") + sev * Decimal("4.0"),
                humidity_delta_pct=Decimal("15.0"),
            )
        elif self.event_type == "extreme_cold":
            climate.apply_event_overrides(
                temp_delta_c=Decimal("-10.0") - sev * Decimal("2.5"),
                wind_add_kmh=Decimal("12.0"),
            )
        elif self.event_type == "extreme_heat":
            climate.apply_event_overrides(
                temp_delta_c=Decimal("8.0") + sev * Decimal("2.2"),
                humidity_delta_pct=Decimal("-18.0"),
                rainfall_override_mm=ZERO,
                aridity_delta=Decimal("0.12") + sev * Decimal("0.03"),
            )
        elif self.event_type == "dense_fog":
            climate.apply_event_overrides(
                fog_override_pct=Decimal("70.0") + sev * Decimal("6.0"),
                humidity_delta_pct=Decimal("20.0"),
                wind_add_kmh=Decimal("-8.0"),
            )
        elif self.event_type == "strong_wind":
            climate.apply_event_overrides(
                wind_add_kmh=Decimal("25.0") + sev * Decimal("9.0"),
            )
        elif self.event_type == "natural_storm":
            climate.apply_event_overrides(
                rainfall_override_mm=Decimal("30.0") + sev * Decimal("9.0"),
                wind_add_kmh=Decimal("40.0") + sev * Decimal("12.0"),
                humidity_delta_pct=Decimal("25.0"),
            )
        elif self.event_type == "drought":
            climate.apply_event_overrides(
                temp_delta_c=Decimal("3.0") + sev * Decimal("1.4"),
                humidity_delta_pct=Decimal("-22.0") - sev * Decimal("2.0"),
                rainfall_override_mm=ZERO,
                aridity_delta=Decimal("0.20") + sev * Decimal("0.05"),
            )
        elif self.event_type == "flood":
            climate.apply_event_overrides(
                rainfall_override_mm=Decimal("48.0") + sev * Decimal("14.0"),
                humidity_delta_pct=Decimal("30.0"),
                wind_add_kmh=Decimal("18.0") + sev * Decimal("4.0"),
            )
        elif self.event_type == "sudden_weather_shift":
            climate.apply_event_overrides(
                temp_delta_c=Decimal("-6.0") if self.severity % 2 == 0 else Decimal("7.0"),
                wind_add_kmh=Decimal("20.0") + sev * Decimal("4.0"),
                humidity_delta_pct=Decimal("12.0") if self.severity % 2 == 0 else Decimal("-14.0"),
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "region_id": self.region_id,
            "start_day": self.start_day,
            "duration_days": self.duration_days,
            "severity": self.severity,
            "remaining_days": self.remaining_days,
            "notes": self.notes.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherEvent":
        return cls(
            event_id=str(data["event_id"]),
            event_type=str(data["event_type"]),
            region_id=str(data["region_id"]),
            start_day=int(data["start_day"]),
            duration_days=int(data["duration_days"]),
            severity=int(data["severity"]),
            remaining_days=int(data["remaining_days"]),
            notes=LocalizedText.from_dict(data.get("notes", {"en": "", "fa": ""})),
        )


@dataclass
class WeatherEventManager:
    """Manages active events, environmental alerts, and historical archive."""

    active_events: List[WeatherEvent] = field(default_factory=list)
    history: List[WeatherEvent] = field(default_factory=list)
    alerts: List[AccessibleMessage] = field(default_factory=list)
    _counter: int = 0

    def trigger_event(
        self,
        event_type: str,
        region_id: str,
        day: int,
        duration_days: int = 3,
        severity: int = 3,
        notes: Optional[LocalizedText] = None,
    ) -> WeatherEvent:
        self._counter += 1
        event = WeatherEvent(
            event_id=f"wx-{self._counter:04d}",
            event_type=event_type,
            region_id=region_id,
            start_day=day,
            duration_days=duration_days,
            severity=severity,
            remaining_days=duration_days,
            notes=notes or LocalizedText(en="", fa=""),
        )
        self.active_events.append(event)
        self.alerts.append(event.to_alert(day))
        return event

    def apply_active_to_region(self, climate: RegionalClimate) -> List[WeatherEvent]:
        applied: List[WeatherEvent] = []
        for event in self.active_events:
            if event.region_id == climate.region_id and event.remaining_days > 0:
                event.apply_to_climate(climate)
                applied.append(event)
        return applied

    def advance_day(self, day: int) -> None:
        still_active: List[WeatherEvent] = []
        for event in self.active_events:
            event.remaining_days -= 1
            if event.remaining_days > 0:
                still_active.append(event)
            else:
                self.history.append(event)
        self.active_events = still_active

    def active_types_for_region(self, region_id: str) -> List[str]:
        return [e.event_type for e in self.active_events if e.region_id == region_id]

    def max_drought_severity(self, region_id: str) -> int:
        severities = [
            e.severity
            for e in self.active_events
            if e.region_id == region_id and e.event_type == "drought"
        ]
        return max(severities) if severities else 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "active_events": [e.to_dict() for e in self.active_events],
            "history": [e.to_dict() for e in self.history],
            "alerts": [a.to_dict() for a in self.alerts],
            "counter": self._counter,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WeatherEventManager":
        return cls(
            active_events=[WeatherEvent.from_dict(e) for e in data.get("active_events", [])],
            history=[WeatherEvent.from_dict(e) for e in data.get("history", [])],
            alerts=[AccessibleMessage.from_dict(a) for a in data.get("alerts", [])],
            _counter=int(data.get("counter", 0)),
        )
