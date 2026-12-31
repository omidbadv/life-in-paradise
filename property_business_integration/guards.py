"""Section I: Integrity, Anti-Duplication & Anti-Contradiction Guards.

Blocks:
- Duplicate trades
- Incompatible contracts
- Contradictory ownership
- Unpermitted construction
- Unrealistic economic growth
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Set, Tuple

from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


class GuardViolation(ValueError):
    """Raised when an integrity guard blocks an invalid operation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message


# Contracts that cannot coexist on the same parcel/asset simultaneously
INCOMPATIBLE_CONTRACT_PAIRS: Set[Tuple[str, str]] = {
    ("exclusive_sale", "long_term_lease"),
    ("exclusive_sale", "active_construction"),
    ("demolition", "long_term_lease"),
    ("demolition", "hotel_operation"),
}


@dataclass
class IntegrityGuards:
    """Centralized anti-duplication, anti-contradiction, and economic sanity guards."""

    executed_trade_ids: Set[str] = field(default_factory=set)
    ownership_ledger: Dict[str, str] = field(default_factory=dict)
    active_contracts_by_asset: Dict[str, Set[str]] = field(default_factory=dict)
    max_growth_factor_per_cycle: Decimal = Decimal("3.00")
    history_cap: int = 500
    violation_log: List[Dict[str, str]] = field(default_factory=list)

    def _log(self, code: str, message: str) -> None:
        self.violation_log.append({"code": code, "message": message})
        if len(self.violation_log) > self.history_cap:
            self.violation_log = self.violation_log[-self.history_cap:]

    def check_duplicate_trade(self, trade_id: str) -> None:
        if trade_id in self.executed_trade_ids:
            msg = f"Duplicate trade detected: {trade_id}"
            self._log("DUPLICATE_TRADE", msg)
            raise GuardViolation("DUPLICATE_TRADE", msg)

    def record_trade(self, trade_id: str) -> None:
        self.check_duplicate_trade(trade_id)
        self.executed_trade_ids.add(trade_id)

    def check_ownership(self, asset_id: str, expected_owner: Optional[str]) -> None:
        current = self.ownership_ledger.get(asset_id)
        if current is not None and current != expected_owner:
            msg = f"Contradictory ownership on {asset_id}: ledger={current}, caller={expected_owner}"
            self._log("CONTRADICTORY_OWNERSHIP", msg)
            raise GuardViolation("CONTRADICTORY_OWNERSHIP", msg)

    def set_owner(self, asset_id: str, new_owner: str, expected_previous: Optional[str] = None) -> None:
        if expected_previous is not None:
            self.check_ownership(asset_id, expected_previous)
        self.ownership_ledger[asset_id] = new_owner

    def check_contract_compatibility(self, asset_id: str, new_contract_type: str) -> None:
        existing = self.active_contracts_by_asset.get(asset_id, set())
        for contract in existing:
            pair = (contract, new_contract_type)
            rev_pair = (new_contract_type, contract)
            if pair in INCOMPATIBLE_CONTRACT_PAIRS or rev_pair in INCOMPATIBLE_CONTRACT_PAIRS:
                msg = f"Incompatible contract '{new_contract_type}' conflicts with '{contract}' on {asset_id}"
                self._log("INCOMPATIBLE_CONTRACT", msg)
                raise GuardViolation("INCOMPATIBLE_CONTRACT", msg)

    def register_contract(self, asset_id: str, contract_type: str) -> None:
        self.check_contract_compatibility(asset_id, contract_type)
        self.active_contracts_by_asset.setdefault(asset_id, set()).add(contract_type)

    def release_contract(self, asset_id: str, contract_type: str) -> None:
        if asset_id in self.active_contracts_by_asset:
            self.active_contracts_by_asset[asset_id].discard(contract_type)

    def check_permit(self, parcel_id: str, has_permit: bool) -> None:
        if not has_permit:
            msg = f"Unpermitted construction blocked on parcel {parcel_id}"
            self._log("UNPERMITTED_CONSTRUCTION", msg)
            raise GuardViolation("UNPERMITTED_CONSTRUCTION", msg)

    def check_economic_growth(self, previous_value: Decimal, new_value: Decimal, label: str = "metric") -> None:
        prev = quantize_money(previous_value)
        curr = quantize_money(new_value)
        if curr < Decimal("0.00"):
            msg = f"Negative economic value blocked for {label}: {curr}"
            self._log("UNREALISTIC_GROWTH", msg)
            raise GuardViolation("UNREALISTIC_GROWTH", msg)
        if prev > Decimal("0.00") and curr > prev * self.max_growth_factor_per_cycle:
            msg = (
                f"Unrealistic growth for {label}: {prev} -> {curr} "
                f"(exceeds {self.max_growth_factor_per_cycle}x cap)"
            )
            self._log("UNREALISTIC_GROWTH", msg)
            raise GuardViolation("UNREALISTIC_GROWTH", msg)

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "executed_trade_ids": sorted(self.executed_trade_ids),
            "ownership_ledger": dict(self.ownership_ledger),
            "active_contracts_by_asset": {k: sorted(v) for k, v in self.active_contracts_by_asset.items()},
            "max_growth_factor_per_cycle": self.max_growth_factor_per_cycle,
            "history_cap": self.history_cap,
            "violation_log": list(self.violation_log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "IntegrityGuards":
        guards = cls(
            executed_trade_ids=set(data.get("executed_trade_ids", [])),  # type: ignore[arg-type]
            ownership_ledger=dict(data.get("ownership_ledger", {})),  # type: ignore[arg-type]
            active_contracts_by_asset={
                k: set(v) for k, v in dict(data.get("active_contracts_by_asset", {})).items()  # type: ignore[arg-type]
            },
            max_growth_factor_per_cycle=to_decimal(data.get("max_growth_factor_per_cycle", "3.00"), "0.01"),
            history_cap=int(data.get("history_cap", 500)),  # type: ignore[arg-type]
            violation_log=list(data.get("violation_log", [])),  # type: ignore[arg-type]
        )
        return guards
