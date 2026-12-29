"""Bilingual (`fa` / `en`) screen-reader & `aria-live` accessibility helpers.

Provides structured announcements with `polite` / `assertive` live-region modes
and `sound_gen/` event keys for audio feedback.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional


VALID_ARIA_LIVE = ("polite", "assertive")
VALID_LANGS = ("fa", "en")


@dataclass(slots=True)
class Announcement:
    """Single screen-reader-ready event announcement."""

    message_fa: str
    message_en: str
    aria_live: str = "polite"  # "polite" | "assertive"
    sound_key: str = "ui.notify.info"
    category: str = "general"
    region_id: Optional[str] = None
    tick: int = 0

    def __post_init__(self) -> None:
        if self.aria_live not in VALID_ARIA_LIVE:
            self.aria_live = "polite"

    def text(self, lang: str = "fa") -> str:
        return self.message_fa if lang == "fa" else self.message_en

    def to_aria_html(self, lang: str = "fa") -> str:
        """Render an accessible HTML live-region snippet ready for screen readers."""
        direction = "rtl" if lang == "fa" else "ltr"
        role = "alert" if self.aria_live == "assertive" else "status"
        safe_text = (
            self.text(lang)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        return (
            f'<div role="{role}" aria-live="{self.aria_live}" aria-atomic="true" '
            f'lang="{lang}" dir="{direction}" data-sound="{self.sound_key}">'
            f"{safe_text}</div>"
        )

    def to_dict(self, lang: Optional[str] = None) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "aria_live": self.aria_live,
            "role": "alert" if self.aria_live == "assertive" else "status",
            "sound_key": self.sound_key,
            "category": self.category,
            "region_id": self.region_id,
            "tick": self.tick,
        }
        if lang in VALID_LANGS:
            payload["lang"] = lang
            payload["message"] = self.text(lang)
        else:
            payload["message_fa"] = self.message_fa
            payload["message_en"] = self.message_en
        return payload


class AccessibilityHub:
    """Bounded FIFO queue for bilingual `aria-live` announcements."""

    def __init__(self, max_items: int = 250) -> None:
        self._items: Deque[Announcement] = deque(maxlen=max_items)

    def emit(
        self,
        *,
        message_fa: str,
        message_en: str,
        aria_live: str = "polite",
        sound_key: str = "ui.notify.info",
        category: str = "general",
        region_id: Optional[str] = None,
        tick: int = 0,
    ) -> Announcement:
        ann = Announcement(
            message_fa=message_fa,
            message_en=message_en,
            aria_live=aria_live,
            sound_key=sound_key,
            category=category,
            region_id=region_id,
            tick=tick,
        )
        self._items.append(ann)
        return ann

    def list(
        self,
        *,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        aria_live: Optional[str] = None,
        category: Optional[str] = None,
        region_id: Optional[str] = None,
    ) -> List[Announcement]:
        items = list(self._items)
        if aria_live is not None:
            items = [a for a in items if a.aria_live == aria_live]
        if category is not None:
            items = [a for a in items if a.category == category]
        if region_id is not None:
            items = [a for a in items if a.region_id == region_id]
        if limit is not None and limit >= 0:
            items = items[-limit:] if limit > 0 else []
        return items

    def drain(self) -> List[Announcement]:
        items = list(self._items)
        self._items.clear()
        return items

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)


def format_number_label(value: float | int, lang: str = "fa") -> str:
    """Screen-reader-friendly numeric formatting without dense symbols."""
    if isinstance(value, float):
        return f"{value:,.2f}"
    return f"{value:,}"
