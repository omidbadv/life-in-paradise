"""Core models, Decimal utilities, enums, and delta JSON helpers for finance_payments_fintech."""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import uuid
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION: int = 1
MONEY_QUANT = Decimal("0.01")
FX_QUANT = Decimal("0.000001")


class PaymentError(Exception):
    """Base domain error for finance_payments_fintech."""


class ValidationError(PaymentError):
    """Raised when input data fails validation."""


class InsufficientFundsError(PaymentError):
    """Raised when an account, wallet, or ATM vault has insufficient funds."""


class IdempotencyConflictError(PaymentError):
    """Raised when an idempotency key is reused with incompatible payload."""


class LimitExceededError(PaymentError):
    """Raised when a fictional amount or rate limit is exceeded."""


class AuthError(PaymentError):
    """Raised when fictional in-world auth verification fails."""


class SecurityViolationError(PaymentError):
    """Raised when balance-integrity guard blocks unauthorized direct edits."""


class NetworkOutageError(PaymentError):
    """Raised when simulated network or terminal is in outage/fault state."""


class TerminalUnavailableError(PaymentError):
    """Raised when a POS terminal, ATM, or endpoint is unavailable."""


class TransactionStatus(str, Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVERSED = "reversed"


class PaymentChannel(str, Enum):
    IN_PERSON = "in_person"
    ONLINE = "online"
    RECURRING = "recurring"
    P2P = "p2p"
    ATM = "atm"
    PAYROLL = "payroll"
    MUNICIPAL = "municipal"


class InstrumentType(str, Enum):
    CARD = "card"
    MOBILE = "mobile"
    DIGITAL_DEVICE = "digital_device"
    WALLET = "wallet"
    BANK_ACCOUNT = "bank_account"
    CASH = "cash"


class TerminalStatus(str, Enum):
    ONLINE = "online"
    FAULT = "fault"
    OUTAGE = "outage"
    OUT_OF_SERVICE = "out_of_service"


class WalletType(str, Enum):
    PERSONAL = "personal"
    BUSINESS = "business"


class BillCategory(str, Enum):
    WATER = "water"
    POWER = "power"
    ENERGY = "energy"
    INTERNET = "internet"
    MUNICIPAL = "municipal"
    RENT = "rent"
    LOAN_INSTALLMENT = "loan_installment"
    SUBSCRIPTION = "subscription"
    TICKETING = "ticketing"
    TOURISM = "tourism"


class FraudFlag(str, Enum):
    NONE = "none"
    HIGH_AMOUNT = "high_amount"
    VELOCITY_SPIKE = "velocity_spike"
    RAPID_RETRY = "rapid_retry"
    AUTH_ANOMALY = "auth_anomaly"
    MANUAL_REVIEW = "manual_review"


class AlertPriority(str, Enum):
    POLITE = "polite"
    ASSERTIVE = "assertive"


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def today_iso() -> str:
    """Return current UTC date as YYYY-MM-DD."""
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def generate_id(prefix: str) -> str:
    """Generate a unique fictional tracking identifier."""
    clean = prefix.upper().strip()
    return f"{clean}-{uuid.uuid4().hex[:12].upper()}"


def to_decimal(value: Any, *, allow_zero: bool = True, allow_negative: bool = False) -> Decimal:
    """Strictly convert value to Decimal (rejecting floats where imprecise)."""
    if isinstance(value, bool):
        raise ValidationError("Boolean is not a valid monetary amount.")
    if isinstance(value, float):
        raise ValidationError("Float is forbidden for monetary amounts; pass Decimal, int, or str.")
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, (int, str)):
        try:
            dec = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError(f"Invalid Decimal value: {value!r}") from exc
    else:
        raise ValidationError(f"Unsupported monetary type: {type(value).__name__}")
    if dec.is_nan() or dec.is_infinite():
        raise ValidationError(f"Non-finite Decimal value: {dec!r}")
    if not allow_negative and dec < Decimal("0"):
        raise ValidationError(f"Negative amount is not allowed: {dec}")
    if not allow_zero and dec == Decimal("0"):
        raise ValidationError("Zero amount is not allowed.")
    return dec


def quantize_money(value: Any, *, allow_zero: bool = True, allow_negative: bool = False) -> Decimal:
    """Convert and round a monetary value to 2 decimal places using ROUND_HALF_UP."""
    dec = to_decimal(value, allow_zero=allow_zero, allow_negative=allow_negative)
    return dec.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def quantize_fx(value: Any) -> Decimal:
    """Convert and round an FX rate to 6 decimal places."""
    dec = to_decimal(value, allow_zero=False, allow_negative=False)
    return dec.quantize(FX_QUANT, rounding=ROUND_HALF_UP)


def decimal_str(value: Decimal) -> str:
    """Serialize Decimal deterministically as fixed string."""
    return str(value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP))


def payload_fingerprint(payload: Dict[str, Any]) -> str:
    """Create a deterministic SHA-256 fingerprint for idempotency conflict checks."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_delta(base_state: Dict[str, Any], new_state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a recursive delta patch between two JSON-serializable state dicts."""
    patch: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "type": "delta",
        "ops": {},
        "deleted": [],
    }
    _diff_dict(base_state, new_state, "", patch["ops"], patch["deleted"])
    return patch


def _diff_dict(
    old: Dict[str, Any],
    new: Dict[str, Any],
    prefix: str,
    ops: Dict[str, Any],
    deleted: List[str],
) -> None:
    for key, old_val in old.items():
        path = f"{prefix}.{key}" if prefix else key
        if key not in new:
            deleted.append(path)
        else:
            new_val = new[key]
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                _diff_dict(old_val, new_val, path, ops, deleted)
            elif old_val != new_val:
                ops[path] = copy.deepcopy(new_val)
    for key, new_val in new.items():
        if key not in old:
            path = f"{prefix}.{key}" if prefix else key
            ops[path] = copy.deepcopy(new_val)


def apply_delta(base_state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta patch produced by compute_delta onto base_state and return new state."""
    if int(delta.get("schema_version", 0)) != SCHEMA_VERSION:
        raise ValidationError(
            f"Unsupported delta schema_version: {delta.get('schema_version')}; expected {SCHEMA_VERSION}"
        )
    result = copy.deepcopy(base_state)
    for path in delta.get("deleted", []):
        parts = path.split(".")
        cursor = result
        for part in parts[:-1]:
            if isinstance(cursor, dict) and part in cursor:
                cursor = cursor[part]
            else:
                cursor = None
                break
        if isinstance(cursor, dict):
            cursor.pop(parts[-1], None)
    for path, value in delta.get("ops", {}).items():
        parts = path.split(".")
        cursor = result
        for part in parts[:-1]:
            if part not in cursor or not isinstance(cursor[part], dict):
                cursor[part] = {}
            cursor = cursor[part]
        cursor[parts[-1]] = copy.deepcopy(value)
    result["schema_version"] = SCHEMA_VERSION
    return result


@dataclass
class CharacterRef:
    """Reference to an in-world character. Characters are sighted by default."""

    character_id: str
    display_name: str
    is_blind: bool = False
    preferred_language: str = "en"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "display_name": self.display_name,
            "is_blind": bool(self.is_blind),
            "preferred_language": self.preferred_language,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterRef":
        return cls(
            character_id=data["character_id"],
            display_name=data["display_name"],
            is_blind=bool(data.get("is_blind", False)),
            preferred_language=data.get("preferred_language", "en"),
        )


@dataclass
class AuditEvent:
    """Immutable audit log entry for balances, refunds, security, and outages."""

    event_id: str
    timestamp: str
    category: str
    actor_id: str
    target_id: str
    amount: Decimal
    currency: str
    description: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "category": self.category,
            "actor_id": self.actor_id,
            "target_id": self.target_id,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "description": self.description,
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEvent":
        return cls(
            event_id=data["event_id"],
            timestamp=data["timestamp"],
            category=data["category"],
            actor_id=data["actor_id"],
            target_id=data["target_id"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            description=data["description"],
            metadata=copy.deepcopy(data.get("metadata", {})),
        )


@dataclass
class IdempotencyRecord:
    """Tracks an idempotency key to guarantee at-most-once financial application."""

    idempotency_key: str
    fingerprint: str
    tracking_id: str
    status: str
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "idempotency_key": self.idempotency_key,
            "fingerprint": self.fingerprint,
            "tracking_id": self.tracking_id,
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IdempotencyRecord":
        return cls(
            idempotency_key=data["idempotency_key"],
            fingerprint=data["fingerprint"],
            tracking_id=data["tracking_id"],
            status=data["status"],
            created_at=data["created_at"],
        )


@dataclass
class AriaAlert:
    """Screen-reader-ready alert payload with direction and aria-live priority."""

    alert_id: str
    language: str
    direction: str
    aria_live: str
    message: str
    category: str
    timestamp: str = field(default_factory=utc_now_iso)

    def format_accessible(self) -> str:
        return f'[ARIA-LIVE {self.aria_live} dir="{self.direction}" lang="{self.language}"] {self.message}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "language": self.language,
            "direction": self.direction,
            "aria_live": self.aria_live,
            "message": self.message,
            "category": self.category,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AriaAlert":
        return cls(
            alert_id=data["alert_id"],
            language=data["language"],
            direction=data["direction"],
            aria_live=data["aria_live"],
            message=data["message"],
            category=data["category"],
            timestamp=data.get("timestamp", utc_now_iso()),
        )
