"""Core types, Decimal utilities, adapters, and delta JSON helpers.

All values in this module represent strictly fictional in-world game mechanics
and are NOT real financial advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple

SCHEMA_VERSION = 1

MONEY_QUANT = Decimal("0.01")
RATE_QUANT = Decimal("0.0001")
ZERO = Decimal("0.00")
ONE = Decimal("1")


class BankError(Exception):
    """Base exception for banking and credit operations."""


class IdempotencyError(BankError):
    """Raised when a duplicate idempotency key is submitted."""


class InsufficientFundsError(BankError):
    """Raised when an account or bank lacks sufficient liquidity/balance."""


class ClosureBlockedError(BankError):
    """Raised when closing an account or bank violates closure rules."""


class BankType(str, Enum):
    COMMERCIAL = "commercial"
    SPECIALIZED = "specialized"
    DEVELOPMENT = "development"
    DIGITAL = "digital"


class BankStatus(str, Enum):
    OPEN = "open"
    RESTRICTED = "restricted"
    MERGED = "merged"
    CLOSED = "closed"


class StaffRole(str, Enum):
    TELLER = "teller"
    BRANCH_MANAGER = "branch_manager"
    LOAN_OFFICER = "loan_officer"
    COMPLIANCE = "compliance"
    EXECUTIVE = "executive"


class AccountType(str, Enum):
    CHECKING = "checking"
    SAVINGS = "savings"
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    BUSINESS = "business"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    FROZEN = "frozen"
    RESTRICTED = "restricted"
    CLOSED = "closed"


class DepositStatus(str, Enum):
    ACTIVE = "active"
    MATURED = "matured"
    WITHDRAWN_EARLY = "withdrawn_early"
    CLOSED = "closed"


class LoanType(str, Enum):
    PERSONAL = "personal"
    GOODS = "goods"
    MORTGAGE = "mortgage"
    AUTO = "auto"
    BUSINESS = "business"
    EDUCATION = "education"


class LoanStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    ACTIVE = "active"
    LATE = "late"
    RESTRUCTURED = "restructured"
    PAID_OFF = "paid_off"
    DEFAULTED = "defaulted"
    REJECTED = "rejected"


def to_decimal(value: Any) -> Decimal:
    """Convert numeric or string input to Decimal safely without float drift."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError("Boolean cannot be converted to Decimal")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Cannot convert {value!r} to Decimal") from exc


def d_money(value: Any) -> Decimal:
    """Round a value to 2 decimal places using ROUND_HALF_UP."""
    return to_decimal(value).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def d_rate(value: Any) -> Decimal:
    """Round a rate (e.g., 0.0850 for 8.5%) to 4 decimal places."""
    return to_decimal(value).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def money_str(value: Any) -> str:
    """Format Decimal monetary value cleanly as string."""
    return format(d_money(value), "f")


def rate_str(value: Any) -> str:
    """Format Decimal rate cleanly as string."""
    return format(d_rate(value), "f")


@dataclass
class AriaNotification:
    """Voice-ready, screen-reader friendly notification payload."""

    message_en: str
    message_fa: str
    aria_live: str = "polite"  # "polite" or "assertive"
    category: str = "info"
    tick: int = 0

    def render(self, lang: str = "en") -> Dict[str, str]:
        normalized = "fa" if lang == "fa" else "en"
        text = self.message_fa if normalized == "fa" else self.message_en
        direction = "rtl" if normalized == "fa" else "ltr"
        return {
            "lang": normalized,
            "dir": direction,
            "aria_live": self.aria_live,
            "category": self.category,
            "tick": str(self.tick),
            "text": text,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_en": self.message_en,
            "message_fa": self.message_fa,
            "aria_live": self.aria_live,
            "category": self.category,
            "tick": self.tick,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AriaNotification":
        return cls(
            message_en=str(data.get("message_en", "")),
            message_fa=str(data.get("message_fa", "")),
            aria_live=str(data.get("aria_live", "polite")),
            category=str(data.get("category", "info")),
            tick=int(data.get("tick", 0)),
        )


# ---------------------------------------------------------------------------
# Adapter Interfaces (finance_monetary_central_bank/, world clock, loans)
# ---------------------------------------------------------------------------


class MonetaryPolicyAdapter:
    """Clean adapter hook for finance_monetary_central_bank/.

    Provides policy rate, reserve requirement ratio, supported currencies,
    and FX conversion using strict Decimal arithmetic.
    """

    def __init__(
        self,
        policy_rate: Any = "0.0800",
        reserve_ratio: Any = "0.1000",
        base_currency: str = "PRD",
        fx_rates_to_base: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.policy_rate: Decimal = d_rate(policy_rate)
        self.reserve_ratio: Decimal = d_rate(reserve_ratio)
        self.base_currency: str = base_currency.upper()
        # Rate = how many base currency units per 1 unit of key currency
        defaults = {self.base_currency: "1.0000", "USD": "1.2000", "EUR": "1.3000"}
        if fx_rates_to_base:
            defaults = {k.upper(): str(v) for k, v in fx_rates_to_base.items()}
            defaults.setdefault(self.base_currency, "1.0000")
        self.fx_rates_to_base: Dict[str, Decimal] = {
            k: d_rate(v) for k, v in defaults.items()
        }

    def get_policy_rate(self) -> Decimal:
        return self.policy_rate

    def set_policy_rate(self, new_rate: Any) -> None:
        self.policy_rate = d_rate(new_rate)

    def get_reserve_ratio(self) -> Decimal:
        return self.reserve_ratio

    def set_reserve_ratio(self, new_ratio: Any) -> None:
        self.reserve_ratio = d_rate(new_ratio)

    def is_supported_currency(self, currency: str) -> bool:
        return currency.upper() in self.fx_rates_to_base

    def get_fx_rate(self, from_currency: str, to_currency: str) -> Decimal:
        fc = from_currency.upper()
        tc = to_currency.upper()
        if fc == tc:
            return Decimal("1.0000")
        if fc not in self.fx_rates_to_base or tc not in self.fx_rates_to_base:
            raise BankError(f"Unsupported FX pair: {fc}->{tc}")
        return d_rate(self.fx_rates_to_base[fc] / self.fx_rates_to_base[tc])

    def convert(self, amount: Any, from_currency: str, to_currency: str) -> Decimal:
        amt = d_money(amount)
        fc = from_currency.upper()
        tc = to_currency.upper()
        if fc == tc:
            return amt
        if fc not in self.fx_rates_to_base or tc not in self.fx_rates_to_base:
            raise BankError(f"Unsupported FX conversion: {fc}->{tc}")
        in_base = amt * self.fx_rates_to_base[fc]
        return d_money(in_base / self.fx_rates_to_base[tc])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_rate": rate_str(self.policy_rate),
            "reserve_ratio": rate_str(self.reserve_ratio),
            "base_currency": self.base_currency,
            "fx_rates_to_base": {k: rate_str(v) for k, v in self.fx_rates_to_base.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MonetaryPolicyAdapter":
        return cls(
            policy_rate=data.get("policy_rate", "0.0800"),
            reserve_ratio=data.get("reserve_ratio", "0.1000"),
            base_currency=data.get("base_currency", "PRD"),
            fx_rates_to_base=data.get("fx_rates_to_base"),
        )


class WorldClockAdapter:
    """Simple adapter for the game world clock (ticks, day, hour)."""

    def __init__(self, current_tick: int = 0, ticks_per_day: int = 24) -> None:
        self.current_tick = int(current_tick)
        self.ticks_per_day = max(1, int(ticks_per_day))

    def now(self) -> int:
        return self.current_tick

    def day(self) -> int:
        return self.current_tick // self.ticks_per_day

    def hour(self) -> int:
        return self.current_tick % self.ticks_per_day

    def advance(self, ticks: int = 1) -> int:
        if ticks < 0:
            raise ValueError("Cannot advance clock backward")
        self.current_tick += int(ticks)
        return self.current_tick

    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_tick": self.current_tick,
            "ticks_per_day": self.ticks_per_day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorldClockAdapter":
        return cls(
            current_tick=int(data.get("current_tick", 0)),
            ticks_per_day=int(data.get("ticks_per_day", 24)),
        )


@dataclass
class ExternalLoanHooks:
    """Optional callbacks for housing/vehicle/education/business modules."""

    on_housing_loan_disbursed: Optional[Callable[[str, str, Decimal], None]] = None
    on_vehicle_loan_disbursed: Optional[Callable[[str, str, Decimal], None]] = None
    on_education_loan_disbursed: Optional[Callable[[str, str, Decimal], None]] = None
    on_business_loan_disbursed: Optional[Callable[[str, str, Decimal], None]] = None
    on_default_consequence: Optional[Callable[[str, str, Decimal], None]] = None


# ---------------------------------------------------------------------------
# Delta JSON Diff & Apply Helpers (schema_version = 1)
# ---------------------------------------------------------------------------

_TOMBSTONE = "__DELETED__"


def compute_delta(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal recursive delta dict transforming `old` into `new`."""
    delta: Dict[str, Any] = {}
    for key, new_val in new.items():
        if key not in old:
            delta[key] = new_val
        elif isinstance(old[key], dict) and isinstance(new_val, dict):
            sub = compute_delta(old[key], new_val)
            if sub:
                delta[key] = sub
        elif old[key] != new_val:
            delta[key] = new_val
    for key in old:
        if key not in new:
            delta[key] = _TOMBSTONE
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Return a new dict produced by applying `delta` onto `base`."""
    import copy

    result = copy.deepcopy(base)
    for key, val in delta.items():
        if val == _TOMBSTONE:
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
