"""Section 4: Stability, Crisis Scenarios, Monetary Health Reports & Reforms.

All crises, counter-policy tools, and monetary reforms (e.g. redenomination)
are strictly fictional in-world game mechanics backed by strict conservation-of-money
ledger validation and atomic rollback on invalid state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from .central_bank import CentralBank
from .common import (
    DecimalLike,
    HUNDRED,
    ONE,
    SCHEMA_VERSION,
    ZERO,
    biling,
    dec_to_str,
    quantize_money,
    quantize_rate,
    to_decimal,
)
from .inflation import InflationDrivers, InflationEngine
from .monetary_ledger import ConservationViolationError, MonetaryLedger, REDENOM_CLEARING_PREFIX


class CrisisType(str, Enum):
    LIQUIDITY_CRUNCH = "liquidity_crunch"
    HIGH_INFLATION = "high_inflation"
    RESERVE_DEPLETION = "reserve_depletion"
    INSTABILITY = "instability"


@dataclass(frozen=True)
class CrisisScenario:
    """Active or resolved fictional monetary crisis scenario."""

    scenario_id: str
    crisis_type: CrisisType
    country_code: str
    severity: Decimal  # 0.00 to 1.00
    started_tick: int
    active: bool
    summary_en: str
    summary_fa: str
    resolved_tick: Optional[int] = None
    counter_policy_applied: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "crisis_type": self.crisis_type.value,
            "country_code": self.country_code,
            "severity": dec_to_str(self.severity),
            "started_tick": self.started_tick,
            "active": self.active,
            "summary_en": self.summary_en,
            "summary_fa": self.summary_fa,
            "resolved_tick": self.resolved_tick,
            "counter_policy_applied": self.counter_policy_applied,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CrisisScenario":
        return cls(
            scenario_id=str(data["scenario_id"]),
            crisis_type=CrisisType(str(data["crisis_type"])),
            country_code=str(data["country_code"]),
            severity=to_decimal(data["severity"], label="severity"),
            started_tick=int(data["started_tick"]),
            active=bool(data["active"]),
            summary_en=str(data["summary_en"]),
            summary_fa=str(data["summary_fa"]),
            resolved_tick=int(data["resolved_tick"]) if data.get("resolved_tick") is not None else None,
            counter_policy_applied=str(data["counter_policy_applied"]) if data.get("counter_policy_applied") else None,
        )


@dataclass(frozen=True)
class MonetaryHealthReport:
    """Periodic fictional monetary health snapshot."""

    tick: int
    country_code: str
    currency_code: str
    health_score: Decimal  # 0.00 to 100.00
    status: str  # "HEALTHY" | "WATCH" | "STRESSED" | "CRITICAL"
    policy_rate_pct: Decimal
    reserve_ratio_pct: Decimal
    latest_inflation_pct: Decimal
    cpi: Decimal
    purchasing_power_index: Decimal
    m0: Decimal
    m1: Decimal
    m2: Decimal
    conservation_valid: bool
    active_crises: Tuple[str, ...]
    urgency: str  # "polite" | "assertive"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tick": self.tick,
            "country_code": self.country_code,
            "currency_code": self.currency_code,
            "health_score": dec_to_str(self.health_score),
            "status": self.status,
            "policy_rate_pct": dec_to_str(self.policy_rate_pct),
            "reserve_ratio_pct": dec_to_str(self.reserve_ratio_pct),
            "latest_inflation_pct": dec_to_str(self.latest_inflation_pct),
            "cpi": dec_to_str(self.cpi),
            "purchasing_power_index": dec_to_str(self.purchasing_power_index),
            "m0": dec_to_str(self.m0),
            "m1": dec_to_str(self.m1),
            "m2": dec_to_str(self.m2),
            "conservation_valid": self.conservation_valid,
            "active_crises": list(self.active_crises),
            "urgency": self.urgency,
        }


@dataclass(frozen=True)
class MonetaryReformResult:
    """Result of a fictional monetary reform (e.g. redenomination / reserve reset)."""

    reform_type: str
    tick: int
    currency_code: str
    factor_or_divisor: Decimal
    old_circulating_supply: Decimal
    new_circulating_supply: Decimal
    notes: str


class StabilityEngine:
    """Monitors stability, simulates crises & counter-policies, reforms, and safe rollbacks."""

    def __init__(self) -> None:
        self._scenarios: List[CrisisScenario] = []
        self._scenario_seq: int = 0
        self._reforms: List[Dict[str, Any]] = []

    @property
    def scenarios(self) -> Tuple[CrisisScenario, ...]:
        return tuple(self._scenarios)

    @property
    def active_scenarios(self) -> Tuple[CrisisScenario, ...]:
        return tuple(s for s in self._scenarios if s.active)

    def trigger_crisis(
        self,
        *,
        tick: int,
        country_code: str,
        crisis_type: CrisisType,
        severity: DecimalLike,
        summary_en: str,
        summary_fa: str,
    ) -> CrisisScenario:
        sev = quantize_rate(severity, precision=2)
        if sev <= ZERO or sev > ONE:
            raise ValueError(f"Crisis severity must be in (0, 1], got {sev}.")
        self._scenario_seq += 1
        sc = CrisisScenario(
            scenario_id=f"CRI-{country_code.upper()}-{self._scenario_seq:04d}",
            crisis_type=crisis_type,
            country_code=country_code.upper(),
            severity=sev,
            started_tick=tick,
            active=True,
            summary_en=summary_en,
            summary_fa=summary_fa,
        )
        self._scenarios.append(sc)
        return sc

    def apply_counter_policy(
        self,
        *,
        scenario_id: str,
        tick: int,
        central_bank: CentralBank,
        ledger: MonetaryLedger,
        counterparty_account: Optional[str] = None,
        injection_amount: Optional[DecimalLike] = None,
    ) -> CrisisScenario:
        """Execute a deterministic counter-policy response to an active crisis scenario."""
        idx = next((i for i, s in enumerate(self._scenarios) if s.scenario_id == scenario_id), None)
        if idx is None:
            raise KeyError(f"Unknown crisis scenario_id: {scenario_id!r}")
        sc = self._scenarios[idx]
        if not sc.active:
            return sc

        action_note = ""
        if sc.crisis_type == CrisisType.LIQUIDITY_CRUNCH:
            target_rate = max(Decimal("0.50"), central_bank.policy_interest_rate_pct - Decimal("1.00") * sc.severity)
            central_bank.set_policy_interest_rate(
                tick=tick,
                new_rate_pct=target_rate,
                rationale=f"Counter-policy rate cut for {sc.scenario_id}",
            )
            new_rr = max(Decimal("2.00"), central_bank.reserve_requirement_pct - Decimal("2.00") * sc.severity)
            central_bank.set_reserve_requirement(
                tick=tick,
                new_ratio_pct=new_rr,
                rationale=f"Reserve relief for {sc.scenario_id}",
            )
            if counterparty_account and injection_amount is not None:
                central_bank.open_market_operation(
                    ledger,
                    tick=tick,
                    operation="INJECT",
                    amount=injection_amount,
                    counterparty_account=counterparty_account,
                    rationale=f"Emergency liquidity injection for {sc.scenario_id}",
                )
            action_note = f"RATE_CUT_TO_{target_rate}%+RR_{new_rr}%+OMO_INJECT"
        elif sc.crisis_type == CrisisType.HIGH_INFLATION:
            target_rate = min(Decimal("35.00"), central_bank.policy_interest_rate_pct + Decimal("2.50") * sc.severity)
            central_bank.set_policy_interest_rate(
                tick=tick,
                new_rate_pct=target_rate,
                rationale=f"Counter-inflation tightening for {sc.scenario_id}",
            )
            new_rr = min(Decimal("40.00"), central_bank.reserve_requirement_pct + Decimal("3.00") * sc.severity)
            central_bank.set_reserve_requirement(
                tick=tick,
                new_ratio_pct=new_rr,
                rationale=f"Tightened reserves for {sc.scenario_id}",
            )
            if counterparty_account and injection_amount is not None:
                central_bank.open_market_operation(
                    ledger,
                    tick=tick,
                    operation="ABSORB",
                    amount=injection_amount,
                    counterparty_account=counterparty_account,
                    rationale=f"Liquidity absorption for {sc.scenario_id}",
                )
            action_note = f"RATE_HIKE_TO_{target_rate}%+RR_{new_rr}%+OMO_ABSORB"
        else:
            new_rr = min(Decimal("30.00"), central_bank.reserve_requirement_pct + Decimal("2.00") * sc.severity)
            central_bank.set_reserve_requirement(
                tick=tick,
                new_ratio_pct=new_rr,
                rationale=f"Stabilization buffer for {sc.scenario_id}",
            )
            action_note = f"STABILIZE_RR_{new_rr}%"

        resolved = CrisisScenario(
            scenario_id=sc.scenario_id,
            crisis_type=sc.crisis_type,
            country_code=sc.country_code,
            severity=sc.severity,
            started_tick=sc.started_tick,
            active=False,
            summary_en=sc.summary_en,
            summary_fa=sc.summary_fa,
            resolved_tick=tick,
            counter_policy_applied=action_note,
        )
        self._scenarios[idx] = resolved
        return resolved

    def evaluate_health(
        self,
        *,
        tick: int,
        central_bank: CentralBank,
        inflation_engine: InflationEngine,
        ledger: MonetaryLedger,
    ) -> MonetaryHealthReport:
        conservation_ok = True
        try:
            ledger.validate_conservation(central_bank.currency_code)
        except ConservationViolationError:
            conservation_ok = False

        agg = central_bank.compute_money_supply(ledger, tick)
        inf = inflation_engine.latest_inflation_pct
        active_crises = tuple(
            s.scenario_id for s in self._scenarios if s.active and s.country_code == central_bank.country_code
        )

        # Deterministic health scoring (100 = ideal)
        score = Decimal("100.00")
        if not conservation_ok:
            score -= Decimal("60.00")
        inf_gap = abs(inf - (central_bank.mandate.inflation_target_pct / Decimal("12")))
        score -= min(Decimal("30.00"), inf_gap * Decimal("6.00"))
        score -= Decimal(len(active_crises)) * Decimal("15.00")
        if score < ZERO:
            score = ZERO
        score = quantize_rate(score, precision=2)

        if not conservation_ok or score < Decimal("40"):
            status, urgency = "CRITICAL", "assertive"
        elif score < Decimal("65") or active_crises:
            status, urgency = "STRESSED", "assertive"
        elif score < Decimal("85"):
            status, urgency = "WATCH", "polite"
        else:
            status, urgency = "HEALTHY", "polite"

        return MonetaryHealthReport(
            tick=tick,
            country_code=central_bank.country_code,
            currency_code=central_bank.currency_code,
            health_score=score,
            status=status,
            policy_rate_pct=central_bank.policy_interest_rate_pct,
            reserve_ratio_pct=central_bank.reserve_requirement_pct,
            latest_inflation_pct=inf,
            cpi=inflation_engine.current_cpi,
            purchasing_power_index=inflation_engine.current_purchasing_power_index,
            m0=agg.m0,
            m1=agg.m1,
            m2=agg.m2,
            conservation_valid=conservation_ok,
            active_crises=active_crises,
            urgency=urgency,
        )

    def simulate_redenomination(
        self,
        *,
        tick: int,
        central_bank: CentralBank,
        ledger: MonetaryLedger,
        divisor: DecimalLike,
        accounts: Tuple[str, ...],
        rationale: str = "Fictional currency redenomination reform",
    ) -> MonetaryReformResult:
        """Execute a strictly conserved redenomination reform with automatic rollback on failure."""
        div = to_decimal(divisor, label="redenomination_divisor")
        if div <= ONE:
            raise ValueError(f"Redenomination divisor must be > 1, got {div}.")

        # Take full rollback snapshots before mutating anything
        ledger_snap = ledger.snapshot()
        cb_snap = central_bank.to_dict()
        code = central_bank.currency_code
        precision = ledger.get_precision(code)
        old_supply = ledger.total_circulating_supply(code)
        clearing = f"{REDENOM_CLEARING_PREFIX}{code}"

        try:
            for acct in accounts:
                bal = ledger.balance_of(acct, code)
                if bal <= ZERO:
                    continue
                new_bal = quantize_money(bal / div, precision)
                diff = bal - new_bal
                if diff > ZERO:
                    ledger.record_transfer(
                        tick=tick,
                        currency_code=code,
                        amount=diff,
                        origin=acct,
                        destination=clearing,
                        reason=f"{rationale} (1:{div})",
                        entry_type="REDENOMINATION",
                        metadata={"divisor": dec_to_str(div)},
                    )
            # Retire the redenomination clearing pool so net circulating supply equals new total
            pool_bal = ledger.balance_of(clearing, code)
            if pool_bal > ZERO:
                ledger.record_burn(
                    tick=tick,
                    currency_code=code,
                    amount=pool_bal,
                    origin=clearing,
                    reason=f"{rationale} (retire excess face units)",
                    metadata={"divisor": dec_to_str(div), "reform": "redenomination"},
                )
            ledger.validate_conservation(code)
        except Exception:
            ledger.restore(ledger_snap)
            raise

        new_supply = ledger.total_circulating_supply(code)
        res = MonetaryReformResult(
            reform_type="REDENOMINATION",
            tick=tick,
            currency_code=code,
            factor_or_divisor=div,
            old_circulating_supply=old_supply,
            new_circulating_supply=new_supply,
            notes=rationale,
        )
        self._reforms.append({
            "reform_type": res.reform_type,
            "tick": res.tick,
            "currency_code": res.currency_code,
            "divisor": dec_to_str(div),
            "old_supply": dec_to_str(old_supply),
            "new_supply": dec_to_str(new_supply),
            "notes": rationale,
        })
        return res

    def run_with_rollback(
        self,
        ledger: MonetaryLedger,
        central_bank: CentralBank,
        operation: Callable[[], Any],
    ) -> Any:
        """Execute a monetary mutation atomically; roll back both ledger & bank on error."""
        l_snap = ledger.snapshot()
        cb_snap = central_bank.to_dict()
        try:
            result = operation()
            ledger.validate_conservation(central_bank.currency_code)
            return result
        except Exception:
            ledger.restore(l_snap)
            restored_cb = CentralBank.from_dict(cb_snap)
            central_bank.policy_interest_rate_pct = restored_cb.policy_interest_rate_pct
            central_bank.reserve_requirement_pct = restored_cb.reserve_requirement_pct
            central_bank._decision_log = restored_cb._decision_log
            central_bank._scheduled_changes = restored_cb._scheduled_changes
            central_bank._decision_seq = restored_cb._decision_seq
            central_bank._omo_net_injected = restored_cb._omo_net_injected
            raise

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "scenario_seq": self._scenario_seq,
            "scenarios": [s.to_dict() for s in self._scenarios],
            "reforms": list(self._reforms),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StabilityEngine":
        eng = cls()
        eng._scenario_seq = int(data.get("scenario_seq", 0))
        eng._scenarios = [CrisisScenario.from_dict(s) for s in data.get("scenarios", [])]
        eng._reforms = list(data.get("reforms", []))
        return eng
