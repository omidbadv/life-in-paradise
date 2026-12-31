"""Section 1: Fictional Currency Model, Denominations, FX Engine & Value Adapters.

All currencies defined here are strictly fictional in-world game currencies for
`omidbadv/life-in-paradise` — NOT real currencies or financial advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Any, Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

from .common import (
    DecimalLike,
    HUNDRED,
    ONE,
    SCHEMA_VERSION,
    ZERO,
    allocate_exact,
    dec_to_str,
    quantize_money,
    quantize_rate,
    to_decimal,
)
from .monetary_ledger import MonetaryLedger


@dataclass(frozen=True)
class Denomination:
    """Banknote or coin denomination with exact Decimal face value."""

    kind: str  # "banknote" | "coin"
    face_value: Decimal
    label_en: str
    label_fa: str

    def __post_init__(self) -> None:
        if self.kind not in ("banknote", "coin"):
            raise ValueError(f"Denomination kind must be 'banknote' or 'coin', got {self.kind!r}.")
        object.__setattr__(self, "face_value", to_decimal(self.face_value, label="face_value"))
        if self.face_value <= ZERO:
            raise ValueError("Denomination face_value must be positive.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "face_value": dec_to_str(self.face_value),
            "label_en": self.label_en,
            "label_fa": self.label_fa,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Denomination":
        return cls(
            kind=str(data["kind"]),
            face_value=to_decimal(data["face_value"], label="face_value"),
            label_en=str(data["label_en"]),
            label_fa=str(data["label_fa"]),
        )


@dataclass(frozen=True)
class HoldingRules:
    """Rules governing payments, receipts, conversions, and holdings for a currency."""

    allow_cash_payments: bool = True
    allow_foreign_holding: bool = True
    max_cash_holding: Optional[Decimal] = None
    min_fx_amount: Decimal = Decimal("1.00")
    legal_tender_only: bool = False

    def __post_init__(self) -> None:
        if self.max_cash_holding is not None:
            object.__setattr__(self, "max_cash_holding", to_decimal(self.max_cash_holding, label="max_cash_holding"))
        object.__setattr__(self, "min_fx_amount", to_decimal(self.min_fx_amount, label="min_fx_amount"))

    def validate_holding(self, amount: DecimalLike) -> None:
        amt = to_decimal(amount, label="holding_amount")
        if amt < ZERO:
            raise ValueError("Holding amount cannot be negative.")
        if self.max_cash_holding is not None and amt > self.max_cash_holding:
            raise ValueError(f"Holding {amt} exceeds max_cash_holding {self.max_cash_holding}.")

    def validate_fx(self, amount: DecimalLike) -> None:
        amt = to_decimal(amount, label="fx_amount")
        if amt < self.min_fx_amount:
            raise ValueError(f"FX amount {amt} is below min_fx_amount {self.min_fx_amount}.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allow_cash_payments": self.allow_cash_payments,
            "allow_foreign_holding": self.allow_foreign_holding,
            "max_cash_holding": dec_to_str(self.max_cash_holding) if self.max_cash_holding is not None else None,
            "min_fx_amount": dec_to_str(self.min_fx_amount),
            "legal_tender_only": self.legal_tender_only,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "HoldingRules":
        max_h = data.get("max_cash_holding")
        return cls(
            allow_cash_payments=bool(data.get("allow_cash_payments", True)),
            allow_foreign_holding=bool(data.get("allow_foreign_holding", True)),
            max_cash_holding=to_decimal(max_h, label="max_cash_holding") if max_h is not None else None,
            min_fx_amount=to_decimal(data.get("min_fx_amount", "1.00"), label="min_fx_amount"),
            legal_tender_only=bool(data.get("legal_tender_only", False)),
        )


@dataclass(frozen=True)
class Currency:
    """Official fictional currency definition."""

    code: str
    name_en: str
    name_fa: str
    symbol: str
    country_code: str
    major_unit_en: str
    major_unit_fa: str
    minor_unit_en: str
    minor_unit_fa: str
    subunit_ratio: int
    precision: int
    denominations: Tuple[Denomination, ...]
    holding_rules: HoldingRules = field(default_factory=HoldingRules)

    def quantize(self, amount: DecimalLike, rounding: str = ROUND_HALF_EVEN) -> Decimal:
        return quantize_money(amount, precision=self.precision, rounding=rounding)

    def make_change(self, amount: DecimalLike) -> Dict[Decimal, int]:
        """Greedy deterministic breakdown into registered banknotes & coins."""
        remaining = self.quantize(amount)
        if remaining < ZERO:
            raise ValueError("Cannot make change for negative amount.")
        result: Dict[Decimal, int] = {}
        for denom in sorted(self.denominations, key=lambda d: d.face_value, reverse=True):
            if remaining >= denom.face_value:
                count = int((remaining // denom.face_value))
                if count > 0:
                    result[denom.face_value] = count
                    remaining -= denom.face_value * count
        if remaining != ZERO:
            raise ValueError(f"Amount {amount} {self.code} cannot be represented with defined denominations (leftover={remaining}).")
        return result

    def format_amount(self, amount: DecimalLike, lang: str = "en") -> str:
        q = self.quantize(amount)
        if lang == "fa":
            return f"{dec_to_str(q)} {self.symbol} ({self.name_fa})"
        return f"{self.symbol}{dec_to_str(q)} {self.code}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "symbol": self.symbol,
            "country_code": self.country_code,
            "major_unit_en": self.major_unit_en,
            "major_unit_fa": self.major_unit_fa,
            "minor_unit_en": self.minor_unit_en,
            "minor_unit_fa": self.minor_unit_fa,
            "subunit_ratio": self.subunit_ratio,
            "precision": self.precision,
            "denominations": [d.to_dict() for d in self.denominations],
            "holding_rules": self.holding_rules.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Currency":
        return cls(
            code=str(data["code"]).upper(),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            symbol=str(data["symbol"]),
            country_code=str(data["country_code"]).upper(),
            major_unit_en=str(data["major_unit_en"]),
            major_unit_fa=str(data["major_unit_fa"]),
            minor_unit_en=str(data["minor_unit_en"]),
            minor_unit_fa=str(data["minor_unit_fa"]),
            subunit_ratio=int(data["subunit_ratio"]),
            precision=int(data["precision"]),
            denominations=tuple(Denomination.from_dict(d) for d in data["denominations"]),
            holding_rules=HoldingRules.from_dict(data.get("holding_rules", {})),
        )


@dataclass(frozen=True)
class Money:
    """Exact Decimal monetary value paired with its ISO-like fictional currency code."""

    amount: Decimal
    currency_code: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", to_decimal(self.amount, label="Money.amount"))
        object.__setattr__(self, "currency_code", self.currency_code.upper())

    def __add__(self, other: "Money") -> "Money":
        if self.currency_code != other.currency_code:
            raise ValueError(f"Cannot add {self.currency_code} and {other.currency_code} without FX conversion.")
        return Money(self.amount + other.amount, self.currency_code)

    def __sub__(self, other: "Money") -> "Money":
        if self.currency_code != other.currency_code:
            raise ValueError(f"Cannot subtract {other.currency_code} from {self.currency_code} without FX conversion.")
        return Money(self.amount - other.amount, self.currency_code)

    def split(self, weights: Sequence[DecimalLike], precision: int = 2) -> List["Money"]:
        parts = allocate_exact(self.amount, weights, precision=precision)
        return [Money(p, self.currency_code) for p in parts]

    def to_dict(self) -> Dict[str, str]:
        return {"amount": dec_to_str(self.amount), "currency_code": self.currency_code}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Money":
        return cls(to_decimal(data["amount"], label="Money.amount"), str(data["currency_code"]))


@dataclass(frozen=True)
class FXQuote:
    """Result of an exact Decimal FX quote."""

    from_currency: str
    to_currency: str
    mid_rate: Decimal
    effective_rate: Decimal
    spread_bps: Decimal
    input_amount: Decimal
    spread_amount: Decimal
    output_amount: Decimal


class CurrencyRegistry:
    """Registry of fictional currencies across Paradise and neighbor countries."""

    def __init__(self, currencies: Optional[Sequence[Currency]] = None) -> None:
        self._currencies: Dict[str, Currency] = {}
        for c in currencies or []:
            self.register(c)

    def register(self, currency: Currency) -> None:
        self._currencies[currency.code.upper()] = currency

    def get(self, code: str) -> Currency:
        key = code.upper()
        if key not in self._currencies:
            raise KeyError(f"Unknown fictional currency code: {code!r}")
        return self._currencies[key]

    def list_codes(self) -> List[str]:
        return sorted(self._currencies.keys())

    def all(self) -> List[Currency]:
        return [self._currencies[k] for k in sorted(self._currencies.keys())]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "currencies": {k: v.to_dict() for k, v in sorted(self._currencies.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CurrencyRegistry":
        reg = cls()
        for c_data in data.get("currencies", {}).values():
            reg.register(Currency.from_dict(c_data))
        return reg


def build_default_currencies() -> CurrencyRegistry:
    """Build Paradise (PRD) plus 3 strictly fictional neighbor currencies (SLR, VRD, KRL)."""
    prd = Currency(
        code="PRD",
        name_en="Paradise Dollar",
        name_fa="دلار پارادایس",
        symbol="℗",
        country_code="PAR",
        major_unit_en="Dollar",
        major_unit_fa="دلار",
        minor_unit_en="Cent",
        minor_unit_fa="سنت",
        subunit_ratio=100,
        precision=2,
        denominations=(
            Denomination("banknote", Decimal("100"), "100 PRD Note", "اسکناس ۱۰۰ دلاری پارادایس"),
            Denomination("banknote", Decimal("50"), "50 PRD Note", "اسکناس ۵۰ دلاری پارادایس"),
            Denomination("banknote", Decimal("20"), "20 PRD Note", "اسکناس ۲۰ دلاری پارادایس"),
            Denomination("banknote", Decimal("10"), "10 PRD Note", "اسکناس ۱۰ دلاری پارادایس"),
            Denomination("banknote", Decimal("5"), "5 PRD Note", "اسکناس ۵ دلاری پارادایس"),
            Denomination("banknote", Decimal("1"), "1 PRD Note", "اسکناس ۱ دلاری پارادایس"),
            Denomination("coin", Decimal("0.25"), "25 Cent Coin", "سکه ۲۵ سنتی"),
            Denomination("coin", Decimal("0.10"), "10 Cent Coin", "سکه ۱۰ سنتی"),
            Denomination("coin", Decimal("0.05"), "5 Cent Coin", "سکه ۵ سنتی"),
            Denomination("coin", Decimal("0.01"), "1 Cent Coin", "سکه ۱ سنتی"),
        ),
    )
    slr = Currency(
        code="SLR",
        name_en="Solari",
        name_fa="سولاری",
        symbol="◈",
        country_code="SOL",
        major_unit_en="Solari",
        major_unit_fa="سولاری",
        minor_unit_en="Lumin",
        minor_unit_fa="لومین",
        subunit_ratio=100,
        precision=2,
        denominations=(
            Denomination("banknote", Decimal("100"), "100 SLR Note", "اسکناس ۱۰۰ سولاری"),
            Denomination("banknote", Decimal("20"), "20 SLR Note", "اسکناس ۲۰ سولاری"),
            Denomination("banknote", Decimal("5"), "5 SLR Note", "اسکناس ۵ سولاری"),
            Denomination("banknote", Decimal("1"), "1 SLR Note", "اسکناس ۱ سولاری"),
            Denomination("coin", Decimal("0.50"), "50 Lumin Coin", "سکه ۵۰ لومین"),
            Denomination("coin", Decimal("0.10"), "10 Lumin Coin", "سکه ۱۰ لومین"),
            Denomination("coin", Decimal("0.01"), "1 Lumin Coin", "سکه ۱ لومین"),
        ),
    )
    vrd = Currency(
        code="VRD",
        name_en="Verden",
        name_fa="وردن",
        symbol="◊",
        country_code="VRD",
        major_unit_en="Verden",
        major_unit_fa="وردن",
        minor_unit_en="Pip",
        minor_unit_fa="پیپ",
        subunit_ratio=100,
        precision=2,
        denominations=(
            Denomination("banknote", Decimal("50"), "50 VRD Note", "اسکناس ۵۰ وردنی"),
            Denomination("banknote", Decimal("10"), "10 VRD Note", "اسکناس ۱۰ وردنی"),
            Denomination("banknote", Decimal("1"), "1 VRD Note", "اسکناس ۱ وردنی"),
            Denomination("coin", Decimal("0.25"), "25 Pip Coin", "سکه ۲۵ پیپی"),
            Denomination("coin", Decimal("0.01"), "1 Pip Coin", "سکه ۱ پیپی"),
        ),
    )
    krl = Currency(
        code="KRL",
        name_en="Koral",
        name_fa="کورال",
        symbol="✦",
        country_code="KRL",
        major_unit_en="Koral",
        major_unit_fa="کورال",
        minor_unit_en="Shell",
        minor_unit_fa="شل",
        subunit_ratio=100,
        precision=2,
        denominations=(
            Denomination("banknote", Decimal("100"), "100 KRL Note", "اسکناس ۱۰۰ کورالی"),
            Denomination("banknote", Decimal("25"), "25 KRL Note", "اسکناس ۲۵ کورالی"),
            Denomination("banknote", Decimal("5"), "5 KRL Note", "اسکناس ۵ کورالی"),
            Denomination("banknote", Decimal("1"), "1 KRL Note", "اسکناس ۱ کورالی"),
            Denomination("coin", Decimal("0.10"), "10 Shell Coin", "سکه ۱۰ شلی"),
            Denomination("coin", Decimal("0.01"), "1 Shell Coin", "سکه ۱ شلی"),
        ),
    )
    return CurrencyRegistry([prd, slr, vrd, krl])


class FXEngine:
    """Exact Decimal simulated Foreign Exchange engine anchored to a base currency."""

    def __init__(
        self,
        registry: CurrencyRegistry,
        base_currency: str = "PRD",
        rates_per_base: Optional[Mapping[str, DecimalLike]] = None,
        default_spread_bps: DecimalLike = Decimal("0"),
    ) -> None:
        self.registry = registry
        self.base_currency = base_currency.upper()
        # Rate definition: 1 unit of base_currency = rate units of target currency
        self._rates_per_base: Dict[str, Decimal] = {self.base_currency: ONE}
        for code, rate in (rates_per_base or {}).items():
            self.set_rate_per_base(code, rate)
        self.default_spread_bps: Decimal = to_decimal(default_spread_bps, label="default_spread_bps")

    def set_rate_per_base(self, currency_code: str, rate: DecimalLike) -> None:
        code = currency_code.upper()
        r = to_decimal(rate, label=f"fx_rate[{code}]")
        if r <= ZERO:
            raise ValueError(f"FX rate for {code} must be positive, got {r}.")
        self._rates_per_base[code] = quantize_rate(r, precision=8)

    def get_mid_rate(self, from_currency: str, to_currency: str) -> Decimal:
        fc = from_currency.upper()
        tc = to_currency.upper()
        if fc == tc:
            return ONE
        if fc not in self._rates_per_base or tc not in self._rates_per_base:
            raise KeyError(f"Missing FX rate for pair {fc}/{tc}.")
        return quantize_rate(self._rates_per_base[tc] / self._rates_per_base[fc], precision=8)

    def quote(
        self,
        from_currency: str,
        to_currency: str,
        amount: DecimalLike,
        *,
        spread_bps: Optional[DecimalLike] = None,
        rounding: str = ROUND_HALF_EVEN,
    ) -> FXQuote:
        fc = from_currency.upper()
        tc = to_currency.upper()
        src_cur = self.registry.get(fc)
        dst_cur = self.registry.get(tc)
        inp = src_cur.quantize(amount, rounding=rounding)
        if inp <= ZERO:
            raise ValueError("FX input amount must be positive.")
        if fc == tc:
            return FXQuote(fc, tc, ONE, ONE, ZERO, inp, ZERO, dst_cur.quantize(inp, rounding=rounding))
        src_cur.holding_rules.validate_fx(inp)
        sp_bps = self.default_spread_bps if spread_bps is None else to_decimal(spread_bps, label="spread_bps")
        if sp_bps < ZERO or sp_bps >= Decimal("10000"):
            raise ValueError(f"Invalid spread_bps: {sp_bps}")
        mid = self.get_mid_rate(fc, tc)
        spread_ratio = sp_bps / Decimal("10000")
        spread_amt = src_cur.quantize(inp * spread_ratio, rounding=rounding)
        net_in = inp - spread_amt
        # Convert using full unrounded cross-ratio for zero intermediate rounding drift
        raw_out = net_in * (self._rates_per_base[tc] / self._rates_per_base[fc])
        out = dst_cur.quantize(raw_out, rounding=rounding)
        eff_rate = quantize_rate(out / inp, precision=8)
        return FXQuote(
            from_currency=fc,
            to_currency=tc,
            mid_rate=mid,
            effective_rate=eff_rate,
            spread_bps=sp_bps,
            input_amount=inp,
            spread_amount=spread_amt,
            output_amount=out,
        )

    def convert_and_record(
        self,
        ledger: MonetaryLedger,
        *,
        tick: int,
        from_currency: str,
        to_currency: str,
        amount: DecimalLike,
        origin_account: str,
        destination_account: str,
        spread_bps: Optional[DecimalLike] = None,
        spread_recipient: Optional[str] = None,
        reason: str = "Simulated FX conversion",
    ) -> FXQuote:
        q = self.quote(from_currency, to_currency, amount, spread_bps=spread_bps)
        if q.from_currency == q.to_currency:
            ledger.record_transfer(
                tick=tick,
                currency_code=q.from_currency,
                amount=q.input_amount,
                origin=origin_account,
                destination=destination_account,
                reason=reason,
            )
            return q
        ledger.record_fx_conversion(
            tick=tick,
            from_currency=q.from_currency,
            to_currency=q.to_currency,
            from_amount=q.input_amount,
            to_amount=q.output_amount,
            origin_account=origin_account,
            destination_account=destination_account,
            rate_str=dec_to_str(q.mid_rate),
            spread_amount=q.spread_amount,
            spread_recipient=spread_recipient,
            reason=reason,
        )
        return q

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "base_currency": self.base_currency,
            "default_spread_bps": dec_to_str(self.default_spread_bps),
            "rates_per_base": {k: dec_to_str(v) for k, v in sorted(self._rates_per_base.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], registry: CurrencyRegistry) -> "FXEngine":
        return cls(
            registry=registry,
            base_currency=str(data["base_currency"]),
            rates_per_base=data.get("rates_per_base", {}),
            default_spread_bps=data.get("default_spread_bps", "0"),
        )


# ---------------------------------------------------------------------------
# Adapter interface to existing assets, accounts, goods prices, and wages
# ---------------------------------------------------------------------------

class AssetPriceWageAdapter(Protocol):
    """Protocol connecting this currency engine to existing game assets, prices, and wages."""

    def get_account_balance(self, account_id: str, currency_code: str) -> Decimal:
        ...

    def apply_wage_index_factor(self, factor: Decimal, currency_code: str) -> None:
        ...

    def apply_goods_price_factor(self, factor: Decimal, currency_code: str) -> None:
        ...

    def revalue_assets_redenomination(self, currency_code: str, divisor: Decimal) -> None:
        ...


def apply_percentage_adjustment(value: DecimalLike, pct: DecimalLike, precision: int = 2) -> Decimal:
    """Exact Decimal helper for adjusting prices/wages by percentage (e.g. +3.5%)."""
    base = to_decimal(value, label="base")
    rate = to_decimal(pct, label="pct")
    return quantize_money(base * (ONE + rate / HUNDRED), precision=precision)
