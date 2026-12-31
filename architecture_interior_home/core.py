"""Core primitives, Decimal helpers, localization, delta save/load, and hooks."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple
import json

SCHEMA_VERSION: int = 1
SUPPORTED_LANGS: Tuple[str, ...] = ("en", "fa")

_TWO_PLACES = Decimal("0.01")
_TOMBSTONE = "__DELETED__"


def money(value: Any) -> Decimal:
    """Convert numeric or string value to quantized Decimal (2 decimal places)."""
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, bool):
        raise ValueError("Boolean cannot be converted to Decimal money value.")
    elif isinstance(value, (int, str)):
        dec = Decimal(str(value))
    elif isinstance(value, float):
        dec = Decimal(str(value))
    else:
        raise TypeError(f"Unsupported monetary value type: {type(value).__name__}")
    return dec.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def money_to_str(value: Decimal) -> str:
    """Serialize Decimal money reliably as a two-decimal string."""
    return str(money(value))


def get_text_direction(lang: str) -> str:
    """Return HTML/ARIA text direction for the language."""
    return "rtl" if lang == "fa" else "ltr"


def localize(en: str, fa: str, lang: str = "en") -> str:
    """Pick localized string for en/fa."""
    return fa if lang == "fa" else en


@dataclass
class LocalizedAnnouncement:
    """Screen-reader / CLI friendly message carrying dir and aria-live metadata."""

    text_en: str
    text_fa: str
    aria_live: str = "polite"  # "polite" or "assertive"
    cue_tags: List[str] = field(default_factory=list)

    def render(self, lang: str = "en") -> Dict[str, Any]:
        """Render structured accessible message dictionary."""
        direction = get_text_direction(lang)
        text = localize(self.text_en, self.text_fa, lang)
        live = self.aria_live if self.aria_live in ("polite", "assertive") else "polite"
        return {
            "lang": lang if lang in SUPPORTED_LANGS else "en",
            "dir": direction,
            "aria-live": live,
            "text": text,
            "cue_tags": list(self.cue_tags),
        }

    def format_cli(self, lang: str = "en") -> str:
        """Format as keyboard-first screen-reader-friendly CLI line."""
        rendered = self.render(lang)
        prefix = f'[dir="{rendered["dir"]}" aria-live="{rendered["aria-live"]}"]'
        cues = f" [{' | '.join(rendered['cue_tags'])}]" if rendered["cue_tags"] else ""
        return f"{prefix} {rendered['text']}{cues}"


@dataclass
class AudioCueDescriptor:
    """Metadata descriptor compatible with audio_sfx_engine naming conventions.

    Does NOT synthesize audio or require a custom TTS engine.
    """

    cue_id: str  # e.g., "room.kitchen.ambience"
    category: str  # e.g., "ambience", "foley", "navigation", "alert", "appliance"
    reverb_preset: str  # e.g., "room_small_tiled", "hallway_echo", "outdoor_open"
    volume_hint: float = 0.6
    loop: bool = False
    description_en: str = ""
    description_fa: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cue_id": self.cue_id,
            "category": self.category,
            "reverb_preset": self.reverb_preset,
            "volume_hint": self.volume_hint,
            "loop": self.loop,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioCueDescriptor":
        return cls(
            cue_id=data["cue_id"],
            category=data.get("category", "foley"),
            reverb_preset=data.get("reverb_preset", "room_medium_neutral"),
            volume_hint=float(data.get("volume_hint", 0.6)),
            loop=bool(data.get("loop", False)),
            description_en=data.get("description_en", ""),
            description_fa=data.get("description_fa", ""),
        )


@dataclass
class CharacterProfile:
    """Player/resident profile. Characters are sighted by default (is_blind=False)."""

    character_id: str
    name_en: str
    name_fa: str
    is_blind: bool = False
    preferred_lang: str = "en"
    wallet_balance: Decimal = field(default_factory=lambda: money("15000.00"))
    mobility_aids: bool = False

    def __post_init__(self) -> None:
        self.wallet_balance = money(self.wallet_balance)

    def can_afford(self, amount: Decimal) -> bool:
        return self.wallet_balance >= money(amount)

    def spend(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Spend amount cannot be negative.")
        if self.wallet_balance < amt:
            raise ValueError(
                f"Insufficient balance: need {amt}, have {self.wallet_balance}."
            )
        self.wallet_balance = money(self.wallet_balance - amt)
        return self.wallet_balance

    def receive(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Receive amount cannot be negative.")
        self.wallet_balance = money(self.wallet_balance + amt)
        return self.wallet_balance

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "wallet_balance": money_to_str(self.wallet_balance),
            "mobility_aids": self.mobility_aids,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data["character_id"],
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=data.get("preferred_lang", "en"),
            wallet_balance=money(data.get("wallet_balance", "0.00")),
            mobility_aids=bool(data.get("mobility_aids", False)),
        )


# ---------------------------------------------------------------------------
# External module compatibility hooks
# ---------------------------------------------------------------------------

@dataclass
class RealEstateHook:
    """Compatibility bridge to real_estate_market/."""

    property_id: str
    base_value: Decimal = field(default_factory=lambda: money("250000.00"))
    quality_score: float = 70.0  # 0.0 to 100.0
    renovation_history: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.base_value = money(self.base_value)

    def apply_renovation_lift(
        self,
        renovation_id: str,
        quality_delta: float,
        value_lift: Decimal,
        summary: str = "",
    ) -> Dict[str, Any]:
        """Update property quality and valuation after renovation."""
        old_val = self.base_value
        old_q = self.quality_score
        lift = money(value_lift)
        self.quality_score = max(0.0, min(100.0, round(self.quality_score + quality_delta, 2)))
        self.base_value = money(self.base_value + lift)
        event = {
            "property_id": self.property_id,
            "renovation_id": renovation_id,
            "old_quality": old_q,
            "new_quality": self.quality_score,
            "old_value": money_to_str(old_val),
            "new_value": money_to_str(self.base_value),
            "value_lift": money_to_str(lift),
            "summary": summary,
        }
        self.renovation_history.append(event)
        return event

    def to_dict(self) -> Dict[str, Any]:
        return {
            "property_id": self.property_id,
            "base_value": money_to_str(self.base_value),
            "quality_score": self.quality_score,
            "renovation_history": list(self.renovation_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RealEstateHook":
        return cls(
            property_id=data["property_id"],
            base_value=money(data.get("base_value", "0.00")),
            quality_score=float(data.get("quality_score", 70.0)),
            renovation_history=list(data.get("renovation_history", [])),
        )


@dataclass
class UrbanZoningHook:
    """Compatibility bridge to urban_planning_zoning/."""

    zone_id: str
    zone_code: str = "R-2"  # e.g., R-1, R-2, MU-1
    max_floors: int = 8
    mixed_use_allowed: bool = False
    accessibility_mandate: bool = True

    def validate_building(self, floor_count: int, is_mixed_use: bool) -> Dict[str, Any]:
        issues: List[str] = []
        if floor_count > self.max_floors:
            issues.append(
                f"Floor count {floor_count} exceeds zoning limit {self.max_floors} for {self.zone_code}."
            )
        if is_mixed_use and not self.mixed_use_allowed:
            issues.append(f"Mixed-use building not permitted in zone {self.zone_code}.")
        return {"compliant": len(issues) == 0, "zone_id": self.zone_id, "issues": issues}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "zone_code": self.zone_code,
            "max_floors": self.max_floors,
            "mixed_use_allowed": self.mixed_use_allowed,
            "accessibility_mandate": self.accessibility_mandate,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UrbanZoningHook":
        return cls(
            zone_id=data["zone_id"],
            zone_code=data.get("zone_code", "R-2"),
            max_floors=int(data.get("max_floors", 8)),
            mixed_use_allowed=bool(data.get("mixed_use_allowed", False)),
            accessibility_mandate=bool(data.get("accessibility_mandate", True)),
        )


@dataclass
class PetCareHook:
    """Optional adapter hook for future/external pet-care module."""

    pet_id: Optional[str] = None
    pet_name: str = ""
    species: str = ""
    hunger: float = 0.0  # 0 (full) to 100 (starving)
    happiness: float = 80.0
    last_fed_day: int = 0

    def care_action(self, action: str, day: int) -> Dict[str, Any]:
        if not self.pet_id:
            return {"handled": False, "reason": "no_pet_registered"}
        if action == "feed":
            self.hunger = max(0.0, self.hunger - 40.0)
            self.happiness = min(100.0, self.happiness + 10.0)
            self.last_fed_day = day
        elif action == "play":
            self.happiness = min(100.0, self.happiness + 20.0)
        elif action == "walk":
            self.happiness = min(100.0, self.happiness + 15.0)
            self.hunger = min(100.0, self.hunger + 10.0)
        return {
            "handled": True,
            "pet_id": self.pet_id,
            "action": action,
            "hunger": self.hunger,
            "happiness": self.happiness,
            "day": day,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pet_id": self.pet_id,
            "pet_name": self.pet_name,
            "species": self.species,
            "hunger": self.hunger,
            "happiness": self.happiness,
            "last_fed_day": self.last_fed_day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PetCareHook":
        return cls(
            pet_id=data.get("pet_id"),
            pet_name=data.get("pet_name", ""),
            species=data.get("species", ""),
            hunger=float(data.get("hunger", 0.0)),
            happiness=float(data.get("happiness", 80.0)),
            last_fed_day=int(data.get("last_fed_day", 0)),
        )


# ---------------------------------------------------------------------------
# Delta JSON save / load utilities (schema_version = 1)
# ---------------------------------------------------------------------------

def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute recursive dict delta from old state to new state."""
    delta: Dict[str, Any] = {}
    all_keys = set(old.keys()) | set(new.keys())
    for key in sorted(all_keys):
        if key not in new:
            delta[key] = _TOMBSTONE
        elif key not in old:
            delta[key] = new[key]
        else:
            ov, nv = old[key], new[key]
            if isinstance(ov, dict) and isinstance(nv, dict):
                sub = compute_delta(ov, nv)
                if sub:
                    delta[key] = {"__dict_delta__": sub}
            elif ov != nv:
                delta[key] = nv
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a recursive delta produced by compute_delta to a copy of base."""
    result = json.loads(json.dumps(base))
    for key, val in delta.items():
        if val == _TOMBSTONE:
            result.pop(key, None)
        elif isinstance(val, dict) and "__dict_delta__" in val and len(val) == 1:
            if isinstance(result.get(key), dict):
                result[key] = apply_delta(result[key], val["__dict_delta__"])
            else:
                result[key] = val["__dict_delta__"]
        else:
            result[key] = val
    return result


def serialize_state_json(state_dict: Dict[str, Any], indent: int = 2) -> str:
    """Serialize state dictionary ensuring schema_version is stamped."""
    payload = dict(state_dict)
    payload["schema_version"] = SCHEMA_VERSION
    return json.dumps(payload, ensure_ascii=False, indent=indent, sort_keys=True)


def deserialize_state_json(raw_json: str) -> Dict[str, Any]:
    """Deserialize JSON string and validate schema_version."""
    data = json.loads(raw_json)
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version: expected {SCHEMA_VERSION}, got {version!r}."
        )
    return data
