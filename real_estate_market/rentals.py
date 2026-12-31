"""Section D: Rental Market (listing, lease, deposit, rent, late fee, maintenance, dispute, renewal, termination)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Mapping

from .adapters import BankingLedgerAdapter
from .models import ZERO, decimal_to_str, quantize_money, quantize_rate, utc_now_iso
from .registry import PropertyRecord, PropertyRegistry


@dataclass
class MaintenanceRequest:
    request_id: str
    lease_id: str
    property_id: str
    tenant_id: str
    issue: str
    estimated_cost: Decimal
    status: str = "open"  # open, resolved
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.estimated_cost = quantize_money(self.estimated_cost)

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "lease_id": self.lease_id,
            "property_id": self.property_id,
            "tenant_id": self.tenant_id,
            "issue": self.issue,
            "estimated_cost": decimal_to_str(self.estimated_cost),
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MaintenanceRequest":
        return cls(
            request_id=str(data["request_id"]),
            lease_id=str(data["lease_id"]),
            property_id=str(data["property_id"]),
            tenant_id=str(data["tenant_id"]),
            issue=str(data["issue"]),
            estimated_cost=quantize_money(data["estimated_cost"]),
            status=str(data.get("status", "open")),
            created_at=str(data.get("created_at", utc_now_iso())),
        )


@dataclass
class ContractualDispute:
    dispute_id: str
    lease_id: str
    raised_by: str
    reason: str
    claimed_amount: Decimal
    status: str = "open"  # open, resolved
    resolution: str = ""
    settled_deduction: Decimal = ZERO

    def __post_init__(self) -> None:
        self.claimed_amount = quantize_money(self.claimed_amount)
        self.settled_deduction = quantize_money(self.settled_deduction)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dispute_id": self.dispute_id,
            "lease_id": self.lease_id,
            "raised_by": self.raised_by,
            "reason": self.reason,
            "claimed_amount": decimal_to_str(self.claimed_amount),
            "status": self.status,
            "resolution": self.resolution,
            "settled_deduction": decimal_to_str(self.settled_deduction),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ContractualDispute":
        return cls(
            dispute_id=str(data["dispute_id"]),
            lease_id=str(data["lease_id"]),
            raised_by=str(data["raised_by"]),
            reason=str(data["reason"]),
            claimed_amount=quantize_money(data["claimed_amount"]),
            status=str(data.get("status", "open")),
            resolution=str(data.get("resolution", "")),
            settled_deduction=quantize_money(data.get("settled_deduction", "0.00")),
        )


@dataclass
class LeaseContract:
    lease_id: str
    property_id: str
    landlord_id: str
    tenant_id: str
    monthly_rent: Decimal
    security_deposit: Decimal
    term_months: int
    months_paid: int = 0
    deposit_held: Decimal = ZERO
    late_fees_accrued: Decimal = ZERO
    late_payments_count: int = 0
    status: str = "active"  # active, renewed, terminated
    started_at: str = field(default_factory=utc_now_iso)
    tenant_moved_out: bool = False
    deposit_refunded: Decimal = ZERO
    deposit_deducted: Decimal = ZERO

    def __post_init__(self) -> None:
        self.monthly_rent = quantize_money(self.monthly_rent)
        self.security_deposit = quantize_money(self.security_deposit)
        self.deposit_held = quantize_money(self.deposit_held)
        self.late_fees_accrued = quantize_money(self.late_fees_accrued)
        self.deposit_refunded = quantize_money(self.deposit_refunded)
        self.deposit_deducted = quantize_money(self.deposit_deducted)

    def to_dict(self) -> dict[str, Any]:
        return {
            "lease_id": self.lease_id,
            "property_id": self.property_id,
            "landlord_id": self.landlord_id,
            "tenant_id": self.tenant_id,
            "monthly_rent": decimal_to_str(self.monthly_rent),
            "security_deposit": decimal_to_str(self.security_deposit),
            "term_months": self.term_months,
            "months_paid": self.months_paid,
            "deposit_held": decimal_to_str(self.deposit_held),
            "late_fees_accrued": decimal_to_str(self.late_fees_accrued),
            "late_payments_count": self.late_payments_count,
            "status": self.status,
            "started_at": self.started_at,
            "tenant_moved_out": self.tenant_moved_out,
            "deposit_refunded": decimal_to_str(self.deposit_refunded),
            "deposit_deducted": decimal_to_str(self.deposit_deducted),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LeaseContract":
        return cls(
            lease_id=str(data["lease_id"]),
            property_id=str(data["property_id"]),
            landlord_id=str(data["landlord_id"]),
            tenant_id=str(data["tenant_id"]),
            monthly_rent=quantize_money(data["monthly_rent"]),
            security_deposit=quantize_money(data["security_deposit"]),
            term_months=int(data["term_months"]),
            months_paid=int(data.get("months_paid", 0)),
            deposit_held=quantize_money(data.get("deposit_held", "0.00")),
            late_fees_accrued=quantize_money(data.get("late_fees_accrued", "0.00")),
            late_payments_count=int(data.get("late_payments_count", 0)),
            status=str(data.get("status", "active")),
            started_at=str(data.get("started_at", utc_now_iso())),
            tenant_moved_out=bool(data.get("tenant_moved_out", False)),
            deposit_refunded=quantize_money(data.get("deposit_refunded", "0.00")),
            deposit_deducted=quantize_money(data.get("deposit_deducted", "0.00")),
        )


class RentalMarket:
    """Manages rental listings, leases, deposits, rent collection, maintenance, and disputes."""

    ESCROW_ACCOUNT = "rental_deposit_escrow"
    MAINTENANCE_VENDOR = "maintenance_vendor_pool"

    def __init__(
        self,
        registry: PropertyRegistry,
        ledger: BankingLedgerAdapter,
        late_fee_rate: Decimal = Decimal("0.0500"),
    ) -> None:
        self.registry = registry
        self.ledger = ledger
        self.late_fee_rate = quantize_rate(late_fee_rate)
        self.leases: dict[str, LeaseContract] = {}
        self.maintenance_requests: dict[str, MaintenanceRequest] = {}
        self.disputes: dict[str, ContractualDispute] = {}
        self._seq: int = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:05d}"

    def list_for_rent(self, property_id: str, owner_id: str, monthly_rent: Decimal | int | str) -> PropertyRecord:
        prop = self.registry.require(property_id)
        if prop.owner_id != owner_id:
            raise PermissionError(f"{owner_id} does not own {property_id}")
        prop.monthly_rent = quantize_money(monthly_rent)
        prop.listed_for_rent = True
        return prop

    def search_rentals(
        self,
        *,
        city: str | None = None,
        district: str | None = None,
        max_monthly_rent: Decimal | int | str | None = None,
    ) -> list[PropertyRecord]:
        max_r = quantize_money(max_monthly_rent) if max_monthly_rent is not None else None
        results: list[PropertyRecord] = []
        for prop in self.registry.search(city=city, district=district, only_for_rent=True):
            if max_r is not None and prop.monthly_rent > max_r:
                continue
            results.append(prop)
        return results

    def sign_lease(
        self,
        property_id: str,
        tenant_id: str,
        term_months: int = 12,
        monthly_rent: Decimal | int | str | None = None,
        security_deposit_months: int = 2,
    ) -> LeaseContract:
        prop = self.registry.require(property_id)
        rent = quantize_money(monthly_rent if monthly_rent is not None else prop.monthly_rent)
        deposit = quantize_money(rent * Decimal(security_deposit_months))
        lease_id = self._next_id("LEASE")

        if deposit > ZERO:
            self.ledger.transfer(
                from_account=tenant_id,
                to_account=self.ESCROW_ACCOUNT,
                amount=deposit,
                category="security_deposit",
                reference_id=lease_id,
                description=f"Security deposit escrow for {property_id}",
            )

        lease = LeaseContract(
            lease_id=lease_id,
            property_id=property_id,
            landlord_id=prop.owner_id,
            tenant_id=tenant_id,
            monthly_rent=rent,
            security_deposit=deposit,
            term_months=term_months,
            deposit_held=deposit,
        )
        prop.listed_for_rent = False
        prop.monthly_rent = rent
        self.leases[lease_id] = lease
        return lease

    def pay_rent(self, lease_id: str, is_late: bool = False) -> dict[str, Decimal]:
        lease = self.leases[lease_id]
        if lease.status not in ("active", "renewed"):
            raise ValueError(f"Cannot pay rent on lease in status {lease.status}")
        late_fee = ZERO
        if is_late:
            late_fee = quantize_money(lease.monthly_rent * self.late_fee_rate)
            lease.late_payments_count += 1
            lease.late_fees_accrued = quantize_money(lease.late_fees_accrued + late_fee)

        total_due = quantize_money(lease.monthly_rent + late_fee)
        self.ledger.transfer(
            from_account=lease.tenant_id,
            to_account=lease.landlord_id,
            amount=total_due,
            category="rent_payment" if not is_late else "rent_payment_late",
            reference_id=lease_id,
            description=f"Rent payment for {lease.property_id}",
        )
        lease.months_paid += 1
        return {"rent_paid": lease.monthly_rent, "late_fee": late_fee, "total_paid": total_due}

    def file_maintenance_request(
        self,
        lease_id: str,
        issue: str,
        estimated_cost: Decimal | int | str,
    ) -> MaintenanceRequest:
        lease = self.leases[lease_id]
        req = MaintenanceRequest(
            request_id=self._next_id("MNT"),
            lease_id=lease_id,
            property_id=lease.property_id,
            tenant_id=lease.tenant_id,
            issue=issue,
            estimated_cost=quantize_money(estimated_cost),
        )
        self.maintenance_requests[req.request_id] = req
        return req

    def resolve_maintenance_request(self, request_id: str, paid_by_landlord: bool = True) -> MaintenanceRequest:
        req = self.maintenance_requests[request_id]
        lease = self.leases[req.lease_id]
        if req.estimated_cost > ZERO:
            payer = lease.landlord_id if paid_by_landlord else lease.tenant_id
            self.ledger.transfer(
                from_account=payer,
                to_account=self.MAINTENANCE_VENDOR,
                amount=req.estimated_cost,
                category="maintenance_expense",
                reference_id=request_id,
                description=f"Maintenance: {req.issue}",
            )
        req.status = "resolved"
        prop = self.registry.require(req.property_id)
        prop.maintenance_state = "good"
        return req

    def open_dispute(
        self,
        lease_id: str,
        raised_by: str,
        reason: str,
        claimed_amount: Decimal | int | str,
    ) -> ContractualDispute:
        if lease_id not in self.leases:
            raise KeyError(f"Lease not found: {lease_id}")
        dispute = ContractualDispute(
            dispute_id=self._next_id("DISP"),
            lease_id=lease_id,
            raised_by=raised_by,
            reason=reason,
            claimed_amount=quantize_money(claimed_amount),
        )
        self.disputes[dispute.dispute_id] = dispute
        return dispute

    def resolve_dispute(
        self,
        dispute_id: str,
        resolution: str,
        deposit_deduction: Decimal | int | str = ZERO,
    ) -> ContractualDispute:
        dispute = self.disputes[dispute_id]
        lease = self.leases[dispute.lease_id]
        deduction = min(quantize_money(deposit_deduction), lease.deposit_held)
        dispute.settled_deduction = deduction
        dispute.resolution = resolution
        dispute.status = "resolved"
        return dispute

    def renew_lease(
        self,
        lease_id: str,
        additional_months: int = 12,
        new_monthly_rent: Decimal | int | str | None = None,
    ) -> LeaseContract:
        lease = self.leases[lease_id]
        if lease.status == "terminated":
            raise ValueError("Cannot renew a terminated lease")
        lease.term_months += additional_months
        if new_monthly_rent is not None:
            lease.monthly_rent = quantize_money(new_monthly_rent)
            self.registry.require(lease.property_id).monthly_rent = lease.monthly_rent
        lease.status = "renewed"
        return lease

    def terminate_and_settle_deposit(
        self,
        lease_id: str,
        deduction_amount: Decimal | int | str = ZERO,
    ) -> dict[str, Decimal]:
        lease = self.leases[lease_id]
        # Sum any resolved dispute deductions not yet deducted
        dispute_deductions = sum(
            (d.settled_deduction for d in self.disputes.values() if d.lease_id == lease_id and d.status == "resolved"),
            ZERO,
        )
        requested_deduction = quantize_money(quantize_money(deduction_amount) + dispute_deductions)
        actual_deduction = min(requested_deduction, lease.deposit_held)
        refund = quantize_money(lease.deposit_held - actual_deduction)

        if actual_deduction > ZERO:
            self.ledger.transfer(
                from_account=self.ESCROW_ACCOUNT,
                to_account=lease.landlord_id,
                amount=actual_deduction,
                category="deposit_deduction",
                reference_id=lease_id,
                description=f"Deposit deduction on termination for {lease.property_id}",
            )
        if refund > ZERO:
            self.ledger.transfer(
                from_account=self.ESCROW_ACCOUNT,
                to_account=lease.tenant_id,
                amount=refund,
                category="deposit_refund",
                reference_id=lease_id,
                description=f"Deposit refund on termination for {lease.property_id}",
            )

        lease.deposit_held = ZERO
        lease.deposit_deducted = actual_deduction
        lease.deposit_refunded = refund
        lease.tenant_moved_out = True
        lease.status = "terminated"
        self.registry.require(lease.property_id).listed_for_rent = True
        return {"deducted": actual_deduction, "refunded": refund}

    def to_dict(self) -> dict[str, Any]:
        return {
            "late_fee_rate": str(self.late_fee_rate),
            "leases": {k: v.to_dict() for k, v in self.leases.items()},
            "maintenance_requests": {k: v.to_dict() for k, v in self.maintenance_requests.items()},
            "disputes": {k: v.to_dict() for k, v in self.disputes.items()},
            "seq": self._seq,
        }

    def load_dict(self, data: Mapping[str, Any]) -> None:
        self.late_fee_rate = quantize_rate(data.get("late_fee_rate", "0.0500"))
        self.leases = {k: LeaseContract.from_dict(v) for k, v in data.get("leases", {}).items()}
        self.maintenance_requests = {
            k: MaintenanceRequest.from_dict(v) for k, v in data.get("maintenance_requests", {}).items()
        }
        self.disputes = {k: ContractualDispute.from_dict(v) for k, v in data.get("disputes", {}).items()}
        self._seq = int(data.get("seq", 0))
