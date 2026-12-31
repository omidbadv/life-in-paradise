"""Section F: Currencies & International Payments.

Includes in-world Decimal exchange rates, FX conversion market, contract valuation
in destination currency, conversion fee/spread (Decimal), time-based FX rate ticks,
rate history, linkage to country economies, FX revenue report, cross-country price
comparison, and an anti-arbitrage guard preventing unlimited risk-free profit loops.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Mapping, Optional, Tuple

from .models import D, ZERO, clamp_decimal, dec_to_str, q_money, q_rate


@dataclass(frozen=True)
class FXConversionResult:
    from_currency: str
    to_currency: str
    input_amount: Decimal
    mid_rate: Decimal
    effective_rate: Decimal
    spread_rate: Decimal
    fee_amount_in_target: Decimal
    output_amount: Decimal

    def to_dict(self) -> Dict[str, str]:
        return {
            "from_currency": self.from_currency,
            "to_currency": self.to_currency,
            "input_amount": dec_to_str(self.input_amount),
            "mid_rate": dec_to_str(self.mid_rate),
            "effective_rate": dec_to_str(self.effective_rate),
            "spread_rate": dec_to_str(self.spread_rate),
            "fee_amount_in_target": dec_to_str(self.fee_amount_in_target),
            "output_amount": dec_to_str(self.output_amount),
        }


class ArbitrageBlockedError(ValueError):
    """Raised when a currency conversion cycle would create a risk-free profit loop."""


class FXMarket:
    """Base-anchored Decimal FX market with spread, history, and anti-arbitrage guard."""

    BASE_CURRENCY = "GLD"  # Internal fictional reference unit

    def __init__(self, spread_rate: Decimal = Decimal("0.008000")) -> None:
        # Value of 1 unit of currency in BASE_CURRENCY (GLD)
        self.rates_to_base: Dict[str, Decimal] = {}
        self.spread_rate: Decimal = q_rate(spread_rate)  # 0.8% default spread
        self.rate_history: List[Dict[str, object]] = []
        self.fx_fee_revenue_base: Decimal = ZERO
        self.conversion_count: int = 0
        self.arbitrage_blocks: int = 0

    def seed_default_rates(self) -> None:
        self.rates_to_base = {
            "GLD": Decimal("1.000000"),
            "ARD": Decimal("1.000000"),  # Ariana
            "VLR": Decimal("1.250000"),  # Veloria
            "SLD": Decimal("0.800000"),  # Solis
            "NHD": Decimal("1.100000"),  # Nordhaven
            "USD": Decimal("1.000000"),
        }
        self._snapshot_history(day=0)

    def _snapshot_history(self, day: int) -> None:
        self.rate_history.append({
            "day": day,
            "rates_to_base": {k: dec_to_str(v) for k, v in sorted(self.rates_to_base.items())},
        })

    def get_mid_rate(self, from_currency: str, to_currency: str) -> Decimal:
        """Return mid-market rate: how many units of to_currency per 1 unit of from_currency."""
        if from_currency == to_currency:
            return Decimal("1.000000")
        src = self.rates_to_base[from_currency]
        dst = self.rates_to_base[to_currency]
        return q_rate(src / dst)

    def convert(
        self,
        amount: Decimal,
        from_currency: str,
        to_currency: str,
        apply_spread: bool = True,
    ) -> FXConversionResult:
        """Convert currency using Decimal arithmetic with optional spread fee."""
        amt = q_money(amount)
        if amt < Decimal("0"):
            raise ValueError("Conversion amount cannot be negative.")
        mid = self.get_mid_rate(from_currency, to_currency)
        if from_currency == to_currency or not apply_spread:
            spread = Decimal("0.000000")
            eff_rate = mid
            fee_target = ZERO
            out_amt = q_money(amt * eff_rate)
        else:
            spread = self.spread_rate
            gross_target = q_money(amt * mid)
            fee_target = q_money(gross_target * spread)
            out_amt = q_money(gross_target - fee_target)
            eff_rate = q_rate(mid * (Decimal("1") - spread))
            fee_in_base = q_money(fee_target * self.rates_to_base[to_currency])
            self.fx_fee_revenue_base = q_money(self.fx_fee_revenue_base + fee_in_base)
            self.conversion_count += 1
        return FXConversionResult(
            from_currency=from_currency,
            to_currency=to_currency,
            input_amount=amt,
            mid_rate=mid,
            effective_rate=eff_rate,
            spread_rate=spread,
            fee_amount_in_target=fee_target,
            output_amount=out_amt,
        )

    def value_contract_in(
        self,
        amount: Decimal,
        source_currency: str,
        destination_currency: str,
    ) -> Decimal:
        """Evaluate a contract price in the destination currency (mid-rate reference)."""
        return self.convert(amount, source_currency, destination_currency, apply_spread=False).output_amount

    def check_cycle_arbitrage(self, currency_cycle: List[str], test_amount: Decimal = Decimal("1000.00")) -> Tuple[bool, Decimal]:
        """Verify that executing a closed FX cycle cannot produce risk-free profit.

        Returns (is_safe, round_trip_factor).
        A cycle is safe if final_amount <= test_amount (factor <= 1.0).
        """
        if len(currency_cycle) < 2:
            return True, Decimal("1.000000")
        cycle = list(currency_cycle)
        if cycle[0] != cycle[-1]:
            cycle.append(cycle[0])
        current = q_money(test_amount)
        for i in range(len(cycle) - 1):
            c_from, c_to = cycle[i], cycle[i + 1]
            # Use pure conversion without logging revenue
            mid = self.get_mid_rate(c_from, c_to)
            if c_from != c_to:
                gross = q_money(current * mid)
                fee = q_money(gross * self.spread_rate)
                current = q_money(gross - fee)
        factor = q_rate(current / q_money(test_amount))
        return factor <= Decimal("1.000000"), factor

    def execute_guarded_cycle(self, currency_cycle: List[str], amount: Decimal) -> FXConversionResult:
        """Anti-arbitrage guard: blocks any cycle yielding risk-free profit."""
        is_safe, factor = self.check_cycle_arbitrage(currency_cycle, amount)
        if not is_safe:
            self.arbitrage_blocks += 1
            raise ArbitrageBlockedError(
                f"Risk-free FX arbitrage loop blocked for cycle {'->'.join(currency_cycle)} (factor={factor})"
            )
        cycle = list(currency_cycle)
        if cycle[0] != cycle[-1]:
            cycle.append(cycle[0])
        current = q_money(amount)
        last_res = self.convert(current, cycle[0], cycle[0], apply_spread=False)
        for i in range(len(cycle) - 1):
            last_res = self.convert(current, cycle[i], cycle[i + 1], apply_spread=True)
            current = last_res.output_amount
        return last_res

    def enforce_zero_arbitrage_spread(self, currencies: Optional[List[str]] = None) -> Decimal:
        """Ensure spread is always positive enough so triangular cycles cannot profit."""
        self.spread_rate = max(self.spread_rate, Decimal("0.002500"))
        currs = currencies or [c for c in self.rates_to_base.keys() if c != self.BASE_CURRENCY]
        # Base-anchored mid rates satisfy R(a,b)*R(b,c)*R(c,a) ≈ 1, so positive spread guarantees safety
        if len(currs) >= 3:
            is_safe, _ = self.check_cycle_arbitrage([currs[0], currs[1], currs[2], currs[0]])
            if not is_safe:
                self.spread_rate = q_rate(self.spread_rate + Decimal("0.005000"))
        return self.spread_rate

    def tick_rates(self, day: int, economy_indices: Mapping[str, Decimal], currency_by_country: Mapping[str, str]) -> Dict[str, Decimal]:
        """Time-based FX rate tick linked to country economy indices."""
        for country_id, econ_idx in economy_indices.items():
            curr = currency_by_country.get(country_id)
            if not curr or curr not in self.rates_to_base or curr == self.BASE_CURRENCY:
                continue
            # Small deterministic drift proportional to deviation from 1.0
            drift = (D(econ_idx) - Decimal("1.000000")) * Decimal("0.05")
            drift = clamp_decimal(drift, Decimal("-0.03"), Decimal("0.03"))
            old_rate = self.rates_to_base[curr]
            new_rate = clamp_decimal(q_rate(old_rate * (Decimal("1") + drift)), Decimal("0.200000"), Decimal("5.000000"))
            self.rates_to_base[curr] = new_rate
        self.enforce_zero_arbitrage_spread()
        self._snapshot_history(day=day)
        return dict(self.rates_to_base)

    def compare_price_across_countries(
        self,
        base_price: Decimal,
        source_currency: str,
        target_currencies: List[str],
    ) -> Dict[str, Decimal]:
        """Compare a good's price converted across multiple destination currencies."""
        return {
            curr: self.value_contract_in(base_price, source_currency, curr)
            for curr in target_currencies
        }

    def revenue_report(self) -> Dict[str, object]:
        return {
            "base_currency": self.BASE_CURRENCY,
            "spread_rate": dec_to_str(self.spread_rate),
            "conversion_count": self.conversion_count,
            "fx_fee_revenue_base": dec_to_str(self.fx_fee_revenue_base),
            "arbitrage_blocks": self.arbitrage_blocks,
            "history_entries": len(self.rate_history),
        }

    def to_dict(self) -> Dict[str, object]:
        return {
            "rates_to_base": {k: dec_to_str(v) for k, v in sorted(self.rates_to_base.items())},
            "spread_rate": dec_to_str(self.spread_rate),
            "rate_history": list(self.rate_history),
            "fx_fee_revenue_base": dec_to_str(self.fx_fee_revenue_base),
            "conversion_count": self.conversion_count,
            "arbitrage_blocks": self.arbitrage_blocks,
        }

    def load_dict(self, data: Mapping[str, object]) -> None:
        self.rates_to_base = {k: q_rate(v) for k, v in data.get("rates_to_base", {}).items()}  # type: ignore[union-attr]
        self.spread_rate = q_rate(data.get("spread_rate", "0.008000"))
        self.rate_history = list(data.get("rate_history", []))  # type: ignore[arg-type]
        self.fx_fee_revenue_base = q_money(data.get("fx_fee_revenue_base", "0.00"))
        self.conversion_count = int(data.get("conversion_count", 0))
        self.arbitrage_blocks = int(data.get("arbitrage_blocks", 0))
