"""Section 3: Double-Entry Accounting Engine, Multi-Currency FX, Statements & Reconciliation."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from .core import (
    PeriodClosedError,
    UnbalancedJournalError,
    ValidationError,
    dec_str,
    generate_id,
    quantize_fx,
    quantize_money,
    to_decimal,
)


class AccountType(str, Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class EntryType(str, Enum):
    STANDARD = "standard"
    ADJUSTING = "adjusting"
    REVERSING = "reversing"
    CLOSING = "closing"


@dataclass
class Account:
    code: str
    name_en: str
    name_fa: str
    account_type: AccountType
    currency: str = "PRD"
    parent_code: Optional[str] = None
    is_active: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.account_type, str):
            self.account_type = AccountType(self.account_type)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "account_type": self.account_type.value,
            "currency": self.currency,
            "parent_code": self.parent_code,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Account":
        return cls(
            code=data["code"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            account_type=AccountType(data["account_type"]),
            currency=data.get("currency", "PRD"),
            parent_code=data.get("parent_code"),
            is_active=bool(data.get("is_active", True)),
        )


@dataclass
class JournalLine:
    account_code: str
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")
    currency: str = "PRD"
    fx_rate: Decimal = Decimal("1.000000")
    memo: str = ""
    subledger_ref: str = ""
    base_debit: Decimal = Decimal("0.00")
    base_credit: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.debit = quantize_money(self.debit, "debit")
        self.credit = quantize_money(self.credit, "credit")
        self.fx_rate = quantize_fx(self.fx_rate, "fx_rate")
        if self.debit < Decimal("0") or self.credit < Decimal("0"):
            raise ValidationError("Journal line debit/credit cannot be negative")
        if self.debit > Decimal("0") and self.credit > Decimal("0"):
            raise ValidationError("Journal line cannot carry both debit and credit")
        self.base_debit = quantize_money(self.debit * self.fx_rate)
        self.base_credit = quantize_money(self.credit * self.fx_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "account_code": self.account_code,
            "debit": dec_str(self.debit),
            "credit": dec_str(self.credit),
            "currency": self.currency,
            "fx_rate": dec_str(self.fx_rate),
            "memo": self.memo,
            "subledger_ref": self.subledger_ref,
            "base_debit": dec_str(self.base_debit),
            "base_credit": dec_str(self.base_credit),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JournalLine":
        return cls(
            account_code=data["account_code"],
            debit=to_decimal(data.get("debit", "0.00"), "debit"),
            credit=to_decimal(data.get("credit", "0.00"), "credit"),
            currency=data.get("currency", "PRD"),
            fx_rate=to_decimal(data.get("fx_rate", "1.000000"), "fx_rate"),
            memo=data.get("memo", ""),
            subledger_ref=data.get("subledger_ref", ""),
        )


@dataclass
class JournalEntry:
    entry_id: str
    period: str
    date: str
    description: str
    lines: List[JournalLine]
    entry_type: EntryType = EntryType.STANDARD
    source_doc_type: str = ""
    source_doc_id: str = ""
    bank_tx_id: str = ""
    invoice_id: str = ""
    trade_id: str = ""
    reverses_entry_id: Optional[str] = None
    is_posted: bool = False
    is_reversed: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.entry_type, str):
            self.entry_type = EntryType(self.entry_type)

    @property
    def total_base_debit(self) -> Decimal:
        return quantize_money(sum((l.base_debit for l in self.lines), Decimal("0.00")))

    @property
    def total_base_credit(self) -> Decimal:
        return quantize_money(sum((l.base_credit for l in self.lines), Decimal("0.00")))

    def is_balanced(self) -> bool:
        return self.total_base_debit == self.total_base_credit and len(self.lines) >= 2

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "period": self.period,
            "date": self.date,
            "description": self.description,
            "lines": [l.to_dict() for l in self.lines],
            "entry_type": self.entry_type.value,
            "source_doc_type": self.source_doc_type,
            "source_doc_id": self.source_doc_id,
            "bank_tx_id": self.bank_tx_id,
            "invoice_id": self.invoice_id,
            "trade_id": self.trade_id,
            "reverses_entry_id": self.reverses_entry_id,
            "is_posted": self.is_posted,
            "is_reversed": self.is_reversed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JournalEntry":
        return cls(
            entry_id=data["entry_id"],
            period=data["period"],
            date=data["date"],
            description=data["description"],
            lines=[JournalLine.from_dict(l) for l in data.get("lines", [])],
            entry_type=EntryType(data.get("entry_type", "standard")),
            source_doc_type=data.get("source_doc_type", ""),
            source_doc_id=data.get("source_doc_id", ""),
            bank_tx_id=data.get("bank_tx_id", ""),
            invoice_id=data.get("invoice_id", ""),
            trade_id=data.get("trade_id", ""),
            reverses_entry_id=data.get("reverses_entry_id"),
            is_posted=bool(data.get("is_posted", False)),
            is_reversed=bool(data.get("is_reversed", False)),
        )


@dataclass
class FiscalPeriod:
    period: str
    is_closed: bool = False
    closing_entry_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "period": self.period,
            "is_closed": self.is_closed,
            "closing_entry_id": self.closing_entry_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FiscalPeriod":
        return cls(
            period=data["period"],
            is_closed=bool(data.get("is_closed", False)),
            closing_entry_id=data.get("closing_entry_id"),
        )


def default_chart_of_accounts(base_currency: str = "PRD") -> List[Account]:
    return [
        Account("1000", "Cash & Bank", "نقد و بانک", AccountType.ASSET, base_currency),
        Account("1100", "Treasury Cash", "نقد خزانه‌داری", AccountType.ASSET, base_currency),
        Account("1200", "Accounts Receivable", "حساب‌های دریافتنی", AccountType.ASSET, base_currency),
        Account("2000", "Accounts Payable", "حساب‌های پرداختنی", AccountType.LIABILITY, base_currency),
        Account("2100", "Tax Payable", "مالیات پرداختنی", AccountType.LIABILITY, base_currency),
        Account("2200", "Public Debt Obligations", "تعهدات بدهی عمومی", AccountType.LIABILITY, base_currency),
        Account("3000", "Equity / Capital", "سرمایه و حقوق مالکانه", AccountType.EQUITY, base_currency),
        Account("3100", "Retained Earnings", "سود انباشته", AccountType.EQUITY, base_currency),
        Account("4000", "Sales & Service Revenue", "درآمد فروش و خدمات", AccountType.REVENUE, base_currency),
        Account("4100", "Tax Revenue (Treasury)", "درآمد مالیاتی (خزانه‌داری)", AccountType.REVENUE, base_currency),
        Account("4200", "Regulatory Fee Revenue", "درآمد عوارض و کارمزد", AccountType.REVENUE, base_currency),
        Account("5000", "Operating Expense", "هزینه عملیاتی", AccountType.EXPENSE, base_currency),
        Account("5100", "Tax Expense", "هزینه مالیات", AccountType.EXPENSE, base_currency),
        Account("5200", "Public Salaries Expense", "هزینه حقوق عمومی", AccountType.EXPENSE, base_currency),
        Account("5300", "Procurement & Contractor Expense", "هزینه خرید و پیمانکاری", AccountType.EXPENSE, base_currency),
    ]


class AccountingEngine:
    """Strict double-entry accounting engine with sub-ledgers, FX rates, closing, and statements."""

    def __init__(self, base_currency: str = "PRD", load_defaults: bool = True) -> None:
        self.base_currency = base_currency
        self.accounts: Dict[str, Account] = {}
        self.entries: List[JournalEntry] = []
        self.periods: Dict[str, FiscalPeriod] = {}
        if load_defaults:
            for acct in default_chart_of_accounts(base_currency):
                self.add_account(acct)

    def add_account(self, account: Account) -> None:
        self.accounts[account.code] = account

    def _ensure_open_period(self, period: str) -> FiscalPeriod:
        fp = self.periods.get(period)
        if fp is None:
            fp = FiscalPeriod(period=period, is_closed=False)
            self.periods[period] = fp
        if fp.is_closed:
            raise PeriodClosedError(f"Fiscal period {period} is closed")
        return fp

    def post_entry(
        self,
        period: str,
        date: str,
        description: str,
        lines: List[JournalLine],
        entry_type: EntryType = EntryType.STANDARD,
        source_doc_type: str = "",
        source_doc_id: str = "",
        bank_tx_id: str = "",
        invoice_id: str = "",
        trade_id: str = "",
        reverses_entry_id: Optional[str] = None,
    ) -> JournalEntry:
        self._ensure_open_period(period)
        for line in lines:
            if line.account_code not in self.accounts:
                raise ValidationError(f"Unknown account code: {line.account_code}")
            if not self.accounts[line.account_code].is_active:
                raise ValidationError(f"Inactive account code: {line.account_code}")
        entry = JournalEntry(
            entry_id=generate_id("je"),
            period=period,
            date=date,
            description=description,
            lines=lines,
            entry_type=entry_type,
            source_doc_type=source_doc_type,
            source_doc_id=source_doc_id,
            bank_tx_id=bank_tx_id,
            invoice_id=invoice_id,
            trade_id=trade_id,
            reverses_entry_id=reverses_entry_id,
            is_posted=True,
        )
        if not entry.is_balanced():
            raise UnbalancedJournalError(
                f"Entry unbalanced: debits={entry.total_base_debit} credits={entry.total_base_credit}"
            )
        self.entries.append(entry)
        return entry

    def reverse_entry(self, entry_id: str, date: str, period: Optional[str] = None, reason: str = "") -> JournalEntry:
        orig = next((e for e in self.entries if e.entry_id == entry_id), None)
        if orig is None:
            raise ValidationError(f"Journal entry not found: {entry_id}")
        if orig.is_reversed:
            raise ValidationError(f"Journal entry already reversed: {entry_id}")
        rev_lines = [
            JournalLine(
                account_code=l.account_code,
                debit=l.credit,
                credit=l.debit,
                currency=l.currency,
                fx_rate=l.fx_rate,
                memo=f"REV: {l.memo}",
                subledger_ref=l.subledger_ref,
            )
            for l in orig.lines
        ]
        rev = self.post_entry(
            period=period or orig.period,
            date=date,
            description=f"Reversal of {orig.entry_id}" + (f": {reason}" if reason else ""),
            lines=rev_lines,
            entry_type=EntryType.REVERSING,
            source_doc_type="reversal",
            source_doc_id=orig.entry_id,
            reverses_entry_id=orig.entry_id,
        )
        orig.is_reversed = True
        return rev

    def account_balance(self, account_code: str, period: Optional[str] = None) -> Decimal:
        acct = self.accounts[account_code]
        dr = Decimal("0.00")
        cr = Decimal("0.00")
        for entry in self.entries:
            if not entry.is_posted:
                continue
            if period and entry.period != period:
                continue
            for line in entry.lines:
                if line.account_code == account_code:
                    dr += line.base_debit
                    cr += line.base_credit
        # Normal balance: Assets & Expenses = Debit; Liabilities, Equity, Revenue = Credit
        if acct.account_type in (AccountType.ASSET, AccountType.EXPENSE):
            return quantize_money(dr - cr)
        return quantize_money(cr - dr)

    def get_subledger(self, account_type: AccountType, period: Optional[str] = None) -> Dict[str, Decimal]:
        return {
            code: self.account_balance(code, period=period)
            for code, acct in self.accounts.items()
            if acct.account_type == account_type
        }

    def close_period(self, period: str, close_date: str, retained_earnings_code: str = "3100") -> FiscalPeriod:
        fp = self._ensure_open_period(period)
        rev_balances = self.get_subledger(AccountType.REVENUE, period=period)
        exp_balances = self.get_subledger(AccountType.EXPENSE, period=period)
        lines: List[JournalLine] = []
        total_rev = Decimal("0.00")
        total_exp = Decimal("0.00")
        for code, bal in rev_balances.items():
            if bal > Decimal("0"):
                lines.append(JournalLine(code, debit=bal, currency=self.base_currency, memo="Period close"))
                total_rev += bal
        for code, bal in exp_balances.items():
            if bal > Decimal("0"):
                lines.append(JournalLine(code, credit=bal, currency=self.base_currency, memo="Period close"))
                total_exp += bal
        net_income = quantize_money(total_rev - total_exp)
        if net_income > Decimal("0"):
            lines.append(
                JournalLine(retained_earnings_code, credit=net_income, currency=self.base_currency, memo="Net income")
            )
        elif net_income < Decimal("0"):
            lines.append(
                JournalLine(retained_earnings_code, debit=abs(net_income), currency=self.base_currency, memo="Net loss")
            )
        if len(lines) >= 2:
            closing_entry = self.post_entry(
                period=period,
                date=close_date,
                description=f"Closing entry for fiscal period {period}",
                lines=lines,
                entry_type=EntryType.CLOSING,
                source_doc_type="period_close",
                source_doc_id=period,
            )
            fp.closing_entry_id = closing_entry.entry_id
        fp.is_closed = True
        return fp

    def income_statement(self, period: Optional[str] = None) -> Dict[str, Any]:
        revenues = self.get_subledger(AccountType.REVENUE, period=period)
        expenses = self.get_subledger(AccountType.EXPENSE, period=period)
        total_rev = quantize_money(sum(revenues.values(), Decimal("0.00")))
        total_exp = quantize_money(sum(expenses.values(), Decimal("0.00")))
        net_income = quantize_money(total_rev - total_exp)
        return {
            "period": period or "ALL",
            "currency": self.base_currency,
            "revenues": {k: dec_str(v) for k, v in revenues.items() if v != Decimal("0.00")},
            "expenses": {k: dec_str(v) for k, v in expenses.items() if v != Decimal("0.00")},
            "total_revenue": dec_str(total_rev),
            "total_expense": dec_str(total_exp),
            "net_income": dec_str(net_income),
        }

    def balance_sheet(self) -> Dict[str, Any]:
        assets = self.get_subledger(AccountType.ASSET)
        liabilities = self.get_subledger(AccountType.LIABILITY)
        equity = self.get_subledger(AccountType.EQUITY)
        # Include unclosed net income/loss in equity for real-time balance sheet invariant
        pnl = self.income_statement(period=None)
        unclosed_ni = to_decimal(pnl["net_income"])
        total_assets = quantize_money(sum(assets.values(), Decimal("0.00")))
        total_liabilities = quantize_money(sum(liabilities.values(), Decimal("0.00")))
        total_equity = quantize_money(sum(equity.values(), Decimal("0.00")) + unclosed_ni)
        return {
            "currency": self.base_currency,
            "assets": {k: dec_str(v) for k, v in assets.items() if v != Decimal("0.00")},
            "liabilities": {k: dec_str(v) for k, v in liabilities.items() if v != Decimal("0.00")},
            "equity": {k: dec_str(v) for k, v in equity.items() if v != Decimal("0.00")},
            "current_period_net_income": dec_str(unclosed_ni),
            "total_assets": dec_str(total_assets),
            "total_liabilities": dec_str(total_liabilities),
            "total_equity": dec_str(total_equity),
            "is_balanced": total_assets == quantize_money(total_liabilities + total_equity),
        }

    def cash_flow_statement(
        self, cash_codes: Tuple[str, ...] = ("1000", "1100"), period: Optional[str] = None
    ) -> Dict[str, Any]:
        inflows = Decimal("0.00")
        outflows = Decimal("0.00")
        for entry in self.entries:
            if not entry.is_posted or (period and entry.period != period):
                continue
            for line in entry.lines:
                if line.account_code in cash_codes:
                    inflows += line.base_debit
                    outflows += line.base_credit
        net = quantize_money(inflows - outflows)
        return {
            "period": period or "ALL",
            "currency": self.base_currency,
            "cash_inflows": dec_str(quantize_money(inflows)),
            "cash_outflows": dec_str(quantize_money(outflows)),
            "net_cash_flow": dec_str(net),
        }

    def reconcile_bank_to_book(
        self, cash_account_code: str, bank_balance: Any, bank_tx_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        book_bal = self.account_balance(cash_account_code)
        bank_bal = quantize_money(bank_balance, "bank_balance")
        diff = quantize_money(bank_bal - book_bal)
        recorded_tx_ids = {e.bank_tx_id for e in self.entries if e.bank_tx_id}
        unmatched = [tx for tx in (bank_tx_ids or []) if tx not in recorded_tx_ids]
        return {
            "account_code": cash_account_code,
            "book_balance": dec_str(book_bal),
            "bank_balance": dec_str(bank_bal),
            "difference": dec_str(diff),
            "is_reconciled": diff == Decimal("0.00") and not unmatched,
            "unmatched_bank_tx_ids": unmatched,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_currency": self.base_currency,
            "accounts": {k: v.to_dict() for k, v in self.accounts.items()},
            "entries": [e.to_dict() for e in self.entries],
            "periods": {k: v.to_dict() for k, v in self.periods.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccountingEngine":
        engine = cls(base_currency=data.get("base_currency", "PRD"), load_defaults=False)
        for k, v in data.get("accounts", {}).items():
            engine.accounts[k] = Account.from_dict(v)
        engine.entries = [JournalEntry.from_dict(e) for e in data.get("entries", [])]
        for k, v in data.get("periods", {}).items():
            engine.periods[k] = FiscalPeriod.from_dict(v)
        return engine
