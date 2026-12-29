"""Game clock, calendar, day phases, and event hooks for Paradise."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List

from .climate_profiles import Season

HookCallback = Callable[["TimeSystem"], None]

MINUTES_PER_HOUR = 60
HOURS_PER_DAY = 24
MINUTES_PER_DAY = MINUTES_PER_HOUR * HOURS_PER_DAY
DAYS_PER_MONTH = 30
MONTHS_PER_YEAR = 12
DAYS_PER_YEAR = DAYS_PER_MONTH * MONTHS_PER_YEAR

WEEKDAYS_EN = (
    "Saturday",
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
)
WEEKDAYS_FA = (
    "شنبه",
    "یکشنبه",
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنجشنبه",
    "جمعه",
)

MONTHS_EN = (
    "Farvardin",
    "Ordibehesht",
    "Khordad",
    "Tir",
    "Mordad",
    "Shahrivar",
    "Mehr",
    "Aban",
    "Azar",
    "Dey",
    "Bahman",
    "Esfand",
)
MONTHS_FA = (
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
)


class DayPhase(str, Enum):
    NIGHT = "night"
    DAWN = "dawn"
    MORNING = "morning"
    NOON = "noon"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    DUSK = "dusk"

    @property
    def label_en(self) -> str:
        return self.value.capitalize()

    @property
    def label_fa(self) -> str:
        return {
            DayPhase.NIGHT: "شب",
            DayPhase.DAWN: "سپیده‌دم",
            DayPhase.MORNING: "صبح",
            DayPhase.NOON: "ظهر",
            DayPhase.AFTERNOON: "بعدازظهر",
            DayPhase.EVENING: "عصر",
            DayPhase.DUSK: "غروب",
        }[self]


@dataclass(frozen=True)
class TimeSnapshot:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    total_minutes: int
    season: Season
    day_phase: DayPhase
    weekday_index: int
    is_daylight: bool
    is_rush_hour: bool


class TimeSystem:
    """Deterministic simulation clock with clean event hooks and JSON save/load."""

    def __init__(
        self,
        year: int = 1,
        month: int = 1,
        day: int = 1,
        hour: int = 8,
        minute: int = 0,
        time_scale: float = 60.0,
    ) -> None:
        if year < 1:
            raise ValueError("year must be >= 1")
        if not (1 <= month <= MONTHS_PER_YEAR):
            raise ValueError(f"month must be between 1 and {MONTHS_PER_YEAR}")
        if not (1 <= day <= DAYS_PER_MONTH):
            raise ValueError(f"day must be between 1 and {DAYS_PER_MONTH}")
        if not (0 <= hour < HOURS_PER_DAY):
            raise ValueError(f"hour must be between 0 and {HOURS_PER_DAY - 1}")
        if not (0 <= minute < MINUTES_PER_HOUR):
            raise ValueError(f"minute must be between 0 and {MINUTES_PER_HOUR - 1}")

        self._total_minutes: int = (
            (year - 1) * DAYS_PER_YEAR * MINUTES_PER_DAY
            + (month - 1) * DAYS_PER_MONTH * MINUTES_PER_DAY
            + (day - 1) * MINUTES_PER_DAY
            + hour * MINUTES_PER_HOUR
            + minute
        )
        self._time_scale: float = max(0.0, float(time_scale))
        self._paused: bool = False
        self._fractional_minutes: float = 0.0

        self._hour_hooks: List[HookCallback] = []
        self._day_hooks: List[HookCallback] = []
        self._season_hooks: List[HookCallback] = []
        self._year_hooks: List[HookCallback] = []
        self._phase_hooks: List[HookCallback] = []

    @property
    def total_minutes(self) -> int:
        return self._total_minutes

    @property
    def year(self) -> int:
        return (self._total_minutes // (DAYS_PER_YEAR * MINUTES_PER_DAY)) + 1

    @property
    def day_of_year(self) -> int:
        return (self._total_minutes // MINUTES_PER_DAY) % DAYS_PER_YEAR + 1

    @property
    def month(self) -> int:
        return ((self.day_of_year - 1) // DAYS_PER_MONTH) + 1

    @property
    def day(self) -> int:
        return ((self.day_of_year - 1) % DAYS_PER_MONTH) + 1

    @property
    def hour(self) -> int:
        return (self._total_minutes // MINUTES_PER_HOUR) % HOURS_PER_DAY

    @property
    def minute(self) -> int:
        return self._total_minutes % MINUTES_PER_HOUR

    @property
    def weekday_index(self) -> int:
        return (self._total_minutes // MINUTES_PER_DAY) % 7

    @property
    def season(self) -> Season:
        month = self.month
        if month in (1, 2, 3):
            return Season.SPRING
        if month in (4, 5, 6):
            return Season.SUMMER
        if month in (7, 8, 9):
            return Season.AUTUMN
        return Season.WINTER

    @property
    def day_phase(self) -> DayPhase:
        h = self.hour
        if 5 <= h < 7:
            return DayPhase.DAWN
        if 7 <= h < 11:
            return DayPhase.MORNING
        if 11 <= h < 14:
            return DayPhase.NOON
        if 14 <= h < 17:
            return DayPhase.AFTERNOON
        if 17 <= h < 19:
            return DayPhase.EVENING
        if 19 <= h < 21:
            return DayPhase.DUSK
        return DayPhase.NIGHT

    @property
    def is_daylight(self) -> bool:
        return 6 <= self.hour < 19

    @property
    def is_rush_hour(self) -> bool:
        """Morning and evening commute windows (excluding Friday weekend)."""
        if self.weekday_index == 6:
            return False
        return (7 <= self.hour < 9) or (17 <= self.hour < 20)

    @property
    def sun_progress(self) -> float:
        """0.0 at 06:00 sunrise, 0.5 at 12:30 peak, 1.0 at 19:00 sunset; 0.0 at night."""
        minutes_today = self.hour * 60 + self.minute
        sunrise = 6 * 60
        sunset = 19 * 60
        if minutes_today <= sunrise or minutes_today >= sunset:
            return 0.0
        return (minutes_today - sunrise) / (sunset - sunrise)

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def time_scale(self) -> float:
        return self._time_scale

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def set_time_scale(self, scale: float) -> None:
        if scale < 0:
            raise ValueError("time_scale must be >= 0")
        self._time_scale = float(scale)

    # Event subscriptions
    def on_hour(self, callback: HookCallback) -> None:
        if callback not in self._hour_hooks:
            self._hour_hooks.append(callback)

    def on_day(self, callback: HookCallback) -> None:
        if callback not in self._day_hooks:
            self._day_hooks.append(callback)

    def on_season(self, callback: HookCallback) -> None:
        if callback not in self._season_hooks:
            self._season_hooks.append(callback)

    def on_year(self, callback: HookCallback) -> None:
        if callback not in self._year_hooks:
            self._year_hooks.append(callback)

    def on_phase_change(self, callback: HookCallback) -> None:
        if callback not in self._phase_hooks:
            self._phase_hooks.append(callback)

    def unsubscribe(self, callback: HookCallback) -> None:
        for hook_list in (
            self._hour_hooks,
            self._day_hooks,
            self._season_hooks,
            self._year_hooks,
            self._phase_hooks,
        ):
            if callback in hook_list:
                hook_list.remove(callback)

    def update(self, real_seconds: float) -> List[str]:
        """Advance simulation clock using real elapsed seconds * time_scale / 60."""
        if self._paused or real_seconds <= 0 or self._time_scale <= 0:
            return []
        self._fractional_minutes += (real_seconds * self._time_scale) / 60.0
        whole_minutes = int(self._fractional_minutes)
        if whole_minutes <= 0:
            return []
        self._fractional_minutes -= whole_minutes
        return self.advance(whole_minutes)

    def advance(self, minutes: int) -> List[str]:
        """Advance time by integer minutes, firing every crossed boundary hook in order."""
        if minutes < 0:
            raise ValueError("minutes must be >= 0")
        if minutes == 0:
            return []

        events: List[str] = []
        target = self._total_minutes + minutes

        while self._total_minutes < target:
            prev_phase = self.day_phase
            prev_day = (self.year, self.month, self.day)
            prev_season = self.season
            prev_year = self.year

            next_hour_boundary = ((self._total_minutes // MINUTES_PER_HOUR) + 1) * MINUTES_PER_HOUR
            step_to = min(target, next_hour_boundary)
            self._total_minutes = step_to

            if self._total_minutes % MINUTES_PER_HOUR == 0:
                events.append("hour")
                for cb in list(self._hour_hooks):
                    cb(self)

            if self.day_phase != prev_phase:
                events.append("phase")
                for cb in list(self._phase_hooks):
                    cb(self)

            if (self.year, self.month, self.day) != prev_day:
                events.append("day")
                for cb in list(self._day_hooks):
                    cb(self)

            if self.season != prev_season:
                events.append("season")
                for cb in list(self._season_hooks):
                    cb(self)

            if self.year != prev_year:
                events.append("year")
                for cb in list(self._year_hooks):
                    cb(self)

        return events

    def weekday_name(self, lang: str = "fa") -> str:
        return WEEKDAYS_FA[self.weekday_index] if lang == "fa" else WEEKDAYS_EN[self.weekday_index]

    def month_name(self, lang: str = "fa") -> str:
        return MONTHS_FA[self.month - 1] if lang == "fa" else MONTHS_EN[self.month - 1]

    def formatted_time(self, lang: str = "fa") -> str:
        hh = f"{self.hour:02d}"
        mm = f"{self.minute:02d}"
        return f"{hh}:{mm}" if lang in ("fa", "en") else f"{hh}:{mm}"

    def formatted_date(self, lang: str = "fa") -> str:
        if lang == "fa":
            return f"{self.weekday_name('fa')}، {self.day} {self.month_name('fa')} سال {self.year}"
        return f"{self.weekday_name('en')}, {self.month_name('en')} {self.day}, Year {self.year}"

    def snapshot(self) -> TimeSnapshot:
        return TimeSnapshot(
            year=self.year,
            month=self.month,
            day=self.day,
            hour=self.hour,
            minute=self.minute,
            total_minutes=self._total_minutes,
            season=self.season,
            day_phase=self.day_phase,
            weekday_index=self.weekday_index,
            is_daylight=self.is_daylight,
            is_rush_hour=self.is_rush_hour,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_minutes": self._total_minutes,
            "time_scale": self._time_scale,
            "paused": self._paused,
            "fractional_minutes": self._fractional_minutes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TimeSystem":
        obj = cls(time_scale=float(data.get("time_scale", 60.0)))
        obj._total_minutes = int(data["total_minutes"])
        obj._paused = bool(data.get("paused", False))
        obj._fractional_minutes = float(data.get("fractional_minutes", 0.0))
        return obj
