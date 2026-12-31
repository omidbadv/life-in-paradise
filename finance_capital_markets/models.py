"""Core data models, strict Decimal helpers, enums, and geographic validation.

All monetary values, share prices, par values, fees, dividends, yields, NAVs,
and P&L figures strictly use ``decimal.Decimal``. Passing raw ``float`` values
to :func:`to_decimal` raises ``TypeError`` to prevent floating-point drift.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION = 1

TOTAL_PROVINCES = 500
TOTAL_STATES = 500
PARADISE_PROVINCE_ID = "paradise_province"

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")

MONEY_QUANT = Decimal("0.01")
PRICE_QUANT = Decimal("0.0001")
RATE_QUANT = Decimal("0.000001")


def to_decimal(value: Any, *, field_name: str = "value") -> Decimal:
    """Convert an exact value to Decimal, explicitly rejecting ``float``."""
    if isinstance(value, bool):
        raise TypeError(f"{field_name} cannot be a bool")
    if isinstance(value, float):
        raise TypeError(
            f"{field_name} must not be a float (got {value!r}); use Decimal, int, or str"
        )
    if isinstance(value, Decimal):
        if value.is_nan() or value.is_infinite():
            raise ValueError(f"{field_name} must be finite (got {value!r})")
        return value
    if isinstance(value, (int, str)):
        try:
            d = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Decimal string for {field_name}: {value!r}") from exc
        if d.is_nan() or d.is_infinite():
            raise ValueError(f"{field_name} must be finite (got {d!r})")
        return d
    raise TypeError(
        f"{field_name} must be Decimal, int, or str (got {type(value).__name__})"
    )


def q_money(value: Any, field_name: str = "amount") -> Decimal:
    """Quantize a monetary amount to 2 decimal places (ROUND_HALF_UP)."""
    return to_decimal(value, field_name=field_name).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def q_price(value: Any, field_name: str = "price") -> Decimal:
    """Quantize a share/bond/NAV price to 4 decimal places (ROUND_HALF_UP)."""
    return to_decimal(value, field_name=field_name).quantize(PRICE_QUANT, rounding=ROUND_HALF_UP)


def q_rate(value: Any, field_name: str = "rate") -> Decimal:
    """Quantize a rate/percentage ratio to 6 decimal places (ROUND_HALF_UP)."""
    return to_decimal(value, field_name=field_name).quantize(RATE_QUANT, rounding=ROUND_HALF_UP)


def dec_str(value: Decimal) -> str:
    """Serialize Decimal deterministically as a plain string without scientific notation."""
    if not isinstance(value, Decimal):
        raise TypeError(f"Expected Decimal, got {type(value).__name__}")
    return format(value, "f")


class MarketTier(str, Enum):
    EQUITIES = "equities"
    BONDS = "bonds"
    FUNDS = "funds"


class SessionPhase(str, Enum):
    PRE_OPEN = "pre_open"
    CONTINUOUS = "continuous"
    AUCTION_CLOSING = "auction_closing"
    CLOSED = "closed"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"


class OrderStatus(str, Enum):
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class ListingStatus(str, Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    IPO_OPEN = "ipo_open"
    LISTED = "listed"
    HALTED = "halted"
    DELISTED = "delisted"


class BondIssuerType(str, Enum):
    GOVERNMENT = "government"
    CORPORATE = "corporate"


class FundType(str, Enum):
    EQUITY = "equity"
    BOND = "bond"
    BALANCED = "balanced"
    MONEY_MARKET = "money_market"


class InvestorStrategy(str, Enum):
    PLAYER = "player"
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    GROWTH = "growth"
    INSTITUTIONAL = "institutional"


class CorporateActionType(str, Enum):
    DIVIDEND = "dividend"
    STOCK_SPLIT = "stock_split"
    SHARE_BUYBACK = "share_buyback"
    DELISTING = "delisting"


class NewsCategory(str, Enum):
    EARNINGS = "earnings"
    IPO = "ipo"
    HALT = "halt"
    RESUMPTION = "resumption"
    DIVIDEND = "dividend"
    RATE_IMPACT = "rate_impact"
    BOND_ISSUANCE = "bond_issuance"
    CORPORATE_ACTION = "corporate_action"
    MACRO = "macro"


@dataclass(frozen=True)
class GeoRef:
    """Geographic link compatible with 500 provinces + 500 states + Paradise Province."""

    country_code: str
    province_id: Optional[str] = None
    state_id: Optional[str] = None
    is_paradise_province: bool = False

    def __post_init__(self) -> None:
        if not self.country_code or not self.country_code.strip():
            raise ValueError("country_code is required")
        if self.is_paradise_province:
            if self.province_id not in (None, PARADISE_PROVINCE_ID):
                raise ValueError(
                    f"Paradise Province links must use province_id={PARADISE_PROVINCE_ID!r} or None"
                )
        elif self.province_id is not None:
            _validate_indexed_geo(self.province_id, "province_", TOTAL_PROVINCES, "province_id")
        if self.state_id is not None:
            _validate_indexed_geo(self.state_id, "state_", TOTAL_STATES, "state_id")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "country_code": self.country_code,
            "province_id": self.province_id,
            "state_id": self.state_id,
            "is_paradise_province": self.is_paradise_province,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeoRef":
        return cls(
            country_code=data["country_code"],
            province_id=data.get("province_id"),
            state_id=data.get("state_id"),
            is_paradise_province=bool(data.get("is_paradise_province", False)),
        )


def _validate_indexed_geo(value: str, prefix: str, maximum: int, field_name: str) -> None:
    if value == PARADISE_PROVINCE_ID and field_name == "province_id":
        return
    if not value.startswith(prefix):
        raise ValueError(f"{field_name} must start with {prefix!r} (got {value!r})")
    raw_num = value[len(prefix):]
    if not raw_num.isdigit():
        raise ValueError(f"{field_name} must end with digits 1..{maximum} (got {value!r})")
    idx = int(raw_num)
    if not (1 <= idx <= maximum):
        raise ValueError(f"{field_name} index out of range 1..{maximum} (got {idx})")


@dataclass
class Regulator:
    regulator_id: str
    name_en: str
    name_fa: str
    geo: GeoRef
    fee_rate: Decimal = Decimal("0.000200")  # 2 bps
    min_paid_in_capital: Decimal = Decimal("1000000.00")
    min_free_float_ratio: Decimal = Decimal("0.150000")
    circuit_breaker_drop_pct: Decimal = Decimal("0.070000")  # 7% drop triggers halt
    price_band_pct: Decimal = Decimal("0.100000")  # +/-10% daily price band

    def __post_init__(self) -> None:
        self.fee_rate = q_rate(self.fee_rate, "fee_rate")
        self.min_paid_in_capital = q_money(self.min_paid_in_capital, "min_paid_in_capital")
        self.min_free_float_ratio = q_rate(self.min_free_float_ratio, "min_free_float_ratio")
        self.circuit_breaker_drop_pct = q_rate(
            self.circuit_breaker_drop_pct, "circuit_breaker_drop_pct"
        )
        self.price_band_pct = q_rate(self.price_band_pct, "price_band_pct")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "regulator_id": self.regulator_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "geo": self.geo.to_dict(),
            "fee_rate": dec_str(self.fee_rate),
            "min_paid_in_capital": dec_str(self.min_paid_in_capital),
            "min_free_float_ratio": dec_str(self.min_free_float_ratio),
            "circuit_breaker_drop_pct": dec_str(self.circuit_breaker_drop_pct),
            "price_band_pct": dec_str(self.price_band_pct),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Regulator":
        return cls(
            regulator_id=data["regulator_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            geo=GeoRef.from_dict(data["geo"]),
            fee_rate=to_decimal(data["fee_rate"], field_name="fee_rate"),
            min_paid_in_capital=to_decimal(data["min_paid_in_capital"], field_name="min_paid_in_capital"),
            min_free_float_ratio=to_decimal(data["min_free_float_ratio"], field_name="min_free_float_ratio"),
            circuit_breaker_drop_pct=to_decimal(
                data["circuit_breaker_drop_pct"], field_name="circuit_breaker_drop_pct"
            ),
            price_band_pct=to_decimal(data["price_band_pct"], field_name="price_band_pct"),
        )


@dataclass
class TradingSchedule:
    business_days: Tuple[int, ...] = (0, 1, 2, 3, 4)  # Mon=0 .. Fri=4
    pre_open_start: str = "08:30"
    continuous_start: str = "09:00"
    auction_closing_start: str = "15:30"
    market_close: str = "16:00"
    holidays: List[str] = field(default_factory=list)  # ISO YYYY-MM-DD

    def phase_at(self, current_date: date, current_time: time) -> SessionPhase:
        if current_date.weekday() not in self.business_days:
            return SessionPhase.CLOSED
        if current_date.isoformat() in self.holidays:
            return SessionPhase.CLOSED
        t_str = current_time.strftime("%H:%M")
        if self.pre_open_start <= t_str < self.continuous_start:
            return SessionPhase.PRE_OPEN
        if self.continuous_start <= t_str < self.auction_closing_start:
            return SessionPhase.CONTINUOUS
        if self.auction_closing_start <= t_str < self.market_close:
            return SessionPhase.AUCTION_CLOSING
        return SessionPhase.CLOSED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "business_days": list(self.business_days),
            "pre_open_start": self.pre_open_start,
            "continuous_start": self.continuous_start,
            "auction_closing_start": self.auction_closing_start,
            "market_close": self.market_close,
            "holidays": list(self.holidays),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradingSchedule":
        return cls(
            business_days=tuple(int(d) for d in data["business_days"]),
            pre_open_start=data["pre_open_start"],
            continuous_start=data["continuous_start"],
            auction_closing_start=data["auction_closing_start"],
            market_close=data["market_close"],
            holidays=list(data.get("holidays", [])),
        )


@dataclass
class Exchange:
    exchange_id: str
    code: str
    name_en: str
    name_fa: str
    currency_code: str
    regulator_id: str
    geo: GeoRef
    tiers: List[MarketTier] = field(
        default_factory=lambda: [MarketTier.EQUITIES, MarketTier.BONDS, MarketTier.FUNDS]
    )
    schedule: TradingSchedule = field(default_factory=TradingSchedule)
    fee_rate: Decimal = Decimal("0.000500")  # 5 bps
    halted: bool = False
    halt_reason_en: str = ""
    halt_reason_fa: str = ""

    def __post_init__(self) -> None:
        self.fee_rate = q_rate(self.fee_rate, "fee_rate")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "exchange_id": self.exchange_id,
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "currency_code": self.currency_code,
            "regulator_id": self.regulator_id,
            "geo": self.geo.to_dict(),
            "tiers": [t.value for t in self.tiers],
            "schedule": self.schedule.to_dict(),
            "fee_rate": dec_str(self.fee_rate),
            "halted": self.halted,
            "halt_reason_en": self.halt_reason_en,
            "halt_reason_fa": self.halt_reason_fa,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Exchange":
        return cls(
            exchange_id=data["exchange_id"],
            code=data["code"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            currency_code=data["currency_code"],
            regulator_id=data["regulator_id"],
            geo=GeoRef.from_dict(data["geo"]),
            tiers=[MarketTier(t) for t in data["tiers"]],
            schedule=TradingSchedule.from_dict(data["schedule"]),
            fee_rate=to_decimal(data["fee_rate"], field_name="fee_rate"),
            halted=bool(data.get("halted", False)),
            halt_reason_en=data.get("halt_reason_en", ""),
            halt_reason_fa=data.get("halt_reason_fa", ""),
        )


@dataclass
class Broker:
    broker_id: str
    license_number: str
    name_en: str
    name_fa: str
    regulator_id: str
    exchange_ids: List[str]
    settlement_account_id: str
    commission_rate: Decimal = Decimal("0.001500")  # 15 bps
    min_commission: Decimal = Decimal("1.00")
    active: bool = True

    def __post_init__(self) -> None:
        self.commission_rate = q_rate(self.commission_rate, "commission_rate")
        self.min_commission = q_money(self.min_commission, "min_commission")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "broker_id": self.broker_id,
            "license_number": self.license_number,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "regulator_id": self.regulator_id,
            "exchange_ids": list(self.exchange_ids),
            "settlement_account_id": self.settlement_account_id,
            "commission_rate": dec_str(self.commission_rate),
            "min_commission": dec_str(self.min_commission),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Broker":
        return cls(
            broker_id=data["broker_id"],
            license_number=data["license_number"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            regulator_id=data["regulator_id"],
            exchange_ids=list(data["exchange_ids"]),
            settlement_account_id=data["settlement_account_id"],
            commission_rate=to_decimal(data["commission_rate"], field_name="commission_rate"),
            min_commission=to_decimal(data["min_commission"], field_name="min_commission"),
            active=bool(data.get("active", True)),
        )


@dataclass
class Company:
    company_id: str
    name_en: str
    name_fa: str
    sector_en: str
    sector_fa: str
    geo: GeoRef
    enterprise_value: Decimal
    assets: Decimal
    revenue: Decimal
    expenses: Decimal
    debt: Decimal
    paid_in_capital: Decimal
    treasury_shares: int = 0

    def __post_init__(self) -> None:
        self.enterprise_value = q_money(self.enterprise_value, "enterprise_value")
        self.assets = q_money(self.assets, "assets")
        self.revenue = q_money(self.revenue, "revenue")
        self.expenses = q_money(self.expenses, "expenses")
        self.debt = q_money(self.debt, "debt")
        self.paid_in_capital = q_money(self.paid_in_capital, "paid_in_capital")

    @property
    def profit(self) -> Decimal:
        return q_money(self.revenue - self.expenses, "profit")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "sector_en": self.sector_en,
            "sector_fa": self.sector_fa,
            "geo": self.geo.to_dict(),
            "enterprise_value": dec_str(self.enterprise_value),
            "assets": dec_str(self.assets),
            "revenue": dec_str(self.revenue),
            "expenses": dec_str(self.expenses),
            "debt": dec_str(self.debt),
            "paid_in_capital": dec_str(self.paid_in_capital),
            "treasury_shares": self.treasury_shares,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Company":
        return cls(
            company_id=data["company_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            sector_en=data["sector_en"],
            sector_fa=data["sector_fa"],
            geo=GeoRef.from_dict(data["geo"]),
            enterprise_value=to_decimal(data["enterprise_value"], field_name="enterprise_value"),
            assets=to_decimal(data["assets"], field_name="assets"),
            revenue=to_decimal(data["revenue"], field_name="revenue"),
            expenses=to_decimal(data["expenses"], field_name="expenses"),
            debt=to_decimal(data["debt"], field_name="debt"),
            paid_in_capital=to_decimal(data["paid_in_capital"], field_name="paid_in_capital"),
            treasury_shares=int(data.get("treasury_shares", 0)),
        )


@dataclass
class EquityListing:
    ticker: str
    company_id: str
    exchange_id: str
    currency_code: str
    par_value: Decimal
    total_shares_outstanding: int
    free_float_shares: int
    reference_price: Decimal
    last_price: Decimal
    status: ListingStatus = ListingStatus.DRAFT
    halt_reason_en: str = ""
    halt_reason_fa: str = ""
    ipo_price: Optional[Decimal] = None
    price_history: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.ticker = self.ticker.upper().strip()
        self.par_value = q_price(self.par_value, "par_value")
        self.reference_price = q_price(self.reference_price, "reference_price")
        self.last_price = q_price(self.last_price, "last_price")
        if self.ipo_price is not None:
            self.ipo_price = q_price(self.ipo_price, "ipo_price")
        if self.total_shares_outstanding < 0:
            raise ValueError("total_shares_outstanding cannot be negative")
        if self.free_float_shares < 0 or self.free_float_shares > self.total_shares_outstanding:
            raise ValueError("free_float_shares must be between 0 and total_shares_outstanding")

    @property
    def market_cap(self) -> Decimal:
        return q_money(self.last_price * Decimal(self.total_shares_outstanding), "market_cap")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "company_id": self.company_id,
            "exchange_id": self.exchange_id,
            "currency_code": self.currency_code,
            "par_value": dec_str(self.par_value),
            "total_shares_outstanding": self.total_shares_outstanding,
            "free_float_shares": self.free_float_shares,
            "reference_price": dec_str(self.reference_price),
            "last_price": dec_str(self.last_price),
            "status": self.status.value,
            "halt_reason_en": self.halt_reason_en,
            "halt_reason_fa": self.halt_reason_fa,
            "ipo_price": dec_str(self.ipo_price) if self.ipo_price is not None else None,
            "price_history": list(self.price_history),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquityListing":
        return cls(
            ticker=data["ticker"],
            company_id=data["company_id"],
            exchange_id=data["exchange_id"],
            currency_code=data["currency_code"],
            par_value=to_decimal(data["par_value"], field_name="par_value"),
            total_shares_outstanding=int(data["total_shares_outstanding"]),
            free_float_shares=int(data["free_float_shares"]),
            reference_price=to_decimal(data["reference_price"], field_name="reference_price"),
            last_price=to_decimal(data["last_price"], field_name="last_price"),
            status=ListingStatus(data["status"]),
            halt_reason_en=data.get("halt_reason_en", ""),
            halt_reason_fa=data.get("halt_reason_fa", ""),
            ipo_price=to_decimal(data["ipo_price"], field_name="ipo_price")
            if data.get("ipo_price") is not None
            else None,
            price_history=list(data.get("price_history", [])),
        )


@dataclass
class CorporateActionRecord:
    action_id: str
    ticker: str
    action_type: CorporateActionType
    ex_date: str
    summary_en: str
    summary_fa: str
    amount_per_share: Decimal = ZERO
    split_ratio_numerator: int = 1
    split_ratio_denominator: int = 1
    shares_affected: int = 0

    def __post_init__(self) -> None:
        self.amount_per_share = q_price(self.amount_per_share, "amount_per_share")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_id": self.action_id,
            "ticker": self.ticker,
            "action_type": self.action_type.value,
            "ex_date": self.ex_date,
            "summary_en": self.summary_en,
            "summary_fa": self.summary_fa,
            "amount_per_share": dec_str(self.amount_per_share),
            "split_ratio_numerator": self.split_ratio_numerator,
            "split_ratio_denominator": self.split_ratio_denominator,
            "shares_affected": self.shares_affected,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CorporateActionRecord":
        return cls(
            action_id=data["action_id"],
            ticker=data["ticker"],
            action_type=CorporateActionType(data["action_type"]),
            ex_date=data["ex_date"],
            summary_en=data["summary_en"],
            summary_fa=data["summary_fa"],
            amount_per_share=to_decimal(data["amount_per_share"], field_name="amount_per_share"),
            split_ratio_numerator=int(data.get("split_ratio_numerator", 1)),
            split_ratio_denominator=int(data.get("split_ratio_denominator", 1)),
            shares_affected=int(data.get("shares_affected", 0)),
        )


@dataclass
class Bond:
    bond_id: str
    symbol: str
    name_en: str
    name_fa: str
    issuer_type: BondIssuerType
    issuer_name_en: str
    issuer_name_fa: str
    exchange_id: str
    currency_code: str
    face_value: Decimal
    market_price: Decimal
    coupon_rate: Decimal  # annual ratio, e.g. 0.085000 = 8.5%
    coupons_per_year: int
    issue_date: str
    maturity_date: str
    credit_rating: str  # fictional ratings e.g. "P-AAA", "P-AA", "P-A", "P-BBB"
    total_units_issued: int
    units_available: int
    redeemed: bool = False
    coupon_dates: List[str] = field(default_factory=list)
    holders: Dict[str, int] = field(default_factory=dict)  # investor_id -> units

    def __post_init__(self) -> None:
        self.face_value = q_money(self.face_value, "face_value")
        self.market_price = q_price(self.market_price, "market_price")
        self.coupon_rate = q_rate(self.coupon_rate, "coupon_rate")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bond_id": self.bond_id,
            "symbol": self.symbol,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "issuer_type": self.issuer_type.value,
            "issuer_name_en": self.issuer_name_en,
            "issuer_name_fa": self.issuer_name_fa,
            "exchange_id": self.exchange_id,
            "currency_code": self.currency_code,
            "face_value": dec_str(self.face_value),
            "market_price": dec_str(self.market_price),
            "coupon_rate": dec_str(self.coupon_rate),
            "coupons_per_year": self.coupons_per_year,
            "issue_date": self.issue_date,
            "maturity_date": self.maturity_date,
            "credit_rating": self.credit_rating,
            "total_units_issued": self.total_units_issued,
            "units_available": self.units_available,
            "redeemed": self.redeemed,
            "coupon_dates": list(self.coupon_dates),
            "holders": dict(self.holders),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Bond":
        return cls(
            bond_id=data["bond_id"],
            symbol=data["symbol"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            issuer_type=BondIssuerType(data["issuer_type"]),
            issuer_name_en=data["issuer_name_en"],
            issuer_name_fa=data["issuer_name_fa"],
            exchange_id=data["exchange_id"],
            currency_code=data["currency_code"],
            face_value=to_decimal(data["face_value"], field_name="face_value"),
            market_price=to_decimal(data["market_price"], field_name="market_price"),
            coupon_rate=to_decimal(data["coupon_rate"], field_name="coupon_rate"),
            coupons_per_year=int(data["coupons_per_year"]),
            issue_date=data["issue_date"],
            maturity_date=data["maturity_date"],
            credit_rating=data["credit_rating"],
            total_units_issued=int(data["total_units_issued"]),
            units_available=int(data["units_available"]),
            redeemed=bool(data.get("redeemed", False)),
            coupon_dates=list(data.get("coupon_dates", [])),
            holders={k: int(v) for k, v in data.get("holders", {}).items()},
        )


@dataclass
class InvestmentFund:
    fund_id: str
    symbol: str
    name_en: str
    name_fa: str
    fund_type: FundType
    exchange_id: str
    currency_code: str
    annual_management_fee_rate: Decimal  # e.g. 0.012000 = 1.2%
    total_units: Decimal
    cash_reserve: Decimal
    equity_holdings: Dict[str, int] = field(default_factory=dict)  # ticker -> shares
    bond_holdings: Dict[str, int] = field(default_factory=dict)  # bond_id -> units
    liabilities: Decimal = ZERO
    unitholders: Dict[str, str] = field(default_factory=dict)  # investor_id -> Decimal str units

    def __post_init__(self) -> None:
        self.annual_management_fee_rate = q_rate(
            self.annual_management_fee_rate, "annual_management_fee_rate"
        )
        self.total_units = q_price(self.total_units, "total_units")
        self.cash_reserve = q_money(self.cash_reserve, "cash_reserve")
        self.liabilities = q_money(self.liabilities, "liabilities")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fund_id": self.fund_id,
            "symbol": self.symbol,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "fund_type": self.fund_type.value,
            "exchange_id": self.exchange_id,
            "currency_code": self.currency_code,
            "annual_management_fee_rate": dec_str(self.annual_management_fee_rate),
            "total_units": dec_str(self.total_units),
            "cash_reserve": dec_str(self.cash_reserve),
            "equity_holdings": dict(self.equity_holdings),
            "bond_holdings": dict(self.bond_holdings),
            "liabilities": dec_str(self.liabilities),
            "unitholders": dict(self.unitholders),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InvestmentFund":
        return cls(
            fund_id=data["fund_id"],
            symbol=data["symbol"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            fund_type=FundType(data["fund_type"]),
            exchange_id=data["exchange_id"],
            currency_code=data["currency_code"],
            annual_management_fee_rate=to_decimal(
                data["annual_management_fee_rate"], field_name="annual_management_fee_rate"
            ),
            total_units=to_decimal(data["total_units"], field_name="total_units"),
            cash_reserve=to_decimal(data["cash_reserve"], field_name="cash_reserve"),
            equity_holdings={k: int(v) for k, v in data.get("equity_holdings", {}).items()},
            bond_holdings={k: int(v) for k, v in data.get("bond_holdings", {}).items()},
            liabilities=to_decimal(data.get("liabilities", "0.00"), field_name="liabilities"),
            unitholders=dict(data.get("unitholders", {})),
        )


@dataclass
class HoldingPosition:
    ticker: str
    quantity: int = 0
    avg_cost_basis: Decimal = ZERO
    reserved_quantity: int = 0

    def __post_init__(self) -> None:
        self.avg_cost_basis = q_price(self.avg_cost_basis, "avg_cost_basis")

    @property
    def available_quantity(self) -> int:
        return self.quantity - self.reserved_quantity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "quantity": self.quantity,
            "avg_cost_basis": dec_str(self.avg_cost_basis),
            "reserved_quantity": self.reserved_quantity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HoldingPosition":
        return cls(
            ticker=data["ticker"],
            quantity=int(data["quantity"]),
            avg_cost_basis=to_decimal(data["avg_cost_basis"], field_name="avg_cost_basis"),
            reserved_quantity=int(data.get("reserved_quantity", 0)),
        )


@dataclass
class DividendEntry:
    entry_id: str
    ticker: str
    ex_date: str
    shares: int
    dividend_per_share: Decimal
    total_received: Decimal

    def __post_init__(self) -> None:
        self.dividend_per_share = q_price(self.dividend_per_share, "dividend_per_share")
        self.total_received = q_money(self.total_received, "total_received")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "ticker": self.ticker,
            "ex_date": self.ex_date,
            "shares": self.shares,
            "dividend_per_share": dec_str(self.dividend_per_share),
            "total_received": dec_str(self.total_received),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DividendEntry":
        return cls(
            entry_id=data["entry_id"],
            ticker=data["ticker"],
            ex_date=data["ex_date"],
            shares=int(data["shares"]),
            dividend_per_share=to_decimal(data["dividend_per_share"], field_name="dividend_per_share"),
            total_received=to_decimal(data["total_received"], field_name="total_received"),
        )


@dataclass
class InvestorAccount:
    investor_id: str
    name_en: str
    name_fa: str
    strategy: InvestorStrategy
    bank_account_id: str
    broker_id: str
    currency_code: str
    geo: GeoRef
    holdings: Dict[str, HoldingPosition] = field(default_factory=dict)
    realized_pnl: Decimal = ZERO
    dividend_history: List[DividendEntry] = field(default_factory=list)
    reserved_cash: Decimal = ZERO

    def __post_init__(self) -> None:
        self.realized_pnl = q_money(self.realized_pnl, "realized_pnl")
        self.reserved_cash = q_money(self.reserved_cash, "reserved_cash")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "investor_id": self.investor_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "strategy": self.strategy.value,
            "bank_account_id": self.bank_account_id,
            "broker_id": self.broker_id,
            "currency_code": self.currency_code,
            "geo": self.geo.to_dict(),
            "holdings": {k: v.to_dict() for k, v in self.holdings.items()},
            "realized_pnl": dec_str(self.realized_pnl),
            "dividend_history": [d.to_dict() for d in self.dividend_history],
            "reserved_cash": dec_str(self.reserved_cash),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InvestorAccount":
        return cls(
            investor_id=data["investor_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            strategy=InvestorStrategy(data["strategy"]),
            bank_account_id=data["bank_account_id"],
            broker_id=data["broker_id"],
            currency_code=data["currency_code"],
            geo=GeoRef.from_dict(data["geo"]),
            holdings={k: HoldingPosition.from_dict(v) for k, v in data.get("holdings", {}).items()},
            realized_pnl=to_decimal(data.get("realized_pnl", "0.00"), field_name="realized_pnl"),
            dividend_history=[DividendEntry.from_dict(d) for d in data.get("dividend_history", [])],
            reserved_cash=to_decimal(data.get("reserved_cash", "0.00"), field_name="reserved_cash"),
        )


@dataclass
class Order:
    order_id: str
    idempotency_key: str
    investor_id: str
    broker_id: str
    exchange_id: str
    ticker: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    remaining_quantity: int
    limit_price: Optional[Decimal]
    timestamp_seq: int
    status: OrderStatus = OrderStatus.NEW
    expires_on: Optional[str] = None
    reserved_cash: Decimal = ZERO
    rejection_reason: str = ""

    def __post_init__(self) -> None:
        self.ticker = self.ticker.upper().strip()
        if self.limit_price is not None:
            self.limit_price = q_price(self.limit_price, "limit_price")
        self.reserved_cash = q_money(self.reserved_cash, "reserved_cash")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "idempotency_key": self.idempotency_key,
            "investor_id": self.investor_id,
            "broker_id": self.broker_id,
            "exchange_id": self.exchange_id,
            "ticker": self.ticker,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "remaining_quantity": self.remaining_quantity,
            "limit_price": dec_str(self.limit_price) if self.limit_price is not None else None,
            "timestamp_seq": self.timestamp_seq,
            "status": self.status.value,
            "expires_on": self.expires_on,
            "reserved_cash": dec_str(self.reserved_cash),
            "rejection_reason": self.rejection_reason,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        return cls(
            order_id=data["order_id"],
            idempotency_key=data["idempotency_key"],
            investor_id=data["investor_id"],
            broker_id=data["broker_id"],
            exchange_id=data["exchange_id"],
            ticker=data["ticker"],
            side=OrderSide(data["side"]),
            order_type=OrderType(data["order_type"]),
            quantity=int(data["quantity"]),
            remaining_quantity=int(data["remaining_quantity"]),
            limit_price=to_decimal(data["limit_price"], field_name="limit_price")
            if data.get("limit_price") is not None
            else None,
            timestamp_seq=int(data["timestamp_seq"]),
            status=OrderStatus(data["status"]),
            expires_on=data.get("expires_on"),
            reserved_cash=to_decimal(data.get("reserved_cash", "0.00"), field_name="reserved_cash"),
            rejection_reason=data.get("rejection_reason", ""),
        )


@dataclass
class FeeBreakdown:
    broker_commission: Decimal
    exchange_fee: Decimal
    regulator_fee: Decimal
    tax: Decimal = ZERO

    def __post_init__(self) -> None:
        self.broker_commission = q_money(self.broker_commission, "broker_commission")
        self.exchange_fee = q_money(self.exchange_fee, "exchange_fee")
        self.regulator_fee = q_money(self.regulator_fee, "regulator_fee")
        self.tax = q_money(self.tax, "tax")

    @property
    def total(self) -> Decimal:
        return q_money(
            self.broker_commission + self.exchange_fee + self.regulator_fee + self.tax,
            "total_fees",
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "broker_commission": dec_str(self.broker_commission),
            "exchange_fee": dec_str(self.exchange_fee),
            "regulator_fee": dec_str(self.regulator_fee),
            "tax": dec_str(self.tax),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeeBreakdown":
        return cls(
            broker_commission=to_decimal(data["broker_commission"], field_name="broker_commission"),
            exchange_fee=to_decimal(data["exchange_fee"], field_name="exchange_fee"),
            regulator_fee=to_decimal(data["regulator_fee"], field_name="regulator_fee"),
            tax=to_decimal(data.get("tax", "0.00"), field_name="tax"),
        )


@dataclass
class TradeExecution:
    trade_id: str
    exchange_id: str
    ticker: str
    buy_order_id: str
    sell_order_id: str
    buyer_id: str
    seller_id: str
    quantity: int
    execution_price: Decimal
    gross_amount: Decimal
    buyer_fees: FeeBreakdown
    seller_fees: FeeBreakdown
    timestamp_seq: int
    settlement_ref: str

    def __post_init__(self) -> None:
        self.execution_price = q_price(self.execution_price, "execution_price")
        self.gross_amount = q_money(self.gross_amount, "gross_amount")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trade_id": self.trade_id,
            "exchange_id": self.exchange_id,
            "ticker": self.ticker,
            "buy_order_id": self.buy_order_id,
            "sell_order_id": self.sell_order_id,
            "buyer_id": self.buyer_id,
            "seller_id": self.seller_id,
            "quantity": self.quantity,
            "execution_price": dec_str(self.execution_price),
            "gross_amount": dec_str(self.gross_amount),
            "buyer_fees": self.buyer_fees.to_dict(),
            "seller_fees": self.seller_fees.to_dict(),
            "timestamp_seq": self.timestamp_seq,
            "settlement_ref": self.settlement_ref,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradeExecution":
        return cls(
            trade_id=data["trade_id"],
            exchange_id=data["exchange_id"],
            ticker=data["ticker"],
            buy_order_id=data["buy_order_id"],
            sell_order_id=data["sell_order_id"],
            buyer_id=data["buyer_id"],
            seller_id=data["seller_id"],
            quantity=int(data["quantity"]),
            execution_price=to_decimal(data["execution_price"], field_name="execution_price"),
            gross_amount=to_decimal(data["gross_amount"], field_name="gross_amount"),
            buyer_fees=FeeBreakdown.from_dict(data["buyer_fees"]),
            seller_fees=FeeBreakdown.from_dict(data["seller_fees"]),
            timestamp_seq=int(data["timestamp_seq"]),
            settlement_ref=data["settlement_ref"],
        )


@dataclass
class NewsItem:
    news_id: str
    category: NewsCategory
    date_iso: str
    title_en: str
    title_fa: str
    body_en: str
    body_fa: str
    ticker: Optional[str] = None
    exchange_id: Optional[str] = None
    sentiment: Decimal = ZERO  # -1.000000 to +1.000000
    priority: str = "polite"  # "polite" | "assertive"

    def __post_init__(self) -> None:
        self.sentiment = q_rate(self.sentiment, "sentiment")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "news_id": self.news_id,
            "category": self.category.value,
            "date_iso": self.date_iso,
            "title_en": self.title_en,
            "title_fa": self.title_fa,
            "body_en": self.body_en,
            "body_fa": self.body_fa,
            "ticker": self.ticker,
            "exchange_id": self.exchange_id,
            "sentiment": dec_str(self.sentiment),
            "priority": self.priority,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NewsItem":
        return cls(
            news_id=data["news_id"],
            category=NewsCategory(data["category"]),
            date_iso=data["date_iso"],
            title_en=data["title_en"],
            title_fa=data["title_fa"],
            body_en=data["body_en"],
            body_fa=data["body_fa"],
            ticker=data.get("ticker"),
            exchange_id=data.get("exchange_id"),
            sentiment=to_decimal(data.get("sentiment", "0"), field_name="sentiment"),
            priority=data.get("priority", "polite"),
        )
