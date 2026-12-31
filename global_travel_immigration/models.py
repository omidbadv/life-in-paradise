"""Shared models, Decimal utilities, and delta JSON persistence for Package 04.

Strictly fictional in-world simulation data models.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

SCHEMA_VERSION = 1
FICTIONAL_DISCLAIMER_EN = (
    "All travel permits, entry passes, immigration rules, and dossiers in this "
    "simulation are strictly fictional and in-world only. Not real-world legal "
    "or immigration advice."
)
FICTIONAL_DISCLAIMER_FA = (
    "تمامی مجوزهای سفر، گذرهای ورود، قوانین مهاجرت و پرونده‌های این شبیه‌سازی "
    "صرفاً تخیلی و درون‌جهانی هستند و هیچ‌گونه مشاوره حقوقی یا مهاجرتی واقعی نیستند."
)


def to_decimal(value: Any, places: str = "0.01") -> Decimal:
    """Convert numeric input to a quantized Decimal."""
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    else:
        dec = Decimal(str(value))
    return dec.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def dec_str(value: Any, places: str = "0.01") -> str:
    """Format a Decimal-compatible value as a fixed-precision string."""
    return str(to_decimal(value, places))


def now_iso() -> str:
    """Return a deterministic-format UTC ISO-8601 timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def compute_delta(
    previous: Mapping[str, Any],
    current: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compute a recursive JSON-serializable delta diff from previous to current.

    Deleted keys are represented with the sentinel object ``{"__deleted__": True}``.
    """
    diff: Dict[str, Any] = {}
    prev_keys = set(previous.keys())
    curr_keys = set(current.keys())

    for key in sorted(prev_keys - curr_keys):
        diff[key] = {"__deleted__": True}

    for key in sorted(curr_keys):
        curr_val = current[key]
        if key not in previous:
            diff[key] = curr_val
        else:
            prev_val = previous[key]
            if prev_val != curr_val:
                if isinstance(prev_val, dict) and isinstance(curr_val, dict):
                    nested = compute_delta(prev_val, curr_val)
                    if nested:
                        diff[key] = nested
                else:
                    diff[key] = curr_val
    return diff


def apply_delta(
    base: Mapping[str, Any],
    delta: Mapping[str, Any],
) -> Dict[str, Any]:
    """Apply a recursive delta produced by ``compute_delta`` onto ``base``."""
    result: Dict[str, Any] = dict(base)
    for key, val in delta.items():
        if isinstance(val, dict) and val.get("__deleted__") is True and len(val) == 1:
            result.pop(key, None)
        elif (
            isinstance(val, dict)
            and key in result
            and isinstance(result[key], dict)
        ):
            result[key] = apply_delta(result[key], val)
        else:
            result[key] = val
    return result


@dataclass
class CitizenProfile:
    """Minimal character profile used by the travel & immigration modules.

    Characters are sighted by default (``is_blind=False``).
    """

    citizen_id: str
    full_name: str
    origin_country_id: str
    current_country_id: str
    current_city_id: str
    languages: List[str] = field(default_factory=lambda: ["en"])
    funds: Decimal = field(default_factory=lambda: Decimal("5000.00"))
    currency: str = "CRD"
    is_blind: bool = False
    has_family: bool = False
    family_size: int = 1
    education_level: str = "bachelor"
    skills: List[str] = field(default_factory=list)
    fictional_passport_valid: bool = True
    fictional_passport_expiry_day: int = 3650
    fictional_passport_id: str = ""
    preferred_locale: str = "en"

    def __post_init__(self) -> None:
        self.funds = to_decimal(self.funds)
        if not self.fictional_passport_id:
            self.fictional_passport_id = f"FP-{self.citizen_id.upper()}"
        if self.family_size < 1:
            self.family_size = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "citizen_id": self.citizen_id,
            "full_name": self.full_name,
            "origin_country_id": self.origin_country_id,
            "current_country_id": self.current_country_id,
            "current_city_id": self.current_city_id,
            "languages": list(self.languages),
            "funds": dec_str(self.funds),
            "currency": self.currency,
            "is_blind": self.is_blind,
            "has_family": self.has_family,
            "family_size": self.family_size,
            "education_level": self.education_level,
            "skills": list(self.skills),
            "fictional_passport_valid": self.fictional_passport_valid,
            "fictional_passport_expiry_day": self.fictional_passport_expiry_day,
            "fictional_passport_id": self.fictional_passport_id,
            "preferred_locale": self.preferred_locale,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CitizenProfile":
        return cls(
            citizen_id=str(data["citizen_id"]),
            full_name=str(data["full_name"]),
            origin_country_id=str(data["origin_country_id"]),
            current_country_id=str(data["current_country_id"]),
            current_city_id=str(data["current_city_id"]),
            languages=list(data.get("languages", ["en"])),
            funds=to_decimal(data.get("funds", "0.00")),
            currency=str(data.get("currency", "CRD")),
            is_blind=bool(data.get("is_blind", False)),
            has_family=bool(data.get("has_family", False)),
            family_size=int(data.get("family_size", 1)),
            education_level=str(data.get("education_level", "bachelor")),
            skills=list(data.get("skills", [])),
            fictional_passport_valid=bool(data.get("fictional_passport_valid", True)),
            fictional_passport_expiry_day=int(data.get("fictional_passport_expiry_day", 3650)),
            fictional_passport_id=str(data.get("fictional_passport_id", "")),
            preferred_locale=str(data.get("preferred_locale", "en")),
        )
