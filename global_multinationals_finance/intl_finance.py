"""Section E: International Financial Market (Fictional In-World Simulation).

Covers world currencies, FX conversion market, rate history, multi-currency
accounts (Decimal per currency), cross-border transfers, transfer fees
(Decimal), foreign asset report, FX gain/loss calculation (Decimal),
fictional country capital/financial restrictions, FX hedging/risk management,
and banking adapter hook.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import BankingHookAdapter, NoOpBankingHook
from .core import D, dec_str, money, pct, rate


@dataclass
class FXRestriction:
    """Fictional in-world country capital/FX control rule."""

    country_code: str
    max_outbound_per_transfer_usd: Decimal
    outbound_fee_pct: Decimal
    blocked_currencies: List[str] = field(default_factory=list)
    requires_approval: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "country_code": self.country_code,
            "max_outbound_per_transfer_usd": dec_str(self.max_outbound_per_transfer_usd),
            "outbound_fee_pct": dec_str(self.outbound_fee_pct),
            "blocked_currencies": list(self.blocked_currencies),
            "requires_approval": self.requires_approval,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FXRestriction":
        return cls(
            country_code=str(data["country_code"]),
            max_outbound_per_transfer_usd=money(data["max_outbound_per_transfer_usd"]),
            outbound_fee_pct=pct(data["outbound_fee_pct"]),
            blocked_currencies=list(data.get("blocked_currencies", [])),
            requires_approval=bool(data.get("requires_approval", False)),
        )


@dataclass
class MultiCurrencyAccount:
    account_id: str
    owner_id: str
    balances: Dict[str, Decimal] = field(default_factory=dict)
    cost_basis_usd: Dict[str, Decimal] = field(default_factory=dict)

    def deposit(self, currency: str, amount: Any, fx_to_usd: Any = "1.0") -> None:
        ccy = currency.upper()
        amt = money(amount)
        if amt <= Decimal("0.00"):
            raise ValueError("Deposit amount must be positive")
        self.balances[ccy] = money(self.balances.get(ccy, Decimal("0.00")) + amt)
        added_basis = money(amt * D(fx_to_usd))
        self.cost_basis_usd[ccy] = money(self.cost_basis_usd.get(ccy, Decimal("0.00")) + added_basis)

    def withdraw(self, currency: str, amount: Any) -> Decimal:
        ccy = currency.upper()
        amt = money(amount)
        bal = self.balances.get(ccy, Decimal("0.00"))
        if amt <= Decimal("0.00"):
            raise ValueError("Withdrawal amount must be positive")
        if amt > bal:
            raise ValueError(f"Insufficient {ccy} balance: have {bal}, need {amt}")
        ratio = amt / bal if bal > Decimal("0.00") else Decimal("0")
        self.balances[ccy] = money(bal - amt)
        old_basis = self.cost_basis_usd.get(ccy, Decimal("0.00"))
        self.cost_basis_usd[ccy] = money(old_basis - (old_basis * ratio))
        return amt

    def to_dict(self) -> Dict[str, Any]:
        return {
            "account_id": self.account_id,
            "owner_id": self.owner_id,
            "balances": {k: dec_str(v) for k, v in self.balances.items()},
            "cost_basis_usd": {k: dec_str(v) for k, v in self.cost_basis_usd.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MultiCurrencyAccount":
        return cls(
            account_id=str(data["account_id"]),
            owner_id=str(data["owner_id"]),
            balances={k: money(v) for k, v in data.get("balances", {}).items()},
            cost_basis_usd={k: money(v) for k, v in data.get("cost_basis_usd", {}).items()},
        )


@dataclass
class FXHedgeContract:
    hedge_id: str
    account_id: str
    pair: str  # e.g. "EUR/USD"
    notional_amount: Decimal
    locked_rate: Decimal
    premium_paid: Decimal
    settled: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hedge_id": self.hedge_id,
            "account_id": self.account_id,
            "pair": self.pair,
            "notional_amount": dec_str(self.notional_amount),
            "locked_rate": dec_str(self.locked_rate),
            "premium_paid": dec_str(self.premium_paid),
            "settled": self.settled,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FXHedgeContract":
        return cls(
            hedge_id=str(data["hedge_id"]),
            account_id=str(data["account_id"]),
            pair=str(data["pair"]),
            notional_amount=money(data["notional_amount"]),
            locked_rate=rate(data["locked_rate"]),
            premium_paid=money(data["premium_paid"]),
            settled=bool(data.get("settled", False)),
        )


@dataclass
class IntlFinanceMarket:
    """Fictional FX market with rate history, restrictions, transfers, and hedging."""

    usd_rates: Dict[str, Decimal] = field(
        default_factory=lambda: {
            "USD": Decimal("1.000000"),
            "EUR": Decimal("0.920000"),
            "GBP": Decimal("0.790000"),
            "JPY": Decimal("150.000000"),
            "AED": Decimal("3.672500"),
            "SGD": Decimal("1.340000"),
            "CAD": Decimal("1.360000"),
            "IRR": Decimal("42000.000000"),
        }
    )
    rate_history: Dict[str, List[str]] = field(default_factory=dict)
    restrictions: Dict[str, FXRestriction] = field(default_factory=dict)
    accounts: Dict[str, MultiCurrencyAccount] = field(default_factory=dict)
    transfers: List[Dict[str, Any]] = field(default_factory=list)
    hedges: Dict[str, FXHedgeContract] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.rate_history:
            for ccy, r in self.usd_rates.items():
                self.rate_history[ccy] = [dec_str(rate(r))]

    def get_fx_rate(self, base_currency: str, quote_currency: str) -> Decimal:
        base = base_currency.upper()
        quote = quote_currency.upper()
        if base == quote:
            return rate("1")
        if base not in self.usd_rates or quote not in self.usd_rates:
            raise ValueError(f"Unknown currency pair: {base}/{quote}")
        return rate(D(self.usd_rates[quote]) / D(self.usd_rates[base]))

    def update_rate(self, currency: str, new_units_per_usd: Any) -> Decimal:
        ccy = currency.upper()
        if ccy == "USD":
            return rate("1")
        new_r = rate(new_units_per_usd)
        if new_r <= Decimal("0"):
            raise ValueError("FX rate must be positive")
        self.usd_rates[ccy] = new_r
        self.rate_history.setdefault(ccy, []).append(dec_str(new_r))
        return new_r

    def set_restriction(self, restriction: FXRestriction) -> None:
        self.restrictions[restriction.country_code.upper()] = restriction

    def create_account(self, account_id: str, owner_id: str) -> MultiCurrencyAccount:
        if account_id in self.accounts:
            raise ValueError(f"Account already exists: {account_id}")
        acct = MultiCurrencyAccount(account_id=account_id, owner_id=owner_id)
        self.accounts[account_id] = acct
        return acct

    def convert(
        self,
        account_id: str,
        from_currency: str,
        to_currency: str,
        amount: Any,
        spread_pct: Any = "0.0050",
    ) -> Dict[str, Any]:
        acct = self.accounts[account_id]
        src = from_currency.upper()
        dst = to_currency.upper()
        amt = money(amount)
        mid_rate = self.get_fx_rate(src, dst)
        eff_rate = rate(mid_rate * (Decimal("1") - pct(spread_pct)))
        acct.withdraw(src, amt)
        received = money(amt * eff_rate)
        dst_to_usd = self.get_fx_rate(dst, "USD")
        acct.deposit(dst, received, fx_to_usd=dst_to_usd)
        return {
            "account_id": account_id,
            "from_currency": src,
            "to_currency": dst,
            "amount_sent": dec_str(amt),
            "amount_received": dec_str(received),
            "effective_rate": dec_str(eff_rate),
        }

    def cross_border_transfer(
        self,
        transfer_id: str,
        from_account_id: str,
        to_account_id: str,
        currency: str,
        amount: Any,
        origin_country: str,
        destination_country: str,
        base_fee_pct: Any = "0.0120",
        banking_hook: Optional[BankingHookAdapter] = None,
    ) -> Dict[str, Any]:
        """Execute a cross-border transfer enforcing fictional capital restrictions and fees."""
        src_acct = self.accounts[from_account_id]
        dst_acct = self.accounts[to_account_id]
        ccy = currency.upper()
        amt = money(amount)
        fx_to_usd = self.get_fx_rate(ccy, "USD")
        amt_usd = money(amt * fx_to_usd)

        fee_pct = pct(base_fee_pct)
        restriction = self.restrictions.get(origin_country.upper())
        if restriction:
            if ccy in [c.upper() for c in restriction.blocked_currencies]:
                raise PermissionError(f"Currency {ccy} is restricted for outbound transfers from {origin_country}")
            if amt_usd > restriction.max_outbound_per_transfer_usd:
                raise PermissionError(
                    f"Transfer exceeds capital restriction cap for {origin_country}: "
                    f"{amt_usd} USD > {restriction.max_outbound_per_transfer_usd} USD"
                )
            fee_pct = pct(fee_pct + restriction.outbound_fee_pct)

        fee = money(amt * fee_pct)
        total_debit = money(amt + fee)
        src_acct.withdraw(ccy, total_debit)
        dst_acct.deposit(ccy, amt, fx_to_usd=fx_to_usd)

        record = {
            "transfer_id": transfer_id,
            "from_account_id": from_account_id,
            "to_account_id": to_account_id,
            "origin_country": origin_country.upper(),
            "destination_country": destination_country.upper(),
            "currency": ccy,
            "amount": dec_str(amt),
            "fee": dec_str(fee),
            "fee_pct": dec_str(fee_pct),
            "amount_usd": dec_str(amt_usd),
        }
        hook = banking_hook or NoOpBankingHook()
        record["banking_confirmed"] = bool(hook.on_cross_border_transfer(record))
        self.transfers.append(record)
        return record

    def foreign_asset_report(self, account_id: str) -> Dict[str, Any]:
        """Calculate total USD value and unrealized FX gain/loss per currency."""
        acct = self.accounts[account_id]
        total_value_usd = Decimal("0.00")
        total_basis_usd = Decimal("0.00")
        breakdown: Dict[str, Dict[str, str]] = {}
        for ccy, bal in acct.balances.items():
            if bal == Decimal("0.00"):
                continue
            fx_to_usd = self.get_fx_rate(ccy, "USD")
            current_usd = money(bal * fx_to_usd)
            basis_usd = money(acct.cost_basis_usd.get(ccy, current_usd))
            fx_gain_loss = money(current_usd - basis_usd)
            total_value_usd = money(total_value_usd + current_usd)
            total_basis_usd = money(total_basis_usd + basis_usd)
            breakdown[ccy] = {
                "balance": dec_str(bal),
                "current_value_usd": dec_str(current_usd),
                "cost_basis_usd": dec_str(basis_usd),
                "fx_gain_loss_usd": dec_str(fx_gain_loss),
            }
        return {
            "account_id": account_id,
            "total_value_usd": dec_str(total_value_usd),
            "total_basis_usd": dec_str(total_basis_usd),
            "total_fx_gain_loss_usd": dec_str(money(total_value_usd - total_basis_usd)),
            "currencies": breakdown,
        }

    def create_fx_hedge(
        self,
        hedge_id: str,
        account_id: str,
        base_currency: str,
        quote_currency: str,
        notional_amount: Any,
        premium_pct: Any = "0.0150",
    ) -> FXHedgeContract:
        notional = money(notional_amount)
        locked = self.get_fx_rate(base_currency, quote_currency)
        premium = money(notional * pct(premium_pct))
        contract = FXHedgeContract(
            hedge_id=hedge_id,
            account_id=account_id,
            pair=f"{base_currency.upper()}/{quote_currency.upper()}",
            notional_amount=notional,
            locked_rate=locked,
            premium_paid=premium,
        )
        self.hedges[hedge_id] = contract
        return contract

    def settle_fx_hedge(self, hedge_id: str) -> Dict[str, Any]:
        hedge = self.hedges[hedge_id]
        base, quote = hedge.pair.split("/")
        spot = self.get_fx_rate(base, quote)
        diff = money((hedge.locked_rate - spot) * hedge.notional_amount)
        net_payout = money(diff - hedge.premium_paid)
        hedge.settled = True
        return {
            "hedge_id": hedge_id,
            "pair": hedge.pair,
            "locked_rate": dec_str(hedge.locked_rate),
            "spot_rate": dec_str(spot),
            "gross_payoff": dec_str(diff),
            "premium_paid": dec_str(hedge.premium_paid),
            "net_hedge_result": dec_str(net_payout),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "usd_rates": {k: dec_str(v) for k, v in self.usd_rates.items()},
            "rate_history": {k: list(v) for k, v in self.rate_history.items()},
            "restrictions": {k: v.to_dict() for k, v in self.restrictions.items()},
            "accounts": {k: v.to_dict() for k, v in self.accounts.items()},
            "transfers": list(self.transfers),
            "hedges": {k: v.to_dict() for k, v in self.hedges.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IntlFinanceMarket":
        mkt = cls(
            usd_rates={k: rate(v) for k, v in data.get("usd_rates", {"USD": "1"}).items()},
            rate_history={k: list(v) for k, v in data.get("rate_history", {}).items()},
        )
        for k, v in data.get("restrictions", {}).items():
            mkt.restrictions[k] = FXRestriction.from_dict(v)
        for k, v in data.get("accounts", {}).items():
            mkt.accounts[k] = MultiCurrencyAccount.from_dict(v)
        mkt.transfers = list(data.get("transfers", []))
        for k, v in data.get("hedges", {}).items():
            mkt.hedges[k] = FXHedgeContract.from_dict(v)
        return mkt
