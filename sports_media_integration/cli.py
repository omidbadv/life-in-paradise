"""Section G: Voice-Ready Bilingual Accessibility CLI.

Supports Persian ('fa', dir='rtl') and English ('en', dir='ltr') with
aria-live ('polite' / 'assertive') output envelopes for NVDA / system screen
readers. Text-first, keyboard-first — does NOT force any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .media import SportsMediaNetwork
from .models import SimulationWorld


@dataclass
class Announcement:
    text: str
    lang: str
    direction: str  # "rtl" or "ltr"
    aria_live: str  # "polite" or "assertive"

    def render_tag(self) -> str:
        return f'[lang="{self.lang}" dir="{self.direction}" aria-live="{self.aria_live}"] {self.text}'


class AccessibleSportsCLI:
    """Keyboard-first, screen-reader-friendly CLI dispatcher."""

    def __init__(self, lang: str = "en") -> None:
        self.set_language(lang)

    def set_language(self, lang: str) -> None:
        if lang not in {"en", "fa"}:
            raise ValueError(f"Unsupported language '{lang}'; use 'en' or 'fa'.")
        self.lang = lang
        self.direction = "rtl" if lang == "fa" else "ltr"

    def announce(self, text: str, aria_live: str = "polite") -> Announcement:
        if aria_live not in {"polite", "assertive"}:
            aria_live = "polite"
        return Announcement(text=text, lang=self.lang, direction=self.direction, aria_live=aria_live)

    def format_menu(self) -> Announcement:
        if self.lang == "fa":
            text = (
                "منوی ورزشی (کلیدها): "
                "[1] مسابقات | [2] جدول لیگ | [3] برنامه رویدادها | [4] نتایج | "
                "[5] عضویت‌ها | [6] برنامه تمرین | [7] قراردادها | [8] مشخصات ورزشگاه | "
                "[9] مسیر حمل‌ونقل | [0] گزارش زنده | [L] تغییر زبان | [Q] خروج"
            )
        else:
            text = (
                "Sports Menu (keys): "
                "[1] Matches | [2] Standings | [3] Schedules | [4] Results | "
                "[5] Memberships | [6] Training Plans | [7] Contracts | [8] Stadium Specs | "
                "[9] Transit Directions | [0] Live Commentary | [L] Switch Language | [Q] Quit"
            )
        return self.announce(text, "polite")

    def dispatch(
        self,
        key: str,
        world: SimulationWorld,
        media: Optional[SportsMediaNetwork] = None,
    ) -> Announcement:
        k = key.strip().upper()
        if k == "L":
            self.set_language("fa" if self.lang == "en" else "en")
            msg = "زبان به فارسی تغییر یافت." if self.lang == "fa" else "Language switched to English."
            return self.announce(msg, "polite")

        if k == "1":
            return self._matches_announcement(world)
        if k == "2":
            return self._standings_announcement(world)
        if k == "3":
            return self._schedules_announcement(world)
        if k == "4":
            return self._results_announcement(world)
        if k == "5":
            return self._memberships_announcement(world)
        if k == "6":
            return self._training_announcement(world)
        if k == "7":
            return self._contracts_announcement(world)
        if k == "8":
            return self._stadiums_announcement(world)
        if k == "9":
            return self._transit_announcement(world)
        if k == "0":
            return self._live_commentary_announcement(world, media)
        if k == "Q":
            msg = "خروج از رابط ورزشی." if self.lang == "fa" else "Exiting sports interface."
            return self.announce(msg, "polite")

        msg = f"کلید نامعتبر: {key}. برای راهنما از منو استفاده کنید." if self.lang == "fa" else f"Unknown key: {key}. Use menu keys 0-9, L, or Q."
        return self.announce(msg, "assertive")

    def _matches_announcement(self, world: SimulationWorld) -> Announcement:
        if not world.matches:
            return self.announce("هیچ مسابقه‌ای ثبت نشده است." if self.lang == "fa" else "No matches recorded.", "polite")
        parts: List[str] = []
        for m in list(world.matches.values())[-5:]:
            h = world.teams[m.home_team_id].name if m.home_team_id in world.teams else m.home_team_id
            a = world.teams[m.away_team_id].name if m.away_team_id in world.teams else m.away_team_id
            parts.append(f"{m.date}: {h} {m.home_score}-{m.away_score} {a}")
        prefix = "آخرین مسابقات: " if self.lang == "fa" else "Recent matches: "
        return self.announce(prefix + " | ".join(parts), "polite")

    def _standings_announcement(self, world: SimulationWorld) -> Announcement:
        if not world.leagues:
            return self.announce("هیچ لیگی فعال نیست." if self.lang == "fa" else "No active leagues.", "polite")
        league = next(iter(world.leagues.values()))
        ordered = sorted(
            league.standings.values(),
            key=lambda s: (-s.points, -s.goal_difference, -s.goals_for, s.team_name),
        )
        rows = [f"{i}. {s.team_name} ({s.points}pt, P{s.played})" for i, s in enumerate(ordered, start=1)]
        prefix = f"جدول {league.name}: " if self.lang == "fa" else f"Standings for {league.name}: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _schedules_announcement(self, world: SimulationWorld) -> Announcement:
        events = list(world.major_events.values())[:5]
        if not events:
            return self.announce("رویدادی برنامه‌ریزی نشده است." if self.lang == "fa" else "No upcoming events scheduled.", "polite")
        rows = [f"{e.name} ({e.start_date} -> {e.end_date}, {e.host_city})" for e in events]
        prefix = "برنامه رویدادها: " if self.lang == "fa" else "Event schedules: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _results_announcement(self, world: SimulationWorld) -> Announcement:
        lines: List[str] = []
        for ev in world.major_events.values():
            for res in ev.results[:3]:
                lines.append(f"{ev.name} - {res.discipline}: #{res.rank} {res.participant_name} ({res.score_display})")
        if not lines:
            return self.announce("نتیجه رویدادی ثبت نشده است." if self.lang == "fa" else "No major event results recorded yet.", "polite")
        prefix = "نتایج ثبت‌شده: " if self.lang == "fa" else "Recorded results: "
        return self.announce(prefix + " | ".join(lines[:5]), "polite")

    def _memberships_announcement(self, world: SimulationWorld) -> Announcement:
        if not world.memberships:
            return self.announce("عضویتی ثبت نشده است." if self.lang == "fa" else "No active club memberships.", "polite")
        rows = [f"{m.athlete_id}@{m.club_id} ({m.tier}, {m.monthly_fee}/mo)" for m in list(world.memberships.values())[:5]]
        prefix = "عضویت‌های فعال: " if self.lang == "fa" else "Active memberships: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _training_announcement(self, world: SimulationWorld) -> Announcement:
        rows = [f"{a.name}: {a.training_sessions} sessions, skill {a.skill}" for a in list(world.athletes.values())[:5]]
        prefix = "برنامه تمرین: " if self.lang == "fa" else "Training plans: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _contracts_announcement(self, world: SimulationWorld) -> Announcement:
        if not world.contracts:
            return self.announce("قراردادی ثبت نشده است." if self.lang == "fa" else "No contracts recorded.", "polite")
        rows = [f"{c.athlete_id} -> {c.club_id}: {c.salary} ({c.term_months}m, bonus {c.signing_bonus})" for c in list(world.contracts.values())[:5]]
        prefix = "قراردادها: " if self.lang == "fa" else "Contracts: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _stadiums_announcement(self, world: SimulationWorld) -> Announcement:
        rows = [f"{s.name} ({s.city}, cap {s.capacity})" for s in list(world.stadiums.values())[:5]]
        prefix = "مشخصات ورزشگاه‌ها: " if self.lang == "fa" else "Stadium specs: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _transit_announcement(self, world: SimulationWorld) -> Announcement:
        rows = [f"{s.name}: {s.transit_line} -> {s.transit_station}" for s in list(world.stadiums.values())[:5]]
        prefix = "مسیر حمل‌ونقل ورزشگاه‌ها: " if self.lang == "fa" else "Transit directions: "
        return self.announce(prefix + " | ".join(rows), "polite")

    def _live_commentary_announcement(
        self,
        world: SimulationWorld,
        media: Optional[SportsMediaNetwork],
    ) -> Announcement:
        if media and media.shows:
            live = [s for s in media.shows if s.show_type == "live_audio"]
            if live:
                last = live[-1]
                return self.announce(last.script_fa if self.lang == "fa" else last.script_en, "assertive")
        if world.matches:
            m = list(world.matches.values())[-1]
            h = world.teams[m.home_team_id].name if m.home_team_id in world.teams else m.home_team_id
            a = world.teams[m.away_team_id].name if m.away_team_id in world.teams else m.away_team_id
            msg = (
                f"گزارش زنده: {h} {m.home_score} برابر {a} {m.away_score}."
                if self.lang == "fa"
                else f"Live feed: {h} {m.home_score}, {a} {m.away_score}."
            )
            return self.announce(msg, "assertive")
        return self.announce("پخش زنده‌ای در دسترس نیست." if self.lang == "fa" else "No live commentary available.", "polite")


def run_interactive_cli(world: SimulationWorld, media: Optional[SportsMediaNetwork] = None, lang: str = "en") -> None:
    """Interactive keyboard-first loop reading lines from stdin."""
    cli = AccessibleSportsCLI(lang=lang)
    print(cli.format_menu().render_tag())
    while True:
        try:
            key = input("> ")
        except EOFError:
            break
        ann = cli.dispatch(key, world, media)
        print(ann.render_tag())
        if key.strip().upper() == "Q":
            break
