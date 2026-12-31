"""Clean integration hooks for Life in Paradise subsystems.

Includes:
- Banking / Payments hook (strict Decimal transfers + idempotency keys)
- Health Insurance separation hook (routes medical/health away to healthcare_network / health_wellbeing)
- Climate / Ecology hazard hook
- Economy macro hook
- Vehicle sales, Real Estate, and Freight/Transport hooks
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .geography import GeoRef
from .models import EXCLUDED_MEDICAL_TYPES, InsuranceType
from .money import ZERO, dec_to_str, money, ratio, require_positive


class MedicalInsuranceDelegationError(ValueError):
    """Raised when a medical/health coverage request is submitted to this non-medical module."""


class HealthInsuranceSeparationHook:
    """Ensures medical/health insurance remains exclusively in healthcare_network / health_wellbeing."""

    TARGET_MODULES = ("healthcare_network", "health_wellbeing")

    def validate_non_medical(self, requested_type: str) -> None:
        normalized = (requested_type or "").strip().lower()
        if normalized in EXCLUDED_MEDICAL_TYPES or "medical" in normalized or "health" in normalized:
            raise MedicalInsuranceDelegationError(
                f"Coverage type {requested_type!r} belongs to "
                f"{' / '.join(self.TARGET_MODULES)} and is excluded from finance_insurance_risk."
            )

    def redirect_payload(self, requested_type: str, owner_id: str) -> Dict[str, Any]:
        return {
            "redirected": True,
            "requested_type": requested_type,
            "owner_id": owner_id,
            "target_modules": list(self.TARGET_MODULES),
        }


@dataclass
class BankTransaction:
    tx_id: str
    from_account: str
    to_account: str
    amount: Decimal
    purpose: str
    idempotency_key: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "from_account": self.from_account,
            "to_account": self.to_account,
            "amount": dec_to_str(self.amount),
            "purpose": self.purpose,
            "idempotency_key": self.idempotency_key,
        }


class BankingPaymentHook:
    """Reference banking/payment adapter with Decimal balances and idempotent transfers."""

    def __init__(self, initial_balances: Optional[Dict[str, Decimal]] = None) -> None:
        self.balances: Dict[str, Decimal] = {}
        self.transactions: List[BankTransaction] = []
        self._tx_by_key: Dict[str, BankTransaction] = {}
        self._seq = 0
        if initial_balances:
            for acct, bal in initial_balances.items():
                self.balances[acct] = money(bal, field_name=f"balance[{acct}]")

    def ensure_account(self, account_id: str, balance: Decimal = ZERO) -> None:
        if account_id not in self.balances:
            self.balances[account_id] = money(balance, field_name=f"balance[{account_id}]")

    def get_balance(self, account_id: str) -> Decimal:
        return self.balances.get(account_id, ZERO)

    def transfer(
        self,
        *,
        from_account: str,
        to_account: str,
        amount: Decimal,
        purpose: str,
        idempotency_key: str,
        allow_overdraft: bool = False,
    ) -> BankTransaction:
        if idempotency_key in self._tx_by_key:
            return self._tx_by_key[idempotency_key]

        amt = require_positive(amount, field_name="transfer_amount")
        self.ensure_account(from_account, ZERO)
        self.ensure_account(to_account, ZERO)

        if not allow_overdraft and self.balances[from_account] < amt:
            raise ValueError(
                f"Insufficient funds in account {from_account}: "
                f"have {self.balances[from_account]}, need {amt}"
            )

        self.balances[from_account] = money(self.balances[from_account] - amt)
        self.balances[to_account] = money(self.balances[to_account] + amt)
        self._seq += 1
        tx = BankTransaction(
            tx_id=f"tx_{self._seq:06d}",
            from_account=from_account,
            to_account=to_account,
            amount=amt,
            purpose=purpose,
            idempotency_key=idempotency_key,
        )
        self.transactions.append(tx)
        self._tx_by_key[idempotency_key] = tx
        return tx


class ClimateEcologyHook:
    """Consumes environmental/climate hazard scores indexed by GeoRef key."""

    def __init__(self, hazard_scores: Optional[Dict[str, Decimal]] = None) -> None:
        self._hazard_scores: Dict[str, Decimal] = {}
        if hazard_scores:
            for k, v in hazard_scores.items():
                self._hazard_scores[k] = ratio(v, field_name=f"hazard[{k}]")

    def set_hazard(self, geo: GeoRef, score: Decimal) -> None:
        self._hazard_scores[geo.key()] = ratio(score, field_name="hazard_score")

    def get_hazard_factor(self, geo: GeoRef) -> Decimal:
        """Return multiplier >= 0.5000 (default 1.0000)."""
        if geo.key() in self._hazard_scores:
            return self._hazard_scores[geo.key()]
        if geo.province_id in self._hazard_scores:
            return self._hazard_scores[geo.province_id]
        return Decimal("1.0000")


class EconomyHook:
    """Macro-economic indicators influencing pricing, expansion, mergers, and bankruptcy."""

    def __init__(
        self,
        *,
        gdp_growth_rate: Decimal = Decimal("0.0250"),
        inflation_rate: Decimal = Decimal("0.0300"),
        economic_stress_index: Decimal = Decimal("0.0000"),
    ) -> None:
        self.gdp_growth_rate = ratio(gdp_growth_rate, field_name="gdp_growth_rate")
        self.inflation_rate = ratio(inflation_rate, field_name="inflation_rate")
        self.economic_stress_index = ratio(economic_stress_index, field_name="economic_stress_index")

    def macro_pricing_multiplier(self) -> Decimal:
        # Mild upward adjustment with inflation and stress
        return ratio(Decimal("1.0000") + self.inflation_rate + (self.economic_stress_index * Decimal("0.2500")))

    def recession_active(self) -> bool:
        return self.gdp_growth_rate < Decimal("0.0000") or self.economic_stress_index >= Decimal("0.6000")


@dataclass
class AssetDomainEvent:
    domain: str  # "vehicle_sales" | "real_estate" | "freight_transport"
    asset_id: str
    owner_id: str
    policy_id: Optional[str]
    verified: bool
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain": self.domain,
            "asset_id": self.asset_id,
            "owner_id": self.owner_id,
            "policy_id": self.policy_id,
            "verified": self.verified,
            "note": self.note,
        }


class AssetDomainHooks:
    """Hooks linking insurance checks to vehicle sales, real estate, and freight/transport."""

    def __init__(self) -> None:
        self.events: List[AssetDomainEvent] = []

    def check_coverage_for_domain(
        self,
        *,
        domain: str,
        asset_id: str,
        owner_id: str,
        active_policies: List[Any],
        required_type: InsuranceType,
    ) -> AssetDomainEvent:
        matched = next(
            (
                p
                for p in active_policies
                if p.asset_id == asset_id
                and p.owner_id == owner_id
                and p.insurance_type == required_type
                and p.status.value == "active"
            ),
            None,
        )
        ev = AssetDomainEvent(
            domain=domain,
            asset_id=asset_id,
            owner_id=owner_id,
            policy_id=matched.policy_id if matched else None,
            verified=matched is not None,
            note="Coverage verified" if matched else f"Missing active {required_type.value} policy",
        )
        self.events.append(ev)
        return ev

    def verify_vehicle_sale(self, asset_id: str, owner_id: str, policies: List[Any]) -> AssetDomainEvent:
        return self.check_coverage_for_domain(
            domain="vehicle_sales",
            asset_id=asset_id,
            owner_id=owner_id,
            active_policies=policies,
            required_type=InsuranceType.AUTO_VEHICLE,
        )

    def verify_real_estate_closing(self, asset_id: str, owner_id: str, policies: List[Any]) -> AssetDomainEvent:
        return self.check_coverage_for_domain(
            domain="real_estate",
            asset_id=asset_id,
            owner_id=owner_id,
            active_policies=policies,
            required_type=InsuranceType.BUILDING_REAL_ESTATE,
        )

    def verify_freight_dispatch(self, asset_id: str, owner_id: str, policies: List[Any]) -> AssetDomainEvent:
        return self.check_coverage_for_domain(
            domain="freight_transport",
            asset_id=asset_id,
            owner_id=owner_id,
            active_policies=policies,
            required_type=InsuranceType.CARGO_FREIGHT,
        )
