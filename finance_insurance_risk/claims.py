"""Claims workflow, coverage verification, appeals, audit history, and idempotent settlement."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Set

from .hooks import BankingPaymentHook
from .models import (
    Claim,
    ClaimAuditEntry,
    ClaimStage,
    Insurer,
    Policy,
    RecordedEvent,
)
from .money import ZERO, money, require_non_negative


class DuplicateClaimError(ValueError):
    """Raised when attempting to file or pay a duplicate claim for the same event+asset+policy."""


class ClaimsService:
    """Manages claim filing, verification, review, approval/rejection, appeal, and payout."""

    def __init__(
        self,
        *,
        insurers: Dict[str, Insurer],
        policies: Dict[str, Policy],
        events: Optional[Dict[str, RecordedEvent]] = None,
        claims: Optional[Dict[str, Claim]] = None,
        banking_hook: Optional[BankingPaymentHook] = None,
    ) -> None:
        self.insurers = insurers
        self.policies = policies
        self.events: Dict[str, RecordedEvent] = events if events is not None else {}
        self.claims: Dict[str, Claim] = claims if claims is not None else {}
        self.banking_hook = banking_hook
        self._claim_seq = len(self.claims)
        self._paid_keys: Set[str] = {
            c.idempotency_key for c in self.claims.values() if c.stage == ClaimStage.PAID
        }
        self._filed_keys: Set[str] = {c.idempotency_key for c in self.claims.values()}

    def record_event(self, event: RecordedEvent) -> RecordedEvent:
        self.events[event.event_id] = event
        return event

    def _audit(self, claim: Claim, to_stage: ClaimStage, actor: str, reason: str, timestamp: str) -> None:
        entry = ClaimAuditEntry(
            timestamp=timestamp,
            from_stage=claim.stage.value if claim.audit_history else None,
            to_stage=to_stage.value,
            actor=actor,
            reason=reason,
        )
        claim.stage = to_stage
        claim.audit_history.append(entry)

    def file_claim(
        self,
        *,
        policy_id: str,
        event_id: str,
        requested_amount: Decimal,
        claimant_id: str,
        timestamp: str = "2026-01-15T10:00:00Z",
        claim_id: Optional[str] = None,
    ) -> Claim:
        if policy_id not in self.policies:
            raise KeyError(f"Unknown policy: {policy_id}")
        if event_id not in self.events:
            raise KeyError(f"Unknown recorded event: {event_id}")

        policy = self.policies[policy_id]
        event = self.events[event_id]

        if event.asset_id != policy.asset_id:
            raise ValueError(
                f"Event asset {event.asset_id!r} does not match policy asset {policy.asset_id!r}"
            )

        idem_key = f"{event_id}:{event.asset_id}:{policy_id}"
        if idem_key in self._filed_keys:
            raise DuplicateClaimError(f"Duplicate claim already filed for {idem_key}")

        req_amt = require_non_negative(requested_amount, field_name="requested_amount")
        self._claim_seq += 1
        cid = claim_id or f"clm_{self._claim_seq:06d}"

        claim = Claim(
            claim_id=cid,
            policy_id=policy_id,
            event_id=event_id,
            asset_id=event.asset_id,
            claimant_id=claimant_id,
            insurer_id=policy.insurer_id,
            requested_amount=req_amt,
            stage=ClaimStage.FILED,
            idempotency_key=idem_key,
        )
        claim.audit_history.append(
            ClaimAuditEntry(
                timestamp=timestamp,
                from_stage=None,
                to_stage=ClaimStage.FILED.value,
                actor=claimant_id,
                reason="Claim filed against recorded event",
            )
        )
        self.claims[cid] = claim
        self._filed_keys.add(idem_key)
        return claim

    def verify_and_review(
        self,
        claim_id: str,
        *,
        reviewer: str = "claims_adjuster",
        timestamp: str = "2026-01-16T09:00:00Z",
    ) -> Claim:
        claim = self.claims[claim_id]
        policy = self.policies[claim.policy_id]
        event = self.events[claim.event_id]

        self._audit(claim, ClaimStage.UNDER_REVIEW, reviewer, "Reviewing policy validity and exclusions", timestamp)

        # 1. Check event verification
        if not event.verified:
            claim.decision_reason = "Recorded event is not verified"
            self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
            return claim

        # 2. Check policy validity on incident date
        if not policy.is_valid_on(event.occurred_on):
            claim.decision_reason = f"Policy not valid on incident date {event.occurred_on}"
            self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
            return claim

        # 3. Check exclusions
        if event.exclusion_code:
            for excl in policy.exclusions:
                if excl.code == event.exclusion_code:
                    claim.decision_reason = f"Excluded by clause {excl.code}: {excl.description_en}"
                    self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
                    return claim

        # 4. Calculate payable amount after deductible & liability cap invariant
        eligible_loss = min(claim.requested_amount, event.estimated_loss)
        after_deductible = money(max(ZERO, eligible_loss - policy.deductible))
        if after_deductible <= ZERO:
            claim.decision_reason = "Eligible loss does not exceed policy deductible"
            self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
            return claim

        rem_cap = policy.remaining_cap()
        if not policy.allow_cap_override_rule:
            approved = min(after_deductible, rem_cap)
        else:
            approved = after_deductible

        if approved <= ZERO:
            claim.decision_reason = "Policy liability cap has been exhausted"
            self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
            return claim

        claim.approved_amount = money(approved)
        claim.decision_reason = "Covered event verified; approved subject to deductible and cap"
        self._audit(claim, ClaimStage.APPROVED, reviewer, claim.decision_reason, timestamp)
        return claim

    def appeal_claim(
        self,
        claim_id: str,
        *,
        appeal_reason: str,
        claimant_id: str,
        timestamp: str = "2026-01-18T12:00:00Z",
    ) -> Claim:
        claim = self.claims[claim_id]
        if claim.stage != ClaimStage.REJECTED:
            raise ValueError(f"Only rejected claims can be appealed (current stage: {claim.stage.value})")
        claim.appeal_reason = appeal_reason
        claim.appeal_count += 1
        self._audit(claim, ClaimStage.APPEALED, claimant_id, f"Appeal submitted: {appeal_reason}", timestamp)
        return claim

    def reconsider_appeal(
        self,
        claim_id: str,
        *,
        approve: bool,
        approved_amount: Decimal = ZERO,
        reason: str = "",
        reviewer: str = "appeals_board",
        timestamp: str = "2026-01-20T14:00:00Z",
    ) -> Claim:
        claim = self.claims[claim_id]
        if claim.stage != ClaimStage.APPEALED:
            raise ValueError(f"Claim {claim_id} is not in appealed stage")
        policy = self.policies[claim.policy_id]
        if approve:
            amt = require_non_negative(approved_amount, field_name="approved_amount")
            if not policy.allow_cap_override_rule:
                amt = min(amt, policy.remaining_cap())
            claim.approved_amount = money(amt)
            claim.decision_reason = reason or "Approved upon appeal reconsideration"
            self._audit(claim, ClaimStage.APPROVED, reviewer, claim.decision_reason, timestamp)
        else:
            claim.decision_reason = reason or "Appeal denied"
            self._audit(claim, ClaimStage.REJECTED, reviewer, claim.decision_reason, timestamp)
        return claim

    def settle_payout(
        self,
        claim_id: str,
        *,
        actor: str = "settlement_engine",
        timestamp: str = "2026-01-21T16:00:00Z",
    ) -> Claim:
        claim = self.claims[claim_id]
        if claim.stage == ClaimStage.PAID or claim.idempotency_key in self._paid_keys:
            raise DuplicateClaimError(f"Duplicate payout blocked for {claim.idempotency_key}")
        if claim.stage != ClaimStage.APPROVED:
            raise ValueError(f"Only approved claims can be paid (current stage: {claim.stage.value})")

        policy = self.policies[claim.policy_id]
        insurer = self.insurers[claim.insurer_id]

        payout = claim.approved_amount
        if not policy.allow_cap_override_rule:
            payout = min(payout, policy.remaining_cap())
        payout = money(payout)

        # Safeguard: payout cannot exceed insurer's available funds
        available = money(insurer.capital + insurer.reserves)
        if payout > available:
            raise ValueError(
                f"Insurer {insurer.insurer_id} lacks liquid funds ({available}) for payout ({payout})"
            )

        tx_id: Optional[str] = None
        if self.banking_hook and payout > ZERO:
            tx = self.banking_hook.transfer(
                from_account=insurer.bank_account_id,
                to_account=policy.owner_bank_account_id,
                amount=payout,
                purpose=f"claim_payout:{claim.claim_id}",
                idempotency_key=f"payout:{claim.idempotency_key}",
            )
            tx_id = tx.tx_id

        # Accounting update: reserves first, then capital
        from_res = min(insurer.reserves, payout)
        insurer.reserves = money(insurer.reserves - from_res)
        rem = money(payout - from_res)
        insurer.capital = money(max(ZERO, insurer.capital - rem))
        insurer.claims_paid_total = money(insurer.claims_paid_total + payout)

        policy.claims_count += 1
        policy.total_paid_claims = money(policy.total_paid_claims + payout)

        claim.payout_amount = payout
        claim.settlement_tx_id = tx_id
        self._paid_keys.add(claim.idempotency_key)
        self._audit(claim, ClaimStage.PAID, actor, f"Settled payout {payout}", timestamp)
        return claim
