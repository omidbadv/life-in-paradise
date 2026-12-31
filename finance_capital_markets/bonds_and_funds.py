"""Section 3: Bonds & Investment Funds — strict Decimal yields, coupon schedules, redemption, and fund NAV."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Dict

from .adapters import BankAccountAdapter
from .equities import EquitiesManager
from .models import (
    Bond,
    InvestmentFund,
    InvestorAccount,
    ZERO,
    dec_str,
    q_money,
    q_price,
    q_rate,
    to_decimal,
)


class BondsAndFundsManager:
    """Handles government & corporate bonds and multi-asset investment funds."""

    def __init__(self, equities: EquitiesManager) -> None:
        self.equities = equities
        self.bonds: Dict[str, Bond] = {}
        self.funds: Dict[str, InvestmentFund] = {}

    # ------------------------------------------------------------------
    # Bonds
    # ------------------------------------------------------------------
    def register_bond(self, bond: Bond) -> None:
        self.bonds[bond.bond_id] = bond

    def bond_current_yield(self, bond_id: str) -> Decimal:
        """Annual coupon payment / market price (Decimal ratio)."""
        bond = self.bonds[bond_id]
        if bond.market_price <= ZERO:
            raise ValueError(f"Bond {bond.symbol} market_price must be positive")
        annual_coupon = bond.face_value * bond.coupon_rate
        return q_rate(annual_coupon / bond.market_price, "current_yield")

    def bond_approx_ytm(self, bond_id: str, as_of_date: Optional_Date = None) -> Decimal:
        """Standard approximate Yield-To-Maturity using strict Decimal math.

        YTM ~= (C + (F - P) / n) / ((F + P) / 2)
        where C = annual coupon, F = face value, P = market price, n = years to maturity.
        """
        bond = self.bonds[bond_id]
        ref_date = as_of_date or date.fromisoformat(bond.issue_date)
        mat_date = date.fromisoformat(bond.maturity_date)
        days_left = max((mat_date - ref_date).days, 1)
        years_left = Decimal(days_left) / Decimal("365")
        annual_coupon = bond.face_value * bond.coupon_rate
        numerator = annual_coupon + (bond.face_value - bond.market_price) / years_left
        denominator = (bond.face_value + bond.market_price) / Decimal("2")
        if denominator <= ZERO:
            raise ValueError("Invalid bond valuation denominator")
        return q_rate(numerator / denominator, "ytm")

    def subscribe_bond(
        self,
        *,
        bond_id: str,
        investor: InvestorAccount,
        units: int,
        bank_adapter: BankAccountAdapter,
        issuer_account_id: Optional_Str = None,
    ) -> Decimal:
        """Purchase bond units atomically from primary/secondary availability."""
        bond = self.bonds[bond_id]
        if bond.redeemed:
            raise ValueError(f"Bond {bond.symbol} is already redeemed")
        if units <= 0:
            raise ValueError("units must be positive")
        if units > bond.units_available:
            raise ValueError(
                f"Insufficient bond units available for {bond.symbol}: "
                f"available={bond.units_available}, requested={units}"
            )
        cost = q_money(bond.market_price * Decimal(units), "bond_purchase_cost")
        bank_adapter.debit(investor.bank_account_id, cost, f"Bond purchase {bond.symbol} x{units}")
        if issuer_account_id is not None:
            bank_adapter.credit(issuer_account_id, cost, f"Bond issuance proceeds {bond.symbol} x{units}")
        bond.units_available -= units
        bond.holders[investor.investor_id] = bond.holders.get(investor.investor_id, 0) + units
        return cost

    def pay_coupon(
        self,
        *,
        bond_id: str,
        investors: Dict[str, InvestorAccount],
        bank_adapter: BankAccountAdapter,
        issuer_account_id: Optional_Str = None,
    ) -> Decimal:
        """Pay one scheduled coupon period to all bondholders."""
        bond = self.bonds[bond_id]
        if bond.redeemed:
            raise ValueError(f"Bond {bond.symbol} is already redeemed")
        coupon_per_unit = (bond.face_value * bond.coupon_rate) / Decimal(bond.coupons_per_year)
        total_paid = ZERO
        for inv_id, qty in bond.holders.items():
            if qty <= 0:
                continue
            payout = q_money(coupon_per_unit * Decimal(qty), "coupon_payout")
            if issuer_account_id is not None:
                bank_adapter.debit(issuer_account_id, payout, f"Coupon {bond.symbol} -> {inv_id}")
            bank_adapter.credit(investors[inv_id].bank_account_id, payout, f"Bond coupon {bond.symbol}")
            total_paid = q_money(total_paid + payout, "total_coupon_paid")
        return total_paid

    def redeem_bond(
        self,
        *,
        bond_id: str,
        investors: Dict[str, InvestorAccount],
        bank_adapter: BankAccountAdapter,
        issuer_account_id: Optional_Str = None,
    ) -> Decimal:
        """Redeem matured bond at face value for all holders."""
        bond = self.bonds[bond_id]
        if bond.redeemed:
            raise ValueError(f"Bond {bond.symbol} is already redeemed")
        total_redeemed = ZERO
        for inv_id, qty in list(bond.holders.items()):
            if qty <= 0:
                continue
            payout = q_money(bond.face_value * Decimal(qty), "redemption_payout")
            if issuer_account_id is not None:
                bank_adapter.debit(issuer_account_id, payout, f"Redemption {bond.symbol} -> {inv_id}")
            bank_adapter.credit(investors[inv_id].bank_account_id, payout, f"Bond redemption {bond.symbol}")
            total_redeemed = q_money(total_redeemed + payout, "total_redeemed")
        bond.holders.clear()
        bond.redeemed = True
        return total_redeemed

    # ------------------------------------------------------------------
    # Investment Funds
    # ------------------------------------------------------------------
    def register_fund(self, fund: InvestmentFund) -> None:
        self.funds[fund.fund_id] = fund

    def calculate_fund_nav(self, fund_id: str) -> Decimal:
        """Compute NAV per unit = (cash + equities + bonds - liabilities) / total_units."""
        fund = self.funds[fund_id]
        if fund.total_units <= ZERO:
            return q_price(Decimal("1.0000"), "nav")
        total_assets = fund.cash_reserve
        for ticker, qty in fund.equity_holdings.items():
            listing = self.equities.listings.get(ticker)
            if listing and qty > 0:
                total_assets += listing.last_price * Decimal(qty)
        for bond_id, qty in fund.bond_holdings.items():
            bond = self.bonds.get(bond_id)
            if bond and qty > 0 and not bond.redeemed:
                total_assets += bond.market_price * Decimal(qty)
        net_assets = total_assets - fund.liabilities
        return q_price(net_assets / fund.total_units, "nav")

    def subscribe_fund(
        self,
        *,
        fund_id: str,
        investor: InvestorAccount,
        amount: Decimal,
        bank_adapter: BankAccountAdapter,
    ) -> Decimal:
        """Invest cash into a fund at current NAV; returns newly issued units."""
        fund = self.funds[fund_id]
        amt = q_money(amount, "subscription_amount")
        if amt <= ZERO:
            raise ValueError("subscription_amount must be positive")
        nav = self.calculate_fund_nav(fund_id)
        if nav <= ZERO:
            raise ValueError(f"Fund {fund.symbol} has non-positive NAV")
        units_issued = q_price(amt / nav, "units_issued")
        bank_adapter.debit(investor.bank_account_id, amt, f"Fund subscribe {fund.symbol}")
        fund.cash_reserve = q_money(fund.cash_reserve + amt, "cash_reserve")
        fund.total_units = q_price(fund.total_units + units_issued, "total_units")
        prev = to_decimal(fund.unitholders.get(investor.investor_id, "0"), field_name="prev_units")
        fund.unitholders[investor.investor_id] = dec_str(q_price(prev + units_issued, "investor_units"))
        return units_issued

    def redeem_fund(
        self,
        *,
        fund_id: str,
        investor: InvestorAccount,
        units: Decimal,
        bank_adapter: BankAccountAdapter,
    ) -> Decimal:
        """Redeem fund units at current NAV; returns cash payout."""
        fund = self.funds[fund_id]
        qty = q_price(units, "redeem_units")
        if qty <= ZERO:
            raise ValueError("redeem_units must be positive")
        owned = to_decimal(fund.unitholders.get(investor.investor_id, "0"), field_name="owned_units")
        if qty > owned:
            raise ValueError(
                f"Cannot redeem {qty} units of {fund.symbol}; investor only owns {owned}"
            )
        nav = self.calculate_fund_nav(fund_id)
        payout = q_money(qty * nav, "redemption_payout")
        if fund.cash_reserve < payout:
            raise ValueError(
                f"Fund {fund.symbol} insufficient cash reserve for redemption: "
                f"reserve={fund.cash_reserve}, required={payout}"
            )
        fund.cash_reserve = q_money(fund.cash_reserve - payout, "cash_reserve")
        fund.total_units = q_price(fund.total_units - qty, "total_units")
        remaining = q_price(owned - qty, "remaining_units")
        if remaining == ZERO:
            fund.unitholders.pop(investor.investor_id, None)
        else:
            fund.unitholders[investor.investor_id] = dec_str(remaining)
        bank_adapter.credit(investor.bank_account_id, payout, f"Fund redeem {fund.symbol}")
        return payout

    def accrue_management_fee(self, fund_id: str, *, days: int = 30) -> Decimal:
        """Deduct pro-rated annual management fee from fund cash reserve into liabilities."""
        fund = self.funds[fund_id]
        if days <= 0:
            raise ValueError("days must be positive")
        nav_total = self.calculate_fund_nav(fund_id) * fund.total_units
        fee = q_money(
            nav_total * fund.annual_management_fee_rate * (Decimal(days) / Decimal("365")),
            "management_fee",
        )
        deducted = min(fee, max(fund.cash_reserve, ZERO))
        fund.cash_reserve = q_money(fund.cash_reserve - deducted, "cash_reserve")
        return deducted

    def to_dict(self) -> Dict[str, object]:
        return {
            "bonds": {k: v.to_dict() for k, v in self.bonds.items()},
            "funds": {k: v.to_dict() for k, v in self.funds.items()},
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.bonds = {
            k: Bond.from_dict(v) for k, v in dict(data.get("bonds", {})).items()  # type: ignore[arg-type]
        }
        self.funds = {
            k: InvestmentFund.from_dict(v) for k, v in dict(data.get("funds", {})).items()  # type: ignore[arg-type]
        }


# Lightweight typing aliases without importing Optional at top for minimal noise
from typing import Optional as _Optional

Optional_Date = _Optional[date]
Optional_Str = _Optional[str]
