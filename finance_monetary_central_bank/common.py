"""Shared Decimal utilities, schema versioning, delta JSON persistence, and i18n helpers.

All currencies, central banks, policy rates, CPI baskets, and reforms in this package
are strictly fictional in-world game mechanics for `omidbadv/life-in-paradise` — NOT
real financial advice.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

SCHEMA_VERSION: int = 1
FICTIONAL_NOTICE_EN: str = (
    "Strictly fictional in-world game simulation for life-in-paradise. "
    "Not real-world financial, monetary, or investment advice."
)
FICTIONAL_NOTICE_FA: str = (
    "شبیه‌سازی کاملاً تخیلی درون‌بازی برای life-in-paradise. "
    "این اطلاعات توصیه مالی، پولی یا سرمایه‌گذاری واقعی نیست."
)

ZERO: Decimal = Decimal("0")
ONE: Decimal = Decimal("1")
HUNDRED: Decimal = Decimal("100")

_DELETED_SENTINEL: str = "__MONETARY_DELETED__"

DecimalLike = Union[Decimal, int, str]


class StrictDecimalError(TypeError):
    """Raised when a float or invalid numeric value is supplied to a Decimal API."""


def to_decimal(value: DecimalLike, *, label: str = "value") -> Decimal:
    """Convert int/str/Decimal to Decimal while rejecting Python floats."""
    if isinstance(value, bool):
        raise StrictDecimalError(f"{label} cannot be a bool; use Decimal, int, or str.")
    if isinstance(value, float):
        raise StrictDecimalError(
            f"{label} received float ({value!r}); floats are forbidden to prevent rounding drift."
        )
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise StrictDecimalError(f"{label} must be finite, got {value!r}.")
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        stripped = value.strip()
        try:
            d = Decimal(stripped)
        except InvalidOperation as exc:
            raise StrictDecimalError(f"{label} is not a valid Decimal string: {value!r}") from exc
        if not d.is_finite():
            raise StrictDecimalError(f"{label} must be finite, got {value!r}.")
        return d
    raise StrictDecimalError(f"{label} must be Decimal, int, or str, got {type(value).__name__}.")


def quantize_money(value: DecimalLike, precision: int = 2, rounding: str = ROUND_HALF_EVEN) -> Decimal:
    """Quantize a monetary Decimal to exact subunit precision."""
    d = to_decimal(value, label="money")
    exp = Decimal(1).scaleb(-precision)
    return d.quantize(exp, rounding=rounding)


def quantize_rate(value: DecimalLike, precision: int = 6, rounding: str = ROUND_HALF_UP) -> Decimal:
    """Quantize a rate/index Decimal deterministically."""
    d = to_decimal(value, label="rate")
    exp = Decimal(1).scaleb(-precision)
    return d.quantize(exp, rounding=rounding)


def dec_to_str(value: Decimal) -> str:
    """Serialize a Decimal losslessly without scientific notation where practical."""
    if not isinstance(value, Decimal):
        value = to_decimal(value)
    return format(value, "f")


def allocate_exact(total: DecimalLike, weights: Sequence[DecimalLike], precision: int = 2) -> List[Decimal]:
    """Allocate `total` across `weights` with zero rounding leak (sum == total exactly)."""
    total_d = quantize_money(total, precision=precision)
    w_list = [to_decimal(w, label="weight") for w in weights]
    if not w_list:
        raise ValueError("weights must not be empty")
    w_sum = sum(w_list, ZERO)
    if w_sum <= ZERO:
        raise ValueError("sum of weights must be positive")
    exp = Decimal(1).scaleb(-precision)
    raw = [total_d * w / w_sum for w in w_list]
    floored = [r.quantize(exp, rounding="ROUND_DOWN") for r in raw]
    remainder_units = int(((total_d - sum(floored, ZERO)) / exp).to_integral_value(rounding=ROUND_HALF_UP))
    # Distribute leftover minor units to largest fractional remainders deterministically
    order = sorted(
        range(len(raw)),
        key=lambda i: (raw[i] - floored[i], -i),
        reverse=True,
    )
    step = exp if remainder_units >= 0 else -exp
    for k in range(abs(remainder_units)):
        floored[order[k % len(order)]] += step
    return floored


# ---------------------------------------------------------------------------
# Delta JSON diff / apply utilities (schema_version = 1)
# ---------------------------------------------------------------------------

def compute_delta(old_state: Mapping[str, Any], new_state: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute a minimal reversible-friendly JSON delta patch from old_state to new_state."""
    if old_state.get("schema_version") != SCHEMA_VERSION or new_state.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version; expected {SCHEMA_VERSION}.")
    diff = _diff_recursive(dict(old_state), dict(new_state))
    return {
        "schema_version": SCHEMA_VERSION,
        "patch_type": "delta",
        "changes": diff,
    }


def _diff_recursive(old: Any, new: Any) -> Any:
    if isinstance(old, dict) and isinstance(new, dict):
        changes: Dict[str, Any] = {}
        all_keys = set(old.keys()) | set(new.keys())
        for k in sorted(all_keys):
            if k not in new:
                changes[k] = _DELETED_SENTINEL
            elif k not in old:
                changes[k] = deepcopy(new[k])
            else:
                if old[k] != new[k]:
                    if isinstance(old[k], dict) and isinstance(new[k], dict):
                        sub = _diff_recursive(old[k], new[k])
                        if sub:
                            changes[k] = sub
                    else:
                        changes[k] = deepcopy(new[k])
        return changes
    return deepcopy(new)


def apply_delta(base_state: Mapping[str, Any], delta: Mapping[str, Any]) -> Dict[str, Any]:
    """Apply a delta JSON patch produced by `compute_delta` onto `base_state`."""
    if base_state.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported base schema_version; expected {SCHEMA_VERSION}.")
    if delta.get("schema_version") != SCHEMA_VERSION or delta.get("patch_type") != "delta":
        raise ValueError("Invalid delta patch header or schema_version.")
    result = deepcopy(dict(base_state))
    _apply_recursive(result, delta.get("changes", {}))
    return result


def _apply_recursive(target: Dict[str, Any], changes: Mapping[str, Any]) -> None:
    for k, v in changes.items():
        if v == _DELETED_SENTINEL:
            target.pop(k, None)
        elif isinstance(v, dict) and isinstance(target.get(k), dict):
            _apply_recursive(target[k], v)
        else:
            target[k] = deepcopy(v)


# ---------------------------------------------------------------------------
# Bilingual Persian (fa) / English (en) + RTL/LTR + ARIA live helpers
# ---------------------------------------------------------------------------

SUPPORTED_LANGS: Tuple[str, ...] = ("en", "fa")


def normalize_lang(lang: str) -> str:
    code = (lang or "en").strip().lower()
    if code not in SUPPORTED_LANGS:
        raise ValueError(f"Unsupported language {lang!r}; expected one of {SUPPORTED_LANGS}.")
    return code


def text_direction(lang: str) -> str:
    """Return HTML/UI text direction attribute value."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


def format_aria_announcement(
    message: str,
    *,
    lang: str = "en",
    urgency: str = "polite",
) -> Dict[str, str]:
    """Return an NVDA/screen-reader friendly live-region payload without forcing custom TTS."""
    norm_lang = normalize_lang(lang)
    if urgency not in ("polite", "assertive"):
        raise ValueError(f"aria-live urgency must be 'polite' or 'assertive', got {urgency!r}.")
    return {
        "lang": norm_lang,
        "dir": text_direction(norm_lang),
        "aria-live": urgency,
        "role": "alert" if urgency == "assertive" else "status",
        "text": message,
    }


@dataclass
class CharacterProfile:
    """Minimal character context honoring sighted-by-default (`is_blind=False`)."""

    character_id: str
    display_name: str
    preferred_lang: str = "en"
    is_blind: bool = False  # Sighted by default per repository contract

    def __post_init__(self) -> None:
        self.preferred_lang = normalize_lang(self.preferred_lang)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "display_name": self.display_name,
            "preferred_lang": self.preferred_lang,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=str(data["character_id"]),
            display_name=str(data["display_name"]),
            preferred_lang=str(data.get("preferred_lang", "en")),
            is_blind=bool(data.get("is_blind", False)),
        )


def biling(en: str, fa: str, lang: str = "en") -> str:
    """Select bilingual string for the active language."""
    return fa if normalize_lang(lang) == "fa" else en
