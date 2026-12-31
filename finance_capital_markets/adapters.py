"""Decoupled integration hooks and default in-memory adapters.

Capital Markets never hardcodes parallel currency, central bank, banking,
payment network, or news engines. Host game modules implement these Protocols
or wrap the provided in-memory adapters.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Protocol

from .models import NewsItem, ZERO, dec_str, q_money, q_rate, to_decimal


class CurrencyAdapter(Protocol):
    """Provides FX conversion rates between fictional in-world currencies."""

    def get_rate(self, from_currency: str, to_currency: str) -> Decimal:
        ...

    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        ...


class CentralBankRateAdapter(Protocol):
    """Provides fictional central bank policy rates."""

    def get_policy_rate(self, currency_code: str) -> Decimal:
        ...


class BankAccountAdapter(Protocol):
    """Reads/debits/credits cash settlement accounts in the banking subsystem."""

    def get_balance(self, account_id: str) -> Decimal:
        ...

    def debit(self, account_id: str, amount: Decimal, memo: str) -> None:
        ...

    def credit(self, account_id: str, amount: Decimal, memo: str) -> None:
        ...


class PaymentNetworkAdapter(Protocol):
    """Executes atomic settlement transfers and tracks settlement references."""

    def settle(
        self,
        *,
        reference_id: str,
        debit_account_id: str,
        credit_account_id: str,
        amount: Decimal,
        currency_code: str,
        memo: str,
    ) -> str:
        ...


class NewsEventAdapter(Protocol):
    """Publishes in-world market news and events to the global news subsystem."""

    def publish(self, item: NewsItem) -> None:
        ...


class InMemoryCurrencyAdapter:
    """Default fictional FX adapter using exact Decimal ratios."""

    def __init__(self, rates_to_base: Optional[Dict[str, Decimal]] = None, base: str = "PRD"):
        self.base = base.upper()
        self.rates_to_base: Dict[str, Decimal] = {self.base: Decimal("1.000000")}
        if rates_to_base:
            for code, rate in rates_to_base.items():
                self.rates_to_base[code.upper()] = q_rate(rate, f"fx_rate[{code}]")

    def get_rate(self, from_currency: str, to_currency: str) -> Decimal:
        fc = from_currency.upper()
        tc = to_currency.upper()
        if fc == tc:
            return Decimal("1.000000")
        if fc not in self.rates_to_base or tc not in self.rates_to_base:
            raise KeyError(f"Missing FX rate for {fc} -> {tc}")
        return q_rate(self.rates_to_base[fc] / self.rates_to_base[tc], "fx_rate")

    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        amt = q_money(amount, "amount")
        rate = self.get_rate(from_currency, to_currency)
        return q_money(amt * rate, "converted_amount")

    def to_dict(self) -> Dict[str, object]:
        return {
            "base": self.base,
            "rates_to_base": {k: dec_str(v) for k, v in self.rates_to_base.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "InMemoryCurrencyAdapter":
        raw_rates = data.get("rates_to_base", {})
        assert isinstance(raw_rates, dict)
        return cls(
            rates_to_base={k: to_decimal(v, field_name=f"fx[{k}]") for k, v in raw_rates.items()},
            base=str(data.get("base", "PRD")),
        )


class InMemoryCentralBankRateAdapter:
    """Default fictional central bank policy rate adapter."""

    def __init__(self, policy_rates: Optional[Dict[str, Decimal]] = None):
        self.policy_rates: Dict[str, Decimal] = {}
        if policy_rates:
            for code, rate in policy_rates.items():
                self.policy_rates[code.upper()] = q_rate(rate, f"policy_rate[{code}]")

    def get_policy_rate(self, currency_code: str) -> Decimal:
        code = currency_code.upper()
        if code not in self.policy_rates:
            raise KeyError(f"No policy rate registered for currency {code!r}")
        return self.policy_rates[code]

    def set_policy_rate(self, currency_code: str, rate: Decimal) -> None:
        self.policy_rates[currency_code.upper()] = q_rate(rate, "policy_rate")

    def to_dict(self) -> Dict[str, str]:
        return {k: dec_str(v) for k, v in self.policy_rates.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "InMemoryCentralBankRateAdapter":
        return cls({k: to_decimal(v, field_name=f"policy_rate[{k}]") for k, v in data.items()})


class InMemoryBankAccountAdapter:
    """Default in-memory settlement account ledger enforcing non-negative balances."""

    def __init__(self, initial_balances: Optional[Dict[str, Decimal]] = None):
        self.balances: Dict[str, Decimal] = {}
        self.ledger: List[Dict[str, str]] = []
        if initial_balances:
            for acct_id, bal in initial_balances.items():
                self.balances[acct_id] = q_money(bal, f"balance[{acct_id}]")

    def ensure_account(self, account_id: str, initial_balance: Decimal = ZERO) -> None:
        if account_id not in self.balances:
            self.balances[account_id] = q_money(initial_balance, "initial_balance")

    def get_balance(self, account_id: str) -> Decimal:
        if account_id not in self.balances:
            raise KeyError(f"Unknown bank account: {account_id!r}")
        return self.balances[account_id]

    def debit(self, account_id: str, amount: Decimal, memo: str) -> None:
        amt = q_money(amount, "debit_amount")
        if amt < ZERO:
            raise ValueError("Debit amount cannot be negative")
        bal = self.get_balance(account_id)
        if bal < amt:
            raise ValueError(
                f"Insufficient balance in {account_id!r}: available={bal}, required={amt}"
            )
        self.balances[account_id] = q_money(bal - amt, "balance")
        self.ledger.append({"account_id": account_id, "type": "debit", "amount": dec_str(amt), "memo": memo})

    def credit(self, account_id: str, amount: Decimal, memo: str) -> None:
        amt = q_money(amount, "credit_amount")
        if amt < ZERO:
            raise ValueError("Credit amount cannot be negative")
        if account_id not in self.balances:
            self.balances[account_id] = ZERO
        self.balances[account_id] = q_money(self.balances[account_id] + amt, "balance")
        self.ledger.append({"account_id": account_id, "type": "credit", "amount": dec_str(amt), "memo": memo})

    def snapshot_balances(self) -> Dict[str, Decimal]:
        return dict(self.balances)

    def restore_balances(self, snapshot: Dict[str, Decimal], ledger_len: int) -> None:
        self.balances = dict(snapshot)
        del self.ledger[ledger_len:]

    def to_dict(self) -> Dict[str, object]:
        return {
            "balances": {k: dec_str(v) for k, v in self.balances.items()},
            "ledger_count": len(self.ledger),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "InMemoryBankAccountAdapter":
        raw_balances = data.get("balances", {})
        assert isinstance(raw_balances, dict)
        return cls({k: to_decimal(v, field_name=f"balance[{k}]") for k, v in raw_balances.items()})


@dataclass
class SettlementRecord:
    reference_id: str
    debit_account_id: str
    credit_account_id: str
    amount: Decimal
    currency_code: str
    memo: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "reference_id": self.reference_id,
            "debit_account_id": self.debit_account_id,
            "credit_account_id": self.credit_account_id,
            "amount": dec_str(self.amount),
            "currency_code": self.currency_code,
            "memo": self.memo,
        }


class InMemoryPaymentNetworkAdapter:
    """Default settlement router that debits/credits through a BankAccountAdapter."""

    def __init__(self, bank_adapter: BankAccountAdapter):
        self.bank_adapter = bank_adapter
        self.settlements: List[SettlementRecord] = []
        self._seen_refs: Dict[str, str] = {}

    def settle(
        self,
        *,
        reference_id: str,
        debit_account_id: str,
        credit_account_id: str,
        amount: Decimal,
        currency_code: str,
        memo: str,
    ) -> str:
        if reference_id in self._seen_refs:
            return self._seen_refs[reference_id]
        amt = q_money(amount, "settlement_amount")
        if amt <= ZERO:
            return reference_id
        self.bank_adapter.debit(debit_account_id, amt, memo)
        self.bank_adapter.credit(credit_account_id, amt, memo)
        rec = SettlementRecord(
            reference_id=reference_id,
            debit_account_id=debit_account_id,
            credit_account_id=credit_account_id,
            amount=amt,
            currency_code=currency_code.upper(),
            memo=memo,
        )
        self.settlements.append(rec)
        self._seen_refs[reference_id] = reference_id
        return reference_id


@dataclass
class InMemoryNewsEventAdapter:
    """Collects published market news items for decoupled consumption."""

    published: List[NewsItem] = field(default_factory=list)

    def publish(self, item: NewsItem) -> None:
        self.published.append(item)
