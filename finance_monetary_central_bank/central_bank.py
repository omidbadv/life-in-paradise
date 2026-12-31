"""Section 2: Central Bank, Money Supply Aggregates (M0/M1/M2) & Monetary Policy Tools.

All central banks, policy rates, reserve requirements, and mandates are strictly
fictional in-world game mechanics for `omidbadv/life-in-paradise` — NOT real financial advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .common import (
    DecimalLike,
    HUNDRED,
    ONE,
    SCHEMA_VERSION,
    ZERO,
    dec_to_str,
    quantize_money,
    quantize_rate,
    to_decimal,
)
from .monetary_ledger import LedgerEntry, MonetaryLedger


@dataclass(frozen=True)
class CentralBankMandate:
    """Fictional central bank mandate covering issuance, liquidity, and oversight."""

    currency_issuance: bool = True
    liquidity_management: bool = True
    monetary_oversight: bool = True
    inflation_target_pct: Decimal = Decimal("2.50")

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "inflation_target_pct",
            quantize_rate(self.inflation_target_pct, precision=4),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "currency_issuance": self.currency_issuance,
            "liquidity_management": self.liquidity_management,
            "monetary_oversight": self.monetary_oversight,
            "inflation_target_pct": dec_to_str(self.inflation_target_pct),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CentralBankMandate":
        return cls(
            currency_issuance=bool(data.get("currency_issuance", True)),
            liquidity_management=bool(data.get("liquidity_management", True)),
            monetary_oversight=bool(data.get("monetary_oversight", True)),
            inflation_target_pct=to_decimal(data.get("inflation_target_pct", "2.50"), label="inflation_target_pct"),
        )


@dataclass(frozen=True)
class MoneySupplyAggregates:
    """Simulated monetary aggregates in exact Decimal."""

    tick: int
    currency_code: str
    m0: Decimal  # Monetary base (currency in circulation + bank reserves)
    m1: Decimal  # M0 + demand deposits
    m2: Decimal  # M1 + savings/time deposits
    reserve_ratio_pct: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "currency_code": self.currency_code,
            "m0": dec_to_str(self.m0),
            "m1": dec_to_str(self.m1),
            "m2": dec_to_str(self.m2),
            "reserve_ratio_pct": dec_to_str(self.reserve_ratio_pct),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MoneySupplyAggregates":
        return cls(
            tick=int(data["tick"]),
            currency_code=str(data["currency_code"]),
            m0=to_decimal(data["m0"], label="m0"),
            m1=to_decimal(data["m1"], label="m1"),
            m2=to_decimal(data["m2"], label="m2"),
            reserve_ratio_pct=to_decimal(data["reserve_ratio_pct"], label="reserve_ratio_pct"),
        )


@dataclass(frozen=True)
class PolicyDecision:
    """Immutable log record of a central bank policy action."""

    decision_id: str
    tick: int
    action: str
    previous_value: str
    new_value: str
    rationale: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "tick": self.tick,
            "action": self.action,
            "previous_value": self.previous_value,
            "new_value": self.new_value,
            "rationale": self.rationale,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PolicyDecision":
        return cls(
            decision_id=str(data["decision_id"]),
            tick=int(data["tick"]),
            action=str(data["action"]),
            previous_value=str(data["previous_value"]),
            new_value=str(data["new_value"]),
            rationale=str(data["rationale"]),
        )


@dataclass(frozen=True)
class ScheduledRateChange:
    """Scheduled future adjustment of policy interest rate at a target game tick."""

    effective_tick: int
    new_rate_pct: Decimal
    rationale: str
    applied: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "new_rate_pct", quantize_rate(self.new_rate_pct, precision=4))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "effective_tick": self.effective_tick,
            "new_rate_pct": dec_to_str(self.new_rate_pct),
            "rationale": self.rationale,
            "applied": self.applied,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ScheduledRateChange":
        return cls(
            effective_tick=int(data["effective_tick"]),
            new_rate_pct=to_decimal(data["new_rate_pct"], label="new_rate_pct"),
            rationale=str(data["rationale"]),
            applied=bool(data.get("applied", False)),
        )


class CentralBank:
    """Per-country/monetary-zone fictional Central Bank."""

    def __init__(
        self,
        *,
        bank_id: str,
        name_en: str,
        name_fa: str,
        country_code: str,
        currency_code: str,
        mandate: Optional[CentralBankMandate] = None,
        policy_interest_rate_pct: DecimalLike = Decimal("4.00"),
        reserve_requirement_pct: DecimalLike = Decimal("10.00"),
        demand_deposit_multiplier: DecimalLike = Decimal("1.80"),
        savings_deposit_multiplier: DecimalLike = Decimal("2.60"),
        reserves_account_id: Optional[str] = None,
        treasury_account_id: Optional[str] = None,
    ) -> None:
        self.bank_id = bank_id
        self.name_en = name_en
        self.name_fa = name_fa
        self.country_code = country_code.upper()
        self.currency_code = currency_code.upper()
        self.mandate = mandate or CentralBankMandate()
        self.policy_interest_rate_pct: Decimal = quantize_rate(policy_interest_rate_pct, precision=4)
        self.reserve_requirement_pct: Decimal = quantize_rate(reserve_requirement_pct, precision=4)
        self.demand_deposit_multiplier: Decimal = quantize_rate(demand_deposit_multiplier, precision=4)
        self.savings_deposit_multiplier: Decimal = quantize_rate(savings_deposit_multiplier, precision=4)
        self.reserves_account_id = reserves_account_id or f"CB::{self.bank_id}::RESERVES"
        self.treasury_account_id = treasury_account_id or f"CB::{self.bank_id}::TREASURY"
        self._decision_log: List[PolicyDecision] = []
        self._scheduled_changes: List[ScheduledRateChange] = []
        self._decision_seq: int = 0
        self._omo_net_injected: Decimal = ZERO
        self._validate_rates()

    def _validate_rates(self) -> None:
        if self.policy_interest_rate_pct < ZERO or self.policy_interest_rate_pct > Decimal("100"):
            raise ValueError(f"Policy interest rate out of bounds: {self.policy_interest_rate_pct}%")
        if self.reserve_requirement_pct < ZERO or self.reserve_requirement_pct > Decimal("100"):
            raise ValueError(f"Reserve requirement out of bounds: {self.reserve_requirement_pct}%")

    @property
    def decision_log(self) -> Tuple[PolicyDecision, ...]:
        """Immutable tuple view of policy history."""
        return tuple(self._decision_log)

    @property
    def scheduled_changes(self) -> Tuple[ScheduledRateChange, ...]:
        return tuple(self._scheduled_changes)

    def _log_decision(self, tick: int, action: str, prev_val: str, new_val: str, rationale: str) -> PolicyDecision:
        self._decision_seq += 1
        rec = PolicyDecision(
            decision_id=f"POL-{self.country_code}-{self._decision_seq:04d}",
            tick=tick,
            action=action,
            previous_value=prev_val,
            new_value=new_val,
            rationale=rationale,
        )
        self._decision_log.append(rec)
        return rec

    def mint_and_issue(
        self,
        ledger: MonetaryLedger,
        *,
        tick: int,
        amount: DecimalLike,
        destination: Optional[str] = None,
        rationale: str = "Scheduled currency issuance",
    ) -> Tuple[LedgerEntry, PolicyDecision]:
        if not self.mandate.currency_issuance:
            raise PermissionError(f"{self.bank_id} mandate does not permit currency issuance.")
        target = destination or self.reserves_account_id
        entry = ledger.record_mint(
            tick=tick,
            currency_code=self.currency_code,
            amount=amount,
            destination=target,
            reason=rationale,
            metadata={"bank_id": self.bank_id},
        )
        decision = self._log_decision(
            tick=tick,
            action="MINT_ISSUANCE",
            prev_val="0",
            new_val=dec_to_str(entry.amount),
            rationale=f"Minted {entry.amount} {self.currency_code} -> {target}: {rationale}",
        )
        return entry, decision

    def retire_currency(
        self,
        ledger: MonetaryLedger,
        *,
        tick: int,
        amount: DecimalLike,
        origin: Optional[str] = None,
        rationale: str = "Currency retirement",
    ) -> Tuple[LedgerEntry, PolicyDecision]:
        if not self.mandate.currency_issuance:
            raise PermissionError(f"{self.bank_id} mandate does not permit currency retirement.")
        src = origin or self.reserves_account_id
        entry = ledger.record_burn(
            tick=tick,
            currency_code=self.currency_code,
            amount=amount,
            origin=src,
            reason=rationale,
            metadata={"bank_id": self.bank_id},
        )
        decision = self._log_decision(
            tick=tick,
            action="BURN_RETIREMENT",
            prev_val=dec_to_str(entry.amount),
            new_val="0",
            rationale=f"Retired {entry.amount} {self.currency_code} from {src}: {rationale}",
        )
        return entry, decision

    def set_policy_interest_rate(
        self,
        *,
        tick: int,
        new_rate_pct: DecimalLike,
        rationale: str,
    ) -> PolicyDecision:
        if not self.mandate.monetary_oversight:
            raise PermissionError(f"{self.bank_id} mandate does not permit rate changes.")
        new_r = quantize_rate(new_rate_pct, precision=4)
        if new_r < ZERO or new_r > Decimal("100"):
            raise ValueError(f"Policy interest rate out of bounds: {new_r}%")
        prev = self.policy_interest_rate_pct
        self.policy_interest_rate_pct = new_r
        return self._log_decision(
            tick=tick,
            action="POLICY_RATE_CHANGE",
            prev_val=f"{dec_to_str(prev)}%",
            new_val=f"{dec_to_str(new_r)}%",
            rationale=rationale,
        )

    def set_reserve_requirement(
        self,
        *,
        tick: int,
        new_ratio_pct: DecimalLike,
        rationale: str,
    ) -> PolicyDecision:
        if not self.mandate.liquidity_management:
            raise PermissionError(f"{self.bank_id} mandate does not permit reserve adjustments.")
        new_r = quantize_rate(new_ratio_pct, precision=4)
        if new_r < ZERO or new_r > Decimal("100"):
            raise ValueError(f"Reserve requirement out of bounds: {new_r}%")
        prev = self.reserve_requirement_pct
        self.reserve_requirement_pct = new_r
        return self._log_decision(
            tick=tick,
            action="RESERVE_REQUIREMENT_CHANGE",
            prev_val=f"{dec_to_str(prev)}%",
            new_val=f"{dec_to_str(new_r)}%",
            rationale=rationale,
        )

    def open_market_operation(
        self,
        ledger: MonetaryLedger,
        *,
        tick: int,
        operation: str,  # "INJECT" | "ABSORB"
        amount: DecimalLike,
        counterparty_account: str,
        rationale: str = "Open Market Operation",
    ) -> Tuple[LedgerEntry, PolicyDecision]:
        if not self.mandate.liquidity_management:
            raise PermissionError(f"{self.bank_id} mandate does not permit OMO.")
        op = operation.upper()
        amt = quantize_money(amount, ledger.get_precision(self.currency_code))
        if op == "INJECT":
            entry = ledger.record_transfer(
                tick=tick,
                currency_code=self.currency_code,
                amount=amt,
                origin=self.reserves_account_id,
                destination=counterparty_account,
                reason=rationale,
                entry_type="OMO_INJECT",
                metadata={"bank_id": self.bank_id},
            )
            self._omo_net_injected += amt
        elif op == "ABSORB":
            entry = ledger.record_transfer(
                tick=tick,
                currency_code=self.currency_code,
                amount=amt,
                origin=counterparty_account,
                destination=self.reserves_account_id,
                reason=rationale,
                entry_type="OMO_ABSORB",
                metadata={"bank_id": self.bank_id},
            )
            self._omo_net_injected -= amt
        else:
            raise ValueError(f"OMO operation must be 'INJECT' or 'ABSORB', got {operation!r}.")
        decision = self._log_decision(
            tick=tick,
            action=f"OMO_{op}",
            prev_val=dec_to_str(self._omo_net_injected - (amt if op == "INJECT" else -amt)),
            new_val=dec_to_str(self._omo_net_injected),
            rationale=f"OMO {op} {amt} {self.currency_code} with {counterparty_account}: {rationale}",
        )
        return entry, decision

    def schedule_rate_change(self, *, effective_tick: int, new_rate_pct: DecimalLike, rationale: str) -> ScheduledRateChange:
        item = ScheduledRateChange(
            effective_tick=effective_tick,
            new_rate_pct=to_decimal(new_rate_pct, label="scheduled_rate_pct"),
            rationale=rationale,
            applied=False,
        )
        self._scheduled_changes.append(item)
        return item

    def process_scheduled_changes(self, current_tick: int) -> List[PolicyDecision]:
        """Apply any scheduled policy rate adjustments due on or before `current_tick`."""
        applied_decisions: List[PolicyDecision] = []
        updated: List[ScheduledRateChange] = []
        for chg in self._scheduled_changes:
            if not chg.applied and chg.effective_tick <= current_tick:
                dec = self.set_policy_interest_rate(
                    tick=current_tick,
                    new_rate_pct=chg.new_rate_pct,
                    rationale=f"[Scheduled tick {chg.effective_tick}] {chg.rationale}",
                )
                applied_decisions.append(dec)
                updated.append(
                    ScheduledRateChange(
                        effective_tick=chg.effective_tick,
                        new_rate_pct=chg.new_rate_pct,
                        rationale=chg.rationale,
                        applied=True,
                    )
                )
            else:
                updated.append(chg)
        self._scheduled_changes = updated
        return applied_decisions

    def compute_money_supply(self, ledger: MonetaryLedger, tick: int) -> MoneySupplyAggregates:
        """Compute simulated M0/M1/M2 aggregates from real ledger circulating supply."""
        precision = ledger.get_precision(self.currency_code)
        m0 = ledger.total_circulating_supply(self.currency_code)
        # Higher reserve ratio tightens the effective multiplier deterministically
        rr_factor = ONE - (self.reserve_requirement_pct / (HUNDRED * Decimal("2")))
        if rr_factor < Decimal("0.50"):
            rr_factor = Decimal("0.50")
        m1 = quantize_money(m0 * (ONE + (self.demand_deposit_multiplier - ONE) * rr_factor), precision)
        m2 = quantize_money(m1 * (ONE + (self.savings_deposit_multiplier - self.demand_deposit_multiplier) * rr_factor), precision)
        return MoneySupplyAggregates(
            tick=tick,
            currency_code=self.currency_code,
            m0=m0,
            m1=m1,
            m2=m2,
            reserve_ratio_pct=self.reserve_requirement_pct,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "bank_id": self.bank_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "country_code": self.country_code,
            "currency_code": self.currency_code,
            "mandate": self.mandate.to_dict(),
            "policy_interest_rate_pct": dec_to_str(self.policy_interest_rate_pct),
            "reserve_requirement_pct": dec_to_str(self.reserve_requirement_pct),
            "demand_deposit_multiplier": dec_to_str(self.demand_deposit_multiplier),
            "savings_deposit_multiplier": dec_to_str(self.savings_deposit_multiplier),
            "reserves_account_id": self.reserves_account_id,
            "treasury_account_id": self.treasury_account_id,
            "decision_seq": self._decision_seq,
            "omo_net_injected": dec_to_str(self._omo_net_injected),
            "decision_log": [d.to_dict() for d in self._decision_log],
            "scheduled_changes": [s.to_dict() for s in self._scheduled_changes],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CentralBank":
        cb = cls(
            bank_id=str(data["bank_id"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            country_code=str(data["country_code"]),
            currency_code=str(data["currency_code"]),
            mandate=CentralBankMandate.from_dict(data.get("mandate", {})),
            policy_interest_rate_pct=data.get("policy_interest_rate_pct", "4.00"),
            reserve_requirement_pct=data.get("reserve_requirement_pct", "10.00"),
            demand_deposit_multiplier=data.get("demand_deposit_multiplier", "1.80"),
            savings_deposit_multiplier=data.get("savings_deposit_multiplier", "2.60"),
            reserves_account_id=str(data.get("reserves_account_id")) if data.get("reserves_account_id") else None,
            treasury_account_id=str(data.get("treasury_account_id")) if data.get("treasury_account_id") else None,
        )
        cb._decision_seq = int(data.get("decision_seq", 0))
        cb._omo_net_injected = to_decimal(data.get("omo_net_injected", "0"), label="omo_net_injected")
        cb._decision_log = [PolicyDecision.from_dict(d) for d in data.get("decision_log", [])]
        cb._scheduled_changes = [ScheduledRateChange.from_dict(s) for s in data.get("scheduled_changes", [])]
        return cb


def build_default_central_banks() -> Dict[str, CentralBank]:
    """Create strictly fictional central banks for Paradise and neighbors."""
    return {
        "PAR": CentralBank(
            bank_id="CB-PAR",
            name_en="Central Bank of Paradise",
            name_fa="بانک مرکزی پارادایس",
            country_code="PAR",
            currency_code="PRD",
            policy_interest_rate_pct=Decimal("4.25"),
            reserve_requirement_pct=Decimal("10.00"),
        ),
        "SOL": CentralBank(
            bank_id="CB-SOL",
            name_en="Solaria Reserve Authority",
            name_fa="مقام ذخیره سولاریا",
            country_code="SOL",
            currency_code="SLR",
            policy_interest_rate_pct=Decimal("3.75"),
            reserve_requirement_pct=Decimal("9.00"),
        ),
        "VRD": CentralBank(
            bank_id="CB-VRD",
            name_en="Verdenia Monetary Board",
            name_fa="هیئت پولی وردنیا",
            country_code="VRD",
            currency_code="VRD",
            policy_interest_rate_pct=Decimal("5.00"),
            reserve_requirement_pct=Decimal("12.00"),
        ),
        "KRL": CentralBank(
            bank_id="CB-KRL",
            name_en="Koral Central Mint",
            name_fa="ضرابخانه مرکزی کورال",
            country_code="KRL",
            currency_code="KRL",
            policy_interest_rate_pct=Decimal("3.50"),
            reserve_requirement_pct=Decimal("8.00"),
        ),
    }
