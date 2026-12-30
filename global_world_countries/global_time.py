"""Global Time Engine: timezones, local clocks, holidays, seasons, travel duration, meeting scheduler, NPC schedules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from typing import Dict, List, Optional, Sequence, Tuple

from .models import City, Country, Hemisphere, Holiday
from .registry import CountryRegistry


@dataclass(frozen=True)
class MeetingSlot:
    start_utc: datetime
    end_utc: datetime
    local_times: Dict[str, str]


class GlobalTimeEngine:
    """Computes city-local clocks, seasons, holidays, travel duration, meetings, and NPC activity states."""

    def __init__(self, registry: CountryRegistry) -> None:
        self.registry = registry

    def _resolve_city(self, city_id: str) -> Tuple[Country, City]:
        hit = self.registry.find_city(city_id)
        if hit is None:
            raise KeyError(f"Unknown city_id: {city_id!r}")
        country, city = hit
        return country, city  # type: ignore[return-value]

    def local_time(self, city_id: str, utc_dt: datetime) -> datetime:
        """Convert a UTC (or tz-aware) datetime to a city's local offset datetime."""
        if utc_dt.tzinfo is None:
            utc_dt = utc_dt.replace(tzinfo=timezone.utc)
        else:
            utc_dt = utc_dt.astimezone(timezone.utc)
        _country, city = self._resolve_city(city_id)
        tz = timezone(timedelta(minutes=city.timezone_offset_minutes))
        return utc_dt.astimezone(tz)

    def is_working_hour(self, city_id: str, utc_dt: datetime) -> bool:
        _country, city = self._resolve_city(city_id)
        loc = self.local_time(city_id, utc_dt)
        return city.working_hours_start <= loc.hour < city.working_hours_end

    def holidays_on(self, country_id: str, month: int, day: int) -> List[Holiday]:
        country = self.registry.require(country_id)
        return [h for h in country.holidays if h.month == month and h.day == day]

    def season_for(self, country_id: str, month: int) -> str:
        """Compute meteorological season aware of Northern, Southern, and Equatorial hemispheres."""
        if not (1 <= month <= 12):
            raise ValueError(f"Month must be 1..12, got {month}")
        country = self.registry.require(country_id)
        if country.hemisphere == Hemisphere.EQUATORIAL:
            return "wet" if month in (4, 5, 6, 10, 11) else "dry"
        if month in (12, 1, 2):
            return "winter" if country.hemisphere == Hemisphere.NORTHERN else "summer"
        if month in (3, 4, 5):
            return "spring" if country.hemisphere == Hemisphere.NORTHERN else "autumn"
        if month in (6, 7, 8):
            return "summer" if country.hemisphere == Hemisphere.NORTHERN else "winter"
        return "autumn" if country.hemisphere == Hemisphere.NORTHERN else "spring"

    def haversine_km(self, city_a_id: str, city_b_id: str) -> float:
        _ca, a = self._resolve_city(city_a_id)
        _cb, b = self._resolve_city(city_b_id)
        r = 6371.0
        lat1, lon1 = math.radians(a.latitude), math.radians(a.longitude)
        lat2, lon2 = math.radians(b.latitude), math.radians(b.longitude)
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        return round(2 * r * math.asin(math.sqrt(h)), 2)

    def estimate_travel_hours(
        self,
        from_city_id: str,
        to_city_id: str,
        mode: str = "flight",
    ) -> float:
        """Calculate international travel duration including realistic terminal overhead."""
        if from_city_id == to_city_id:
            return 0.0
        distance_km = self.haversine_km(from_city_id, to_city_id)
        speeds = {
            "flight": (800.0, 2.0),
            "rail": (180.0, 0.5),
            "sea": (35.0, 1.0),
            "road": (85.0, 0.25),
        }
        if mode not in speeds:
            raise ValueError(f"Unsupported travel mode: {mode!r}")
        speed_kmh, overhead_h = speeds[mode]
        return round(distance_km / speed_kmh + overhead_h, 2)

    def find_meeting_slots(
        self,
        city_ids: Sequence[str],
        date_utc: datetime,
        duration_hours: int = 1,
    ) -> List[MeetingSlot]:
        """Return UTC hour slots where every participant city is within its working hours."""
        if not city_ids:
            return []
        if duration_hours < 1 or duration_hours > 8:
            raise ValueError("duration_hours must be between 1 and 8")
        day_start = datetime(
            date_utc.year, date_utc.month, date_utc.day, 0, 0, tzinfo=timezone.utc
        )
        slots: List[MeetingSlot] = []
        for hour in range(0, 24 - duration_hours + 1):
            start = day_start + timedelta(hours=hour)
            end = start + timedelta(hours=duration_hours)
            if all(
                self.is_working_hour(cid, start)
                and self.is_working_hour(cid, end - timedelta(minutes=1))
                for cid in city_ids
            ):
                locals_map = {
                    cid: self.local_time(cid, start).strftime("%Y-%m-%d %H:%M %z")
                    for cid in city_ids
                }
                slots.append(MeetingSlot(start_utc=start, end_utc=end, local_times=locals_map))
        return slots

    def npc_activity_state(self, city_id: str, utc_dt: datetime) -> str:
        """Link local city time (and national holidays) to an NPC's daily activity state."""
        country, city = self._resolve_city(city_id)
        loc = self.local_time(city_id, utc_dt)
        if self.holidays_on(country.country_id, loc.month, loc.day):
            return "holiday_celebration"
        hour = loc.hour
        if 0 <= hour < 6:
            return "sleeping"
        if 6 <= hour < city.working_hours_start:
            return "commuting_or_morning"
        if city.working_hours_start <= hour < city.working_hours_end:
            return "working"
        if city.working_hours_end <= hour < 22:
            return "leisure_or_dinner"
        return "winding_down"
