"""Section 4: Treasury & Public Revenue Ledger with Mission 2 Budget Hooks & Anti-Double-Counting."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from .accounting import AccountingEngine, JournalLine
from .core import (
    BudgetHook,
    DoubleCountingError,
    GeographyRef,
    MonetaryHook,
    ValidationError,
    dec_str,
    generate_id,
    quantize_money,
)


class TreasuryTransactionType(str, Enum):
    TAX_RECEIPT = "tax_receipt"
    FEE_RECEIPT = "fee_receipt"
    SALARY_DISBURSEMENT = "salary_disbursement"
    PROCUREMENT_DISBURSEMENT = "procurement_disbursement"
    CONTRACTOR_DISBURSEMENT = "contractor_disbursement"
    REFUND_DISBURSEMENT = "refund_disbursement"
    DEBT_SERVICE = "debt_service"
    OTHER_RECEIPT = "other_receipt"
    OTHER_DISBURSEMENT = "other_disbursement"


@dataclass
class TreasuryEntry:
    treasury_id: str
    tx_type: TreasuryTransactionType
    revenue_or_expense_source: str
    amount: Decimal
    currency: str
    period: str
    date: str
    geography: GeographyRef
    budget_line_id: str = ""
    journal_entry_id: str = ""
    source_ref_id: str = ""
    description: str = ""
    is_receipt: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.tx_type, str):
            self.tx_type = TreasuryTransactionType(self.tx_type)
        self.amount = quantize_money(self.amount, "amount")
        if self.amount <= Decimal("0"):
            raise ValidationError("Treasury entry amount must be positive")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "treasury_id": self.treasury_id,
            "tx_type": self.tx_type.value,
            "revenue_or_expense_source": self.revenue_or_expense_source,
            "amount": dec_str(self.amount),
            "currency": self.currency,
            "period": self.period,
            "date": self.date,
            "geography": self.geography.to_dict(),
            "budget_line_id": self.budget_line_id,
            "journal_entry_id": self.journal_entry_id,
            "source_ref_id": self.source_ref_id,
            "description": self.description,
            "is_receipt": self.is_receipt,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TreasuryEntry":
        return cls(
            treasury_id=data["treasury_id"],
            tx_type=TreasuryTransactionType(data["tx_type"]),
            revenue_or_expense_source=data["revenue_or_expense_source"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            period=data["period"],
            date=data["date"],
            geography=GeographyRef.from_dict(data["geography"]),
            budget_line_id=data.get("budget_line_id", ""),
            journal_entry_id=data.get("journal_entry_id", ""),
            source_ref_id=data.get("source_ref_id", ""),
            description=data.get("description", ""),
            is_receipt=bool(data.get("is_receipt", True)),
        )


@dataclass
class BudgetLineItem:
    budget_line_id: str
    period: str
    geography: GeographyRef
    category: str
    planned_amount: Decimal
    actual_amount: Decimal = Decimal("0.00")
    is_revenue: bool = True

    def __post_init__(self) -> None:
        self.planned_amount = quantize_money(self.planned_amount, "planned_amount")
        self.actual_amount = quantize_money(self.actual_amount, "actual_amount")

    @property
    def variance(self) -> Decimal:
        return quantize_money(self.actual_amount - self.planned_amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "budget_line_id": self.budget_line_id,
            "period": self.period,
            "geography": self.geography.to_dict(),
            "category": self.category,
            "planned_amount": dec_str(self.planned_amount),
            "actual_amount": dec_str(self.actual_amount),
            "is_revenue": self.is_revenue,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BudgetLineItem":
        return cls(
            budget_line_id=data["budget_line_id"],
            period=data["period"],
            geography=GeographyRef.from_dict(data["geography"]),
            category=data["category"],
            planned_amount=quantize_money(data["planned_amount"]),
            actual_amount=quantize_money(data.get("actual_amount", "0.00")),
            is_revenue=bool(data.get("is_revenue", True)),
        )


class TreasuryEngine:
    """Connects tax collections and public disbursements to treasury ledger, budget hooks, and accounting."""

    def __init__(
        self,
        accounting: AccountingEngine,
        budget_hook: Optional[BudgetHook] = None,
        monetary_hook: Optional[MonetaryHook] = None,
    ) -> None:
        self.accounting = accounting
        self.budget_hook = budget_hook
        self.monetary_hook = monetary_hook
        self.entries: List[TreasuryEntry] = []
        self.budget_lines: Dict[str, BudgetLineItem] = {}
        self.recorded_revenue_refs: Set[str] = set()

    def register_budget_line(self, line: BudgetLineItem) -> None:
        self.budget_lines[line.budget_line_id] = line

    def record_receipt(
        self,
        tx_type: TreasuryTransactionType,
        revenue_source: str,
        amount: Any,
        currency: str,
        period: str,
        date: str,
        geography: GeographyRef,
        source_ref_id: str,
        budget_line_id: str = "",
        bank_tx_id: str = "",
        description: str = "",
        revenue_account_code: str = "4100",
    ) -> TreasuryEntry:
        amt = quantize_money(amount, "amount")
        # Strict anti-double-counting check
        if source_ref_id in self.recorded_revenue_refs:
            raise DoubleCountingError(
                f"Revenue already recorded in treasury: {source_ref_id}"
            )
        if self.budget_hook and self.budget_hook.is_revenue_recorded(source_ref_id):
            raise DoubleCountingError(
                f"Revenue already recorded in budget hook: {source_ref_id}"
            )

        fx_rate = Decimal("1.000000")
        if currency != self.accounting.base_currency and self.monetary_hook:
            fx_rate = self.monetary_hook.get_fx_rate(currency, self.accounting.base_currency, date)

        je = self.accounting.post_entry(
            period=period,
            date=date,
            description=description or f"Treasury receipt: {revenue_source}",
            lines=[
                JournalLine("1100", debit=amt, currency=currency, fx_rate=fx_rate, memo=revenue_source),
                JournalLine(revenue_account_code, credit=amt, currency=currency, fx_rate=fx_rate, memo=source_ref_id),
            ],
            source_doc_type="treasury_receipt",
            source_doc_id=source_ref_id,
            bank_tx_id=bank_tx_id,
        )
        entry = TreasuryEntry(
            treasury_id=generate_id("trs"),
            tx_type=tx_type,
            revenue_or_expense_source=revenue_source,
            amount=amt,
            currency=currency,
            period=period,
            date=date,
            geography=geography,
            budget_line_id=budget_line_id,
            journal_entry_id=je.entry_id,
            source_ref_id=source_ref_id,
            description=description,
            is_receipt=True,
        )
        self.entries.append(entry)
        self.recorded_revenue_refs.add(source_ref_id)
        if self.budget_hook:
            self.budget_hook.record_budget_revenue(source_ref_id, budget_line_id, amt, currency)
        if budget_line_id and budget_line_id in self.budget_lines:
            bl = self.budget_lines[budget_line_id]
            bl.actual_amount = quantize_money(bl.actual_amount + amt)
        return entry

    def record_disbursement(
        self,
        tx_type: TreasuryTransactionType,
        expense_source: str,
        amount: Any,
        currency: str,
        period: str,
        date: str,
        geography: GeographyRef,
        source_ref_id: str,
        budget_line_id: str = "",
        bank_tx_id: str = "",
        description: str = "",
    ) -> TreasuryEntry:
        amt = quantize_money(amount, "amount")
        expense_acct = (
            "5200"
            if tx_type == TreasuryTransactionType.SALARY_DISBURSEMENT
            else "5300"
            if tx_type
            in (
                TreasuryTransactionType.PROCUREMENT_DISBURSEMENT,
                TreasuryTransactionType.CONTRACTOR_DISBURSEMENT,
            )
            else "5000"
        )
        fx_rate = Decimal("1.000000")
        if currency != self.accounting.base_currency and self.monetary_hook:
            fx_rate = self.monetary_hook.get_fx_rate(currency, self.accounting.base_currency, date)
        je = self.accounting.post_entry(
            period=period,
            date=date,
            description=description or f"Treasury disbursement: {expense_source}",
            lines=[
                JournalLine(expense_acct, debit=amt, currency=currency, fx_rate=fx_rate, memo=expense_source),
                JournalLine("1100", credit=amt, currency=currency, fx_rate=fx_rate, memo=source_ref_id),
            ],
            source_doc_type="treasury_disbursement",
            source_doc_id=source_ref_id,
            bank_tx_id=bank_tx_id,
        )
        entry = TreasuryEntry(
            treasury_id=generate_id("trs"),
            tx_type=tx_type,
            revenue_or_expense_source=expense_source,
            amount=amt,
            currency=currency,
            period=period,
            date=date,
            geography=geography,
            budget_line_id=budget_line_id,
            journal_entry_id=je.entry_id,
            source_ref_id=source_ref_id,
            description=description,
            is_receipt=False,
        )
        self.entries.append(entry)
        if budget_line_id and budget_line_id in self.budget_lines:
            bl = self.budget_lines[budget_line_id]
            bl.actual_amount = quantize_money(bl.actual_amount + amt)
        return entry

    def register_public_debt(
        self, obligation_id: str, amount: Any, currency: str, period: str, date: str, maturity_date: str
    ) -> str:
        amt = quantize_money(amount, "amount")
        je = self.accounting.post_entry(
            period=period,
            date=date,
            description=f"Public debt obligation {obligation_id}",
            lines=[
                JournalLine("1100", debit=amt, currency=currency, memo=obligation_id),
                JournalLine("2200", credit=amt, currency=currency, memo=f"Maturity {maturity_date}"),
            ],
            source_doc_type="public_debt",
            source_doc_id=obligation_id,
        )
        if self.monetary_hook:
            self.monetary_hook.register_debt_obligation(obligation_id, amt, currency, maturity_date)
        return je.entry_id

    def budget_variance_report(self, period: Optional[str] = None) -> Dict[str, Any]:
        rows: List[Dict[str, Any]] = []
        total_planned_rev = Decimal("0.00")
        total_actual_rev = Decimal("0.00")
        total_planned_exp = Decimal("0.00")
        total_actual_exp = Decimal("0.00")
        for bl in self.budget_lines.values():
            if period and bl.period != period:
                continue
            pct = (
                quantize_money((bl.variance / bl.planned_amount) * Decimal("100"))
                if bl.planned_amount > Decimal("0")
                else Decimal("0.00")
            )
            rows.append(
                {
                    "budget_line_id": bl.budget_line_id,
                    "category": bl.category,
                    "region": bl.geography.region_key(),
                    "is_revenue": bl.is_revenue,
                    "planned": dec_str(bl.planned_amount),
                    "actual": dec_str(bl.actual_amount),
                    "variance": dec_str(bl.variance),
                    "variance_pct": dec_str(pct),
                }
            )
            if bl.is_revenue:
                total_planned_rev += bl.planned_amount
                total_actual_rev += bl.actual_amount
            else:
                total_planned_exp += bl.planned_amount
                total_actual_exp += bl.actual_amount
        return {
            "period": period or "ALL",
            "lines": rows,
            "total_planned_revenue": dec_str(quantize_money(total_planned_rev)),
            "total_actual_revenue": dec_str(quantize_money(total_actual_rev)),
            "total_planned_expense": dec_str(quantize_money(total_planned_exp)),
            "total_actual_expense": dec_str(quantize_money(total_actual_exp)),
        }

    def regional_report(self, region_prefix: str, period: Optional[str] = None) -> Dict[str, Any]:
        receipts = Decimal("0.00")
        disbursements = Decimal("0.00")
        by_source: Dict[str, Decimal] = {}
        for e in self.entries:
            if period and e.period != period:
                continue
            if not e.geography.region_key().startswith(region_prefix):
                continue
            if e.is_receipt:
                receipts += e.amount
            else:
                disbursements += e.amount
            by_source[e.revenue_or_expense_source] = quantize_money(
                by_source.get(e.revenue_or_expense_source, Decimal("0.00")) + e.amount
            )
        return {
            "region_prefix": region_prefix,
            "period": period or "ALL",
            "total_receipts": dec_str(quantize_money(receipts)),
            "total_disbursements": dec_str(quantize_money(disbursements)),
            "net_balance": dec_str(quantize_money(receipts - disbursements)),
            "by_source": {k: dec_str(v) for k, v in by_source.items()},
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entries": [e.to_dict() for e in self.entries],
            "budget_lines": {k: v.to_dict() for k, v in self.budget_lines.items()},
            "recorded_revenue_refs": sorted(self.recorded_revenue_refs),
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        accounting: AccountingEngine,
        budget_hook: Optional[BudgetHook] = None,
        monetary_hook: Optional[MonetaryHook] = None,
    ) -> "TreasuryEngine":
        engine = cls(accounting=accounting, budget_hook=budget_hook, monetary_hook=monetary_hook)
        engine.entries = [TreasuryEntry.from_dict(e) for e in data.get("entries", [])]
        for k, v in data.get("budget_lines", {}).items():
            engine.budget_lines[k] = BudgetLineItem.from_dict(v)
        engine.recorded_revenue_refs = set(data.get("recorded_revenue_refs", []))
        return engine
