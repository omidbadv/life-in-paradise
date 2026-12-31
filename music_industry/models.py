"""Shared models, Decimal helpers, and delta JSON utilities for music_industry."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional

SCHEMA_VERSION: int = 1
ZERO: Decimal = Decimal("0.00")
CENT: Decimal = Decimal("0.01")


def q_money(value: Any) -> Decimal:
    """Quantize a numeric value to 2 decimal places using Decimal."""
    if isinstance(value, Decimal):
        return value.quantize(CENT, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def d_str(value: Decimal) -> str:
    """Serialize a Decimal as a normalized fixed-point string."""
    return str(q_money(value))


def d_load(value: Any) -> Decimal:
    """Deserialize a Decimal from str, int, or Decimal."""
    return q_money(value)


def clamp_int(value: int, low: int = 0, high: int = 100) -> int:
    """Clamp an integer value into [low, high]."""
    return max(low, min(high, int(value)))


def direction_for_lang(lang: str) -> str:
    """Return HTML/UI reading direction for supported languages."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass
class LocalizedText:
    """Bilingual Persian (fa) and English (en) text container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == "fa" else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocalizedText":
        return cls(en=str(data["en"]), fa=str(data["fa"]))


@dataclass
class AccessibilityMessage:
    """Screen-reader-friendly announcement metadata (NVDA / aria-live compatible)."""

    text_en: str
    text_fa: str
    aria_live: str = "polite"  # "polite" | "assertive"
    lang: str = "en"
    requires_ducking: bool = False

    def __post_init__(self) -> None:
        if self.aria_live not in ("polite", "assertive"):
            raise ValueError(f"Unsupported aria_live value: {self.aria_live}")
        if self.aria_live == "assertive":
            self.requires_ducking = True

    @property
    def direction(self) -> str:
        return direction_for_lang(self.lang)

    @property
    def text(self) -> str:
        return self.text_fa if self.lang == "fa" else self.text_en

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text_en": self.text_en,
            "text_fa": self.text_fa,
            "aria_live": self.aria_live,
            "lang": self.lang,
            "dir": self.direction,
            "requires_ducking": self.requires_ducking,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilityMessage":
        return cls(
            text_en=str(data["text_en"]),
            text_fa=str(data["text_fa"]),
            aria_live=str(data.get("aria_live", "polite")),
            lang=str(data.get("lang", "en")),
            requires_ducking=bool(data.get("requires_ducking", False)),
        )


@dataclass
class MusicCharacter:
    """Core character profile for the music industry simulation.

    Characters are sighted by default (is_blind=False).
    """

    character_id: str
    name: str
    stage_name: Optional[str] = None
    is_blind: bool = False
    preferred_lang: str = "en"
    wallet: Decimal = field(default_factory=lambda: Decimal("5000.00"))
    skills: Dict[str, int] = field(default_factory=dict)
    certificates: List[str] = field(default_factory=list)
    fame: int = 0
    career_id: Optional[str] = None
    career_level: int = 1
    owned_instruments: List[str] = field(default_factory=list)
    rented_instruments: List[str] = field(default_factory=list)
    band_ids: List[str] = field(default_factory=list)
    reputation: int = 10

    def __post_init__(self) -> None:
        self.wallet = q_money(self.wallet)
        self.fame = clamp_int(self.fame, 0, 1000)
        self.reputation = clamp_int(self.reputation, 0, 100)
        self.career_level = max(1, min(5, int(self.career_level)))

    def get_skill(self, skill_name: str) -> int:
        return int(self.skills.get(skill_name, 0))

    def train_skill(self, skill_name: str, delta: int) -> int:
        updated = clamp_int(self.get_skill(skill_name) + delta, 0, 100)
        self.skills[skill_name] = updated
        return updated

    def can_afford(self, amount: Decimal) -> bool:
        return self.wallet >= q_money(amount)

    def debit(self, amount: Decimal) -> Decimal:
        amt = q_money(amount)
        if amt < ZERO:
            raise ValueError("Debit amount cannot be negative.")
        if self.wallet < amt:
            raise ValueError(f"Insufficient funds: have {self.wallet}, need {amt}")
        self.wallet = q_money(self.wallet - amt)
        return self.wallet

    def credit(self, amount: Decimal) -> Decimal:
        amt = q_money(amount)
        if amt < ZERO:
            raise ValueError("Credit amount cannot be negative.")
        self.wallet = q_money(self.wallet + amt)
        return self.wallet

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "stage_name": self.stage_name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "wallet": d_str(self.wallet),
            "skills": dict(self.skills),
            "certificates": list(self.certificates),
            "fame": self.fame,
            "career_id": self.career_id,
            "career_level": self.career_level,
            "owned_instruments": list(self.owned_instruments),
            "rented_instruments": list(self.rented_instruments),
            "band_ids": list(self.band_ids),
            "reputation": self.reputation,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MusicCharacter":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            stage_name=data.get("stage_name"),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            wallet=d_load(data.get("wallet", "0.00")),
            skills={str(k): int(v) for k, v in data.get("skills", {}).items()},
            certificates=[str(x) for x in data.get("certificates", [])],
            fame=int(data.get("fame", 0)),
            career_id=data.get("career_id"),
            career_level=int(data.get("career_level", 1)),
            owned_instruments=[str(x) for x in data.get("owned_instruments", [])],
            rented_instruments=[str(x) for x in data.get("rented_instruments", [])],
            band_ids=[str(x) for x in data.get("band_ids", [])],
            reputation=int(data.get("reputation", 10)),
        )


_TOMBSTONE = "__DELETE__"


def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff between two state dicts."""
    diff: Dict[str, Any] = {}
    all_keys = set(old.keys()) | set(new.keys())
    for key in all_keys:
        if key not in new:
            diff[key] = _TOMBSTONE
        elif key not in old:
            diff[key] = new[key]
        else:
            old_val = old[key]
            new_val = new[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                nested = compute_delta(old_val, new_val)
                if nested:
                    diff[key] = nested
            elif old_val != new_val:
                diff[key] = new_val
    return diff


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta diff produced by compute_delta to a base state dict."""
    import copy

    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _TOMBSTONE:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result
