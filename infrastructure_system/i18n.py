"""Bilingual (Persian/English) aria-live alert helpers for infrastructure_system."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Literal

AriaLive = Literal["polite", "assertive", "off"]
Language = Literal["fa", "en"]


def normalize_lang(lang: str) -> Language:
    if str(lang).lower().startswith("fa"):
        return "fa"
    return "en"


def localize(text_fa: str, text_en: str, lang: str = "fa") -> str:
    return text_fa if normalize_lang(lang) == "fa" else text_en


@dataclass(frozen=True)
class UtilityAlert:
    """Screen-reader-ready utility alert with assertive/polite priority and sound key."""

    event_key: str
    utility: str
    text_fa: str
    text_en: str
    aria_live: AriaLive = "polite"
    role: str = "status"
    sound_key: str = "infra_notify"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def text(self, lang: str = "fa") -> str:
        return localize(self.text_fa, self.text_en, lang)

    def to_aria_payload(self, lang: str = "fa") -> Dict[str, Any]:
        norm = normalize_lang(lang)
        return {
            "event_key": self.event_key,
            "utility": self.utility,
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
        return {
            "event_key": self.event_key,
            "utility": self.utility,
            "text_fa": self.text_fa,
            "text_en": self.text_en,
            "aria_live": self.aria_live,
            "role": self.role,
            "sound_key": self.sound_key,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UtilityAlert":
        return cls(
            event_key=str(data["event_key"]),
            utility=str(data.get("utility", "system")),
            text_fa=str(data["text_fa"]),
            text_en=str(data["text_en"]),
            aria_live=data.get("aria_live", "polite"),
            role=str(data.get("role", "status")),
            sound_key=str(data.get("sound_key", "infra_notify")),
            metadata=dict(data.get("metadata", {})),
        )


def make_alert(
    event_key: str,
    utility: str,
    text_fa: str,
    text_en: str,
    *,
    aria_live: AriaLive = "polite",
    sound_key: str = "infra_notify",
    metadata: Dict[str, Any] | None = None,
) -> UtilityAlert:
    role = "alert" if aria_live == "assertive" else "status"
    return UtilityAlert(
        event_key=event_key,
        utility=utility,
        text_fa=text_fa,
        text_en=text_en,
        aria_live=aria_live,
        role=role,
        sound_key=sound_key,
        metadata=dict(metadata or {}),
    )
