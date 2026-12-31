"""Section 5: Oversight, RBAC, Hash-Chained Immutable Audit Log, Anomaly Detection & Transparency."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from .accounting import AccountingEngine
from .core import (
    AccessDeniedError,
    IntegrityError,
    ValidationError,
    dec_str,
    generate_id,
    quantize_money,
)
from .treasury import TreasuryEngine


class Role(str, Enum):
    FINANCE_CLERK = "finance_clerk"
    AUDITOR = "auditor"
    MANAGER = "manager"
    CITIZEN = "citizen"
    BUSINESS_OWNER = "business_owner"


ROLE_PERMISSIONS: Dict[Role, Set[str]] = {
    Role.FINANCE_CLERK: {"post_journal", "file_return", "record_receipt", "view_ledger"},
    Role.AUDITOR: {"view_ledger", "run_audit", "manage_case", "verify_log", "view_transparency"},
    Role.MANAGER: {
        "post_journal",
        "reverse_journal",
        "close_period",
        "file_return",
        "record_receipt",
        "record_disbursement",
        "view_ledger",
        "run_audit",
        "manage_case",
        "verify_log",
        "view_transparency",
    },
    Role.CITIZEN: {"view_own_tax", "view_transparency"},
    Role.BUSINESS_OWNER: {"view_own_tax", "file_return", "view_ledger", "view_transparency"},
}


def check_permission(role: Role, action: str) -> None:
    allowed = ROLE_PERMISSIONS.get(role, set())
    if action not in allowed:
        raise AccessDeniedError(f"Role '{role.value}' is not permitted to perform '{action}'")


GENESIS_HASH = "0" * 64


@dataclass
class AuditLogEntry:
    index: int
    timestamp: str
    actor_id: str
    actor_role: Role
    action: str
    target_type: str
    target_id: str
    payload_summary: str
    prev_hash: str
    entry_hash: str = ""

    def compute_hash(self) -> str:
        body = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "actor_id": self.actor_id,
                "actor_role": self.actor_role.value,
                "action": self.action,
                "target_type": self.target_type,
                "target_id": self.target_id,
                "payload_summary": self.payload_summary,
                "prev_hash": self.prev_hash,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role.value,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "payload_summary": self.payload_summary,
            "prev_hash": self.prev_hash,
            "entry_hash": self.entry_hash,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditLogEntry":
        return cls(
            index=int(data["index"]),
            timestamp=data["timestamp"],
            actor_id=data["actor_id"],
            actor_role=Role(data["actor_role"]),
            action=data["action"],
            target_type=data["target_type"],
            target_id=data["target_id"],
            payload_summary=data["payload_summary"],
            prev_hash=data["prev_hash"],
            entry_hash=data["entry_hash"],
        )


class ImmutableAuditLog:
    """Append-only SHA-256 hash-chained log for posted financial operations."""

    def __init__(self) -> None:
        self.entries: List[AuditLogEntry] = []

    def append(
        self,
        timestamp: str,
        actor_id: str,
        actor_role: Role,
        action: str,
        target_type: str,
        target_id: str,
        payload_summary: str,
    ) -> AuditLogEntry:
        prev_hash = self.entries[-1].entry_hash if self.entries else GENESIS_HASH
        entry = AuditLogEntry(
            index=len(self.entries),
            timestamp=timestamp,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            target_type=target_type,
            target_id=target_id,
            payload_summary=payload_summary,
            prev_hash=prev_hash,
        )
        entry.entry_hash = entry.compute_hash()
        self.entries.append(entry)
        return entry

    def verify_chain(self) -> Tuple[bool, Optional[int]]:
        expected_prev = GENESIS_HASH
        for i, entry in enumerate(self.entries):
            if entry.index != i or entry.prev_hash != expected_prev:
                return False, i
            if entry.entry_hash != entry.compute_hash():
                return False, i
            expected_prev = entry.entry_hash
        return True, None

    def assert_valid(self) -> None:
        ok, bad_idx = self.verify_chain()
        if not ok:
            raise IntegrityError(f"Audit log hash chain tampered at index {bad_idx}")

    def to_dict(self) -> Dict[str, Any]:
        return {"entries": [e.to_dict() for e in self.entries]}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImmutableAuditLog":
        log = cls()
        log.entries = [AuditLogEntry.from_dict(e) for e in data.get("entries", [])]
        return log


@dataclass
class Anomaly:
    anomaly_id: str
    anomaly_type: str  # unbalanced_entry | duplicate_transaction | account_discrepancy | cash_recon_mismatch
    severity: str  # low | medium | high
    target_id: str
    description_en: str
    description_fa: str
    resolved: bool = False
    resolution_note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "anomaly_id": self.anomaly_id,
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "target_id": self.target_id,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
            "resolved": self.resolved,
            "resolution_note": self.resolution_note,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Anomaly":
        return cls(
            anomaly_id=data["anomaly_id"],
            anomaly_type=data["anomaly_type"],
            severity=data["severity"],
            target_id=data["target_id"],
            description_en=data["description_en"],
            description_fa=data["description_fa"],
            resolved=bool(data.get("resolved", False)),
            resolution_note=data.get("resolution_note", ""),
        )


@dataclass
class AuditCase:
    """Fictional administrative/economic compliance case file."""

    case_id: str
    entity_id: str
    auditor_id: str
    opened_date: str
    status: str = "open"  # open | under_review | remediated | closed
    findings: List[str] = field(default_factory=list)
    remediation_trail: List[str] = field(default_factory=list)
    compliance_outcome: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "entity_id": self.entity_id,
            "auditor_id": self.auditor_id,
            "opened_date": self.opened_date,
            "status": self.status,
            "findings": list(self.findings),
            "remediation_trail": list(self.remediation_trail),
            "compliance_outcome": self.compliance_outcome,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditCase":
        return cls(
            case_id=data["case_id"],
            entity_id=data["entity_id"],
            auditor_id=data["auditor_id"],
            opened_date=data["opened_date"],
            status=data.get("status", "open"),
            findings=list(data.get("findings", [])),
            remediation_trail=list(data.get("remediation_trail", [])),
            compliance_outcome=data.get("compliance_outcome", ""),
        )


class AuditEngine:
    """Oversight body engine: anomalies, compliance cases, reconciliation report, and transparency."""

    def __init__(self, log: Optional[ImmutableAuditLog] = None) -> None:
        self.log = log or ImmutableAuditLog()
        self.cases: Dict[str, AuditCase] = {}
        self.anomalies: Dict[str, Anomaly] = {}

    def open_case(
        self, actor_role: Role, auditor_id: str, entity_id: str, opened_date: str, initial_finding: str = ""
    ) -> AuditCase:
        check_permission(actor_role, "manage_case")
        case = AuditCase(
            case_id=generate_id("case"),
            entity_id=entity_id,
            auditor_id=auditor_id,
            opened_date=opened_date,
            findings=[initial_finding] if initial_finding else [],
        )
        self.cases[case.case_id] = case
        self.log.append(
            opened_date, auditor_id, actor_role, "open_audit_case", "audit_case", case.case_id, entity_id
        )
        return case

    def resolve_anomaly(self, actor_role: Role, actor_id: str, anomaly_id: str, note: str, date: str) -> Anomaly:
        check_permission(actor_role, "manage_case")
        if anomaly_id not in self.anomalies:
            raise ValidationError(f"Unknown anomaly_id: {anomaly_id}")
        anomaly = self.anomalies[anomaly_id]
        anomaly.resolved = True
        anomaly.resolution_note = note
        self.log.append(
            date, actor_id, actor_role, "resolve_anomaly", "anomaly", anomaly_id, note
        )
        return anomaly

    def run_anomaly_scan(
        self,
        actor_role: Role,
        accounting: AccountingEngine,
        treasury: Optional[TreasuryEngine] = None,
        actual_cash_balance: Optional[Any] = None,
    ) -> List[Anomaly]:
        check_permission(actor_role, "run_audit")
        found: List[Anomaly] = []
        # 1. Check for unbalanced journal entries
        for entry in accounting.entries:
            if not entry.is_balanced():
                a = Anomaly(
                    anomaly_id=generate_id("anom"),
                    anomaly_type="unbalanced_entry",
                    severity="high",
                    target_id=entry.entry_id,
                    description_en=f"Unbalanced journal entry {entry.entry_id}",
                    description_fa=f"سند حسابداری نامتراز {entry.entry_id}",
                )
                self.anomalies[a.anomaly_id] = a
                found.append(a)
        # 2. Check for duplicate posted source document + amount signatures
        seen_sigs: Set[str] = set()
        for entry in accounting.entries:
            if entry.entry_type.value == "reversing" or not entry.source_doc_id:
                continue
            sig = f"{entry.source_doc_type}|{entry.source_doc_id}|{entry.total_base_debit}"
            if sig in seen_sigs:
                a = Anomaly(
                    anomaly_id=generate_id("anom"),
                    anomaly_type="duplicate_transaction",
                    severity="high",
                    target_id=entry.entry_id,
                    description_en=f"Duplicate transaction detected for {entry.source_doc_id}",
                    description_fa=f"تراکنش تکراری برای {entry.source_doc_id} شناسایی شد",
                )
                self.anomalies[a.anomaly_id] = a
                found.append(a)
            seen_sigs.add(sig)
        # 3. Check Balance Sheet invariant
        bs = accounting.balance_sheet()
        if not bs["is_balanced"]:
            a = Anomaly(
                anomaly_id=generate_id("anom"),
                anomaly_type="account_discrepancy",
                severity="high",
                target_id="balance_sheet",
                description_en="Balance sheet does not satisfy Assets = Liabilities + Equity",
                description_fa="ترازنامه با معادله دارایی = بدهی + حقوق مالکانه مطابقت ندارد",
            )
            self.anomalies[a.anomaly_id] = a
            found.append(a)
        # 4. Book vs. actual cash flow discrepancy
        if actual_cash_balance is not None and treasury is not None:
            recon = accounting.reconcile_bank_to_book("1100", actual_cash_balance)
            if not recon["is_reconciled"]:
                a = Anomaly(
                    anomaly_id=generate_id("anom"),
                    anomaly_type="cash_recon_mismatch",
                    severity="medium",
                    target_id="1100",
                    description_en=f"Treasury cash mismatch: diff={recon['difference']}",
                    description_fa=f"مغایرت نقد خزانه‌داری: اختلاف={recon['difference']}",
                )
                self.anomalies[a.anomaly_id] = a
                found.append(a)
        return found

    def cash_flow_discrepancy_report(
        self, accounting: AccountingEngine, actual_cash_balance: Any, account_code: str = "1100"
    ) -> Dict[str, Any]:
        return accounting.reconcile_bank_to_book(account_code, actual_cash_balance)

    def public_transparency_report(
        self, accounting: AccountingEngine, treasury: TreasuryEngine, period: Optional[str] = None
    ) -> Dict[str, Any]:
        variance = treasury.budget_variance_report(period=period)
        bs = accounting.balance_sheet()
        chain_ok, bad_idx = self.log.verify_chain()
        return {
            "period": period or "ALL",
            "total_public_revenue": variance["total_actual_revenue"],
            "total_public_expenditure": variance["total_actual_expense"],
            "total_assets": bs["total_assets"],
            "total_liabilities": bs["total_liabilities"],
            "audit_log_verified": chain_ok,
            "audit_log_entries": len(self.log.entries),
            "tamper_index": bad_idx,
            "open_anomalies": sum(1 for a in self.anomalies.values() if not a.resolved),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log": self.log.to_dict(),
            "cases": {k: v.to_dict() for k, v in self.cases.items()},
            "anomalies": {k: v.to_dict() for k, v in self.anomalies.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEngine":
        engine = cls(log=ImmutableAuditLog.from_dict(data.get("log", {})))
        for k, v in data.get("cases", {}).items():
            engine.cases[k] = AuditCase.from_dict(v)
        for k, v in data.get("anomalies", {}).items():
            engine.anomalies[k] = Anomaly.from_dict(v)
        return engine
