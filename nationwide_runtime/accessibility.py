"""Screen-reader accessibility formatting and ``aria-live`` announcement queue."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class Announcement:
    """Single screen-reader announcement compatible with ``aria-live`` regions."""

    tick: int
    priority: str  # "polite" or "assertive"
    category: str
    text_fa: str
    text_en: str
    sound_key: Optional[str] = None

    def get_text(self, lang: str = "fa") -> str:
        return self.text_fa if lang.lower().startswith("fa") else self.text_en

    def to_aria_live(self, lang: str = "fa") -> Dict[str, Any]:
        return {
            "aria-live": self.priority,
            "role": "alert" if self.priority == "assertive" else "status",
            "category": self.category,
            "text": self.get_text(lang),
            "sound_key": self.sound_key,
            "tick": self.tick,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "priority": self.priority,
            "category": self.category,
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "sound_key": self.sound_key,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Announcement":
        return cls(
            tick=int(data["tick"]),
            priority=str(data.get("priority", "polite")),
            category=str(data.get("category", "general")),
            text_fa=str(data.get("text_fa", "")),
            text_en=str(data.get("text_en", "")),
            sound_key=data.get("sound_key"),
        )


class AccessibilityAnnouncer:
    """Bounded bilingual announcement queue for screen readers."""

    def __init__(self, max_history: int = 100) -> None:
        self.max_history = max_history
        self._pending: List[Announcement] = []
        self._history: List[Announcement] = []

    def emit(
        self,
        tick: int,
        category: str,
        text_fa: str,
        text_en: str,
        priority: str = "polite",
        sound_key: Optional[str] = None,
    ) -> Announcement:
        """Queue a new bilingual announcement."""
        prio = "assertive" if priority == "assertive" else "polite"
        item = Announcement(
            tick=tick,
            priority=prio,
            category=category,
            text_fa=text_fa,
            text_en=text_en,
            sound_key=sound_key,
        )
        self._pending.append(item)
        self._history.append(item)
        if len(self._history) > self.max_history:
            self._history = self._history[-self.max_history :]
        return item

    def drain(self) -> List[Announcement]:
        """Pop and return all unread announcements."""
        items = list(self._pending)
        self._pending.clear()
        return items

    def peek_pending(self) -> List[Announcement]:
        return list(self._pending)

    def recent_history(self, limit: int = 10) -> List[Announcement]:
        return list(self._history[-limit:])

    def render_aria_live_payload(self, lang: str = "fa", drain: bool = False) -> List[Dict[str, Any]]:
        """Render pending announcements as ``aria-live`` JSON objects."""
        items = self.drain() if drain else self._pending
        return [item.to_aria_live(lang) for item in items]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "max_history": self.max_history,
            "pending": [a.to_dict() for a in self._pending],
            "history": [a.to_dict() for a in self._history],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilityAnnouncer":
        obj = cls(max_history=int(data.get("max_history", 100)))
        obj._pending = [Announcement.from_dict(a) for a in data.get("pending", [])]
        obj._history = [Announcement.from_dict(a) for a in data.get("history", [])]
        return obj
