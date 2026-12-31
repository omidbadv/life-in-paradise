"""Strict Decimal arithmetic helpers for Life in Paradise finance_insurance_risk.

All monetary values, premiums, coverage limits, deductibles, reserves,
claims payouts, solvency ratios, and accounting calculations MUST use Decimal.
Floating-point money is rejected.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

MONEY_QUANT = Decimal("0.01")
RATIO_QUANT = Decimal("0.0001")
ZERO = Decimal("0.00")
ONE = Decimal("1.00")
HUNDRED = Decimal("100.00")


def to_decimal(value: Any, *, field_name: str = "value") -> Decimal:
    """Convert an int, str, or Decimal to Decimal. Rejects float and bool."""
    if isinstance(value, bool):
        raise TypeError(f"{field_name} must not be a bool")
    if isinstance(value, float):
        raise TypeError(
            f"{field_name} must use Decimal/str/int, not float ({value!r})"
        )
    if isinstance(value, Decimal):
        if value.is_nan() or value.is_infinite():
            raise ValueError(f"{field_name} must be finite")
        return value
    if isinstance(value, (int, str)):
        try:
            d = Decimal(str(value).strip())
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Decimal for {field_name}: {value!r}") from exc
        if d.is_nan() or d.is_infinite():
            raise ValueError(f"{field_name} must be finite")
        return d
    raise TypeError(f"Unsupported type for {field_name}: {type(value).__name__}")


def money(value: Any, *, field_name: str = "amount") -> Decimal:
    """Quantize a monetary value to 2 decimal places using ROUND_HALF_UP."""
    return to_decimal(value, field_name=field_name).quantize(
        MONEY_QUANT, rounding=ROUND_HALF_UP
    )


def ratio(value: Any, *, field_name: str = "ratio") -> Decimal:
    """Quantize a ratio or factor to 4 decimal places using ROUND_HALF_UP."""
    return to_decimal(value, field_name=field_name).quantize(
        RATIO_QUANT, rounding=ROUND_HALF_UP
    )


def require_non_negative(value: Any, *, field_name: str = "amount") -> Decimal:
    """Validate and quantize a non-negative monetary amount."""
    d = money(value, field_name=field_name)
    if d < ZERO:
        raise ValueError(f"{field_name} must be non-negative, got {d}")
    return d


def require_positive(value: Any, *, field_name: str = "amount") -> Decimal:
    """Validate and quantize a strictly positive monetary amount."""
    d = money(value, field_name=field_name)
    if d <= ZERO:
        raise ValueError(f"{field_name} must be positive, got {d}")
    return d


def require_rate(value: Any, *, field_name: str = "rate", max_value: Decimal = Decimal("10.0000")) -> Decimal:
    """Validate and quantize a non-negative rate/ratio capped at max_value."""
    d = ratio(value, field_name=field_name)
    if d < Decimal("0.0000") or d > max_value:
        raise ValueError(f"{field_name} must be between 0 and {max_value}, got {d}")
    return d


def dec_to_str(value: Decimal) -> str:
    """Serialize a Decimal safely to string for JSON."""
    if not isinstance(value, Decimal):
        raise TypeError(f"Expected Decimal, got {type(value).__name__}")
    return format(value, "f")


def safe_div(numerator: Decimal, denominator: Decimal, *, default: Decimal = Decimal("0.0000")) -> Decimal:
    """Divide two Decimals safely, returning default when denominator is zero."""
    num = to_decimal(numerator, field_name="numerator")
    den = to_decimal(denominator, field_name="denominator")
    if den == Decimal("0"):
        return default
    return (num / den).quantize(RATIO_QUANT, rounding=ROUND_HALF_UP)
