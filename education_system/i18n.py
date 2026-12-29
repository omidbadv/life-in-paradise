"""Bilingual (Persian/English) accessibility and aria-live helpers for education_system."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Literal

AriaLive = Literal["polite", "assertive", "off"]
Language = Literal["fa", "en"]


def normalize_lang(lang: str) -> Language:
    """Normalize language code to 'fa' or 'en'."""
    if str(lang).lower().startswith("fa"):
        return "fa"
    return "en"


def localize(text_fa: str, text_en: str, lang: str = "fa") -> str:
    """Return Persian or English text based on language."""
    return text_fa if normalize_lang(lang) == "fa" else text_en


@dataclass(frozen=True)
class Announcement:
    """Screen-reader-ready bilingual announcement with sound event hook."""

    event_key: str
    text_fa: str
    text_en: str
    aria_live: AriaLive = "polite"
    role: str = "status"
    sound_key: str = "edu_notify"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def text(self, lang: str = "fa") -> str:
        """Return localized text."""
        return localize(self.text_fa, self.text_en, lang)

    def to_aria_payload(self, lang: str = "fa") -> Dict[str, Any]:
        """Return an accessible payload suitable for UI/screen-reader output."""
        norm = normalize_lang(lang)
        return {
            "event_key": self.event_key,
            "lang": norm,
            "role": self.role,
            "aria-live": self.aria_live,
            "aria_live": self.aria_live,
            "message": self.text(norm),
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "sound_key": self.sound_key,
            "metadata": dict(self.metadata),
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serialize announcement to a JSON-safe dictionary."""
        return {
            "event_key": self.event_key,
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "aria_live": self.aria_live,
            "role": self.role,
            "sound_key": self.sound_key,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Announcement":
        """Deserialize announcement from a dictionary."""
        return cls(
            event_key=str(data["event_key"]),
            text_fa=str(data["text_fa"]),
            text_en=str(data["text_en"]),
            aria_live=data.get("aria_live", "polite"),
            role=str(data.get("role", "status")),
            sound_key=str(data.get("sound_key", "edu_notify")),
            metadata=dict(data.get("metadata", {})),
        )


def make_announcement(
    event_key: str,
    text_fa: str,
    text_en: str,
    *,
    aria_live: AriaLive = "polite",
    sound_key: str = "edu_notify",
    metadata: Dict[str, Any] | None = None,
) -> Announcement:
    """Create a standardized Announcement with matching ARIA role."""
    role = "alert" if aria_live == "assertive" else "status"
    return Announcement(
        event_key=event_key,
        text_fa=text_fa,
        text_en=text_en,
        aria_live=aria_live,
        role=role,
        sound_key=sound_key,
        metadata=dict(metadata or {}),
    )
