"""Bilingual (fa/en), RTL/LTR, and aria-live accessibility helpers for NVDA-friendly CLI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from .models import load_json

_MESSAGES_PATH = Path(__file__).resolve().parent / "data" / "messages_i18n.json"
SUPPORTED_LANGUAGES = ("en", "fa")


def get_direction(lang: str) -> str:
    """Return text direction: 'rtl' for Persian ('fa'), 'ltr' otherwise."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass(frozen=True)
class AccessibleMessage:
    """Structured screen-reader-friendly message without forcing custom TTS."""

    text_en: str
    text_fa: str
    aria_live: str = "polite"  # "polite" | "assertive"
    role: str = "status"  # "status" | "alert"

    def text(self, lang: str = "en") -> str:
        return self.text_fa if lang == "fa" else self.text_en

    def dir(self, lang: str = "en") -> str:
        return get_direction(lang)

    def to_metadata(self, lang: str = "en") -> Dict[str, str]:
        return {
            "lang": lang if lang in SUPPORTED_LANGUAGES else "en",
            "dir": self.dir(lang),
            "aria_live": self.aria_live,
            "role": self.role,
            "text": self.text(lang),
        }

    def format_cli(self, lang: str = "en") -> str:
        meta = self.to_metadata(lang)
        return (
            f'[lang="{meta["lang"]}" dir="{meta["dir"]}" '
            f'aria-live="{meta["aria_live"]}" role="{meta["role"]}"] '
            f'{meta["text"]}'
        )


class MessageCatalog:
    """Data-driven bilingual message catalog loaded from messages_i18n.json."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or _MESSAGES_PATH
        self._messages: Dict[str, Dict[str, str]] = load_json(self.path)

    def get(self, key: str, lang: str = "en") -> str:
        bucket = self._messages.get(lang, self._messages.get("en", {}))
        return bucket.get(key, self._messages.get("en", {}).get(key, key))

    def build(
        self,
        key: str,
        aria_live: str = "polite",
        role: Optional[str] = None,
    ) -> AccessibleMessage:
        effective_role = role or ("alert" if aria_live == "assertive" else "status")
        return AccessibleMessage(
            text_en=self.get(key, "en"),
            text_fa=self.get(key, "fa"),
            aria_live=aria_live,
            role=effective_role,
        )
