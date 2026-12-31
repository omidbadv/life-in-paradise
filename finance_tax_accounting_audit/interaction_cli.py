"""Section 6: Citizen & Business Panels, Careers, NPC Decisions, Notifications, Search & NVDA-friendly CLI."""

from __future__ import annotations

import io
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TextIO

from .accounting import AccountingEngine
from .audit import AuditEngine
from .core import dec_str, quantize_money, to_decimal
from .i18n import LocaleConfig, format_accessible_block, t
from .tax_returns import TaxReturnsEngine
from .tax_system import TaxType
from .treasury import TreasuryEngine


class FinanceCareer(str, Enum):
    ACCOUNTANT = "accountant"
    TAX_SPECIALIST = "tax_specialist"
    TREASURY_OFFICER = "treasury_officer"
    AUDITOR = "auditor"


CAREER_LABELS: Dict[FinanceCareer, Dict[str, str]] = {
    FinanceCareer.ACCOUNTANT: {"en": "Accountant", "fa": "حسابدار"},
    FinanceCareer.TAX_SPECIALIST: {"en": "Tax Specialist", "fa": "کارشناس مالیات"},
    FinanceCareer.TREASURY_OFFICER: {"en": "Treasury Officer", "fa": "مسئول خزانه‌داری"},
    FinanceCareer.AUDITOR: {"en": "Auditor", "fa": "حسابرس"},
}


@dataclass
class VoiceNotification:
    category: str  # due_date | liability | posted_entry | audit_result
    message_en: str
    message_fa: str
    politeness: str = "polite"  # "polite" | "assertive"

    def render(self, lang: str = "en") -> str:
        msg = self.message_fa if lang == "fa" else self.message_en
        direction = "rtl" if lang == "fa" else "ltr"
        return f'[dir="{direction}" aria-live="{self.politeness}"] [{self.category}] {msg}'


class NPCBusinessAdvisor:
    """Deterministic fictional NPC business decision helper for costs & tax obligations."""

    @staticmethod
    def recommend_payment_strategy(
        cash_reserve: Any,
        tax_liability: Any,
        safety_buffer_ratio: Any = "0.25",
    ) -> Dict[str, Any]:
        cash = quantize_money(cash_reserve)
        tax = quantize_money(tax_liability)
        ratio = to_decimal(safety_buffer_ratio)
        min_buffer = quantize_money(cash * ratio)
        spendable = quantize_money(cash - min_buffer)
        if tax <= Decimal("0"):
            action = "no_payment_needed"
            installments = 0
        elif spendable >= tax:
            action = "pay_in_full"
            installments = 1
        else:
            action = "request_installment_plan"
            installments = 3
        return {
            "action": action,
            "recommended_installments": installments,
            "cash_reserve": dec_str(cash),
            "spendable_cash": dec_str(spendable),
            "tax_liability": dec_str(tax),
        }


class RecordSearchEngine:
    """Search across tax returns, receipts, journal entries, and treasury entries."""

    @staticmethod
    def search(
        tax_returns: TaxReturnsEngine,
        accounting: AccountingEngine,
        treasury: TreasuryEngine,
        doc_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        min_amount: Optional[Any] = None,
        max_amount: Optional[Any] = None,
    ) -> List[Dict[str, str]]:
        min_a = quantize_money(min_amount) if min_amount is not None else None
        max_a = quantize_money(max_amount) if max_amount is not None else None
        results: List[Dict[str, str]] = []

        def match(dtype: str, dt: str, amt: Decimal) -> bool:
            if doc_type and dtype != doc_type:
                return False
            if date_from and dt < date_from:
                return False
            if date_to and dt > date_to:
                return False
            if min_a is not None and amt < min_a:
                return False
            if max_a is not None and amt > max_a:
                return False
            return True

        for r in tax_returns.returns.values():
            dt = r.submitted_date or r.due_date
            if match("tax_return", dt, r.calculated_tax):
                results.append(
                    {
                        "doc_type": "tax_return",
                        "id": r.return_id,
                        "date": dt,
                        "amount": dec_str(r.calculated_tax),
                        "currency": r.currency,
                        "summary": f"{r.taxpayer_id} {r.tax_type.value} {r.period}",
                    }
                )
        for rc in tax_returns.receipts.values():
            if match("receipt", rc.date, rc.amount):
                results.append(
                    {
                        "doc_type": "receipt",
                        "id": rc.receipt_id,
                        "date": rc.date,
                        "amount": dec_str(rc.amount),
                        "currency": rc.currency,
                        "summary": f"{rc.kind} for {rc.return_id}",
                    }
                )
        for je in accounting.entries:
            amt = je.total_base_debit
            if match("journal_entry", je.date, amt):
                results.append(
                    {
                        "doc_type": "journal_entry",
                        "id": je.entry_id,
                        "date": je.date,
                        "amount": dec_str(amt),
                        "currency": accounting.base_currency,
                        "summary": je.description,
                    }
                )
        for tr in treasury.entries:
            if match("treasury_entry", tr.date, tr.amount):
                results.append(
                    {
                        "doc_type": "treasury_entry",
                        "id": tr.treasury_id,
                        "date": tr.date,
                        "amount": dec_str(tr.amount),
                        "currency": tr.currency,
                        "summary": tr.revenue_or_expense_source,
                    }
                )
        return results


def build_taxpayer_panel(
    tax_returns: TaxReturnsEngine,
    taxpayer_id: str,
    locale: LocaleConfig,
) -> str:
    history = tax_returns.get_taxpayer_history(taxpayer_id)
    income = quantize_money(sum((r.gross_income for r in history), Decimal("0.00")))
    expenses = quantize_money(sum((r.deductible_expenses for r in history), Decimal("0.00")))
    liability = quantize_money(sum((r.total_liability for r in history), Decimal("0.00")))
    paid = quantize_money(sum((r.amount_paid for r in history), Decimal("0.00")))
    debt = quantize_money(sum((r.remaining_balance for r in history), Decimal("0.00")))
    status = "paid" if debt == Decimal("0.00") and history else ("open" if debt > Decimal("0") else "none")
    lang = locale.lang
    title = f"{t('menu_citizen_panel', lang=lang)} — {taxpayer_id}"
    lines = [
        f"{t('panel_income', lang=lang)}: {dec_str(income)}",
        f"{t('panel_expenses', lang=lang)}: {dec_str(expenses)}",
        f"{t('panel_tax', lang=lang)}: {dec_str(liability)}",
        f"{t('panel_paid', lang=lang)}: {dec_str(paid)}",
        f"{t('panel_debt', lang=lang)}: {dec_str(debt)}",
        f"{t('panel_status', lang=lang)}: {status}",
    ]
    return format_accessible_block(title, lines, lang=lang, politeness="polite")


def export_text_statement(
    tax_returns: TaxReturnsEngine,
    accounting: AccountingEngine,
    taxpayer_id: str,
    locale: LocaleConfig,
) -> str:
    panel = build_taxpayer_panel(tax_returns, taxpayer_id, locale)
    receipts = [rc for rc in tax_returns.receipts.values() if rc.taxpayer_id == taxpayer_id]
    parts = [panel]
    for rc in receipts:
        parts.append(rc.render_voice_ready(lang=locale.lang))
    pnl = accounting.income_statement()
    parts.append(
        format_accessible_block(
            "Income Statement (P&L)",
            [
                f"Revenue: {pnl['total_revenue']} {pnl['currency']}",
                f"Expenses: {pnl['total_expense']} {pnl['currency']}",
                f"Net Income: {pnl['net_income']} {pnl['currency']}",
            ],
            lang=locale.lang,
            politeness="polite",
        )
    )
    return "\n\n".join(parts)


class FinanceCLI:
    """Keyboard-first, text-first, NVDA-friendly CLI (no forced custom TTS engines)."""

    def __init__(
        self,
        tax_returns: TaxReturnsEngine,
        accounting: AccountingEngine,
        treasury: TreasuryEngine,
        audit: AuditEngine,
        locale: Optional[LocaleConfig] = None,
        input_fn: Optional[Callable[[str], str]] = None,
        output_stream: Optional[TextIO] = None,
    ) -> None:
        self.tax_returns = tax_returns
        self.accounting = accounting
        self.treasury = treasury
        self.audit = audit
        self.locale = locale or LocaleConfig(lang="en", is_blind=False)
        self._input_fn = input_fn or input
        self._out = output_stream if output_stream is not None else io.StringIO()

    def _emit(self, text: str) -> None:
        self._out.write(text + "\n")

    def run(self, max_steps: int = 20) -> str:
        lang = self.locale.lang
        self._emit(
            format_accessible_block(
                t("app_title", lang=lang),
                [
                    t("menu_citizen_panel", lang=lang),
                    t("menu_business_panel", lang=lang),
                    t("menu_file_return", lang=lang),
                    t("menu_search", lang=lang),
                    t("menu_transparency", lang=lang),
                    t("menu_quit", lang=lang),
                ],
                lang=lang,
                politeness="polite",
            )
        )
        for _ in range(max_steps):
            try:
                choice = self._input_fn(t("menu_prompt", lang=lang)).strip().lower()
            except EOFError:
                break
            if choice in ("0", "q", "quit", "exit"):
                self._emit(t("exiting", lang=lang))
                break
            if choice in ("1", "2"):
                tid = self._input_fn("Taxpayer ID: ").strip()
                self._emit(build_taxpayer_panel(self.tax_returns, tid, self.locale))
            elif choice == "3":
                tid = self._input_fn("Taxpayer ID: ").strip()
                auth = self._input_fn("Authority ID: ").strip()
                ttype = TaxType(self._input_fn("Tax Type: ").strip())
                period = self._input_fn("Period: ").strip()
                base_id = self._input_fn("Tax Base ID: ").strip()
                gross = self._input_fn("Gross Income: ").strip()
                ret = self.tax_returns.file_return(tid, auth, ttype, period, base_id, gross)
                self._emit(
                    format_accessible_block(
                        t("return_filed", lang=lang, return_id=ret.return_id, tax=dec_str(ret.calculated_tax), currency=ret.currency),
                        [f"Due Date: {ret.due_date}"],
                        lang=lang,
                        politeness="assertive",
                    )
                )
            elif choice == "4":
                dtype = self._input_fn("Document Type (blank for all): ").strip() or None
                rows = RecordSearchEngine.search(
                    self.tax_returns, self.accounting, self.treasury, doc_type=dtype
                )
                lines = (
                    [f"{r['doc_type']} | {r['id']} | {r['date']} | {r['amount']} {r['currency']}" for r in rows]
                    if rows
                    else [t("no_results", lang=lang)]
                )
                self._emit(format_accessible_block(t("search_results_title", lang=lang), lines, lang=lang))
            elif choice == "5":
                rep = self.audit.public_transparency_report(self.accounting, self.treasury)
                self._emit(
                    format_accessible_block(
                        t("transparency_title", lang=lang),
                        [f"{k}: {v}" for k, v in rep.items()],
                        lang=lang,
                        politeness="polite",
                    )
                )
            else:
                self._emit(t("invalid_choice", lang=lang))
        return self._out.getvalue() if isinstance(self._out, io.StringIO) else ""
