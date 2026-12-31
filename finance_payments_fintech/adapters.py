"""Clean fictional adapter hooks for central bank, banking/credit, utilities, transit, payroll, and tourism."""

from __future__ import annotations

import copy
import threading
from decimal import Decimal
from typing import Any, Dict, Optional

from .models import (
    InsufficientFundsError,
    SecurityViolationError,
    ValidationError,
    decimal_str,
    quantize_fx,
    quantize_money,
)


class CentralBankAdapter:
    """Adapter hook for finance_monetary_central_bank/ (currencies and FX rates)."""

    def __init__(self, base_currency: str = "PRD", fx_rates: Optional[Dict[str, Decimal]] = None) -> None:
        self.base_currency = base_currency.upper()
        # Units of currency per 1 base_currency
        self._fx_rates: Dict[str, Decimal] = {self.base_currency: Decimal("1.000000")}
        if fx_rates:
            for code, rate in fx_rates.items():
                self._fx_rates[code.upper()] = quantize_fx(rate)
        else:
            self._fx_rates.update(
                {
                    "USD": quantize_fx("1.000000"),
                    "EUR": quantize_fx("0.920000"),
                    "IRR": quantize_fx("42000.000000"),
                }
            )

    def supported_currencies(self) -> Dict[str, Decimal]:
        return dict(self._fx_rates)

    def set_rate(self, currency: str, rate_per_base: Decimal) -> None:
        code = currency.upper()
        self._fx_rates[code] = quantize_fx(rate_per_base)

    def get_rate(self, currency: str) -> Decimal:
        code = currency.upper()
        if code not in self._fx_rates:
            raise ValidationError(f"Unsupported currency code: {code}")
        return self._fx_rates[code]

    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        amt = quantize_money(amount)
        src = from_currency.upper()
        dst = to_currency.upper()
        if src == dst:
            return amt
        src_rate = self.get_rate(src)
        dst_rate = self.get_rate(dst)
        in_base = amt / src_rate
        return quantize_money(in_base * dst_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_currency": self.base_currency,
            "fx_rates": {k: str(v) for k, v in self._fx_rates.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CentralBankAdapter":
        rates = {k: quantize_fx(v) for k, v in data.get("fx_rates", {}).items()}
        return cls(base_currency=data.get("base_currency", "PRD"), fx_rates=rates)


class BankingCreditAdapter:
    """Adapter hook for finance_banking_credit/ (accounts, loans, transfers).

    Direct balance edits are blocked by a private write capability token so only
    verified payment/banking workflows can mutate balances.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._accounts: Dict[str, Dict[str, Any]] = {}
        self._loans: Dict[str, Dict[str, Any]] = {}
        self._write_token = object()

    def register_account(
        self,
        account_id: str,
        owner_id: str,
        bank_id: str,
        currency: str = "PRD",
        opening_balance: Decimal = Decimal("0.00"),
    ) -> Dict[str, Any]:
        with self._lock:
            bal = quantize_money(opening_balance)
            if account_id in self._accounts:
                raise ValidationError(f"Account already exists: {account_id}")
            self._accounts[account_id] = {
                "account_id": account_id,
                "owner_id": owner_id,
                "bank_id": bank_id,
                "currency": currency.upper(),
                "balance": bal,
            }
            return copy.deepcopy(self._accounts[account_id])

    def has_account(self, account_id: str) -> bool:
        with self._lock:
            return account_id in self._accounts

    def get_account(self, account_id: str) -> Dict[str, Any]:
        with self._lock:
            if account_id not in self._accounts:
                raise ValidationError(f"Unknown bank account: {account_id}")
            return copy.deepcopy(self._accounts[account_id])

    def get_balance(self, account_id: str) -> Decimal:
        with self._lock:
            if account_id not in self._accounts:
                raise ValidationError(f"Unknown bank account: {account_id}")
            return self._accounts[account_id]["balance"]

    def get_currency(self, account_id: str) -> str:
        with self._lock:
            if account_id not in self._accounts:
                raise ValidationError(f"Unknown bank account: {account_id}")
            return self._accounts[account_id]["currency"]

    def unsafe_direct_set_balance(self, account_id: str, new_balance: Decimal) -> None:
        """Always blocked: demonstrates balance-integrity guard against unauthorized edits."""
        raise SecurityViolationError(
            f"Direct balance modification on account '{account_id}' is strictly forbidden."
        )

    def _debit(self, account_id: str, amount: Decimal, *, token: object) -> Decimal:
        if token is not self._write_token:
            raise SecurityViolationError("Unauthorized balance debit attempt blocked.")
        amt = quantize_money(amount, allow_zero=False)
        with self._lock:
            acct = self._accounts.get(account_id)
            if acct is None:
                raise ValidationError(f"Unknown bank account: {account_id}")
            if acct["balance"] < amt:
                raise InsufficientFundsError(
                    f"Account {account_id} has {decimal_str(acct['balance'])} {acct['currency']}, "
                    f"needs {decimal_str(amt)}."
                )
            acct["balance"] = quantize_money(acct["balance"] - amt)
            return acct["balance"]

    def _credit(self, account_id: str, amount: Decimal, *, token: object) -> Decimal:
        if token is not self._write_token:
            raise SecurityViolationError("Unauthorized balance credit attempt blocked.")
        amt = quantize_money(amount, allow_zero=False)
        with self._lock:
            acct = self._accounts.get(account_id)
            if acct is None:
                raise ValidationError(f"Unknown bank account: {account_id}")
            acct["balance"] = quantize_money(acct["balance"] + amt)
            return acct["balance"]

    def debit(self, account_id: str, amount: Decimal) -> Decimal:
        return self._debit(account_id, amount, token=self._write_token)

    def credit(self, account_id: str, amount: Decimal) -> Decimal:
        return self._credit(account_id, amount, token=self._write_token)

    def transfer(self, from_account: str, to_account: str, amount: Decimal) -> None:
        amt = quantize_money(amount, allow_zero=False)
        with self._lock:
            if from_account == to_account:
                raise ValidationError("Source and destination accounts must differ.")
            if from_account not in self._accounts:
                raise ValidationError(f"Unknown source account: {from_account}")
            if to_account not in self._accounts:
                raise ValidationError(f"Unknown destination account: {to_account}")
            self._debit(from_account, amt, token=self._write_token)
            self._credit(to_account, amt, token=self._write_token)

    def register_loan(
        self,
        loan_id: str,
        borrower_id: str,
        lender_account_id: str,
        principal_remaining: Decimal,
        installment_amount: Decimal,
        currency: str = "PRD",
    ) -> Dict[str, Any]:
        with self._lock:
            self._loans[loan_id] = {
                "loan_id": loan_id,
                "borrower_id": borrower_id,
                "lender_account_id": lender_account_id,
                "principal_remaining": quantize_money(principal_remaining),
                "installment_amount": quantize_money(installment_amount, allow_zero=False),
                "currency": currency.upper(),
            }
            return copy.deepcopy(self._loans[loan_id])

    def apply_loan_payment(self, loan_id: str, amount: Decimal) -> Decimal:
        amt = quantize_money(amount, allow_zero=False)
        with self._lock:
            loan = self._loans.get(loan_id)
            if loan is None:
                raise ValidationError(f"Unknown loan: {loan_id}")
            new_rem = max(Decimal("0.00"), quantize_money(loan["principal_remaining"] - amt))
            loan["principal_remaining"] = new_rem
            return new_rem

    def get_loan(self, loan_id: str) -> Dict[str, Any]:
        with self._lock:
            if loan_id not in self._loans:
                raise ValidationError(f"Unknown loan: {loan_id}")
            return copy.deepcopy(self._loans[loan_id])

    def total_money_supply(self, currency: str = "PRD") -> Decimal:
        code = currency.upper()
        with self._lock:
            total = Decimal("0.00")
            for acct in self._accounts.values():
                if acct["currency"] == code:
                    total += acct["balance"]
            return quantize_money(total)

    def to_dict(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "accounts": {
                    aid: {**a, "balance": decimal_str(a["balance"])}
                    for aid, a in self._accounts.items()
                },
                "loans": {
                    lid: {
                        **l,
                        "principal_remaining": decimal_str(l["principal_remaining"]),
                        "installment_amount": decimal_str(l["installment_amount"]),
                    }
                    for lid, l in self._loans.items()
                },
            }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BankingCreditAdapter":
        adapter = cls()
        for aid, a in data.get("accounts", {}).items():
            adapter.register_account(
                account_id=aid,
                owner_id=a["owner_id"],
                bank_id=a["bank_id"],
                currency=a["currency"],
                opening_balance=quantize_money(a["balance"]),
            )
        for lid, l in data.get("loans", {}).items():
            adapter.register_loan(
                loan_id=lid,
                borrower_id=l["borrower_id"],
                lender_account_id=l["lender_account_id"],
                principal_remaining=quantize_money(l["principal_remaining"]),
                installment_amount=quantize_money(l["installment_amount"], allow_zero=False),
                currency=l["currency"],
            )
        return adapter


class UtilityServiceAdapter:
    """Adapter hook for municipal/utility billers (water, power, energy, internet)."""

    def __init__(self) -> None:
        self.settled_bills: Dict[str, Dict[str, Any]] = {}

    def notify_paid(self, bill_id: str, tracking_id: str, amount: Decimal, currency: str) -> None:
        self.settled_bills[bill_id] = {
            "bill_id": bill_id,
            "tracking_id": tracking_id,
            "amount": decimal_str(quantize_money(amount)),
            "currency": currency.upper(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"settled_bills": copy.deepcopy(self.settled_bills)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UtilityServiceAdapter":
        obj = cls()
        obj.settled_bills = copy.deepcopy(data.get("settled_bills", {}))
        return obj


class TransitAdapter:
    """Adapter hook for public transit, ticketing, and municipal fee endpoints."""

    def __init__(self) -> None:
        self.issued_passes: Dict[str, Dict[str, Any]] = {}

    def issue_ticket(self, endpoint_id: str, rider_id: str, tracking_id: str, fare: Decimal, currency: str) -> Dict[str, Any]:
        rec = {
            "ticket_id": f"TKT-{tracking_id[-8:]}",
            "endpoint_id": endpoint_id,
            "rider_id": rider_id,
            "tracking_id": tracking_id,
            "fare": decimal_str(quantize_money(fare)),
            "currency": currency.upper(),
        }
        self.issued_passes[rec["ticket_id"]] = rec
        return copy.deepcopy(rec)

    def to_dict(self) -> Dict[str, Any]:
        return {"issued_passes": copy.deepcopy(self.issued_passes)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransitAdapter":
        obj = cls()
        obj.issued_passes = copy.deepcopy(data.get("issued_passes", {}))
        return obj


class PayrollAdapter:
    """Adapter hook for employer payroll payout records."""

    def __init__(self) -> None:
        self.payout_log: Dict[str, Dict[str, Any]] = {}

    def record_payout(self, payroll_id: str, employee_id: str, tracking_id: str, amount: Decimal, currency: str) -> None:
        self.payout_log[payroll_id] = {
            "payroll_id": payroll_id,
            "employee_id": employee_id,
            "tracking_id": tracking_id,
            "amount": decimal_str(quantize_money(amount)),
            "currency": currency.upper(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"payout_log": copy.deepcopy(self.payout_log)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PayrollAdapter":
        obj = cls()
        obj.payout_log = copy.deepcopy(data.get("payout_log", {}))
        return obj


class TourismAdapter:
    """Adapter hook for tourism, hotel, and attraction bookings."""

    def __init__(self) -> None:
        self.confirmed_bookings: Dict[str, Dict[str, Any]] = {}

    def confirm_booking(self, booking_ref: str, traveler_id: str, tracking_id: str, amount: Decimal, currency: str) -> None:
        self.confirmed_bookings[booking_ref] = {
            "booking_ref": booking_ref,
            "traveler_id": traveler_id,
            "tracking_id": tracking_id,
            "amount": decimal_str(quantize_money(amount)),
            "currency": currency.upper(),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {"confirmed_bookings": copy.deepcopy(self.confirmed_bookings)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TourismAdapter":
        obj = cls()
        obj.confirmed_bookings = copy.deepcopy(data.get("confirmed_bookings", {}))
        return obj
