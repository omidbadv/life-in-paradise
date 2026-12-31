"""Core primitives, Decimal helpers, bilingual accessibility, and delta JSON utilities."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple
import json

SCHEMA_VERSION: int = 1
_CENT = Decimal("0.01")
_TOMBSTONE = "__DELETED__"


def money(value: Any) -> Decimal:
    """Convert any numeric/str value into a quantized 2-decimal-place Decimal."""
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, bool):
        raise ValueError("Boolean is not a valid monetary value.")
    else:
        d = Decimal(str(value))
    return d.quantize(_CENT, rounding=ROUND_HALF_UP)


def fmt_money(value: Decimal) -> str:
    """Format Decimal as exact string for JSON serialization."""
    return f"{money(value):.2f}"


class Language(str, Enum):
    EN = "en"
    FA = "fa"


def text_dir(lang: str) -> str:
    """Return HTML/accessibility direction attribute value for language."""
    return "rtl" if lang == Language.FA.value else "ltr"


@dataclass(frozen=True)
class BilingualText:
    """Bilingual Persian/English text container."""

    en: str
    fa: str

    def get(self, lang: str = "en") -> str:
        return self.fa if lang == Language.FA.value else self.en

    def to_dict(self) -> Dict[str, str]:
        return {"en": self.en, "fa": self.fa}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BilingualText":
        return cls(en=str(data["en"]), fa=str(data["fa"]))


@dataclass(frozen=True)
class LiveAnnouncement:
    """Screen-reader compatible bilingual announcement with aria-live semantics."""

    text: BilingualText
    politeness: str = "polite"  # "polite" | "assertive"

    def __post_init__(self) -> None:
        if self.politeness not in ("polite", "assertive"):
            raise ValueError(f"Unsupported aria-live politeness: {self.politeness}")

    def render(self, lang: str = "en") -> str:
        direction = text_dir(lang)
        msg = self.text.get(lang)
        return f'[dir="{direction}" aria-live="{self.politeness}"] {msg}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text.to_dict(),
            "politeness": self.politeness,
            "dir": {"en": "ltr", "fa": "rtl"},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LiveAnnouncement":
        return cls(
            text=BilingualText.from_dict(data["text"]),
            politeness=str(data.get("politeness", "polite")),
        )


@dataclass
class CharacterProfile:
    """Game character reference. Sighted by default (is_blind=False)."""

    character_id: str
    name: str
    is_blind: bool = False
    preferred_lang: str = "en"
    skills: Dict[str, int] = field(default_factory=dict)
    stamina: int = 100
    age: int = 24
    wallet_balance: Decimal = field(default_factory=lambda: money("1000.00"))
    owned_gear: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.wallet_balance = money(self.wallet_balance)
        if self.preferred_lang not in (Language.EN.value, Language.FA.value):
            self.preferred_lang = Language.EN.value

    def can_afford(self, amount: Decimal) -> bool:
        return self.wallet_balance >= money(amount)

    def debit(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Debit amount cannot be negative.")
        if self.wallet_balance < amt:
            raise ValueError(
                f"Insufficient balance for {self.character_id}: "
                f"has {fmt_money(self.wallet_balance)}, needs {fmt_money(amt)}."
            )
        self.wallet_balance = money(self.wallet_balance - amt)
        return self.wallet_balance

    def credit(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt < Decimal("0.00"):
            raise ValueError("Credit amount cannot be negative.")
        self.wallet_balance = money(self.wallet_balance + amt)
        return self.wallet_balance

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "is_blind": self.is_blind,
            "preferred_lang": self.preferred_lang,
            "skills": dict(self.skills),
            "stamina": self.stamina,
            "age": self.age,
            "wallet_balance": fmt_money(self.wallet_balance),
            "owned_gear": list(self.owned_gear),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            is_blind=bool(data.get("is_blind", False)),
            preferred_lang=str(data.get("preferred_lang", "en")),
            skills={str(k): int(v) for k, v in data.get("skills", {}).items()},
            stamina=int(data.get("stamina", 100)),
            age=int(data.get("age", 24)),
            wallet_balance=money(data.get("wallet_balance", "1000.00")),
            owned_gear=[str(g) for g in data.get("owned_gear", [])],
        )


@dataclass
class LedgerEntry:
    """Immutable-style financial ledger record using Decimal amounts."""

    entry_id: str
    character_id: str
    category: str
    description: BilingualText
    amount: Decimal  # positive = charge, negative = payout/refund
    currency: str = "USD"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.amount = money(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "character_id": self.character_id,
            "category": self.category,
            "description": self.description.to_dict(),
            "amount": fmt_money(self.amount),
            "currency": self.currency,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            character_id=str(data["character_id"]),
            category=str(data["category"]),
            description=BilingualText.from_dict(data["description"]),
            amount=money(data["amount"]),
            currency=str(data.get("currency", "USD")),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class ActivityLifecycleRecord:
    """Tracks the 5-step acceptance lifecycle for an activity participation."""

    record_id: str
    category: str  # individual | water | mountain | equestrian | motorsport | recreation
    activity_id: str
    character_id: str
    venue_id: str
    stage: str = "registered"
    equipment_ready: List[str] = field(default_factory=list)
    rented_equipment: List[str] = field(default_factory=list)
    performance_log: Dict[str, Any] = field(default_factory=dict)
    total_billed: Decimal = field(default_factory=lambda: money("0.00"))
    prize_awarded: Decimal = field(default_factory=lambda: money("0.00"))
    tourism_bundle_id: Optional[str] = None
    region_id: Optional[str] = None
    announcements: List[LiveAnnouncement] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.total_billed = money(self.total_billed)
        self.prize_awarded = money(self.prize_awarded)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "category": self.category,
            "activity_id": self.activity_id,
            "character_id": self.character_id,
            "venue_id": self.venue_id,
            "stage": self.stage,
            "equipment_ready": list(self.equipment_ready),
            "rented_equipment": list(self.rented_equipment),
            "performance_log": dict(self.performance_log),
            "total_billed": fmt_money(self.total_billed),
            "prize_awarded": fmt_money(self.prize_awarded),
            "tourism_bundle_id": self.tourism_bundle_id,
            "region_id": self.region_id,
            "announcements": [a.to_dict() for a in self.announcements],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ActivityLifecycleRecord":
        return cls(
            record_id=str(data["record_id"]),
            category=str(data["category"]),
            activity_id=str(data["activity_id"]),
            character_id=str(data["character_id"]),
            venue_id=str(data["venue_id"]),
            stage=str(data.get("stage", "registered")),
            equipment_ready=[str(x) for x in data.get("equipment_ready", [])],
            rented_equipment=[str(x) for x in data.get("rented_equipment", [])],
            performance_log=dict(data.get("performance_log", {})),
            total_billed=money(data.get("total_billed", "0.00")),
            prize_awarded=money(data.get("prize_awarded", "0.00")),
            tourism_bundle_id=data.get("tourism_bundle_id"),
            region_id=data.get("region_id"),
            announcements=[
                LiveAnnouncement.from_dict(a) for a in data.get("announcements", [])
            ],
        )


def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff between two state dicts."""
    delta: Dict[str, Any] = {}
    old_keys = set(old_state.keys())
    new_keys = set(new_state.keys())

    for key in sorted(old_keys - new_keys):
        delta[key] = _TOMBSTONE

    for key in sorted(new_keys):
        new_val = new_state[key]
        if key not in old_state:
            delta[key] = new_val
            continue
        old_val = old_state[key]
        if isinstance(old_val, dict) and isinstance(new_val, dict):
            sub = compute_delta(old_val, new_val)
            if sub:
                delta[key] = sub
        elif old_val != new_val:
            delta[key] = new_val
    return delta


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta produced by compute_delta onto a base state dict."""
    result: Dict[str, Any] = json.loads(json.dumps(dict(base_state)))
    for key, val in delta.items():
        if val == _TOMBSTONE:
            result.pop(key, None)
        elif isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = json.loads(json.dumps(val))
    return result


def ensure_schema_version(data: Mapping[str, Any]) -> None:
    """Validate schema_version matches SCHEMA_VERSION (1)."""
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported schema_version={version!r}; expected {SCHEMA_VERSION}."
        )
