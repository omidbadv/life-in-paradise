"""Shared domain primitives, Decimal utilities, bilingual text, and validation helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any, Literal

SUPPORTED_LANGUAGES = ("en", "fa")
LanguageCode = Literal["en", "fa"]
TextDirection = Literal["ltr", "rtl"]
AriaPoliteness = Literal["polite", "assertive"]

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-:.]{1,79}$")
_MONEY_QUANT = Decimal("0.01")
_FX_QUANT = Decimal("0.000001")


class IntegrationError(Exception):
    """Base error for global_media_integration."""


class ValidationError(IntegrationError):
    """Raised when identifiers, financial values, or schema constraints fail."""


class HallucinatedNewsError(IntegrationError):
    """Raised when news generation attempts to publish an unverified or missing event."""


class SecurityViolationError(IntegrationError):
    """Raised on ownership mismatch, negative-balance contradiction, or unsafe input."""


class PersistenceError(IntegrationError):
    """Raised when save/load fails without a recoverable backup."""


def utc_now_iso() -> str:
    """Return a deterministic-format UTC ISO-8601 timestamp."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def to_decimal(value: Any, *, field_name: str = "amount") -> Decimal:
    """Convert numeric input strictly to Decimal without silent float drift."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} cannot be a boolean")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, str)):
        try:
            dec = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError(f"Invalid Decimal for {field_name}: {value!r}") from exc
        if dec.is_nan() or dec.is_infinite():
            raise ValidationError(f"{field_name} must be finite")
        return dec
    if isinstance(value, float):
        try:
            dec = Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError(f"Invalid float-to-Decimal for {field_name}: {value!r}") from exc
        if dec.is_nan() or dec.is_infinite():
            raise ValidationError(f"{field_name} must be finite")
        return dec
    raise ValidationError(f"Unsupported type for {field_name}: {type(value).__name__}")


def money(value: Any, *, field_name: str = "amount") -> Decimal:
    """Quantize a monetary amount to 2 decimal places using ROUND_HALF_UP."""
    return to_decimal(value, field_name=field_name).quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)


def fx_rate(value: Any, *, field_name: str = "fx_rate") -> Decimal:
    """Quantize an FX rate to 6 decimal places using ROUND_HALF_UP."""
    rate = to_decimal(value, field_name=field_name).quantize(_FX_QUANT, rounding=ROUND_HALF_UP)
    if rate <= Decimal("0"):
        raise ValidationError(f"{field_name} must be positive")
    return rate


def validate_id(identifier: str, *, field_name: str = "id") -> str:
    """Validate an entity identifier against safe alphanumeric rules."""
    if not isinstance(identifier, str) or not _ID_PATTERN.match(identifier):
        raise ValidationError(f"Invalid {field_name}: {identifier!r}")
    return identifier


def validate_non_negative(value: Decimal, *, field_name: str = "amount") -> Decimal:
    """Ensure a Decimal value is non-negative."""
    if value < Decimal("0"):
        raise SecurityViolationError(f"{field_name} cannot be negative: {value}")
    return value


def get_direction(lang: str) -> TextDirection:
    """Return HTML/accessibility text direction for a language code."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass(frozen=True)
class BilingualText:
    """Bilingual English/Persian text pair."""

    en: str
    fa: str

    def get(self, lang: LanguageCode = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BilingualText":
        return cls(en=str(data.get("en", "")), fa=str(data.get("fa", "")))


@dataclass(frozen=True)
class AriaAnnouncement:
    """Screen-reader-friendly announcement metadata (no custom TTS forced)."""

    text: str
    lang: LanguageCode = "en"
    direction: TextDirection = "ltr"
    aria_live: AriaPoliteness = "polite"

    @classmethod
    def create(
        cls,
        text: BilingualText | str,
        lang: LanguageCode = "en",
        aria_live: AriaPoliteness = "polite",
    ) -> "AriaAnnouncement":
        resolved = text.get(lang) if isinstance(text, BilingualText) else text
        return cls(text=resolved, lang=lang, direction=get_direction(lang), aria_live=aria_live)

    def format_line(self) -> str:
        return f'[lang="{self.lang}" dir="{self.direction}" aria-live="{self.aria_live}"] {self.text}'

    def to_dict(self) -> dict[str, str]:
        return {
            "text": self.text,
            "lang": self.lang,
            "dir": self.direction,
            "aria_live": self.aria_live,
        }


@dataclass
class VerifiedSimulationEvent:
    """Authoritative event log entry emitted by real simulation subsystems."""

    event_id: str
    event_type: str
    tick: int
    timestamp: str
    country_code: str
    city: str
    actor_ids: list[str] = field(default_factory=list)
    metrics: dict[str, str] = field(default_factory=dict)
    summary: BilingualText = field(default_factory=lambda: BilingualText("", ""))
    source_package: str = "global_media_integration"
    verified: bool = True

    def __post_init__(self) -> None:
        validate_id(self.event_id, field_name="event_id")
        if self.tick < 0:
            raise ValidationError("event tick must be >= 0")

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "tick": self.tick,
            "timestamp": self.timestamp,
            "country_code": self.country_code,
            "city": self.city,
            "actor_ids": list(self.actor_ids),
            "metrics": dict(self.metrics),
            "summary": self.summary.to_dict(),
            "source_package": self.source_package,
            "verified": self.verified,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VerifiedSimulationEvent":
        return cls(
            event_id=str(data["event_id"]),
            event_type=str(data["event_type"]),
            tick=int(data["tick"]),
            timestamp=str(data["timestamp"]),
            country_code=str(data["country_code"]),
            city=str(data["city"]),
            actor_ids=list(data.get("actor_ids", [])),
            metrics={str(k): str(v) for k, v in data.get("metrics", {}).items()},
            summary=BilingualText.from_dict(data.get("summary", {})),
            source_package=str(data.get("source_package", "global_media_integration")),
            verified=bool(data.get("verified", True)),
        )


class AuthoritativeEventLog:
    """Append-only simulation event ledger used as the grounding source for news."""

    def __init__(self) -> None:
        self._events: dict[str, VerifiedSimulationEvent] = {}
        self._order: list[str] = []

    def record(self, event: VerifiedSimulationEvent) -> VerifiedSimulationEvent:
        if not event.verified:
            raise ValidationError(f"Unverified event cannot be committed to log: {event.event_id}")
        if event.event_id in self._events:
            raise ValidationError(f"Duplicate event_id in authoritative log: {event.event_id}")
        self._events[event.event_id] = event
        self._order.append(event.event_id)
        return event

    def get(self, event_id: str) -> VerifiedSimulationEvent | None:
        return self._events.get(event_id)

    def exists(self, event_id: str) -> bool:
        event = self._events.get(event_id)
        return bool(event is not None and event.verified)

    def list_all(self) -> list[VerifiedSimulationEvent]:
        return [self._events[eid] for eid in self._order]

    def list_since_tick(self, tick: int) -> list[VerifiedSimulationEvent]:
        return [self._events[eid] for eid in self._order if self._events[eid].tick >= tick]

    def to_dict(self) -> dict[str, Any]:
        return {"events": [self._events[eid].to_dict() for eid in self._order]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AuthoritativeEventLog":
        log = cls()
        for raw in data.get("events", []):
            log.record(VerifiedSimulationEvent.from_dict(raw))
        return log
