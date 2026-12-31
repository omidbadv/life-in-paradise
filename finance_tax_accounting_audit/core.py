"""Core utilities, strict Decimal helpers, geography validation, delta serialization, and adapter hooks."""

from __future__ import annotations

import copy
import json
import uuid
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Tuple

SCHEMA_VERSION = 1
PACKAGE_NAME = "finance_tax_accounting_audit"
TARGET_BRANCH = "feat/finance-tax-accounting-audit"

MONEY_QUANT = Decimal("0.01")
RATE_QUANT = Decimal("0.0001")
FX_QUANT = Decimal("0.000001")
MAX_PROVINCES = 500
MAX_STATES = 500
PARADISE_PROVINCE_ID = "paradise_province"
DELETE_SENTINEL = "__DELETED__"


class FinanceError(Exception):
    """Base error for the finance, tax, accounting, and audit package."""


class ValidationError(FinanceError):
    """Raised when input or persisted data fails validation."""


class DoubleTaxationError(FinanceError):
    """Raised when attempting to tax the same taxpayer, type, base, and period twice."""


class DoubleCountingError(FinanceError):
    """Raised when attempting to record revenue already present in budget/treasury."""


class UnbalancedJournalError(FinanceError):
    """Raised when a journal entry violates sum(debits) == sum(credits)."""


class PeriodClosedError(FinanceError):
    """Raised when attempting to post to a closed fiscal period."""


class AccessDeniedError(FinanceError):
    """Raised when a role lacks permission for an operation."""


class IntegrityError(FinanceError):
    """Raised when schema, hash-chain, or ledger integrity verification fails."""


def to_decimal(value: Any, field_name: str = "value") -> Decimal:
    """Convert a string, int, or Decimal strictly to Decimal (rejecting floats)."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} cannot be a boolean")
    if isinstance(value, float):
        raise ValidationError(
            f"{field_name} must not be float; pass str, int, or Decimal"
        )
    if isinstance(value, Decimal):
        if value.is_nan() or value.is_infinite():
            raise ValidationError(f"{field_name} must be finite")
        return value
    if isinstance(value, (int, str)):
        try:
            d = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError(f"Invalid Decimal for {field_name}: {value!r}") from exc
        if d.is_nan() or d.is_infinite():
            raise ValidationError(f"{field_name} must be finite")
        return d
    raise ValidationError(f"Unsupported type for {field_name}: {type(value).__name__}")


def quantize_money(value: Any, field_name: str = "amount") -> Decimal:
    return to_decimal(value, field_name).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def quantize_rate(value: Any, field_name: str = "rate") -> Decimal:
    return to_decimal(value, field_name).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def quantize_fx(value: Any, field_name: str = "fx_rate") -> Decimal:
    d = to_decimal(value, field_name)
    if d <= Decimal("0"):
        raise ValidationError(f"{field_name} must be positive")
    return d.quantize(FX_QUANT, rounding=ROUND_HALF_UP)


def dec_str(value: Decimal) -> str:
    """Format Decimal deterministically as string for JSON serialization."""
    return str(value)


def generate_id(prefix: str, seed: Optional[str] = None) -> str:
    if seed:
        return f"{prefix}_{seed}"
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@dataclass
class GeographyRef:
    """Compatibility link to the 500 provinces + 500 states + Paradise Province hierarchy."""

    country_id: str
    province_id: Optional[str] = None
    state_id: Optional[str] = None
    city_id: Optional[str] = None
    is_paradise_province: bool = False

    def __post_init__(self) -> None:
        if not self.country_id or not isinstance(self.country_id, str):
            raise ValidationError("country_id must be a non-empty string")
        if self.province_id == PARADISE_PROVINCE_ID:
            self.is_paradise_province = True
        if self.province_id and not self.is_paradise_province:
            self._validate_indexed_id(self.province_id, "prov_", MAX_PROVINCES, "province_id")
        if self.state_id:
            self._validate_indexed_id(self.state_id, "state_", MAX_STATES, "state_id")

    @staticmethod
    def _validate_indexed_id(value: str, prefix: str, upper: int, label: str) -> None:
        if value.startswith(prefix):
            suffix = value[len(prefix) :]
            if suffix.isdigit():
                idx = int(suffix)
                if not (1 <= idx <= upper):
                    raise ValidationError(
                        f"{label} index out of range (1..{upper}): {value}"
                    )
                return
        raise ValidationError(
            f"{label} must follow '{prefix}001'..'{prefix}{upper:03d}' (got {value!r})"
        )

    def region_key(self) -> str:
        parts = [self.country_id]
        if self.is_paradise_province:
            parts.append(PARADISE_PROVINCE_ID)
        elif self.province_id:
            parts.append(self.province_id)
        if self.state_id:
            parts.append(self.state_id)
        if self.city_id:
            parts.append(self.city_id)
        return "/".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "country_id": self.country_id,
            "province_id": self.province_id,
            "state_id": self.state_id,
            "city_id": self.city_id,
            "is_paradise_province": self.is_paradise_province,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeographyRef":
        return cls(
            country_id=data["country_id"],
            province_id=data.get("province_id"),
            state_id=data.get("state_id"),
            city_id=data.get("city_id"),
            is_paradise_province=bool(data.get("is_paradise_province", False)),
        )


def validate_schema_version(data: Dict[str, Any]) -> None:
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise IntegrityError(
            f"Unsupported schema_version: expected {SCHEMA_VERSION}, got {version!r}"
        )


def compute_delta(base: Any, current: Any) -> Any:
    """Compute a JSON-serializable structural diff between base and current."""
    if base == current:
        return {}
    if isinstance(base, dict) and isinstance(current, dict):
        delta: Dict[str, Any] = {}
        all_keys = set(base.keys()) | set(current.keys())
        for key in sorted(all_keys):
            if key not in current:
                delta[key] = DELETE_SENTINEL
            elif key not in base:
                delta[key] = copy.deepcopy(current[key])
            else:
                if base[key] != current[key]:
                    if isinstance(base[key], dict) and isinstance(current[key], dict):
                        sub = compute_delta(base[key], current[key])
                        if sub:
                            delta[key] = sub
                    else:
                        delta[key] = copy.deepcopy(current[key])
        return delta
    return copy.deepcopy(current)


def apply_delta(base: Any, delta: Any) -> Any:
    """Apply a structural diff produced by compute_delta onto base."""
    if not delta:
        return copy.deepcopy(base)
    if isinstance(base, dict) and isinstance(delta, dict):
        result = copy.deepcopy(base)
        for key, value in delta.items():
            if value == DELETE_SENTINEL:
                result.pop(key, None)
            elif (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = apply_delta(result[key], value)
            else:
                result[key] = copy.deepcopy(value)
        return result
    return copy.deepcopy(delta)


def save_snapshot(data: Dict[str, Any], path: str | Path) -> Path:
    validate_schema_version(data)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_snapshot(path: str | Path) -> Dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_schema_version(data)
    return data


def save_delta(base: Dict[str, Any], current: Dict[str, Any], path: str | Path) -> Path:
    validate_schema_version(base)
    validate_schema_version(current)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "delta_type": "diff",
        "changes": compute_delta(base, current),
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_delta(path: str | Path) -> Dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_schema_version(payload)
    if payload.get("delta_type") != "diff" or "changes" not in payload:
        raise IntegrityError("Invalid delta payload format")
    return payload["changes"]


# ---- Adapter Hooks for Existing Game Systems (Mission 2 & Mission 10) ----


class BankingHook(Protocol):
    """Adapter interface connecting tax/accounting to the banking & payment network."""

    def deposit(
        self, account_id: str, amount: Decimal, currency: str, reference_id: str, memo: str
    ) -> str: ...

    def pay(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: Decimal,
        currency: str,
        reference_id: str,
        memo: str,
    ) -> str: ...

    def get_transactions(self, account_id: str) -> List[Dict[str, Any]]: ...


class BudgetHook(Protocol):
    """Adapter interface connecting treasury to Mission 2 budget structure."""

    def is_revenue_recorded(self, source_ref_id: str) -> bool: ...

    def record_budget_revenue(
        self, source_ref_id: str, budget_line_id: str, amount: Decimal, currency: str
    ) -> None: ...


class GovernmentHook(Protocol):
    """Adapter interface connecting tax authorities to Mission 2 government structure."""

    def validate_authority_jurisdiction(
        self, authority_id: str, geography: GeographyRef
    ) -> bool: ...


class MonetaryHook(Protocol):
    """Adapter interface connecting multi-currency journals & public debt to monetary system."""

    def get_fx_rate(self, from_currency: str, to_currency: str, date: str) -> Decimal: ...

    def register_debt_obligation(
        self, obligation_id: str, amount: Decimal, currency: str, maturity_date: str
    ) -> None: ...


@dataclass
class InMemoryBankingHook:
    """Default pure-stdlib banking adapter for standalone play and testing."""

    balances: Dict[str, Decimal] = field(default_factory=dict)
    transactions: List[Dict[str, Any]] = field(default_factory=list)

    def ensure_account(self, account_id: str, initial_balance: Decimal = Decimal("0.00")) -> None:
        if account_id not in self.balances:
            self.balances[account_id] = quantize_money(initial_balance)

    def deposit(
        self, account_id: str, amount: Decimal, currency: str, reference_id: str, memo: str
    ) -> str:
        amt = quantize_money(amount)
        if amt <= Decimal("0"):
            raise ValidationError("Deposit amount must be positive")
        self.balances[account_id] = self.balances.get(account_id, Decimal("0.00")) + amt
        tx_id = generate_id("btx")
        self.transactions.append(
            {
                "tx_id": tx_id,
                "account_id": account_id,
                "counterparty": "EXTERNAL_DEPOSIT",
                "amount": dec_str(amt),
                "direction": "IN",
                "currency": currency,
                "reference_id": reference_id,
                "memo": memo,
            }
        )
        return tx_id

    def pay(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: Decimal,
        currency: str,
        reference_id: str,
        memo: str,
    ) -> str:
        amt = quantize_money(amount)
        if amt <= Decimal("0"):
            raise ValidationError("Payment amount must be positive")
        current = self.balances.get(from_account_id, Decimal("0.00"))
        if current < amt:
            raise ValidationError(
                f"Insufficient balance in {from_account_id}: {current} < {amt}"
            )
        self.balances[from_account_id] = current - amt
        self.balances[to_account_id] = self.balances.get(to_account_id, Decimal("0.00")) + amt
        tx_id = generate_id("btx")
        self.transactions.append(
            {
                "tx_id": tx_id,
                "account_id": from_account_id,
                "counterparty": to_account_id,
                "amount": dec_str(-amt),
                "direction": "OUT",
                "currency": currency,
                "reference_id": reference_id,
                "memo": memo,
            }
        )
        self.transactions.append(
            {
                "tx_id": tx_id,
                "account_id": to_account_id,
                "counterparty": from_account_id,
                "amount": dec_str(amt),
                "direction": "IN",
                "currency": currency,
                "reference_id": reference_id,
                "memo": memo,
            }
        )
        return tx_id

    def get_transactions(self, account_id: str) -> List[Dict[str, Any]]:
        return [tx for tx in self.transactions if tx["account_id"] == account_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "balances": {k: dec_str(v) for k, v in self.balances.items()},
            "transactions": list(self.transactions),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InMemoryBankingHook":
        return cls(
            balances={k: quantize_money(v) for k, v in data.get("balances", {}).items()},
            transactions=list(data.get("transactions", [])),
        )


@dataclass
class InMemoryBudgetHook:
    """Default pure-stdlib budget hook preventing duplicate revenue recording."""

    recorded_sources: Dict[str, Dict[str, str]] = field(default_factory=dict)

    def is_revenue_recorded(self, source_ref_id: str) -> bool:
        return source_ref_id in self.recorded_sources

    def record_budget_revenue(
        self, source_ref_id: str, budget_line_id: str, amount: Decimal, currency: str
    ) -> None:
        if source_ref_id in self.recorded_sources:
            raise DoubleCountingError(
                f"Revenue source already recorded in budget hook: {source_ref_id}"
            )
        self.recorded_sources[source_ref_id] = {
            "budget_line_id": budget_line_id,
            "amount": dec_str(quantize_money(amount)),
            "currency": currency,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"recorded_sources": copy.deepcopy(self.recorded_sources)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InMemoryBudgetHook":
        return cls(recorded_sources=copy.deepcopy(data.get("recorded_sources", {})))


@dataclass
class InMemoryGovernmentHook:
    """Default government jurisdiction validator hook."""

    allowed_countries: List[str] = field(default_factory=list)

    def validate_authority_jurisdiction(
        self, authority_id: str, geography: GeographyRef
    ) -> bool:
        if not self.allowed_countries:
            return True
        return geography.country_id in self.allowed_countries


@dataclass
class InMemoryMonetaryHook:
    """Default FX and public debt coordination hook."""

    fx_rates: Dict[Tuple[str, str], Decimal] = field(default_factory=dict)
    debt_obligations: Dict[str, Dict[str, str]] = field(default_factory=dict)

    def set_fx_rate(self, from_currency: str, to_currency: str, rate: Any) -> None:
        self.fx_rates[(from_currency, to_currency)] = quantize_fx(rate)

    def get_fx_rate(self, from_currency: str, to_currency: str, date: str = "") -> Decimal:
        if from_currency == to_currency:
            return Decimal("1.000000")
        key = (from_currency, to_currency)
        if key in self.fx_rates:
            return self.fx_rates[key]
        inv_key = (to_currency, from_currency)
        if inv_key in self.fx_rates:
            return (Decimal("1") / self.fx_rates[inv_key]).quantize(
                FX_QUANT, rounding=ROUND_HALF_UP
            )
        raise ValidationError(f"Missing FX rate for {from_currency} -> {to_currency}")

    def register_debt_obligation(
        self, obligation_id: str, amount: Decimal, currency: str, maturity_date: str
    ) -> None:
        self.debt_obligations[obligation_id] = {
            "amount": dec_str(quantize_money(amount)),
            "currency": currency,
            "maturity_date": maturity_date,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fx_rates": {f"{a}:{b}": dec_str(v) for (a, b), v in self.fx_rates.items()},
            "debt_obligations": copy.deepcopy(self.debt_obligations),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InMemoryMonetaryHook":
        fx_rates: Dict[Tuple[str, str], Decimal] = {}
        for k, v in data.get("fx_rates", {}).items():
            a, b = k.split(":", 1)
            fx_rates[(a, b)] = quantize_fx(v)
        return cls(
            fx_rates=fx_rates,
            debt_obligations=copy.deepcopy(data.get("debt_obligations", {})),
        )
