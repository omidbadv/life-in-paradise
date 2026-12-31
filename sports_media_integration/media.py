"""Section A: Sports Media Ecosystem.

Strictly fictional / in-world TV network, radio network, magazines, news agency,
NPC journalists, play-by-play reporters, match commentators, athlete interviews,
match analysis, league intro shows, athlete spotlight shows, results archive,
live audio-ready broadcasts (text-only / screen-reader compatible, no forced TTS),
and independent licensed in-world content.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .models import MatchRecord, SimulationWorld


@dataclass
class MediaOutlet:
    outlet_id: str
    name: str
    outlet_type: str  # tv_network, radio_network, magazine, news_agency
    language_support: List[str] = field(default_factory=lambda: ["en", "fa"])
    licensed_independent: bool = True


@dataclass
class MediaPersonality:
    person_id: str
    name: str
    role: str  # journalist, play_by_play, commentator
    outlet_id: str
    specialty_sport: str


@dataclass
class BroadcastShow:
    show_id: str
    title_en: str
    title_fa: str
    show_type: str  # interview, match_analysis, league_intro, athlete_spotlight, live_audio
    outlet_id: str
    host_name: str
    subject_id: str
    script_en: str
    script_fa: str
    aria_live: str = "polite"  # polite or assertive


@dataclass
class LicensedContentItem:
    content_id: str
    title: str
    creator_outlet_id: str
    license_code: str
    category: str


class SportsMediaNetwork:
    """In-world sports media hub powering shows, commentary, and archives."""

    def __init__(self) -> None:
        self.outlets: Dict[str, MediaOutlet] = {
            "TV-PSN": MediaOutlet("TV-PSN", "Paradise Sports Network", "tv_network"),
            "RAD-HSR": MediaOutlet("RAD-HSR", "Horizon Sports Radio", "radio_network"),
            "MAG-AAM": MediaOutlet("MAG-AAM", "Apex Athletics Monthly", "magazine"),
            "MAG-CPR": MediaOutlet("MAG-CPR", "Crown Pitch Review", "magazine"),
            "AGY-VSW": MediaOutlet("AGY-VSW", "Veridian Sports Wire", "news_agency"),
        }
        self.personalities: Dict[str, MediaPersonality] = {
            "MED-01": MediaPersonality("MED-01", "Leila Ramezani", "journalist", "AGY-VSW", "football"),
            "MED-02": MediaPersonality("MED-02", "Marcus Holloway", "play_by_play", "TV-PSN", "football"),
            "MED-03": MediaPersonality("MED-03", "Soren Halvorsen", "commentator", "RAD-HSR", "basketball"),
            "MED-04": MediaPersonality("MED-04", "Yasmin Farhadi", "journalist", "MAG-AAM", "athletics"),
            "MED-05": MediaPersonality("MED-05", "Daniela Ortega", "commentator", "TV-PSN", "swimming"),
        }
        self.shows: List[BroadcastShow] = []
        self.results_archive: List[Dict[str, str]] = []
        self.licensed_catalog: List[LicensedContentItem] = [
            LicensedContentItem(
                "LIC-001",
                "Origins of the Veridian Cup",
                "MAG-CPR",
                "INWORLD-LIC-2026-01",
                "documentary",
            ),
            LicensedContentItem(
                "LIC-002",
                "High-Altitude Training Chronicles",
                "TV-PSN",
                "INWORLD-LIC-2026-02",
                "docuseries",
            ),
            LicensedContentItem(
                "LIC-003",
                "Voices from the Sideline",
                "RAD-HSR",
                "INWORLD-LIC-2026-03",
                "podcast_series",
            ),
        ]

    def produce_athlete_interview(self, world: SimulationWorld, athlete_id: str) -> BroadcastShow:
        ath = world.athletes[athlete_id]
        journalist = self.personalities["MED-01"]
        club_name = world.clubs[ath.club_id].name if ath.club_id and ath.club_id in world.clubs else "Independent"
        show = BroadcastShow(
            show_id=f"SHW-INT-{len(self.shows) + 1:04d}",
            title_en=f"One-on-One with {ath.name}",
            title_fa=f"گفت‌وگوی اختصاصی با {ath.name}",
            show_type="interview",
            outlet_id=journalist.outlet_id,
            host_name=journalist.name,
            subject_id=ath.athlete_id,
            script_en=f"{journalist.name} interviews {ath.name} ({club_name}) after {ath.training_sessions} recorded training sessions (skill {ath.skill}).",
            script_fa=f"{journalist.name} با {ath.name} ({club_name}) پس از {ath.training_sessions} جلسه تمرین ثبت‌شده (مهارت {ath.skill}) گفت‌وگو می‌کند.",
            aria_live="polite",
        )
        self.shows.append(show)
        return show

    def produce_match_analysis(self, world: SimulationWorld, match: MatchRecord) -> BroadcastShow:
        home = world.teams[match.home_team_id].name if match.home_team_id in world.teams else match.home_team_id
        away = world.teams[match.away_team_id].name if match.away_team_id in world.teams else match.away_team_id
        analyst = self.personalities["MED-03"]
        self.results_archive.append(
            {
                "match_id": match.match_id,
                "date": match.date,
                "sport": match.sport,
                "summary": f"{home} {match.home_score}-{match.away_score} {away}",
            }
        )
        show = BroadcastShow(
            show_id=f"SHW-ANL-{len(self.shows) + 1:04d}",
            title_en=f"Match Analysis: {home} vs {away}",
            title_fa=f"تحلیل مسابقه: {home} برابر {away}",
            show_type="match_analysis",
            outlet_id="TV-PSN",
            host_name=analyst.name,
            subject_id=match.match_id,
            script_en=f"Final verified score: {home} {match.home_score} - {match.away_score} {away}. Attendance: {match.attendance}.",
            script_fa=f"نتیجه نهایی تأییدشده: {home} {match.home_score} - {match.away_score} {away}. تماشاگران: {match.attendance}.",
            aria_live="polite",
        )
        self.shows.append(show)
        return show

    def produce_league_intro(self, world: SimulationWorld, league_id: str) -> BroadcastShow:
        league = world.leagues[league_id]
        show = BroadcastShow(
            show_id=f"SHW-LGI-{len(self.shows) + 1:04d}",
            title_en=f"Season Preview: {league.name}",
            title_fa=f"معرفی لیگ: {league.name}",
            show_type="league_intro",
            outlet_id="TV-PSN",
            host_name=self.personalities["MED-02"].name,
            subject_id=league.league_id,
            script_en=f"Welcome to {league.name} ({league.season}) featuring {len(league.team_ids)} clubs competing across the season.",
            script_fa=f"به معرفی {league.name} ({league.season}) با حضور {len(league.team_ids)} تیم خوش آمدید.",
            aria_live="polite",
        )
        self.shows.append(show)
        return show

    def produce_athlete_spotlight(self, world: SimulationWorld, athlete_id: str) -> BroadcastShow:
        ath = world.athletes[athlete_id]
        show = BroadcastShow(
            show_id=f"SHW-SPT-{len(self.shows) + 1:04d}",
            title_en=f"Athlete Spotlight: {ath.name}",
            title_fa=f"معرفی ورزشکار: {ath.name}",
            show_type="athlete_spotlight",
            outlet_id="MAG-AAM",
            host_name=self.personalities["MED-04"].name,
            subject_id=ath.athlete_id,
            script_en=f"Spotlight on {ath.name}, age {ath.age}, {ath.sport} athlete with skill rating {ath.skill}.",
            script_fa=f"نگاهی ویژه به {ath.name}، {ath.age} ساله، ورزشکار {ath.sport} با سطح مهارت {ath.skill}.",
            aria_live="polite",
        )
        self.shows.append(show)
        return show

    def create_live_audio_broadcast(
        self,
        world: SimulationWorld,
        match: MatchRecord,
        minute: int = 90,
        note_en: Optional[str] = None,
        note_fa: Optional[str] = None,
    ) -> BroadcastShow:
        home = world.teams[match.home_team_id].name if match.home_team_id in world.teams else match.home_team_id
        away = world.teams[match.away_team_id].name if match.away_team_id in world.teams else match.away_team_id
        reporter = self.personalities["MED-02"]
        en_text = note_en or f"[{minute}'] Live on Horizon Sports Radio: {home} {match.home_score}, {away} {match.away_score}."
        fa_text = note_fa or f"[دقیقه {minute}] پخش زنده رادیو ورزش افق: {home} {match.home_score}، {away} {match.away_score}."
        show = BroadcastShow(
            show_id=f"SHW-AUD-{len(self.shows) + 1:04d}",
            title_en=f"Live Commentary: {home} vs {away}",
            title_fa=f"گزارش زنده: {home} برابر {away}",
            show_type="live_audio",
            outlet_id="RAD-HSR",
            host_name=reporter.name,
            subject_id=match.match_id,
            script_en=en_text,
            script_fa=fa_text,
            aria_live="assertive",
        )
        self.shows.append(show)
        return show
