"""Section G — Voice-Ready Accessibility CLI (Keyboard-first, NVDA-friendly, bilingual fa/en).

Design principles:
- Zero dependency on posters or images.
- Does NOT force any custom TTS engine; emits clean text with `dir` and `aria-live` metadata
  compatible with NVDA / system screen readers.
- Independent music vs. speech volume controls (0–100).
- Bilingual Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from .events import CityEvent, EventRegistry
from .festival_manager import Festival
from .models import AriaLiveAnnouncement, Language, money


AUDIO_GUIDES: dict[str, dict[str, str]] = {
    "gallery": {
        "en": "Gallery Audio Guide: Step into the Azure Dome wing. Spatial plaques are read aloud with artist, medium, and historical notes.",
        "fa": "راهنمای صوتی گالری: وارد تالار گنبد لاجورد شوید. معرفی آثار با نام هنرمند، تکنیک و پیشینه تاریخی به‌صورت متنی و صوتی ارائه می‌شود.",
    },
    "museum": {
        "en": "Museum Audio Guide: Chronological narration across three heritage halls covering calligraphy, ceramics, and contemporary sculpture.",
        "fa": "راهنمای صوتی موزه: روایت تاریخی در سه تالار میراث فرهنگی شامل خوشنویسی، سفالگری و مجسمه‌سازی معاصر.",
    },
    "cinema": {
        "en": "Cinema Audio Guide: Audio-described screening notes with director introduction, scene cues, and cast credits.",
        "fa": "راهنمای صوتی سینما: توضیحات صوتی فیلم شامل معرفی کارگردان، راهنمای صحنه‌ها و فهرست عوامل.",
    },
    "theatre": {
        "en": "Theatre Audio Guide: Stage layout briefing, character voice introductions, and intermission cues.",
        "fa": "راهنمای صوتی تئاتر: معرفی چیدمان صحنه، صدای شخصیت‌ها و زمان‌های تنفس نمایش.",
    },
}


@dataclass(slots=True)
class AudioPreferences:
    """Independent music and speech volume controls (0–100); no forced TTS engine."""

    music_volume: int = 40
    speech_volume: int = 85
    use_system_screen_reader: bool = True

    def set_music_volume(self, level: int) -> None:
        self.music_volume = max(0, min(100, int(level)))

    def set_speech_volume(self, level: int) -> None:
        self.speech_volume = max(0, min(100, int(level)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "music_volume": self.music_volume,
            "speech_volume": self.speech_volume,
            "use_system_screen_reader": self.use_system_screen_reader,
        }


class AccessibleFestivalCLI:
    """Keyboard-first, text-first bilingual CLI emitting NVDA/ARIA-friendly announcements."""

    def __init__(self, lang: Language = "en", audio: AudioPreferences | None = None) -> None:
        self.lang: Language = lang
        self.audio = audio or AudioPreferences()

    def set_language(self, lang: Language) -> AriaLiveAnnouncement:
        self.lang = "fa" if lang == "fa" else "en"
        msg = "زبان رابط به فارسی (راست‌به‌چپ) تغییر یافت." if self.lang == "fa" else "Interface language switched to English (LTR)."
        return self._announce(msg, politeness="assertive", category="language")

    def _announce(
        self,
        message: str,
        politeness: str = "polite",
        category: str = "general",
    ) -> AriaLiveAnnouncement:
        direction = "rtl" if self.lang == "fa" else "ltr"
        return AriaLiveAnnouncement(
            message=message,
            lang=self.lang,
            politeness="assertive" if politeness == "assertive" else "polite",
            direction=direction,
            category=category,
        )

    def announce_festival_schedule(self, festival: Festival) -> list[AriaLiveAnnouncement]:
        announcements: list[AriaLiveAnnouncement] = []
        title = festival.title.get(self.lang)
        if self.lang == "fa":
            header = f"جشنواره {title} در شهر {festival.host_city}، مکان {festival.venue_id}، از {festival.start_date} تا {festival.end_date}. ظرفیت باقی‌مانده: {festival.remaining_capacity} بلیت."
        else:
            header = f"Festival: {title} in {festival.host_city}, venue {festival.venue_id}, {festival.start_date} to {festival.end_date}. Remaining tickets: {festival.remaining_capacity}."
        announcements.append(self._announce(header, politeness="polite", category="schedule_header"))

        for slot in festival.schedule:
            slot_title = slot.title.get(self.lang)
            artists = ", ".join(slot.artist_ids) if slot.artist_ids else ("اعلام‌نشده" if self.lang == "fa" else "TBA")
            if self.lang == "fa":
                line = f"برنامه: {slot_title} | سالن: {slot.venue_hall} | زمان: {slot.start_time} تا {slot.end_time} | هنرمندان: {artists}"
            else:
                line = f"Session: {slot_title} | Hall: {slot.venue_hall} | Time: {slot.start_time} to {slot.end_time} | Artists: {artists}"
            announcements.append(self._announce(line, politeness="polite", category="schedule_slot"))
        return announcements

    def search_events_voice(self, registry: EventRegistry, query: str, city: str | None = None) -> AriaLiveAnnouncement:
        matches = registry.search(query, city=city)
        if not matches:
            msg = f"رویدادی برای «{query}» پیدا نشد." if self.lang == "fa" else f"No events found matching '{query}'."
            return self._announce(msg, politeness="polite", category="search")
        labels = ", ".join(f"{e.title.get(self.lang)} ({e.city}, {money(e.ticket_price)})" for e in matches[:5])
        if self.lang == "fa":
            msg = f"{len(matches)} رویداد برای «{query}» پیدا شد: {labels}."
        else:
            msg = f"Found {len(matches)} event(s) matching '{query}': {labels}."
        return self._announce(msg, politeness="polite", category="search")

    def book_ticket_cli(
        self,
        festival: Festival,
        event: CityEvent,
        buyer_npc_id: str,
        quantity: int = 1,
        tier: str = "standard",
        purchased_on: str = "2026-11-10",
    ) -> AriaLiveAnnouncement:
        tid = f"cli_tkt_{festival.festival_id}_{buyer_npc_id}_{festival.total_tickets_sold + 1}"
        try:
            ticket = festival.sell_ticket(
                ticket_id=tid,
                event_id=event.event_id,
                buyer_npc_id=buyer_npc_id,
                unit_price=Decimal(event.ticket_price),
                quantity=quantity,
                tier=tier,
                purchased_on=purchased_on,
            )
        except ValueError as exc:
            msg = f"خطا در رزرو بلیت: {exc}" if self.lang == "fa" else f"Ticket booking failed: {exc}"
            return self._announce(msg, politeness="assertive", category="booking_error")

        if self.lang == "fa":
            msg = f"رزرو انجام شد: {ticket.quantity} بلیت برای {event.title.get('fa')} با مبلغ کل {ticket.total_price}."
        else:
            msg = f"Booking confirmed: {ticket.quantity} ticket(s) for {event.title.get('en')}, total {ticket.total_price}."
        return self._announce(msg, politeness="assertive", category="booking_confirmed")

    def get_audio_guide(self, space_type: str) -> AriaLiveAnnouncement:
        key = space_type.strip().lower()
        guide = AUDIO_GUIDES.get(key)
        if not guide:
            msg = f"راهنمای صوتی برای {space_type} موجود نیست." if self.lang == "fa" else f"No audio guide available for '{space_type}'."
            return self._announce(msg, politeness="polite", category="audio_guide")
        return self._announce(guide[self.lang], politeness="polite", category="audio_guide")

    def update_volumes(self, music_volume: int | None = None, speech_volume: int | None = None) -> AriaLiveAnnouncement:
        if music_volume is not None:
            self.audio.set_music_volume(music_volume)
        if speech_volume is not None:
            self.audio.set_speech_volume(speech_volume)
        if self.lang == "fa":
            msg = f"تنظیمات صدا به‌روزرسانی شد — موسیقی: {self.audio.music_volume}٪، گفتار: {self.audio.speech_volume}٪ (سازگار با NVDA)."
        else:
            msg = f"Volume updated — music: {self.audio.music_volume}%, speech: {self.audio.speech_volume}% (NVDA-compatible)."
        return self._announce(msg, politeness="polite", category="audio_settings")

    def alert_new_event(self, event: CityEvent) -> AriaLiveAnnouncement:
        if self.lang == "fa":
            msg = f"هشدار رویداد جدید: {event.title.get('fa')} در {event.city} از {event.start_date}."
        else:
            msg = f"New event alert: {event.title.get('en')} in {event.city} starting {event.start_date}."
        return self._announce(msg, politeness="assertive", category="event_alert")
