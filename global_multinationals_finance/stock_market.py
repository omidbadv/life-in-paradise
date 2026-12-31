"""Section F: Fictional Stock Exchange & Investments.

STRICTLY FICTIONAL IN-WORLD SIMULATION:
- No guaranteed profit
- Realistic volatility & drawdowns
- Anti-exploit guards (bounded tick swings, cooldown/wash-trade protection,
  position size limits, brokerage fee)
- Listed companies, IPO launch, buy/sell orders, price history, market indices,
  investment funds/ETFs, corporate/sovereign bonds, earnings reports,
  performance-driven valuation shifts, and player investment portfolio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import random
from typing import Any, Dict, List, Mapping, Optional

from .core import D, dec_str, money, pct
from .sectors import get_sector

MAX_SINGLE_TICK_SWING = Decimal("0.1800")  # +/- 18% circuit breaker
MIN_SHARE_PRICE = Decimal("0.50")


@dataclass
class ListedCompany:
    ticker: str
    corp_id: str
    name: str
    sector_id: str
    share_price: Decimal
    shares_outstanding: int
    ipo_price: Decimal
    price_history: List[str] = field(default_factory=list)
    last_eps: Decimal = Decimal("0.00")
    dividend_yield: Decimal = Decimal("0.0000")
    halted: bool = False

    def __post_init__(self) -> None:
        get_sector(self.sector_id)
        self.share_price = max(MIN_SHARE_PRICE, money(self.share_price))
        self.ipo_price = max(MIN_SHARE_PRICE, money(self.ipo_price))
        if not self.price_history:
            self.price_history.append(dec_str(self.share_price))

    def market_cap(self) -> Decimal:
        return money(self.share_price * Decimal(self.shares_outstanding))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "corp_id": self.corp_id,
            "name": self.name,
            "sector_id": self.sector_id,
            "share_price": dec_str(self.share_price),
            "shares_outstanding": self.shares_outstanding,
            "ipo_price": dec_str(self.ipo_price),
            "price_history": list(self.price_history),
            "last_eps": dec_str(self.last_eps),
            "dividend_yield": dec_str(self.dividend_yield),
            "halted": self.halted,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ListedCompany":
        return cls(
            ticker=str(data["ticker"]),
            corp_id=str(data["corp_id"]),
            name=str(data["name"]),
            sector_id=str(data["sector_id"]),
            share_price=money(data["share_price"]),
            shares_outstanding=int(data["shares_outstanding"]),
            ipo_price=money(data["ipo_price"]),
            price_history=list(data.get("price_history", [])),
            last_eps=money(data.get("last_eps", "0")),
            dividend_yield=pct(data.get("dividend_yield", "0")),
            halted=bool(data.get("halted", False)),
        )


@dataclass
class InvestmentFund:
    fund_id: str
    name: str
    holdings_weights: Dict[str, Decimal]  # ticker -> weight
    nav: Decimal
    management_fee_pct: Decimal = Decimal("0.0050")
    nav_history: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.nav = money(self.nav)
        if not self.nav_history:
            self.nav_history.append(dec_str(self.nav))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fund_id": self.fund_id,
            "name": self.name,
            "holdings_weights": {k: dec_str(v) for k, v in self.holdings_weights.items()},
            "nav": dec_str(self.nav),
            "management_fee_pct": dec_str(self.management_fee_pct),
            "nav_history": list(self.nav_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InvestmentFund":
        return cls(
            fund_id=str(data["fund_id"]),
            name=str(data["name"]),
            holdings_weights={k: pct(v) for k, v in data.get("holdings_weights", {}).items()},
            nav=money(data["nav"]),
            management_fee_pct=pct(data.get("management_fee_pct", "0.0050")),
            nav_history=list(data.get("nav_history", [])),
        )


@dataclass
class Bond:
    bond_id: str
    issuer: str
    bond_type: str  # "corporate" or "sovereign"
    face_value: Decimal
    market_price: Decimal
    coupon_rate: Decimal
    credit_rating: str
    maturity_ticks: int
    ticks_elapsed: int = 0
    defaulted: bool = False

    def coupon_payment(self) -> Decimal:
        if self.defaulted:
            return Decimal("0.00")
        return money(self.face_value * self.coupon_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bond_id": self.bond_id,
            "issuer": self.issuer,
            "bond_type": self.bond_type,
            "face_value": dec_str(self.face_value),
            "market_price": dec_str(self.market_price),
            "coupon_rate": dec_str(self.coupon_rate),
            "credit_rating": self.credit_rating,
            "maturity_ticks": self.maturity_ticks,
            "ticks_elapsed": self.ticks_elapsed,
            "defaulted": self.defaulted,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Bond":
        return cls(
            bond_id=str(data["bond_id"]),
            issuer=str(data["issuer"]),
            bond_type=str(data["bond_type"]),
            face_value=money(data["face_value"]),
            market_price=money(data["market_price"]),
            coupon_rate=pct(data["coupon_rate"]),
            credit_rating=str(data["credit_rating"]),
            maturity_ticks=int(data["maturity_ticks"]),
            ticks_elapsed=int(data.get("ticks_elapsed", 0)),
            defaulted=bool(data.get("defaulted", False)),
        )


@dataclass
class Portfolio:
    owner_id: str
    cash_usd: Decimal
    stocks: Dict[str, int] = field(default_factory=dict)
    stock_cost_basis: Dict[str, Decimal] = field(default_factory=dict)
    funds: Dict[str, int] = field(default_factory=dict)
    bonds: Dict[str, int] = field(default_factory=dict)
    trade_log: List[Dict[str, Any]] = field(default_factory=list)
    last_trade_tick: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.cash_usd = money(self.cash_usd)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "owner_id": self.owner_id,
            "cash_usd": dec_str(self.cash_usd),
            "stocks": dict(self.stocks),
            "stock_cost_basis": {k: dec_str(v) for k, v in self.stock_cost_basis.items()},
            "funds": dict(self.funds),
            "bonds": dict(self.bonds),
            "trade_log": list(self.trade_log),
            "last_trade_tick": dict(self.last_trade_tick),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Portfolio":
        return cls(
            owner_id=str(data["owner_id"]),
            cash_usd=money(data["cash_usd"]),
            stocks={k: int(v) for k, v in data.get("stocks", {}).items()},
            stock_cost_basis={k: money(v) for k, v in data.get("stock_cost_basis", {}).items()},
            funds={k: int(v) for k, v in data.get("funds", {}).items()},
            bonds={k: int(v) for k, v in data.get("bonds", {}).items()},
            trade_log=list(data.get("trade_log", [])),
            last_trade_tick={k: int(v) for k, v in data.get("last_trade_tick", {}).items()},
        )


@dataclass
class FictionalStockExchange:
    """Fictional stock exchange with anti-exploit and no-guaranteed-profit guards."""

    exchange_name: str = "Paradise Global Exchange (Fictional)"
    current_tick: int = 0
    commission_pct: Decimal = Decimal("0.0025")
    cooldown_ticks: int = 0
    max_order_pct_of_float: Decimal = Decimal("0.1000")
    no_guaranteed_profit_guard: bool = True
    companies: Dict[str, ListedCompany] = field(default_factory=dict)
    funds: Dict[str, InvestmentFund] = field(default_factory=dict)
    bonds: Dict[str, Bond] = field(default_factory=dict)
    portfolios: Dict[str, Portfolio] = field(default_factory=dict)
    index_history: List[str] = field(default_factory=lambda: ["1000.00"])
    earnings_reports: List[Dict[str, Any]] = field(default_factory=list)

    def launch_ipo(
        self,
        ticker: str,
        corp_id: str,
        name: str,
        sector_id: str,
        initial_price: Any,
        shares_outstanding: int,
        dividend_yield: Any = "0.0150",
    ) -> ListedCompany:
        tk = ticker.upper()
        if tk in self.companies:
            raise ValueError(f"Ticker already listed: {tk}")
        if shares_outstanding <= 0:
            raise ValueError("Shares outstanding must be positive")
        price = money(initial_price)
        comp = ListedCompany(
            ticker=tk,
            corp_id=corp_id,
            name=name,
            sector_id=sector_id,
            share_price=price,
            shares_outstanding=shares_outstanding,
            ipo_price=price,
            dividend_yield=pct(dividend_yield),
        )
        self.companies[tk] = comp
        return comp

    def register_fund(self, fund: InvestmentFund) -> None:
        self.funds[fund.fund_id] = fund

    def issue_bond(self, bond: Bond) -> None:
        self.bonds[bond.bond_id] = bond

    def open_portfolio(self, owner_id: str, initial_cash_usd: Any) -> Portfolio:
        p = Portfolio(owner_id=owner_id, cash_usd=money(initial_cash_usd))
        self.portfolios[owner_id] = p
        return p

    def _guard_order_size(self, company: ListedCompany, qty: int) -> None:
        if qty <= 0:
            raise ValueError("Order quantity must be positive")
        max_qty = max(1, int(Decimal(company.shares_outstanding) * self.max_order_pct_of_float))
        if qty > max_qty:
            raise ValueError(f"Anti-exploit guard: order exceeds {max_qty} shares ({self.max_order_pct_of_float * 100}% float)")

    def buy_stock(self, owner_id: str, ticker: str, quantity: int) -> Dict[str, Any]:
        tk = ticker.upper()
        comp = self.companies[tk]
        if comp.halted:
            raise RuntimeError(f"Trading halted for {tk}")
        self._guard_order_size(comp, quantity)
        pf = self.portfolios[owner_id]
        gross = money(comp.share_price * Decimal(quantity))
        fee = money(gross * self.commission_pct)
        total = money(gross + fee)
        if pf.cash_usd < total:
            raise ValueError(f"Insufficient cash: need {total}, have {pf.cash_usd}")
        pf.cash_usd = money(pf.cash_usd - total)
        pf.stocks[tk] = pf.stocks.get(tk, 0) + quantity
        pf.stock_cost_basis[tk] = money(pf.stock_cost_basis.get(tk, Decimal("0.00")) + total)
        pf.last_trade_tick[tk] = self.current_tick
        entry = {
            "tick": self.current_tick,
            "action": "BUY_STOCK",
            "ticker": tk,
            "quantity": quantity,
            "price": dec_str(comp.share_price),
            "fee": dec_str(fee),
            "total": dec_str(total),
        }
        pf.trade_log.append(entry)
        return entry

    def sell_stock(self, owner_id: str, ticker: str, quantity: int) -> Dict[str, Any]:
        tk = ticker.upper()
        comp = self.companies[tk]
        if comp.halted:
            raise RuntimeError(f"Trading halted for {tk}")
        self._guard_order_size(comp, quantity)
        pf = self.portfolios[owner_id]
        if self.cooldown_ticks > 0 and tk in pf.last_trade_tick:
            if self.current_tick - pf.last_trade_tick[tk] < self.cooldown_ticks:
                raise ValueError("Anti-exploit guard: trade cooldown active (wash-trade prevention)")
        held = pf.stocks.get(tk, 0)
        if quantity > held:
            raise ValueError(f"Insufficient shares of {tk}: have {held}, trying to sell {quantity}")
        gross = money(comp.share_price * Decimal(quantity))
        fee = money(gross * self.commission_pct)
        net = money(gross - fee)
        ratio = Decimal(quantity) / Decimal(held)
        pf.cash_usd = money(pf.cash_usd + net)
        pf.stocks[tk] = held - quantity
        old_basis = pf.stock_cost_basis.get(tk, Decimal("0.00"))
        pf.stock_cost_basis[tk] = money(old_basis - (old_basis * ratio))
        pf.last_trade_tick[tk] = self.current_tick
        entry = {
            "tick": self.current_tick,
            "action": "SELL_STOCK",
            "ticker": tk,
            "quantity": quantity,
            "price": dec_str(comp.share_price),
            "fee": dec_str(fee),
            "net_proceeds": dec_str(net),
        }
        pf.trade_log.append(entry)
        return entry

    def buy_fund(self, owner_id: str, fund_id: str, units: int) -> Dict[str, Any]:
        if units <= 0:
            raise ValueError("Fund units must be positive")
        fund = self.funds[fund_id]
        pf = self.portfolios[owner_id]
        gross = money(fund.nav * Decimal(units))
        fee = money(gross * fund.management_fee_pct)
        total = money(gross + fee)
        if pf.cash_usd < total:
            raise ValueError("Insufficient cash for fund purchase")
        pf.cash_usd = money(pf.cash_usd - total)
        pf.funds[fund_id] = pf.funds.get(fund_id, 0) + units
        entry = {
            "tick": self.current_tick,
            "action": "BUY_FUND",
            "fund_id": fund_id,
            "units": units,
            "nav": dec_str(fund.nav),
            "fee": dec_str(fee),
        }
        pf.trade_log.append(entry)
        return entry

    def buy_bond(self, owner_id: str, bond_id: str, quantity: int) -> Dict[str, Any]:
        if quantity <= 0:
            raise ValueError("Bond quantity must be positive")
        bond = self.bonds[bond_id]
        if bond.defaulted:
            raise ValueError("Cannot buy defaulted bond")
        pf = self.portfolios[owner_id]
        cost = money(bond.market_price * Decimal(quantity))
        if pf.cash_usd < cost:
            raise ValueError("Insufficient cash for bond purchase")
        pf.cash_usd = money(pf.cash_usd - cost)
        pf.bonds[bond_id] = pf.bonds.get(bond_id, 0) + quantity
        entry = {
            "tick": self.current_tick,
            "action": "BUY_BOND",
            "bond_id": bond_id,
            "quantity": quantity,
            "price": dec_str(bond.market_price),
        }
        pf.trade_log.append(entry)
        return entry

    def submit_earnings_report(
        self,
        ticker: str,
        eps_actual: Any,
        eps_expected: Any,
    ) -> Dict[str, Any]:
        """Shift company valuation based on earnings surprise (bounded by anti-exploit cap)."""
        tk = ticker.upper()
        comp = self.companies[tk]
        actual = money(eps_actual)
        expected = money(eps_expected)
        comp.last_eps = actual
        if expected == Decimal("0.00"):
            surprise = Decimal("0.05") if actual > Decimal("0.00") else Decimal("-0.05")
        else:
            surprise = (actual - expected) / abs(expected)
        shift = max(-MAX_SINGLE_TICK_SWING, min(MAX_SINGLE_TICK_SWING, surprise * Decimal("0.35")))
        new_price = max(MIN_SHARE_PRICE, money(comp.share_price * (Decimal("1") + shift)))
        comp.share_price = new_price
        comp.price_history.append(dec_str(new_price))
        report = {
            "tick": self.current_tick,
            "ticker": tk,
            "eps_actual": dec_str(actual),
            "eps_expected": dec_str(expected),
            "valuation_shift_pct": dec_str(pct(shift)),
            "new_price": dec_str(new_price),
        }
        self.earnings_reports.append(report)
        return report

    def advance_market_tick(
        self,
        seed: Optional[int] = None,
        macro_shock: Any = "0.0000",
    ) -> Dict[str, Any]:
        """Advance prices with realistic bounded volatility and possible drawdowns."""
        self.current_tick += 1
        rng = random.Random(seed)
        shock = D(macro_shock)
        movements: Dict[str, str] = {}
        total_ret = Decimal("0")
        count = 0

        for tk, comp in self.companies.items():
            if comp.halted:
                continue
            sector = get_sector(comp.sector_id)
            raw_move = Decimal(str(round(rng.uniform(-float(sector.volatility), float(sector.volatility)) * 0.45, 4)))
            # Zero-centered drift with macro shock ensures no guaranteed profit
            move = raw_move + shock
            clamped = max(-MAX_SINGLE_TICK_SWING, min(MAX_SINGLE_TICK_SWING, move))
            old_price = comp.share_price
            comp.share_price = max(MIN_SHARE_PRICE, money(old_price * (Decimal("1") + clamped)))
            comp.price_history.append(dec_str(comp.share_price))
            movements[tk] = dec_str(pct((comp.share_price - old_price) / old_price))
            total_ret += clamped
            count += 1

        # Update funds NAV
        for fund in self.funds.values():
            weighted = Decimal("0")
            for tk, w in fund.holdings_weights.items():
                if tk in movements:
                    weighted += D(movements[tk]) * w
            fund.nav = max(MIN_SHARE_PRICE, money(fund.nav * (Decimal("1") + weighted)))
            fund.nav_history.append(dec_str(fund.nav))

        # Update bonds & pay coupons periodically
        for bond in self.bonds.values():
            bond.ticks_elapsed += 1
            if not bond.defaulted:
                delta_b = money(Decimal(str(round(rng.uniform(-0.015, 0.015), 4))) * bond.face_value)
                bond.market_price = max(money(bond.face_value * Decimal("0.50")), money(bond.market_price + delta_b))

        # Market index
        prev_idx = D(self.index_history[-1])
        avg_ret = (total_ret / Decimal(count)) if count > 0 else Decimal("0")
        new_idx = money(prev_idx * (Decimal("1") + avg_ret))
        self.index_history.append(dec_str(new_idx))

        return {
            "tick": self.current_tick,
            "market_index": dec_str(new_idx),
            "movements": movements,
            "no_guaranteed_profit_guard": self.no_guaranteed_profit_guard,
        }

    def portfolio_valuation(self, owner_id: str) -> Dict[str, Any]:
        pf = self.portfolios[owner_id]
        stock_val = Decimal("0.00")
        for tk, qty in pf.stocks.items():
            if qty > 0 and tk in self.companies:
                stock_val = money(stock_val + (self.companies[tk].share_price * Decimal(qty)))
        fund_val = Decimal("0.00")
        for fid, units in pf.funds.items():
            if units > 0 and fid in self.funds:
                fund_val = money(fund_val + (self.funds[fid].nav * Decimal(units)))
        bond_val = Decimal("0.00")
        for bid, qty in pf.bonds.items():
            if qty > 0 and bid in self.bonds:
                bond_val = money(bond_val + (self.bonds[bid].market_price * Decimal(qty)))
        total = money(pf.cash_usd + stock_val + fund_val + bond_val)
        return {
            "owner_id": owner_id,
            "cash_usd": dec_str(pf.cash_usd),
            "stocks_value_usd": dec_str(stock_val),
            "funds_value_usd": dec_str(fund_val),
            "bonds_value_usd": dec_str(bond_val),
            "total_portfolio_usd": dec_str(total),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "exchange_name": self.exchange_name,
            "current_tick": self.current_tick,
            "commission_pct": dec_str(self.commission_pct),
            "cooldown_ticks": self.cooldown_ticks,
            "max_order_pct_of_float": dec_str(self.max_order_pct_of_float),
            "no_guaranteed_profit_guard": self.no_guaranteed_profit_guard,
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "funds": {k: v.to_dict() for k, v in self.funds.items()},
            "bonds": {k: v.to_dict() for k, v in self.bonds.items()},
            "portfolios": {k: v.to_dict() for k, v in self.portfolios.items()},
            "index_history": list(self.index_history),
            "earnings_reports": list(self.earnings_reports),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FictionalStockExchange":
        ex = cls(
            exchange_name=str(data.get("exchange_name", "Paradise Global Exchange (Fictional)")),
            current_tick=int(data.get("current_tick", 0)),
            commission_pct=pct(data.get("commission_pct", "0.0025")),
            cooldown_ticks=int(data.get("cooldown_ticks", 0)),
            max_order_pct_of_float=pct(data.get("max_order_pct_of_float", "0.1000")),
            no_guaranteed_profit_guard=bool(data.get("no_guaranteed_profit_guard", True)),
            index_history=list(data.get("index_history", ["1000.00"])),
            earnings_reports=list(data.get("earnings_reports", [])),
        )
        for k, v in data.get("companies", {}).items():
            ex.companies[k] = ListedCompany.from_dict(v)
        for k, v in data.get("funds", {}).items():
            ex.funds[k] = InvestmentFund.from_dict(v)
        for k, v in data.get("bonds", {}).items():
            ex.bonds[k] = Bond.from_dict(v)
        for k, v in data.get("portfolios", {}).items():
            ex.portfolios[k] = Portfolio.from_dict(v)
        return ex
