"""Section F: Keyboard-first, screen-reader/NVDA-friendly bilingual CLI & voice-ready announcer.

Outputs clean text-first lines with lang, dir="rtl"/"ltr", and aria-live="polite"/"assertive".
Does NOT force any custom TTS engine.
"""

from __future__ import annotations

from typing import Callable, List, Optional

from .clubs import ClubRegistry, SportsClub
from .i18n import Announcement, AriaLive, announce, get_dir, normalize_lang
from .management import FacilityManager
from .models import BookingKind, CharacterProfile, Coordinates
from .venues import Venue, VenueRegistry


class AccessibleSportsCLI:
    """Keyboard-first, voice-ready CLI interface for Paradise Sports Infrastructure."""

    def __init__(
        self,
        venue_registry: VenueRegistry,
        club_registry: ClubRegistry,
        facility_manager: FacilityManager,
        character: Optional[CharacterProfile] = None,
        lang: str = "en",
        printer: Optional[Callable[[str], None]] = None,
        prompter: Optional[Callable[[str], str]] = None,
    ) -> None:
        self.venue_registry = venue_registry
        self.club_registry = club_registry
        self.facility_manager = facility_manager
        self.character = character or CharacterProfile(
            character_id="PLY-DEFAULT",
            name="Default Player",
            is_blind=False,
            preferred_lang=lang,
        )
        self.lang = normalize_lang(lang)
        self.printer = printer or print
        self.prompter = prompter or input
        self.history: List[Announcement] = []

    @property
    def direction(self) -> str:
        return get_dir(self.lang)

    def emit(self, key: str, aria_live: AriaLive = AriaLive.POLITE, **kwargs: object) -> Announcement:
        ann = announce(key, lang=self.lang, aria_live=aria_live, **kwargs)
        self.history.append(ann)
        self.printer(ann.format_line(include_attrs=True))
        return ann

    def toggle_language(self) -> Announcement:
        self.lang = "fa" if self.lang == "en" else "en"
        self.character.preferred_lang = self.lang
        return self.emit("menu_switch_lang", aria_live=AriaLive.ASSERTIVE)

    def player_coordinates(self) -> Coordinates:
        return Coordinates(self.character.location_lat, self.character.location_lon)

    def announce_venue(self, venue: Venue) -> Announcement:
        dist = venue.distance_from_km(self.player_coordinates())
        ann = self.emit(
            "venue_announcement",
            aria_live=AriaLive.POLITE,
            name=venue.name,
            sport=venue.sport_type,
            city=venue.city,
            district=venue.district,
            distance_km=dist,
            athlete_cap=venue.athlete_capacity,
            spectator_cap=venue.spectator_capacity,
            hours=venue.operating_hours.format_text(),
            fee=str(venue.usage_fee),
            status=venue.maintenance_status.value,
        )
        return ann

    def announce_distance_and_location(self, venue: Venue) -> Announcement:
        dist = venue.distance_from_km(self.player_coordinates())
        return self.emit(
            "distance_location_announcement",
            aria_live=AriaLive.POLITE,
            city=venue.city,
            district=venue.district,
            lat=venue.coordinates.latitude,
            lon=venue.coordinates.longitude,
            distance_km=dist,
        )

    def announce_sport_type(self, venue: Venue) -> Announcement:
        return self.emit(
            "sport_type_announcement",
            aria_live=AriaLive.POLITE,
            sport_type=venue.sport_type,
            venue_type=venue.venue_type.value,
        )

    def announce_capacity_and_hours(self, venue: Venue) -> Announcement:
        return self.emit(
            "capacity_hours_announcement",
            aria_live=AriaLive.POLITE,
            athlete_cap=venue.athlete_capacity,
            spectator_cap=venue.spectator_capacity,
            hours=venue.operating_hours.format_text(),
        )

    def announce_ambient_audio(self, venue: Venue) -> Announcement:
        return self.emit(
            "venue_audio_profile",
            aria_live=AriaLive.POLITE,
            description=venue.ambient_audio_profile.describe(self.lang),
        )

    def voice_ready_search(self, query: str = "") -> List[Announcement]:
        """Search venues by spoken/typed keyword and return structured announcements."""
        results = self.venue_registry.search(query=query, near=self.player_coordinates())
        out: List[Announcement] = []
        if not results:
            out.append(self.emit("no_venues_found", aria_live=AriaLive.ASSERTIVE))
            return out
        out.append(self.emit("search_results_count", aria_live=AriaLive.POLITE, count=len(results)))
        for venue, _dist in results:
            out.append(self.announce_venue(venue))
        return out

    def voice_ready_book(
        self,
        venue_id: str,
        date: str,
        start_hour: int,
        end_hour: int,
        booking_kind: BookingKind = BookingKind.HALL,
        athletes_count: int = 1,
        spectators_count: int = 0,
    ) -> Announcement:
        """Perform a booking with polite confirmation or assertive error announcement."""
        try:
            venue = self.venue_registry.get(venue_id)
            if venue is None:
                raise KeyError(f"Unknown venue: {venue_id}")
            booking = self.facility_manager.book(
                venue_id=venue_id,
                character_id=self.character.character_id,
                booking_kind=booking_kind,
                date=date,
                start_hour=start_hour,
                end_hour=end_hour,
                athletes_count=athletes_count,
                spectators_count=spectators_count,
            )
            return self.emit(
                "booking_confirmed",
                aria_live=AriaLive.ASSERTIVE,
                booking_id=booking.booking_id,
                venue_name=venue.name,
                date=booking.date,
                start_hour=booking.start_hour,
                end_hour=booking.end_hour,
                total_fee=str(booking.total_fee),
            )
        except (ValueError, KeyError, RuntimeError) as exc:
            return self.emit("booking_failed", aria_live=AriaLive.ASSERTIVE, reason=str(exc))

    def announce_club(self, club: SportsClub) -> Announcement:
        return self.emit(
            "club_announcement",
            aria_live=AriaLive.POLITE,
            name=club.name,
            club_type=club.club_type.value,
            branches=len(club.branches),
            monthly=str(club.monthly_tuition),
            annual=str(club.annual_tuition),
            members=club.active_member_count(),
        )

    def print_menu(self) -> None:
        self.emit("menu_search_venues", aria_live=AriaLive.POLITE)
        self.emit("menu_list_venues", aria_live=AriaLive.POLITE)
        self.emit("menu_book_venue", aria_live=AriaLive.POLITE)
        self.emit("menu_list_clubs", aria_live=AriaLive.POLITE)

    def run_interactive(self, max_turns: int = 50) -> None:
        """Keyboard-first loop compatible with NVDA / system screen readers."""
        self.emit("cli_welcome", aria_live=AriaLive.POLITE)
        for _ in range(max_turns):
            self.print_menu()
            prompt_text = announce("menu_prompt", lang=self.lang).text
            choice = self.prompter(prompt_text).strip().lower()
            if choice in ("q", "quit", "exit"):
                self.emit("goodbye", aria_live=AriaLive.POLITE)
                return
            if choice in ("b", "back"):
                continue
            if choice == "l":
                self.toggle_language()
                continue
            if choice == "1":
                q = self.prompter(announce("venue_search_prompt", lang=self.lang).text)
                self.voice_ready_search(q)
            elif choice == "2":
                self.voice_ready_search("")
            elif choice == "3":
                vid = self.prompter("Venue ID: ").strip()
                date = self.prompter("Date (YYYY-MM-DD): ").strip()
                start_h = int(self.prompter("Start hour (0-23): ").strip())
                end_h = int(self.prompter("End hour (1-24): ").strip())
                self.voice_ready_book(vid, date, start_h, end_h)
            elif choice == "4":
                for club in self.club_registry.list_all():
                    self.announce_club(club)
            else:
                self.emit("invalid_choice", aria_live=AriaLive.ASSERTIVE)
