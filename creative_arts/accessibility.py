"""Accessibility, localization (`fa`/`en`), `aria-live` announcements, and shared helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

SCHEMA_VERSION: int = 1
SUPPORTED_LANGUAGES: tuple[str, ...] = ("fa", "en")


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Clamp a numeric value to the inclusive range [low, high]."""
    return max(low, min(high, value))


def normalize_lang(lang: str) -> str:
    """Return a supported language code (`fa` or `en`), defaulting to `fa`."""
    code = (lang or "fa").strip().lower()
    if code.startswith("en"):
        return "en"
    return "fa"


def localized(text_fa: str, text_en: str, lang: str = "fa") -> str:
    """Select Persian (`fa`) or English (`en`) text."""
    return text_en if normalize_lang(lang) == "en" else text_fa


class QualityTier(str, Enum):
    """Standardized quality rating across creative disciplines."""

    BURNT = "burnt"
    POOR = "poor"
    DECENT = "decent"
    GOOD = "good"
    EXCELLENT = "excellent"
    MASTERWORK = "masterwork"

    def label(self, lang: str = "fa") -> str:
        labels = {
            QualityTier.BURNT: ("سوخته/ناموفق", "Burnt/Failed"),
            QualityTier.POOR: ("ضعیف", "Poor"),
            QualityTier.DECENT: ("متوسط", "Decent"),
            QualityTier.GOOD: ("خوب", "Good"),
            QualityTier.EXCELLENT: ("عالی", "Excellent"),
            QualityTier.MASTERWORK: ("شاهکار", "Masterwork"),
        }
        fa, en = labels[self]
        return localized(fa, en, lang)


def score_to_quality_tier(score: float, *, burnt: bool = False) -> QualityTier:
    """Convert a 0-100 quality score into a QualityTier."""
    if burnt or score < 15.0:
        return QualityTier.BURNT
    if score < 35.0:
        return QualityTier.POOR
    if score < 55.0:
        return QualityTier.DECENT
    if score < 75.0:
        return QualityTier.GOOD
    if score < 90.0:
        return QualityTier.EXCELLENT
    return QualityTier.MASTERWORK


def format_aria_live(
    text: str,
    politeness: str = "polite",
    lang: str = "fa",
) -> dict[str, str]:
    """Build an ARIA-live-compatible payload for screen readers or web/CLI bridges."""
    norm_lang = normalize_lang(lang)
    level = "assertive" if politeness == "assertive" else "polite"
    return {
        "role": "alert" if level == "assertive" else "status",
        "aria_live": level,
        "aria_atomic": "true",
        "lang": norm_lang,
        "dir": "rtl" if norm_lang == "fa" else "ltr",
        "text": text,
    }


@dataclass
class LiveAnnouncement:
    """Single bilingual screen-reader announcement event."""

    text_fa: str
    text_en: str
    politeness: str = "polite"
    category: str = "general"
    tick: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.politeness not in ("polite", "assertive"):
            self.politeness = "polite"

    def text(self, lang: str = "fa") -> str:
        return localized(self.text_fa, self.text_en, lang)

    def as_aria_live(self, lang: str = "fa") -> dict[str, str]:
        return format_aria_live(self.text(lang), politeness=self.politeness, lang=lang)

    def to_dict(self) -> dict[str, Any]:
        return {
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "politeness": self.politeness,
            "category": self.category,
            "tick": self.tick,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LiveAnnouncement":
        return cls(
            text_fa=str(data.get("text_fa", "")),
            text_en=str(data.get("text_en", "")),
            politeness=str(data.get("politeness", "polite")),
            category=str(data.get("category", "general")),
            tick=int(data.get("tick", 0)),
            metadata=dict(data.get("metadata", {})),
        )


class AnnouncementBuffer:
    """Bounded FIFO buffer of screen-reader `aria-live` announcements."""

    def __init__(self, max_items: int = 50) -> None:
        self.max_items = max(1, int(max_items))
        self._items: list[LiveAnnouncement] = []
        self._tick: int = 0

    def emit(
        self,
        text_fa: str,
        text_en: str,
        *,
        politeness: str = "polite",
        category: str = "general",
        metadata: dict[str, Any] | None = None,
    ) -> LiveAnnouncement:
        self._tick += 1
        item = LiveAnnouncement(
            text_fa=text_fa,
            text_en=text_en,
            politeness=politeness,
            category=category,
            tick=self._tick,
            metadata=dict(metadata or {}),
        )
        self._items.append(item)
        if len(self._items) > self.max_items:
            self._items = self._items[-self.max_items :]
        return item

    def items(self) -> list[LiveAnnouncement]:
        return list(self._items)

    def latest(self) -> LiveAnnouncement | None:
        return self._items[-1] if self._items else None

    def drain(self, lang: str = "fa") -> list[dict[str, str]]:
        """Return all buffered ARIA-live payloads and clear the buffer."""
        out = [item.as_aria_live(lang) for item in self._items]
        self._items.clear()
        return out

    def clear(self) -> None:
        self._items.clear()

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_items": self.max_items,
            "tick": self._tick,
            "items": [item.to_dict() for item in self._items],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnnouncementBuffer":
        buf = cls(max_items=int(data.get("max_items", 50)))
        buf._tick = int(data.get("tick", 0))
        buf._items = [LiveAnnouncement.from_dict(x) for x in data.get("items", [])]
        return buf


@dataclass
class SkillProgress:
    """XP and level progression for an individual artistic or creative skill."""

    skill_id: str
    name_fa: str
    name_en: str
    level: int = 1
    xp: float = 0.0
    max_level: int = 100

    def xp_for_next_level(self) -> float:
        return 50.0 + (self.level - 1) * 35.0

    def add_xp(self, amount: float) -> dict[str, Any]:
        """Add XP and return level-up metadata."""
        if amount <= 0:
            return {"gained_xp": 0.0, "leveled_up": False, "new_level": self.level}
        old_level = self.level
        self.xp += float(amount)
        while self.level < self.max_level and self.xp >= self.xp_for_next_level():
            self.xp -= self.xp_for_next_level()
            self.level += 1
        if self.level >= self.max_level:
            self.xp = 0.0
        return {
            "gained_xp": round(float(amount), 2),
            "leveled_up": self.level > old_level,
            "old_level": old_level,
            "new_level": self.level,
        }

    def describe(self, lang: str = "fa") -> str:
        name = localized(self.name_fa, self.name_en, lang)
        nxt = self.xp_for_next_level()
        if normalize_lang(lang) == "en":
            return f"{name}: level {self.level}/{self.max_level}, {self.xp:.0f}/{nxt:.0f} XP."
        return f"{name}: سطح {self.level} از {self.max_level}، تجربه {self.xp:.0f} از {nxt:.0f}."

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "level": self.level,
            "xp": round(self.xp, 2),
            "max_level": self.max_level,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SkillProgress":
        return cls(
            skill_id=str(data["skill_id"]),
            name_fa=str(data.get("name_fa", data["skill_id"])),
            name_en=str(data.get("name_en", data["skill_id"])),
            level=int(data.get("level", 1)),
            xp=float(data.get("xp", 0.0)),
            max_level=int(data.get("max_level", 100)),
        )
