"""Section 5: Security & Reliability.

All authentication tokens, fraud flags, and anomaly rules are strictly fictional
in-world game mechanics (NOT real financial security advice).
"""

from __future__ import annotations

import copy
import threading
import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    AuthError,
    AuditEvent,
    FraudFlag,
    SecurityViolationError,
    ValidationError,
    decimal_str,
    generate_id,
    quantize_money,
    utc_now_iso,
)


@dataclass
class AuthToken:
    """Fictional in-world authentication token for characters or terminals."""

    token_id: str
    subject_id: str
    scope: str = "payments"
    active: bool = True
    issued_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "token_id": self.token_id,
            "subject_id": self.subject_id,
            "scope": self.scope,
            "active": self.active,
            "issued_at": self.issued_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuthToken":
        return cls(
            token_id=data["token_id"],
            subject_id=data["subject_id"],
            scope=data.get("scope", "payments"),
            active=bool(data.get("active", True)),
            issued_at=data.get("issued_at", utc_now_iso()),
        )


class AuthVerifier:
    """Verifies fictional game-world auth tokens."""

    def __init__(self) -> None:
        self._tokens: Dict[str, AuthToken] = {}

    def issue_token(self, subject_id: str, scope: str = "payments") -> AuthToken:
        token = AuthToken(token_id=f"tok_sim_{generate_id('KEY')}", subject_id=subject_id, scope=scope)
        self._tokens[token.token_id] = token
        return token

    def revoke_token(self, token_id: str) -> None:
        if token_id in self._tokens:
            self._tokens[token_id].active = False

    def verify(self, token_id: Optional[str], expected_subject: str) -> AuthToken:
        if not token_id:
            raise AuthError("Missing fictional auth token.")
        token = self._tokens.get(token_id)
        if token is None or not token.active:
            raise AuthError("Invalid or revoked fictional auth token.")
        if token.subject_id != expected_subject:
            raise AuthError("Auth token subject mismatch.")
        return token

    def to_dict(self) -> Dict[str, Any]:
        return {"tokens": {k: v.to_dict() for k, v in self._tokens.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuthVerifier":
        verifier = cls()
        for k, v in data.get("tokens", {}).items():
            verifier._tokens[k] = AuthToken.from_dict(v)
        return verifier


@dataclass
class AnomalyEvent:
    """Fictional suspicious/anomaly flag record."""

    anomaly_id: str
    subject_id: str
    tracking_id: str
    flag: FraudFlag
    amount: Decimal
    currency: str
    reason: str
    timestamp: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "anomaly_id": self.anomaly_id,
            "subject_id": self.subject_id,
            "tracking_id": self.tracking_id,
            "flag": self.flag.value,
            "amount": decimal_str(self.amount),
            "currency": self.currency,
            "reason": self.reason,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnomalyEvent":
        return cls(
            anomaly_id=data["anomaly_id"],
            subject_id=data["subject_id"],
            tracking_id=data["tracking_id"],
            flag=FraudFlag(data["flag"]),
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            reason=data["reason"],
            timestamp=data.get("timestamp", utc_now_iso()),
        )


class RiskEngine:
    """Evaluates fictional anomaly flags such as high amount or velocity spikes."""

    def __init__(
        self,
        high_amount_threshold: Decimal = Decimal("5000.00"),
        velocity_window_seconds: int = 60,
        velocity_max_count: int = 5,
    ) -> None:
        self.high_amount_threshold = quantize_money(high_amount_threshold)
        self.velocity_window_seconds = int(velocity_window_seconds)
        self.velocity_max_count = int(velocity_max_count)
        self._recent_timestamps: Dict[str, List[float]] = {}
        self.anomalies: List[AnomalyEvent] = []
        self._lock = threading.RLock()

    def evaluate(
        self,
        *,
        subject_id: str,
        tracking_id: str,
        amount: Decimal,
        currency: str,
        is_duplicate_retry: bool = False,
    ) -> List[FraudFlag]:
        amt = quantize_money(amount)
        flags: List[FraudFlag] = []
        now = time.monotonic()
        with self._lock:
            if is_duplicate_retry:
                flags.append(FraudFlag.RAPID_RETRY)
                self.anomalies.append(
                    AnomalyEvent(
                        anomaly_id=generate_id("ANM"),
                        subject_id=subject_id,
                        tracking_id=tracking_id,
                        flag=FraudFlag.RAPID_RETRY,
                        amount=amt,
                        currency=currency,
                        reason="Duplicate/rapid retry detected (blocked by idempotency guard).",
                    )
                )
            if amt >= self.high_amount_threshold:
                flags.append(FraudFlag.HIGH_AMOUNT)
                self.anomalies.append(
                    AnomalyEvent(
                        anomaly_id=generate_id("ANM"),
                        subject_id=subject_id,
                        tracking_id=tracking_id,
                        flag=FraudFlag.HIGH_AMOUNT,
                        amount=amt,
                        currency=currency,
                        reason=f"Amount {decimal_str(amt)} >= fictional threshold {decimal_str(self.high_amount_threshold)}.",
                    )
                )
            history = self._recent_timestamps.setdefault(subject_id, [])
            cutoff = now - self.velocity_window_seconds
            history[:] = [ts for ts in history if ts >= cutoff]
            history.append(now)
            if len(history) > self.velocity_max_count:
                flags.append(FraudFlag.VELOCITY_SPIKE)
                self.anomalies.append(
                    AnomalyEvent(
                        anomaly_id=generate_id("ANM"),
                        subject_id=subject_id,
                        tracking_id=tracking_id,
                        flag=FraudFlag.VELOCITY_SPIKE,
                        amount=amt,
                        currency=currency,
                        reason=f"Exceeded {self.velocity_max_count} requests within {self.velocity_window_seconds}s.",
                    )
                )
        return flags

    def to_dict(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "high_amount_threshold": decimal_str(self.high_amount_threshold),
                "velocity_window_seconds": self.velocity_window_seconds,
                "velocity_max_count": self.velocity_max_count,
                "anomalies": [a.to_dict() for a in self.anomalies],
            }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RiskEngine":
        engine = cls(
            high_amount_threshold=quantize_money(data.get("high_amount_threshold", "5000.00")),
            velocity_window_seconds=int(data.get("velocity_window_seconds", 60)),
            velocity_max_count=int(data.get("velocity_max_count", 5)),
        )
        engine.anomalies = [AnomalyEvent.from_dict(a) for a in data.get("anomalies", [])]
        return engine


@dataclass
class DisputeCase:
    """Tracks a customer/merchant payment dispute and its resolution."""

    dispute_id: str
    tracking_id: str
    opened_by: str
    reason: str
    status: str = "open"  # open, resolved_refunded, rejected
    resolution_note: str = ""
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dispute_id": self.dispute_id,
            "tracking_id": self.tracking_id,
            "opened_by": self.opened_by,
            "reason": self.reason,
            "status": self.status,
            "resolution_note": self.resolution_note,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DisputeCase":
        return cls(
            dispute_id=data["dispute_id"],
            tracking_id=data["tracking_id"],
            opened_by=data["opened_by"],
            reason=data["reason"],
            status=data.get("status", "open"),
            resolution_note=data.get("resolution_note", ""),
            created_at=data.get("created_at", utc_now_iso()),
        )


@dataclass
class ReconciliationReport:
    """Result of recovering and reconciling queued transactions after an outage."""

    report_id: str
    recovered_count: int
    failed_count: int
    skipped_already_applied: int
    details: List[str]
    timestamp: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "recovered_count": self.recovered_count,
            "failed_count": self.failed_count,
            "skipped_already_applied": self.skipped_already_applied,
            "details": list(self.details),
            "timestamp": self.timestamp,
        }


class NetworkFaultController:
    """Controls simulated payment-network outage and recovery state."""

    def __init__(self) -> None:
        self.outage_active: bool = False
        self.outage_reason: str = ""
        self.pending_queue: List[Dict[str, Any]] = []
        self.reports: List[ReconciliationReport] = []
        self._lock = threading.RLock()

    def start_outage(self, reason: str = "Simulated core switch outage") -> None:
        with self._lock:
            self.outage_active = True
            self.outage_reason = reason

    def end_outage(self) -> None:
        with self._lock:
            self.outage_active = False
            self.outage_reason = ""

    def queue_pending(self, tx_payload: Dict[str, Any]) -> None:
        with self._lock:
            self.pending_queue.append(copy.deepcopy(tx_payload))

    def drain_pending(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = self.pending_queue
            self.pending_queue = []
            return items

    def to_dict(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "outage_active": self.outage_active,
                "outage_reason": self.outage_reason,
                "pending_queue": copy.deepcopy(self.pending_queue),
                "reports": [r.to_dict() for r in self.reports],
            }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NetworkFaultController":
        ctrl = cls()
        ctrl.outage_active = bool(data.get("outage_active", False))
        ctrl.outage_reason = data.get("outage_reason", "")
        ctrl.pending_queue = copy.deepcopy(data.get("pending_queue", []))
        for r in data.get("reports", []):
            ctrl.reports.append(
                ReconciliationReport(
                    report_id=r["report_id"],
                    recovered_count=int(r["recovered_count"]),
                    failed_count=int(r["failed_count"]),
                    skipped_already_applied=int(r["skipped_already_applied"]),
                    details=list(r.get("details", [])),
                    timestamp=r.get("timestamp", utc_now_iso()),
                )
            )
        return ctrl


class ConcurrencyGuard:
    """Thread-safe global and per-key locking manager preventing double-spend races."""

    def __init__(self) -> None:
        self._meta_lock = threading.RLock()
        self._global_lock = threading.RLock()
        self._key_locks: Dict[str, threading.RLock] = {}

    def get_lock(self, key: str) -> threading.RLock:
        with self._meta_lock:
            lock = self._key_locks.get(key)
            if lock is None:
                lock = threading.RLock()
                self._key_locks[key] = lock
            return lock

    @property
    def global_lock(self) -> threading.RLock:
        return self._global_lock


class BalanceIntegrityGuard:
    """Blocks unauthorized direct edits to monetary balances and verifies conservation."""

    @staticmethod
    def forbid_direct_edit(entity_name: str, entity_id: str) -> None:
        raise SecurityViolationError(
            f"Balance-integrity guard blocked unauthorized direct edit on {entity_name} '{entity_id}'."
        )

    @staticmethod
    def verify_non_negative(balance: Decimal, entity_id: str) -> None:
        if balance < Decimal("0.00"):
            raise SecurityViolationError(
                f"Balance-integrity violation: {entity_id} has negative balance {decimal_str(balance)}."
            )

    @staticmethod
    def verify_conservation(before_total: Decimal, after_total: Decimal, tolerance: Decimal = Decimal("0.00")) -> bool:
        diff = abs(quantize_money(after_total) - quantize_money(before_total))
        if diff > tolerance:
            raise SecurityViolationError(
                f"Money-conservation violation: before={decimal_str(before_total)}, "
                f"after={decimal_str(after_total)}, diff={decimal_str(diff)}."
            )
        return True
