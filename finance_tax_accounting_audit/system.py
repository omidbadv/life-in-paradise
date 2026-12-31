"""Unified facade for Mission 10 Package 06 with schema_version=1 serialization, delta JSON, and E2E cycle."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

from .accounting import AccountingEngine, JournalLine
from .audit import AuditEngine, Role
from .core import (
    SCHEMA_VERSION,
    GeographyRef,
    InMemoryBankingHook,
    InMemoryBudgetHook,
    InMemoryGovernmentHook,
    InMemoryMonetaryHook,
    apply_delta,
    compute_delta,
    dec_str,
    quantize_money,
    validate_schema_version,
)
from .i18n import LocaleConfig
from .tax_returns import TaxDossier, TaxReturnsEngine
from .tax_system import TaxSystemEngine, TaxType
from .treasury import BudgetLineItem, TreasuryEngine, TreasuryTransactionType


class FinanceTaxAccountingSystem:
    """Top-level coordinator integrating Tax, Returns, Accounting, Treasury, Audit, and Accessibility."""

    def __init__(
        self,
        base_currency: str = "PRD",
        locale: Optional[LocaleConfig] = None,
        banking_hook: Optional[InMemoryBankingHook] = None,
        budget_hook: Optional[InMemoryBudgetHook] = None,
        government_hook: Optional[InMemoryGovernmentHook] = None,
        monetary_hook: Optional[InMemoryMonetaryHook] = None,
    ) -> None:
        self.base_currency = base_currency
        self.locale = locale or LocaleConfig(lang="en", is_blind=False)
        self.banking_hook = banking_hook or InMemoryBankingHook()
        self.budget_hook = budget_hook or InMemoryBudgetHook()
        self.government_hook = government_hook or InMemoryGovernmentHook()
        self.monetary_hook = monetary_hook or InMemoryMonetaryHook()

        self.tax_system = TaxSystemEngine(government_hook=self.government_hook)
        self.tax_returns = TaxReturnsEngine(self.tax_system, self.banking_hook)
        self.accounting = AccountingEngine(base_currency=base_currency)
        self.treasury = TreasuryEngine(
            accounting=self.accounting,
            budget_hook=self.budget_hook,
            monetary_hook=self.monetary_hook,
        )
        self.audit = AuditEngine()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "base_currency": self.base_currency,
            "locale": self.locale.to_dict(),
            "banking_hook": self.banking_hook.to_dict(),
            "budget_hook": self.budget_hook.to_dict(),
            "monetary_hook": self.monetary_hook.to_dict(),
            "tax_system": self.tax_system.to_dict(),
            "tax_returns": self.tax_returns.to_dict(),
            "accounting": self.accounting.to_dict(),
            "treasury": self.treasury.to_dict(),
            "audit": self.audit.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FinanceTaxAccountingSystem":
        validate_schema_version(data)
        base_currency = data.get("base_currency", "PRD")
        locale = LocaleConfig.from_dict(data.get("locale", {}))
        banking_hook = InMemoryBankingHook.from_dict(data.get("banking_hook", {}))
        budget_hook = InMemoryBudgetHook.from_dict(data.get("budget_hook", {}))
        monetary_hook = InMemoryMonetaryHook.from_dict(data.get("monetary_hook", {}))

        sys_obj = cls(
            base_currency=base_currency,
            locale=locale,
            banking_hook=banking_hook,
            budget_hook=budget_hook,
            monetary_hook=monetary_hook,
        )
        sys_obj.tax_system = TaxSystemEngine.from_dict(
            data.get("tax_system", {}), government_hook=sys_obj.government_hook
        )
        sys_obj.tax_returns = TaxReturnsEngine.from_dict(
            data.get("tax_returns", {}),
            tax_system=sys_obj.tax_system,
            banking_hook=sys_obj.banking_hook,
        )
        sys_obj.accounting = AccountingEngine.from_dict(data.get("accounting", {}))
        sys_obj.treasury = TreasuryEngine.from_dict(
            data.get("treasury", {}),
            accounting=sys_obj.accounting,
            budget_hook=sys_obj.budget_hook,
            monetary_hook=sys_obj.monetary_hook,
        )
        sys_obj.audit = AuditEngine.from_dict(data.get("audit", {}))
        return sys_obj

    def compute_delta_from(self, base_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        validate_schema_version(base_snapshot)
        return {
            "schema_version": SCHEMA_VERSION,
            "delta_type": "diff",
            "changes": compute_delta(base_snapshot, self.to_dict()),
        }

    @classmethod
    def from_delta(cls, base_snapshot: Dict[str, Any], delta_payload: Dict[str, Any]) -> "FinanceTaxAccountingSystem":
        validate_schema_version(base_snapshot)
        validate_schema_version(delta_payload)
        merged = apply_delta(base_snapshot, delta_payload["changes"])
        return cls.from_dict(merged)

    def execute_e2e_cycle(
        self,
        citizen_id: str,
        seller_id: str,
        authority_id: str,
        geography: GeographyRef,
        period: str,
        date: str,
        income_amount: Any,
        purchase_amount: Any,
        budget_line_id: str = "bl_tax_rev_01",
    ) -> Dict[str, Any]:
        """Run full traceable cycle:
        Income -> Bank deposit -> Purchase payment -> Seller revenue ->
        Tax calculated -> Tax paid -> Revenue enters treasury ->
        Double-entry journal posted -> Reports generated (P&L, Balance Sheet, Treasury Variance).
        """
        inc = quantize_money(income_amount)
        pur = quantize_money(purchase_amount)
        citizen_acct = f"acct_{citizen_id}"
        seller_acct = f"acct_{seller_id}"
        self.banking_hook.ensure_account(citizen_acct, Decimal("0.00"))
        self.banking_hook.ensure_account(seller_acct, Decimal("0.00"))
        self.banking_hook.ensure_account(self.tax_returns.treasury_bank_account_id, Decimal("0.00"))

        if seller_id not in {d.taxpayer_id for d in self.tax_returns.dossiers.values()}:
            self.tax_returns.create_dossier(
                TaxDossier(
                    dossier_id=f"dos_{seller_id}",
                    taxpayer_id=seller_id,
                    entity_type="company",
                    name=f"Fictional Enterprise {seller_id}",
                    geography=geography,
                    bank_account_id=seller_acct,
                    sector="retail",
                    currency=self.base_currency,
                )
            )
        if budget_line_id not in self.treasury.budget_lines:
            self.treasury.register_budget_line(
                BudgetLineItem(
                    budget_line_id=budget_line_id,
                    period=period,
                    geography=geography,
                    category="corporate_profit_tax",
                    planned_amount=Decimal("500.00"),
                    is_revenue=True,
                )
            )

        # 1. Citizen/business income -> Bank deposit
        deposit_tx = self.banking_hook.deposit(
            citizen_acct, inc, self.base_currency, f"salary_{citizen_id}_{period}", "Monthly income deposit"
        )
        # 2. Purchase / service payment
        purchase_tx = self.banking_hook.pay(
            citizen_acct, seller_acct, pur, self.base_currency, f"inv_{seller_id}_{period}", "Purchase/service payment"
        )
        # 3. Seller revenue recorded in double-entry accounting
        seller_je = self.accounting.post_entry(
            period=period,
            date=date,
            description=f"Seller revenue from {citizen_id}",
            lines=[
                JournalLine("1000", debit=pur, currency=self.base_currency, memo="Cash received"),
                JournalLine("4000", credit=pur, currency=self.base_currency, memo="Sales revenue"),
            ],
            source_doc_type="invoice",
            source_doc_id=f"inv_{seller_id}_{period}",
            bank_tx_id=purchase_tx,
        )
        # 4. Tax calculated & return filed
        tax_ret = self.tax_returns.file_return(
            taxpayer_id=seller_id,
            authority_id=authority_id,
            tax_type=TaxType.CORPORATE_PROFIT,
            period=period,
            tax_base_id=f"profit_{seller_id}_{period}",
            gross_income=pur,
            deductible_expenses=Decimal("0.00"),
            submitted_date=date,
            source_doc_ids=[seller_je.entry_id],
        )
        # 5. Tax paid via banking hook
        receipt = self.tax_returns.pay_return(tax_ret.return_id, tax_ret.calculated_tax, date=date)
        # 6. Revenue enters treasury & double-entry journal posted
        treasury_entry = self.treasury.record_receipt(
            tx_type=TreasuryTransactionType.TAX_RECEIPT,
            revenue_source="corporate_profit_tax",
            amount=receipt.amount,
            currency=receipt.currency,
            period=period,
            date=date,
            geography=geography,
            source_ref_id=receipt.receipt_id,
            budget_line_id=budget_line_id,
            bank_tx_id=receipt.bank_tx_id,
            description=f"Tax receipt from {seller_id}",
        )
        # 7. Append to hash-chained audit log
        audit_entry = self.audit.log.append(
            timestamp=date,
            actor_id="system_e2e",
            actor_role=Role.MANAGER,
            action="e2e_tax_treasury_cycle",
            target_type="treasury_entry",
            target_id=treasury_entry.treasury_id,
            payload_summary=f"tax={dec_str(receipt.amount)} {receipt.currency}",
        )
        # 8. Generate reports
        return {
            "deposit_tx_id": deposit_tx,
            "purchase_tx_id": purchase_tx,
            "seller_journal_entry_id": seller_je.entry_id,
            "tax_return_id": tax_ret.return_id,
            "receipt_id": receipt.receipt_id,
            "treasury_entry_id": treasury_entry.treasury_id,
            "treasury_journal_entry_id": treasury_entry.journal_entry_id,
            "audit_log_hash": audit_entry.entry_hash,
            "income_statement": self.accounting.income_statement(period=period),
            "balance_sheet": self.accounting.balance_sheet(),
            "treasury_variance": self.treasury.budget_variance_report(period=period),
        }
