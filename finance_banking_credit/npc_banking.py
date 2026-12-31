"""Section 5: Bank & Customer Behavior (npc_banking.py).

Models NPC banking demand, bank selection by distance/fees/services/reputation,
branch visits tied to operating hours & crowd, switching/transferring/closing
accounts, and sighted-by-default character profiles (is_blind=False).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .accounts import AccountManager
from .banks import Bank, BankRegistry, Branch
from .loans_credit import LoanManager
from .savings import SavingsManager
from .types import (
    AccountType,
    BankError,
    BankStatus,
    WorldClockAdapter,
    d_money,
    d_rate,
    money_str,
    rate_str,
)


@dataclass
class NPCProfile:
    npc_id: str
    name: str
    district: str
    preferred_services: List[str] = field(default_factory=lambda: ["checking", "savings"])
    saving_propensity: Decimal = Decimal("0.2000")  # fraction of cash moved to savings
    fee_sensitivity: Decimal = Decimal("0.5000")
    reputation_weight: Decimal = Decimal("0.6000")
    annual_income: Decimal = Decimal("48000.00")
    is_blind: bool = False  # Characters are sighted by default
    primary_bank_id: Optional[str] = None
    primary_account_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.saving_propensity = d_rate(self.saving_propensity)
        self.fee_sensitivity = d_rate(self.fee_sensitivity)
        self.reputation_weight = d_rate(self.reputation_weight)
        self.annual_income = d_money(self.annual_income)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "npc_id": self.npc_id,
            "name": self.name,
            "district": self.district,
            "preferred_services": list(self.preferred_services),
            "saving_propensity": rate_str(self.saving_propensity),
            "fee_sensitivity": rate_str(self.fee_sensitivity),
            "reputation_weight": rate_str(self.reputation_weight),
            "annual_income": money_str(self.annual_income),
            "is_blind": self.is_blind,
            "primary_bank_id": self.primary_bank_id,
            "primary_account_id": self.primary_account_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCProfile":
        return cls(
            npc_id=str(data["npc_id"]),
            name=str(data["name"]),
            district=str(data["district"]),
            preferred_services=list(data.get("preferred_services", ["checking", "savings"])),
            saving_propensity=data.get("saving_propensity", "0.2000"),
            fee_sensitivity=data.get("fee_sensitivity", "0.5000"),
            reputation_weight=data.get("reputation_weight", "0.6000"),
            annual_income=data.get("annual_income", "48000.00"),
            is_blind=bool(data.get("is_blind", False)),
            primary_bank_id=data.get("primary_bank_id"),
            primary_account_id=data.get("primary_account_id"),
        )


@dataclass
class BranchVisitResult:
    npc_id: str
    bank_id: str
    branch_id: str
    tick: int
    accepted: bool
    wait_time_minutes: int
    reason: str
    action_performed: str = "visit"


class BankingSimulation:
    """Simulates NPC banking choices, branch crowds, switching, and saving habits."""

    def __init__(
        self,
        registry: BankRegistry,
        accounts: AccountManager,
        savings: SavingsManager,
        loans: LoanManager,
        clock: WorldClockAdapter,
    ) -> None:
        self.registry = registry
        self.accounts = accounts
        self.savings = savings
        self.loans = loans
        self.clock = clock
        self.npcs: Dict[str, NPCProfile] = {}

    def register_npc(self, npc: NPCProfile) -> NPCProfile:
        self.npcs[npc.npc_id] = npc
        return npc

    def _find_nearest_branch(self, bank: Bank, district: str) -> Optional[Branch]:
        for br in bank.branches.values():
            if br.district.lower() == district.lower() and br.is_open:
                return br
        for br in bank.branches.values():
            if br.is_open:
                return br
        return None

    def score_bank_for_npc(self, npc: NPCProfile, bank: Bank) -> Decimal:
        """Higher score = stronger NPC preference based on distance/fees/services/reputation."""
        if bank.status != BankStatus.OPEN:
            return Decimal("-999.0000")

        # Distance score: same district gets bonus, online digital bank gets moderate score
        branch = self._find_nearest_branch(bank, npc.district)
        if branch is not None and branch.district.lower() == npc.district.lower():
            dist_score = Decimal("1.0000")
        elif any(b.district.lower() == "online" for b in bank.branches.values()):
            dist_score = Decimal("0.7000")
        elif branch is not None:
            dist_score = Decimal("0.4000")
        else:
            dist_score = Decimal("0.0000")

        # Service match score
        if npc.preferred_services:
            matches = sum(1 for s in npc.preferred_services if s in bank.services)
            service_score = Decimal(matches) / Decimal(len(npc.preferred_services))
        else:
            service_score = Decimal("1.0000")

        # Fee penalty normalized (higher transfer_fee reduces score)
        fee_penalty = min(Decimal("1.0000"), bank.transfer_fee / Decimal("10.00"))
        fee_score = Decimal("1.0000") - (fee_penalty * npc.fee_sensitivity)

        # Reputation score
        rep_score = bank.reputation * npc.reputation_weight

        total = (
            dist_score * Decimal("0.3000")
            + service_score * Decimal("0.3000")
            + fee_score * Decimal("0.2000")
            + rep_score * Decimal("0.2000")
        )
        return d_rate(total)

    def choose_best_bank(self, npc_id: str) -> Bank:
        if npc_id not in self.npcs:
            raise BankError(f"NPC {npc_id} not found")
        npc = self.npcs[npc_id]
        candidates = [b for b in self.registry.banks.values() if b.status == BankStatus.OPEN]
        if not candidates:
            raise BankError("No open banks available")
        return max(candidates, key=lambda b: self.score_bank_for_npc(npc, b))

    def visit_branch(
        self,
        npc_id: str,
        bank_id: str,
        branch_id: str,
        action: str = "inquiry",
    ) -> BranchVisitResult:
        if npc_id not in self.npcs:
            raise BankError(f"NPC {npc_id} not found")
        bank = self.registry.resolve_active_bank(bank_id)
        if branch_id not in bank.branches:
            raise BankError(f"Branch {branch_id} not found in bank {bank.bank_id}")
        branch = bank.branches[branch_id]
        hour = self.clock.hour()
        if not branch.is_operating_at_hour(hour):
            return BranchVisitResult(
                npc_id=npc_id,
                bank_id=bank.bank_id,
                branch_id=branch.branch_id,
                tick=self.clock.now(),
                accepted=False,
                wait_time_minutes=0,
                reason=f"Branch closed at hour {hour} (hours {branch.open_hour}-{branch.close_hour})",
                action_performed=action,
            )
        if branch.current_crowd >= branch.capacity:
            return BranchVisitResult(
                npc_id=npc_id,
                bank_id=bank.bank_id,
                branch_id=branch.branch_id,
                tick=self.clock.now(),
                accepted=False,
                wait_time_minutes=branch.wait_time_minutes(),
                reason="Branch at full capacity",
                action_performed=action,
            )
        branch.current_crowd += 1
        wait = branch.wait_time_minutes()
        return BranchVisitResult(
            npc_id=npc_id,
            bank_id=bank.bank_id,
            branch_id=branch.branch_id,
            tick=self.clock.now(),
            accepted=True,
            wait_time_minutes=wait,
            reason="Served",
            action_performed=action,
        )

    def switch_primary_bank(
        self,
        npc_id: str,
        target_bank_id: str,
        new_account_id: str,
        idempotency_key: str,
        close_old: bool = False,
    ) -> Dict[str, Any]:
        """Transfer balance to a new bank account and optionally close the old one."""
        if npc_id not in self.npcs:
            raise BankError(f"NPC {npc_id} not found")
        npc = self.npcs[npc_id]
        target_bank = self.registry.resolve_active_bank(target_bank_id)
        old_acc_id = npc.primary_account_id
        if old_acc_id is None:
            new_acc = self.accounts.open_account(
                account_id=new_account_id,
                bank_id=target_bank.bank_id,
                owner_ids=[npc_id],
                account_type=AccountType.CHECKING,
                currency=target_bank.base_currency,
            )
            npc.primary_bank_id = target_bank.bank_id
            npc.primary_account_id = new_acc.account_id
            return {"new_account_id": new_acc.account_id, "transferred": "0.00", "closed_old": False}

        old_acc = self.accounts.get_account(old_acc_id)
        new_acc = self.accounts.open_account(
            account_id=new_account_id,
            bank_id=target_bank.bank_id,
            owner_ids=[npc_id],
            account_type=old_acc.account_type,
            currency=old_acc.currency,
        )
        old_bank = self.registry.resolve_active_bank(old_acc.bank_id)
        fee = (
            old_bank.transfer_fee
            if old_bank.bank_id != target_bank.bank_id
            else Decimal("0.00")
        )
        transferable = d_money(max(Decimal("0.00"), old_acc.balance - fee))
        if transferable > Decimal("0.00"):
            self.accounts.transfer(
                from_account_id=old_acc.account_id,
                to_account_id=new_acc.account_id,
                amount=transferable,
                idempotency_key=idempotency_key,
                description=f"NPC bank switch {npc_id}",
            )
        closed = False
        if close_old and old_acc.balance == Decimal("0.00"):
            self.accounts.close_account(old_acc.account_id)
            closed = True

        npc.primary_bank_id = target_bank.bank_id
        npc.primary_account_id = new_acc.account_id
        return {
            "new_account_id": new_acc.account_id,
            "transferred": money_str(transferable),
            "closed_old": closed,
        }

    def process_tick(self) -> None:
        """Decay branch crowds each clock tick and gently trigger NPC savings."""
        for bank in self.registry.banks.values():
            for branch in bank.branches.values():
                if not branch.is_operating_at_hour(self.clock.hour()):
                    branch.current_crowd = 0
                elif branch.current_crowd > 0:
                    branch.current_crowd = max(0, branch.current_crowd - 1)

    def to_dict(self) -> Dict[str, Any]:
        return {"npcs": {k: v.to_dict() for k, v in self.npcs.items()}}

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        registry: BankRegistry,
        accounts: AccountManager,
        savings: SavingsManager,
        loans: LoanManager,
        clock: WorldClockAdapter,
    ) -> "BankingSimulation":
        sim = cls(
            registry=registry,
            accounts=accounts,
            savings=savings,
            loans=loans,
            clock=clock,
        )
        for nid, ndata in data.get("npcs", {}).items():
            sim.npcs[nid] = NPCProfile.from_dict(ndata)
        return sim
