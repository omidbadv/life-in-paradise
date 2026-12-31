"""Top-level orchestrator for finance_banking_credit with schema_version=1 delta JSON."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .accounts import AccountManager
from .banks import BankRegistry
from .loans_credit import LoanManager
from .npc_banking import BankingSimulation
from .savings import SavingsManager
from .types import (
    SCHEMA_VERSION,
    AriaNotification,
    ExternalLoanHooks,
    MonetaryPolicyAdapter,
    WorldClockAdapter,
    apply_delta,
    compute_delta,
)


class FinanceBankingSystem:
    """Unified facade connecting all 5 sections of the fictional banking system."""

    schema_version: int = SCHEMA_VERSION

    def __init__(
        self,
        policy: Optional[MonetaryPolicyAdapter] = None,
        clock: Optional[WorldClockAdapter] = None,
        hooks: Optional[ExternalLoanHooks] = None,
    ) -> None:
        self.policy = policy or MonetaryPolicyAdapter()
        self.clock = clock or WorldClockAdapter()
        self.hooks = hooks or ExternalLoanHooks()
        self.notifications: List[AriaNotification] = []

        self.registry = BankRegistry(policy=self.policy)
        self.accounts = AccountManager(
            registry=self.registry,
            policy=self.policy,
            clock=self.clock,
        )
        self.savings = SavingsManager(
            registry=self.registry,
            accounts=self.accounts,
            policy=self.policy,
            clock=self.clock,
            notifications=self.notifications,
        )
        self.loans = LoanManager(
            registry=self.registry,
            accounts=self.accounts,
            policy=self.policy,
            clock=self.clock,
            notifications=self.notifications,
            hooks=self.hooks,
        )
        # Wire active debt checker into AccountManager closure rules
        self.accounts.active_debt_checker = self.loans.active_debt_for_owner

        self.simulation = BankingSimulation(
            registry=self.registry,
            accounts=self.accounts,
            savings=self.savings,
            loans=self.loans,
            clock=self.clock,
        )

    def tick(self, ticks: int = 1) -> List[AriaNotification]:
        """Advance the world clock and run periodic interest, loans, and NPC ticks."""
        emitted: List[AriaNotification] = []
        for _ in range(max(0, int(ticks))):
            self.clock.advance(1)
            emitted.extend(self.savings.process_tick())
            emitted.extend(self.loans.process_tick())
            self.simulation.process_tick()
        return emitted

    def merge_banks(self, source_bank_id: str, target_bank_id: str) -> Dict[str, Any]:
        """Merge two banks and migrate accounts, deposits, and loans cleanly."""
        result = self.registry.merge_banks(source_bank_id, target_bank_id)
        migrated_accounts = self.accounts.migrate_bank_accounts(source_bank_id, target_bank_id)
        for dep in self.savings.deposits.values():
            if dep.bank_id == source_bank_id:
                dep.bank_id = target_bank_id
        for loan in self.loans.loans.values():
            if loan.bank_id == source_bank_id:
                loan.bank_id = target_bank_id
        result["migrated_accounts"] = migrated_accounts
        return result

    def drain_notifications(self, lang: str = "en") -> List[Dict[str, str]]:
        rendered = [n.render(lang=lang) for n in self.notifications]
        self.notifications.clear()
        return rendered

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "policy": self.policy.to_dict(),
            "clock": self.clock.to_dict(),
            "registry": self.registry.to_dict(),
            "accounts": self.accounts.to_dict(),
            "savings": self.savings.to_dict(),
            "loans": self.loans.to_dict(),
            "simulation": self.simulation.to_dict(),
            "notifications": [n.to_dict() for n in self.notifications],
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        hooks: Optional[ExternalLoanHooks] = None,
    ) -> "FinanceBankingSystem":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        policy = MonetaryPolicyAdapter.from_dict(data["policy"])
        clock = WorldClockAdapter.from_dict(data["clock"])
        system = cls(policy=policy, clock=clock, hooks=hooks)
        system.notifications = [
            AriaNotification.from_dict(n) for n in data.get("notifications", [])
        ]
        system.registry = BankRegistry.from_dict(data["registry"], policy=policy)
        system.accounts = AccountManager.from_dict(
            data["accounts"],
            registry=system.registry,
            policy=policy,
            clock=clock,
        )
        system.savings = SavingsManager.from_dict(
            data["savings"],
            registry=system.registry,
            accounts=system.accounts,
            policy=policy,
            clock=clock,
            notifications=system.notifications,
        )
        system.loans = LoanManager.from_dict(
            data["loans"],
            registry=system.registry,
            accounts=system.accounts,
            policy=policy,
            clock=clock,
            notifications=system.notifications,
            hooks=system.hooks,
        )
        system.accounts.active_debt_checker = system.loans.active_debt_for_owner
        system.simulation = BankingSimulation.from_dict(
            data["simulation"],
            registry=system.registry,
            accounts=system.accounts,
            savings=system.savings,
            loans=system.loans,
            clock=clock,
        )
        return system

    def export_delta(self, baseline_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Export minimal delta dict from a prior to_dict() snapshot."""
        return {
            "schema_version": self.schema_version,
            "delta": compute_delta(baseline_snapshot, self.to_dict()),
        }

    @classmethod
    def from_delta(
        cls,
        baseline_snapshot: Dict[str, Any],
        delta_payload: Dict[str, Any],
        hooks: Optional[ExternalLoanHooks] = None,
    ) -> "FinanceBankingSystem":
        """Reconstruct a FinanceBankingSystem by applying a delta payload to baseline."""
        version = int(delta_payload.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported delta schema_version: {version} (expected {SCHEMA_VERSION})"
            )
        merged = apply_delta(baseline_snapshot, delta_payload["delta"])
        return cls.from_dict(merged, hooks=hooks)
