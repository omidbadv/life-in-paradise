"""Currency system, exact Decimal/integer Money arithmetic, wallet, and inflation.

Eliminates floating-point rounding errors across all Paradise transactions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import random
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

SCHEMA_VERSION = 1

MoneyInput = Union[Decimal, int, str]


def to_decimal(value: MoneyInput) -> Decimal:
    """Safely convert int, str, or Decimal to Decimal (rejects raw floats)."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("Boolean cannot be converted to Decimal money value.")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError(f"Invalid decimal string: {value!r}") from exc
    raise TypeError(
        f"Unsupported money input type {type(value).__name__}; use Decimal, int, or str to avoid float bugs."
    )


@dataclass(frozen=True)
class CurrencySpec:
    """Metadata and coin/bill denominations for a currency."""

    code: str
    name_en: str
    name_fa: str
    symbol: str
    minor_unit_decimals: int = 2
    denominations_minor: Tuple[int, ...] = ()
    is_primary: bool = False

    def quantizer(self) -> Decimal:
        if self.minor_unit_decimals <= 0:
            return Decimal("1")
        return Decimal("10") ** (-self.minor_unit_decimals)

    def scale(self) -> int:
        return 10 ** self.minor_unit_decimals

    def to_dict(self) -> Dict[str, object]:
        return {
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "symbol": self.symbol,
            "minor_unit_decimals": self.minor_unit_decimals,
            "denominations_minor": list(self.denominations_minor),
            "is_primary": self.is_primary,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CurrencySpec":
        return cls(
            code=str(data["code"]),
            name_en=str(data["name_en"]),
            name_fa=str(data["name_fa"]),
            symbol=str(data["symbol"]),
            minor_unit_decimals=int(data.get("minor_unit_decimals", 2)),
            denominations_minor=tuple(int(x) for x in data.get("denominations_minor", ())),
            is_primary=bool(data.get("is_primary", False)),
        )


DEFAULT_CURRENCIES: Dict[str, CurrencySpec] = {
    "PRD": CurrencySpec(
        code="PRD",
        name_en="Paradise Dollar",
        name_fa="دلار پردایس",
        symbol="Ƥ",
        minor_unit_decimals=2,
        denominations_minor=(
            100000,  # 1000 PRD bill
            50000,   # 500 PRD bill
            20000,   # 200 PRD bill
            10000,   # 100 PRD bill
            5000,    # 50 PRD bill
            2000,    # 20 PRD bill
            1000,    # 10 PRD bill
            500,     # 5 PRD bill
            200,     # 2 PRD coin
            100,     # 1 PRD coin
            50,      # 0.50 PRD coin
            25,      # 0.25 PRD coin
            10,      # 0.10 PRD coin
            5,       # 0.05 PRD coin
            1,       # 0.01 PRD coin
        ),
        is_primary=True,
    ),
    "USD": CurrencySpec(
        code="USD",
        name_en="US Dollar",
        name_fa="دلار آمریکا",
        symbol="$",
        minor_unit_decimals=2,
        denominations_minor=(10000, 5000, 2000, 1000, 500, 200, 100, 25, 10, 5, 1),
    ),
    "EUR": CurrencySpec(
        code="EUR",
        name_en="Euro",
        name_fa="یورو",
        symbol="€",
        minor_unit_decimals=2,
        denominations_minor=(50000, 20000, 10000, 5000, 2000, 1000, 500, 200, 100, 50, 20, 10, 5, 2, 1),
    ),
    "IRR": CurrencySpec(
        code="IRR",
        name_en="Iranian Rial",
        name_fa="ریال ایران",
        symbol="﷼",
        minor_unit_decimals=0,
        denominations_minor=(1000000, 500000, 100000, 50000, 20000, 10000, 5000, 1000, 500),
    ),
    "SLR": CurrencySpec(
        code="SLR",
        name_en="Solar Credit",
        name_fa="اعتبار سولار",
        symbol="☼",
        minor_unit_decimals=2,
        denominations_minor=(50000, 10000, 5000, 1000, 100, 10, 1),
    ),
    "GLD": CurrencySpec(
        code="GLD",
        name_en="Paradise Gold Gram",
        name_fa="گرم طلای پردایس",
        symbol="Au",
        minor_unit_decimals=2,
        denominations_minor=(10000, 5000, 1000, 500, 100, 50, 10, 1),
    ),
}


def get_currency_spec(
    code: str, registry: Optional[Mapping[str, CurrencySpec]] = None
) -> CurrencySpec:
    source = registry if registry is not None else DEFAULT_CURRENCIES
    upper = code.upper()
    if upper not in source:
        raise ValueError(f"Unknown currency code: {code!r}")
    return source[upper]


class Money:
    """Immutable, exact Decimal/minor-unit monetary value."""

    __slots__ = ("_amount", "_currency", "_decimals")

    def __init__(
        self,
        amount: MoneyInput,
        currency: str = "PRD",
        decimals: Optional[int] = None,
    ) -> None:
        code = currency.upper()
        if decimals is None:
            spec = DEFAULT_CURRENCIES.get(code)
            decimals = spec.minor_unit_decimals if spec is not None else 2
        q = Decimal("1") if decimals <= 0 else Decimal("10") ** (-decimals)
        dec = to_decimal(amount).quantize(q, rounding=ROUND_HALF_UP)
        if dec == 0:
            dec = Decimal("0").quantize(q)
        self._amount = dec
        self._currency = code
        self._decimals = decimals

    @classmethod
    def zero(cls, currency: str = "PRD") -> "Money":
        return cls(Decimal("0"), currency=currency)

    @classmethod
    def from_minor(cls, minor_units: int, currency: str = "PRD") -> "Money":
        if not isinstance(minor_units, int) or isinstance(minor_units, bool):
            raise TypeError("minor_units must be an integer.")
        spec = DEFAULT_CURRENCIES.get(currency.upper())
        decimals = spec.minor_unit_decimals if spec is not None else 2
        amount = Decimal(minor_units) / (Decimal(10) ** decimals)
        return cls(amount, currency=currency, decimals=decimals)

    @property
    def amount(self) -> Decimal:
        return self._amount

    @property
    def currency(self) -> str:
        return self._currency

    @property
    def decimals(self) -> int:
        return self._decimals

    def to_minor(self) -> int:
        return int((self._amount * (Decimal(10) ** self._decimals)).to_integral_exact(rounding=ROUND_HALF_UP))

    def _assert_same_currency(self, other: "Money") -> None:
        if not isinstance(other, Money):
            raise TypeError(f"Expected Money, got {type(other).__name__}")
        if self._currency != other._currency:
            raise ValueError(f"Currency mismatch: {self._currency} vs {other._currency}")

    def __add__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self._amount + other._amount, self._currency, self._decimals)

    def __sub__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(self._amount - other._amount, self._currency, self._decimals)

    def __neg__(self) -> "Money":
        return Money(-self._amount, self._currency, self._decimals)

    def __abs__(self) -> "Money":
        return Money(abs(self._amount), self._currency, self._decimals)

    def __mul__(self, factor: MoneyInput) -> "Money":
        return Money(self._amount * to_decimal(factor), self._currency, self._decimals)

    def __rmul__(self, factor: MoneyInput) -> "Money":
        return self.__mul__(factor)

    def __truediv__(self, divisor: MoneyInput) -> "Money":
        d = to_decimal(divisor)
        if d == 0:
            raise ZeroDivisionError("Cannot divide Money by zero.")
        return Money(self._amount / d, self._currency, self._decimals)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return False
        return self._currency == other._currency and self._amount == other._amount

    def __lt__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self._amount < other._amount

    def __le__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self._amount <= other._amount

    def __gt__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self._amount > other._amount

    def __ge__(self, other: "Money") -> bool:
        self._assert_same_currency(other)
        return self._amount >= other._amount

    def __hash__(self) -> int:
        return hash((self._currency, self._amount))

    def __repr__(self) -> str:
        return f"Money('{self._amount}', '{self._currency}')"

    def __str__(self) -> str:
        spec = DEFAULT_CURRENCIES.get(self._currency)
        if spec:
            return f"{spec.symbol}{self._amount:,.{self._decimals}f} {self._currency}"
        return f"{self._amount:,.{self._decimals}f} {self._currency}"

    def allocate(self, ratios: Sequence[MoneyInput]) -> List["Money"]:
        """Split this amount across ratios without losing a single minor unit."""
        if not ratios:
            raise ValueError("ratios must be non-empty.")
        dec_ratios = [to_decimal(r) for r in ratios]
        total_ratio = sum(dec_ratios, Decimal("0"))
        if total_ratio <= 0:
            raise ValueError("Sum of ratios must be positive.")
        total_minor = self.to_minor()
        sign = -1 if total_minor < 0 else 1
        abs_total = abs(total_minor)
        shares: List[int] = []
        remainders: List[Tuple[Decimal, int]] = []
        assigned = 0
        for idx, ratio in enumerate(dec_ratios):
            exact = (Decimal(abs_total) * ratio) / total_ratio
            floored = int(exact)
            shares.append(floored)
            remainders.append((exact - Decimal(floored), idx))
            assigned += floored
        leftover = abs_total - assigned
        remainders.sort(key=lambda pair: (-pair[0], pair[1]))
        for i in range(leftover):
            shares[remainders[i][1]] += 1
        return [Money.from_minor(sign * s, self._currency) for s in shares]

    def format(self, lang: str = "fa") -> str:
        spec = DEFAULT_CURRENCIES.get(self._currency)
        formatted = f"{self._amount:,.{self._decimals}f}"
        if spec is None:
            return f"{formatted} {self._currency}"
        if lang == "fa":
            return f"{formatted} {spec.name_fa}"
        return f"{spec.symbol}{formatted} ({spec.name_en})"

    def to_dict(self) -> Dict[str, object]:
        return {
            "amount": str(self._amount),
            "currency": self._currency,
            "decimals": self._decimals,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "Money":
        return cls(
            amount=str(data["amount"]),
            currency=str(data["currency"]),
            decimals=int(data["decimals"]) if "decimals" in data else None,
        )


class ExchangeRateTable:
    """Exchange rates expressed as PRD units per 1 unit of foreign currency."""

    def __init__(
        self,
        rates_to_prd: Optional[Mapping[str, MoneyInput]] = None,
        currencies: Optional[Mapping[str, CurrencySpec]] = None,
    ) -> None:
        self.currencies: Dict[str, CurrencySpec] = dict(currencies or DEFAULT_CURRENCIES)
        defaults: Dict[str, Decimal] = {
            "PRD": Decimal("1"),
            "USD": Decimal("1.25"),
            "EUR": Decimal("1.36"),
            "IRR": Decimal("0.000020"),
            "SLR": Decimal("2.40"),
            "GLD": Decimal("85.00"),
        }
        if rates_to_prd:
            for k, v in rates_to_prd.items():
                defaults[k.upper()] = to_decimal(v)
        defaults["PRD"] = Decimal("1")
        self.rates_to_prd: Dict[str, Decimal] = defaults

    def get_rate(self, from_currency: str, to_currency: str) -> Decimal:
        src = from_currency.upper()
        dst = to_currency.upper()
        if src not in self.rates_to_prd or dst not in self.rates_to_prd:
            raise ValueError(f"Unsupported currency pair: {src}->{dst}")
        if src == dst:
            return Decimal("1")
        return self.rates_to_prd[src] / self.rates_to_prd[dst]

    def convert(self, money: Money, target_currency: str) -> Money:
        dst = target_currency.upper()
        if money.currency == dst:
            return money
        rate = self.get_rate(money.currency, dst)
        spec = get_currency_spec(dst, self.currencies)
        converted = money.amount * rate
        return Money(converted, dst, spec.minor_unit_decimals)

    def apply_drift(self, rng: random.Random, max_pct: Decimal = Decimal("0.015")) -> None:
        """Apply bounded deterministic exchange-rate drift to non-primary currencies."""
        for code, rate in list(self.rates_to_prd.items()):
            if code == "PRD":
                continue
            delta = Decimal(str(round(rng.uniform(-float(max_pct), float(max_pct)), 6)))
            new_rate = rate * (Decimal("1") + delta)
            min_floor = Decimal("0.000001")
            self.rates_to_prd[code] = max(min_floor, new_rate).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "rates_to_prd": {k: str(v) for k, v in self.rates_to_prd.items()},
            "currencies": {k: v.to_dict() for k, v in self.currencies.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "ExchangeRateTable":
        raw_currencies = data.get("currencies", {})
        currencies = (
            {k: CurrencySpec.from_dict(v) for k, v in raw_currencies.items()}  # type: ignore[union-attr]
            if isinstance(raw_currencies, Mapping) and raw_currencies
            else dict(DEFAULT_CURRENCIES)
        )
        raw_rates = data.get("rates_to_prd", {})
        return cls(rates_to_prd=raw_rates if isinstance(raw_rates, Mapping) else None, currencies=currencies)


@dataclass
class InflationIndex:
    """Consumer price index & purchasing-power tracker (base = 100.00)."""

    cpi: Decimal = Decimal("100.00")
    annual_inflation_rate: Decimal = Decimal("0.032")  # 3.2% baseline
    base_cpi: Decimal = Decimal("100.00")

    def purchasing_power(self) -> Decimal:
        """Real value of 1 nominal unit relative to base CPI."""
        if self.cpi <= 0:
            return Decimal("1.0000")
        return (self.base_cpi / self.cpi).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def nominal_from_real(self, amount: Money) -> Money:
        """Adjust a base-period real price to current nominal price."""
        factor = self.cpi / self.base_cpi
        return Money(amount.amount * factor, amount.currency, amount.decimals)

    def real_from_nominal(self, amount: Money) -> Money:
        """Convert a current nominal amount into base-period purchasing power."""
        factor = self.base_cpi / self.cpi
        return Money(amount.amount * factor, amount.currency, amount.decimals)

    def apply_monthly_drift(
        self, rng: Optional[random.Random] = None, volatility: Decimal = Decimal("0.004")
    ) -> Decimal:
        """Advance CPI by one month and return the monthly inflation rate."""
        monthly_base = self.annual_inflation_rate / Decimal("12")
        noise = Decimal("0")
        if rng is not None:
            noise = Decimal(str(round(rng.uniform(-float(volatility), float(volatility)), 6)))
        monthly_rate = max(Decimal("-0.01"), monthly_base + noise)
        self.cpi = (self.cpi * (Decimal("1") + monthly_rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return monthly_rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def to_dict(self) -> Dict[str, str]:
        return {
            "cpi": str(self.cpi),
            "annual_inflation_rate": str(self.annual_inflation_rate),
            "base_cpi": str(self.base_cpi),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "InflationIndex":
        return cls(
            cpi=to_decimal(str(data.get("cpi", "100.00"))),
            annual_inflation_rate=to_decimal(str(data.get("annual_inflation_rate", "0.032"))),
            base_cpi=to_decimal(str(data.get("base_cpi", "100.00"))),
        )


@dataclass
class CashWallet:
    """Physical cash wallet holding multi-currency balances with coin/bill breakdown."""

    owner_id: str
    balances: Dict[str, Money] = field(default_factory=dict)

    def get_balance(self, currency: str = "PRD") -> Money:
        code = currency.upper()
        return self.balances.get(code, Money.zero(code))

    def deposit(self, money: Money) -> Money:
        if money.amount < 0:
            raise ValueError("Deposit amount must be non-negative.")
        current = self.get_balance(money.currency)
        updated = current + money
        self.balances[money.currency] = updated
        return updated

    def withdraw(self, money: Money) -> Money:
        if money.amount < 0:
            raise ValueError("Withdrawal amount must be non-negative.")
        current = self.get_balance(money.currency)
        if current < money:
            raise ValueError(f"Insufficient cash in {money.currency}: have {current}, need {money}.")
        updated = current - money
        self.balances[money.currency] = updated
        return updated

    def total_in_currency(self, target_currency: str, fx: ExchangeRateTable) -> Money:
        total = Money.zero(target_currency)
        for bal in self.balances.values():
            total = total + fx.convert(bal, target_currency)
        return total

    def coin_bill_breakdown(self, currency: str = "PRD") -> List[Tuple[Money, int]]:
        """Greedy optimal breakdown into bills and coins for accessible narration."""
        spec = get_currency_spec(currency)
        remaining = self.get_balance(currency).to_minor()
        breakdown: List[Tuple[Money, int]] = []
        if remaining <= 0 or not spec.denominations_minor:
            return breakdown
        for denom in sorted(spec.denominations_minor, reverse=True):
            count, remaining = divmod(remaining, denom)
            if count > 0:
                breakdown.append((Money.from_minor(denom, spec.code), count))
        return breakdown

    def narrate_breakdown(self, currency: str = "PRD", lang: str = "fa") -> str:
        """Screen-reader-friendly narration of physical bills and coins."""
        balance = self.get_balance(currency)
        parts = self.coin_bill_breakdown(currency)
        if not parts:
            return (
                f"کیف‌پول {self.owner_id}: {balance.format('fa')} (بدون اسکناس یا سکه)."
                if lang == "fa"
                else f"Wallet {self.owner_id}: {balance.format('en')} (no bills or coins)."
            )
        if lang == "fa":
            items = "، ".join(f"{cnt} عدد {m.format('fa')}" for m, cnt in parts)
            return f"موجودی نقدی {balance.format('fa')} شامل: {items}."
        items = ", ".join(f"{cnt} x {m.format('en')}" for m, cnt in parts)
        return f"Cash balance {balance.format('en')} consists of: {items}."

    def to_dict(self) -> Dict[str, object]:
        return {
            "owner_id": self.owner_id,
            "balances": {code: m.to_dict() for code, m in self.balances.items()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CashWallet":
        raw = data.get("balances", {})
        balances = (
            {k: Money.from_dict(v) for k, v in raw.items()}  # type: ignore[union-attr]
            if isinstance(raw, Mapping)
            else {}
        )
        return cls(owner_id=str(data["owner_id"]), balances=balances)
