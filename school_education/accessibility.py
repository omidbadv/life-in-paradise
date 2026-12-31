"""Section H: Accessibility Layer (NVDA / Screen-Reader Friendly Event Queue & Formatters).

Does NOT replace the system screen reader with a forced custom TTS engine.
Instead provides structured text/audio-cue event announcements, aria-live metadata,
and bilingual RTL/LTR rendering ready for NVDA or any assistive technology.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .i18n import AriaLive, BilingualText, Language, format_aria_attrs, get_direction


@dataclass
class Announcement:
    id: str
    message: BilingualText
    aria_live: AriaLive = "polite"  # "polite" or "assertive"
    category: str = "general"  # "schedule", "grade", "attendance", "maintenance", "guidance", "system"
    audio_cue: str = "info"  # semantic cue name for optional client audio icons
    timestamp: str = ""
    read: bool = False

    def render(self, lang: Language = "en") -> dict[str, Any]:
        """Return screen-reader-ready structured payload with dir and aria-live."""
        attrs = format_aria_attrs(lang, self.aria_live)
        return {
            "id": self.id,
            "text": self.message.get(lang),
            "category": self.category,
            "audio_cue": self.audio_cue,
            "timestamp": self.timestamp,
            "attrs": attrs,
        }

    def format_line(self, lang: Language = "en") -> str:
        prefix = f"[aria-live={self.aria_live} dir={get_direction(lang)} cue={self.audio_cue}]"
        return f"{prefix} {self.message.get(lang)}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "message": self.message.to_dict(),
            "aria_live": self.aria_live,
            "category": self.category,
            "audio_cue": self.audio_cue,
            "timestamp": self.timestamp,
            "read": self.read,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Announcement":
        return cls(
            id=data["id"],
            message=BilingualText.from_dict(data["message"]),
            aria_live=data.get("aria_live", "polite"),
            category=data.get("category", "general"),
            audio_cue=data.get("audio_cue", "info"),
            timestamp=data.get("timestamp", ""),
            read=bool(data.get("read", False)),
        )


class AnnouncementQueue:
    """Ordered queue of structured announcements ready for screen readers."""

    def __init__(self) -> None:
        self.items: list[Announcement] = []

    def push(
        self,
        announcement_id: str,
        message_en: str,
        message_fa: str,
        aria_live: AriaLive = "polite",
        category: str = "general",
        audio_cue: str = "info",
        timestamp: str = "",
    ) -> Announcement:
        item = Announcement(
            id=announcement_id,
            message=BilingualText(en=message_en, fa=message_fa),
            aria_live=aria_live,
            category=category,
            audio_cue=audio_cue,
            timestamp=timestamp,
        )
        self.items.append(item)
        return item

    def unread(self) -> list[Announcement]:
        return [item for item in self.items if not item.read]

    def mark_all_read(self) -> int:
        count = 0
        for item in self.items:
            if not item.read:
                item.read = True
                count += 1
        return count

    def render_all(self, lang: Language = "en", unread_only: bool = False) -> list[str]:
        source = self.unread() if unread_only else self.items
        return [item.format_line(lang) for item in source]

    def to_dict(self) -> dict[str, Any]:
        return {"items": [item.to_dict() for item in self.items]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnnouncementQueue":
        q = cls()
        q.items = [Announcement.from_dict(i) for i in data.get("items", [])]
        return q
