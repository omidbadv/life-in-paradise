"""Core utilities, Decimal math, delta JSON persistence, and accessibility helpers.

Designed for full compatibility with `school_education` (Package 01) and `jobs_sim`.
Pure Python stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
import copy
import json
from typing import Any, Dict, List, Literal, Optional

SCHEMA_VERSION = 1
DELETED_SENTINEL = "__DELETED__"

LangCode = Literal["en", "fa"]
AriaLive = Literal["polite", "assertive"]
Direction = Literal["ltr", "rtl"]

DECIMAL_ZERO = Decimal("0.00")
MONEY_QUANT = Decimal("0.01")
GPA_QUANT = Decimal("0.01")


def money(value: Any) -> Decimal:
    """Convert any numeric/str/Decimal input into a 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        return value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    if isinstance(value, bool):
        raise TypeError("Boolean is not a valid monetary amount")
    try:
        return Decimal(str(value)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid monetary value: {value!r}") from exc


def gpa_decimal(value: Any) -> Decimal:
    """Convert a score or ratio to a 2-decimal-place Decimal GPA value."""
    if isinstance(value, Decimal):
        return value.quantize(GPA_QUANT, rounding=ROUND_HALF_UP)
    try:
        return Decimal(str(value)).quantize(GPA_QUANT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid GPA value: {value!r}") from exc


def decimal_to_str(value: Decimal) -> str:
    return str(value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP))


def lang_direction(lang: str) -> Direction:
    """Return HTML/text direction for a language code."""
    return "rtl" if lang.lower().startswith("fa") else "ltr"


def compute_delta(old_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from old_state to new_state.

    Removed dict keys are marked with `DELETED_SENTINEL`.
    Lists and scalar values are replaced directly when changed.
    """
    delta: Dict[str, Any] = {}
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for key in all_keys:
        if key not in new_state:
            delta[key] = DELETED_SENTINEL
        elif key not in old_state:
            delta[key] = copy.deepcopy(new_state[key])
        else:
            old_val = old_state[key]
            new_val = new_state[key]
            if old_val == new_val:
                continue
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                nested = compute_delta(old_val, new_val)
                if nested:
                    delta[key] = nested
            else:
                delta[key] = copy.deepcopy(new_val)
    return delta


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by `compute_delta` to a deep copy of base_state."""
    result = copy.deepcopy(base_state)
    for key, val in delta.items():
        if val == DELETED_SENTINEL:
            result.pop(key, None)
        elif (
            isinstance(val, dict)
            and key in result
            and isinstance(result[key], dict)
        ):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


def dumps_state(state: Dict[str, Any]) -> str:
    """Serialize a state dict to deterministic JSON text."""
    return json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2)


def loads_state(raw_json: str) -> Dict[str, Any]:
    """Deserialize JSON text and validate schema_version."""
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("State JSON must be an object")
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: {version!r} (expected {SCHEMA_VERSION})"
        )
    return data


@dataclass
class I18nText:
    """Bilingual English/Persian text container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang.lower().startswith("fa") else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "I18nText":
        return cls(en=data["en"], fa=data["fa"])


@dataclass
class Announcement:
    """Structured screen-reader-ready announcement (NVDA / system screen readers).

    Does NOT force any custom TTS engine; exposes text, direction, aria-live
    politeness level, and optional symbolic audio cue.
    """

    message_en: str
    message_fa: str
    aria_live: AriaLive = "polite"
    audio_cue: str = "info"
    category: str = "general"

    def render(self, lang: str = "en") -> Dict[str, str]:
        direction = lang_direction(lang)
        text = self.message_fa if direction == "rtl" else self.message_en
        return {
            "text": text,
            "lang": "fa" if direction == "rtl" else "en",
            "dir": direction,
            "aria_live": self.aria_live,
            "audio_cue": self.audio_cue,
            "category": self.category,
        }

    def format_cli(self, lang: str = "en") -> str:
        payload = self.render(lang)
        return (
            f'[dir="{payload["dir"]}" aria-live="{payload["aria_live"]}" '
            f'cue="{payload["audio_cue"]}"] {payload["text"]}'
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "aria_live": self.aria_live,
            "audio_cue": self.audio_cue,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "Announcement":
        return cls(
            message_en=data["message_en"],
            message_fa=data["message_fa"],
            aria_live=data.get("aria_live", "polite"),  # type: ignore[arg-type]
            audio_cue=data.get("audio_cue", "info"),
            category=data.get("category", "general"),
        )


class AccessibilityManager:
    """Manages language, text direction, and screen-reader announcement queue."""

    def __init__(self, lang: str = "en") -> None:
        self.lang: LangCode = "fa" if lang.lower().startswith("fa") else "en"
        self.queue: List[Announcement] = []

    @property
    def direction(self) -> Direction:
        return lang_direction(self.lang)

    def set_language(self, lang: str) -> None:
        self.lang = "fa" if lang.lower().startswith("fa") else "en"
        self.announce(
            message_en="Language switched to English (LTR).",
            message_fa="زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
            aria_live="polite",
            audio_cue="nav",
            category="accessibility",
        )

    def html_attributes(self) -> Dict[str, str]:
        return {
            "lang": self.lang,
            "dir": self.direction,
        }

    def announce(
        self,
        message_en: str,
        message_fa: str,
        aria_live: AriaLive = "polite",
        audio_cue: str = "info",
        category: str = "general",
    ) -> Announcement:
        item = Announcement(
            message_en=message_en,
            message_fa=message_fa,
            aria_live=aria_live,
            audio_cue=audio_cue,
            category=category,
        )
        self.queue.append(item)
        return item

    def flush(self) -> List[Dict[str, str]]:
        items = [a.render(self.lang) for a in self.queue]
        self.queue.clear()
        return items

    def peek_all(self) -> List[Dict[str, str]]:
        return [a.render(self.lang) for a in self.queue]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lang": self.lang,
            "dir": self.direction,
            "queue": [a.to_dict() for a in self.queue],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilityManager":
        mgr = cls(lang=data.get("lang", "en"))
        mgr.queue = [Announcement.from_dict(x) for x in data.get("queue", [])]
        return mgr


@dataclass
class CharacterProfile:
    """Player/NPC character compatible with Package 01 (`school_education`) & `jobs_sim`.

    Characters are sighted by default (`is_blind=False`).
    """

    character_id: str
    name: str
    age: int = 18
    wallet: Decimal = field(default_factory=lambda: money("15000.00"))
    is_blind: bool = False
    preferred_lang: LangCode = "en"
    high_school_diploma: bool = True
    high_school_gpa: Decimal = field(default_factory=lambda: gpa_decimal("3.50"))
    school_education_ref: Optional[str] = None
    skills: Dict[str, int] = field(default_factory=dict)
    degrees: List[str] = field(default_factory=list)
    certificates: List[str] = field(default_factory=list)
    language_certificates: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.wallet = money(self.wallet)
        self.high_school_gpa = gpa_decimal(self.high_school_gpa)

    def charge(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < DECIMAL_ZERO:
            raise ValueError("Charge amount cannot be negative")
        if self.wallet < amt:
            raise ValueError(
                f"Insufficient funds: wallet={self.wallet}, required={amt}"
            )
        self.wallet = money(self.wallet - amt)
        return amt

    def credit(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < DECIMAL_ZERO:
            raise ValueError("Credit amount cannot be negative")
        self.wallet = money(self.wallet + amt)
        return self.wallet

    def add_skill(self, skill_name: str, points: int, cap: int = 100) -> int:
        key = skill_name.strip().lower()
        current = self.skills.get(key, 0)
        updated = max(0, min(cap, current + int(points)))
        self.skills[key] = updated
        return updated

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "age": self.age,
            "wallet": decimal_to_str(self.wallet),
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "high_school_diploma": self.high_school_diploma,
            "high_school_gpa": str(self.high_school_gpa),
            "school_education_ref": self.school_education_ref,
            "skills": dict(self.skills),
            "degrees": list(self.degrees),
            "certificates": list(self.certificates),
            "language_certificates": dict(self.language_certificates),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            age=int(data.get("age", 18)),
            wallet=money(data.get("wallet", "0.00")),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=data.get("preferred_lang", "en"),
            high_school_diploma=bool(data.get("high_school_diploma", True)),
            high_school_gpa=gpa_decimal(data.get("high_school_gpa", "3.00")),
            school_education_ref=data.get("school_education_ref"),
            skills=dict(data.get("skills", {})),
            degrees=list(data.get("degrees", [])),
            certificates=list(data.get("certificates", [])),
            language_certificates=dict(data.get("language_certificates", {})),
        )

    @classmethod
    def from_school_education(cls, graduate_payload: Dict[str, Any]) -> "CharacterProfile":
        """Adapter to import a Package 01 (`school_education`) graduate record."""
        return cls(
            character_id=str(graduate_payload["character_id"]),
            name=str(graduate_payload["name"]),
            age=int(graduate_payload.get("age", 18)),
            wallet=money(graduate_payload.get("wallet", "10000.00")),
            is_blind=bool(graduate_payload.get("is_blind", False)),
            preferred_lang=graduate_payload.get("preferred_lang", "en"),
            high_school_diploma=bool(graduate_payload.get("has_diploma", True)),
            high_school_gpa=gpa_decimal(graduate_payload.get("gpa", "3.50")),
            school_education_ref=graduate_payload.get("record_id"),
            skills=dict(graduate_payload.get("skills", {})),
        )
