"""Section H: Unified Accessibility Manager (NVDA/screen-reader friendly, zero forced TTS)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import time
from typing import Dict, List, Literal

from .models import direction_for, money, tr

PriorityLevel = Literal["low", "normal", "high", "assertive"]

PRIORITY_RANK: Dict[PriorityLevel, int] = {
    "low": 1,
    "normal": 2,
    "high": 3,
    "assertive": 4,
}


@dataclass
class Announcement:
    message: str
    priority: PriorityLevel
    aria_live: Literal["polite", "assertive"]
    direction: str
    timestamp: float
    category: str = "general"

    def to_metadata(self, speech_rate: float, volume: float) -> dict:
        return {
            "text": self.message,
            "priority": self.priority,
            "aria_live": self.aria_live,
            "dir": self.direction,
            "category": self.category,
            "speech_rate": speech_rate,
            "volume": volume,
        }


class UnifiedAccessibilityManager:
    """Text-first, keyboard-first accessibility manager compatible with NVDA/system screen readers."""

    def __init__(
        self,
        lang: str = "en",
        image_free_mode: bool = True,
        speech_rate: float = 1.0,
        volume: float = 1.0,
        throttle_seconds: float = 1.5,
    ) -> None:
        self.lang = "fa" if lang == "fa" else "en"
        self.image_free_mode = image_free_mode
        self.speech_rate = max(0.5, min(2.0, speech_rate))
        self.volume = max(0.0, min(1.0, volume))
        self.throttle_seconds = throttle_seconds
        self.queue: List[Announcement] = []
        self.history: List[Announcement] = []
        self._last_sent: Dict[str, float] = {}
        self.nav_stack: List[str] = ["home"]

    def configure_speech(self, rate: float | None = None, volume: float | None = None) -> dict:
        """Store speech metadata for the client/screen reader without forcing a custom TTS engine."""
        if rate is not None:
            self.speech_rate = max(0.5, min(2.0, float(rate)))
        if volume is not None:
            self.volume = max(0.0, min(1.0, float(volume)))
        return {"speech_rate": self.speech_rate, "volume": self.volume}

    def announce(
        self,
        message: str,
        priority: PriorityLevel = "normal",
        category: str = "general",
        now: float | None = None,
    ) -> Announcement | None:
        ts = time.monotonic() if now is None else now
        dedupe_key = f"{category}:{message}"
        # Anti-spam suppression for non-assertive repeated announcements
        if priority != "assertive":
            prev = self._last_sent.get(dedupe_key)
            if prev is not None and (ts - prev) < self.throttle_seconds:
                return None
        self._last_sent[dedupe_key] = ts
        aria_live: Literal["polite", "assertive"] = "assertive" if priority in ("high", "assertive") else "polite"
        item = Announcement(
            message=message,
            priority=priority,
            aria_live=aria_live,
            direction=direction_for(self.lang),
            timestamp=ts,
            category=category,
        )
        self.queue.append(item)
        self.queue.sort(key=lambda a: PRIORITY_RANK[a.priority], reverse=True)
        self.history.append(item)
        return item

    def pop_next_announcement(self) -> dict | None:
        if not self.queue:
            return None
        item = self.queue.pop(0)
        return item.to_metadata(self.speech_rate, self.volume)

    def keyboard_shortcuts(self) -> Dict[str, str]:
        return {
            "Enter": tr("Select / Confirm", "انتخاب / تایید", self.lang),
            "Backspace": tr("Go Back", "بازگشت", self.lang),
            "Tab": tr("Next Item", "مورد بعدی", self.lang),
            "Shift+Tab": tr("Previous Item", "مورد قبلی", self.lang),
            "H": tr("Audio Guide Summary", "خلاصه راهنمای صوتی", self.lang),
            "S": tr("Repeat Status", "تکرار وضعیت", self.lang),
            "Q": tr("Exit View", "خروج از نما", self.lang),
        }

    def navigate_to(self, route: str) -> str:
        if not self.nav_stack or self.nav_stack[-1] != route:
            self.nav_stack.append(route)
        return route

    def go_back(self) -> str:
        if len(self.nav_stack) > 1:
            self.nav_stack.pop()
        return self.nav_stack[-1]

    def paginate_items(self, items: List[str], page: int = 1, page_size: int = 5) -> dict:
        total = len(items)
        page_size = max(1, page_size)
        total_pages = max(1, (total + page_size - 1) // page_size)
        current_page = max(1, min(total_pages, page))
        start = (current_page - 1) * page_size
        end = start + page_size
        return {
            "page": current_page,
            "total_pages": total_pages,
            "items": items[start:end],
            "has_prev": current_page > 1,
            "has_next": current_page < total_pages,
            "dir": direction_for(self.lang),
        }

    def format_financial_reader(self, label: str, amount: Decimal | str, currency: str = "USD") -> str:
        amt = money(amount)
        if self.lang == "fa":
            return f"{label}: {amt} {currency}"
        return f"{label}: {amt} {currency}"

    def format_schedule_reader(self, hour: int, activity: str) -> str:
        if self.lang == "fa":
            return f"ساعت {hour:02d}:00 — {activity}"
        return f"{hour:02d}:00 — {activity}"

    def generate_audio_guide(self, screen_title: str, options: List[str]) -> str:
        header = tr(
            f"Screen: {screen_title}. {len(options)} items available.",
            f"صفحه: {screen_title}. {len(options)} گزینه موجود است.",
            self.lang,
        )
        lines = [header]
        for idx, opt in enumerate(options, start=1):
            lines.append(f"{idx}. {opt}")
        if self.image_free_mode:
            lines.append(tr("Image-free text mode active.", "حالت متنی بدون تصویر فعال است.", self.lang))
        return " ".join(lines)

    def screen_reader_metadata(self) -> dict:
        return {
            "nvda_compatible": True,
            "custom_tts_forced": False,
            "text_first": True,
            "image_free_mode": self.image_free_mode,
            "lang": self.lang,
            "dir": direction_for(self.lang),
            "speech_rate": self.speech_rate,
            "volume": self.volume,
        }
