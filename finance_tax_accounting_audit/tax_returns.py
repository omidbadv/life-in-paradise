"""Section 2: Tax Returns, Collection, Penalties, Installments, Amendments & Voice-Ready Receipts."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

from .core import (
    BankingHook,
    GeographyRef,
    ValidationError,
    dec_str,
    generate_id,
    quantize_money,
    quantize_rate,
    to_decimal,
)
from .i18n import format_accessible_block, t
from .tax_system import TaxSystemEngine, TaxType


class ReturnStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    ASSESSED = "assessed"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERPAID_REFUNDED = "overpaid_refunded"
    AMENDED = "amended"
    DELINQUENT = "delinquent"


@dataclass
class TaxDossier:
    """Tax dossier/file for an individual citizen or legal business entity."""

    dossier_id: str
    taxpayer_id: str
    entity_type: str  # "individual" | "company" | "organization"
    name: str
    geography: GeographyRef
    bank_account_id: str
    sector: str = ""
    job_title: str = ""
    currency: str = "PRD"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dossier_id": self.dossier_id,
            "taxpayer_id": self.taxpayer_id,
            "entity_type": self.entity_type,
            "name": self.name,
            "geography": self.geography.to_dict(),
            "bank_account_id": self.bank_account_id,
            "sector": self.sector,
            "job_title": self.job_title,
            "currency": self.currency,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxDossier":
        return cls(
            dossier_id=data["dossier_id"],
            taxpayer_id=data["taxpayer_id"],
            entity_type=data["entity_type"],
            name=data["name"],
            geography=GeographyRef.from_dict(data["geography"]),
            bank_account_id=data["bank_account_id"],
            sector=data.get("sector", ""),
            job_title=data.get("job_title", ""),
            currency=data.get("currency", "PRD"),
        )


@dataclass
class TaxReturn:
    return_id: str
    dossier_id: str
    taxpayer_id: str
    authority_id: str
    tax_type: TaxType
    period: str
    tax_base_id: str
    currency: str
    gross_income: Decimal
    deductible_expenses: Decimal
    taxable_assets: Decimal
    taxable_base: Decimal
    calculated_tax: Decimal
    rule_id: str
    due_date: str
    penalties: Decimal = Decimal("0.00")
    amount_paid: Decimal = Decimal("0.00")
    refund_amount: Decimal = Decimal("0.00")
    submitted_date: Optional[str] = None
    status: ReturnStatus = ReturnStatus.DRAFT
    is_amended: bool = False
    supersedes_return_id: Optional[str] = None
    linked_bank_tx_ids: List[str] = field(default_factory=list)
    receipt_ids: List[str] = field(default_factory=list)
    source_doc_ids: List[str] = field(default_factory=list)

    @property
    def total_liability(self) -> Decimal:
        return quantize_money(self.calculated_tax + self.penalties)

    @property
    def remaining_balance(self) -> Decimal:
        bal = self.total_liability - self.amount_paid
        return quantize_money(bal if bal > Decimal("0") else Decimal("0.00"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "return_id": self.return_id,
            "dossier_id": self.dossier_id,
            "taxpayer_id": self.taxpayer_id,
            "authority_id": self.authority_id,
            "tax_type": self.tax_type.value,
            "period": self.period,
            "tax_base_id": self.tax_base_id,
            "currency": self.currency,
            "gross_income": dec_str(self.gross_income),
            "deductible_expenses": dec_str(self.deductible_expenses),
            "taxable_assets": dec_str(self.taxable_assets),
            "taxable_base": dec_str(self.taxable_base),
            "calculated_tax": dec_str(self.calculated_tax),
            "rule_id": self.rule_id,
            "due_date": self.due_date,
            "penalties": dec_str(self.penalties),
            "amount_paid": dec_str(self.amount_paid),
            "refund_amount": dec_str(self.refund_amount),
            "submitted_date": self.submitted_date,
            "status": self.status.value,
            "is_amended": self.is_amended,
            "supersedes_return_id": self.supersedes_return_id,
            "linked_bank_tx_ids": list(self.linked_bank_tx_ids),
            "receipt_ids": list(self.receipt_ids),
            "source_doc_ids": list(self.source_doc_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxReturn":
        return cls(
            return_id=data["return_id"],
            dossier_id=data["dossier_id"],
            taxpayer_id=data["taxpayer_id"],
            authority_id=data["authority_id"],
            tax_type=TaxType(data["tax_type"]),
            period=data["period"],
            tax_base_id=data["tax_base_id"],
            currency=data["currency"],
            gross_income=quantize_money(data["gross_income"]),
            deductible_expenses=quantize_money(data["deductible_expenses"]),
            taxable_assets=quantize_money(data["taxable_assets"]),
            taxable_base=quantize_money(data["taxable_base"]),
            calculated_tax=quantize_money(data["calculated_tax"]),
            rule_id=data["rule_id"],
            due_date=data["due_date"],
            penalties=quantize_money(data.get("penalties", "0.00")),
            amount_paid=quantize_money(data.get("amount_paid", "0.00")),
            refund_amount=quantize_money(data.get("refund_amount", "0.00")),
            submitted_date=data.get("submitted_date"),
            status=ReturnStatus(data.get("status", "draft")),
            is_amended=bool(data.get("is_amended", False)),
            supersedes_return_id=data.get("supersedes_return_id"),
            linked_bank_tx_ids=list(data.get("linked_bank_tx_ids", [])),
            receipt_ids=list(data.get("receipt_ids", [])),
            source_doc_ids=list(data.get("source_doc_ids", [])),
        )


@dataclass
class InstallmentPlan:
    plan_id: str
    return_id: str
    total_amount: Decimal
    num_installments: int
    installment_amount: Decimal
    paid_installments: int = 0
    remaining_balance: Decimal = Decimal("0.00")
    status: str = "active"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "return_id": self.return_id,
            "total_amount": dec_str(self.total_amount),
            "num_installments": self.num_installments,
            "installment_amount": dec_str(self.installment_amount),
            "paid_installments": self.paid_installments,
            "remaining_balance": dec_str(self.remaining_balance),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstallmentPlan":
        return cls(
            plan_id=data["plan_id"],
            return_id=data["return_id"],
            total_amount=quantize_money(data["total_amount"]),
            num_installments=int(data["num_installments"]),
            installment_amount=quantize_money(data["installment_amount"]),
            paid_installments=int(data.get("paid_installments", 0)),
            remaining_balance=quantize_money(data.get("remaining_balance", "0.00")),
            status=data.get("status", "active"),
        )


@dataclass
class TaxReceipt:
    receipt_id: str
    return_id: str
    taxpayer_id: str
    amount: Decimal
    currency: str
    remaining_balance: Decimal
    date: str
    bank_tx_id: str
    kind: str = "payment"  # "payment" | "refund"

    def render_voice_ready(self, lang: str = "en") -> str:
        title = t("receipt_title", lang=lang)
        body = t(
            "receipt_body",
            lang=lang,
            receipt_id=self.receipt_id,
            taxpayer_id=self.taxpayer_id,
            amount=dec_str(self.amount),
            currency=self.currency,
            return_id=self.return_id,
            balance=dec_str(self.remaining_balance),
        )
        return format_accessible_block(
            title,
            [body, f"Date: {self.date}", f"Bank TX: {self.bank_tx_id}", f"Kind: {self.kind}"],
            lang=lang,
            politeness="polite",
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "return_id": self.return_id,
            "taxpayer_id": self.taxpayer_id,
            "amount": dec_str(self.amount),
            "currency": self.currency,
            "remaining_balance": dec_str(self.remaining_balance),
            "date": self.date,
            "bank_tx_id": self.bank_tx_id,
            "kind": self.kind,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxReceipt":
        return cls(
            receipt_id=data["receipt_id"],
            return_id=data["return_id"],
            taxpayer_id=data["taxpayer_id"],
            amount=quantize_money(data["amount"]),
            currency=data["currency"],
            remaining_balance=quantize_money(data["remaining_balance"]),
            date=data["date"],
            bank_tx_id=data["bank_tx_id"],
            kind=data.get("kind", "payment"),
        )


class TaxReturnsEngine:
    """Lifecycle engine for dossiers, returns, payments, penalties, installments, and amendments."""

    def __init__(
        self,
        tax_system: TaxSystemEngine,
        banking_hook: BankingHook,
        treasury_bank_account_id: str = "TREASURY_MAIN",
    ) -> None:
        self.tax_system = tax_system
        self.banking_hook = banking_hook
        self.treasury_bank_account_id = treasury_bank_account_id
        self.dossiers: Dict[str, TaxDossier] = {}
        self.returns: Dict[str, TaxReturn] = {}
        self.installment_plans: Dict[str, InstallmentPlan] = {}
        self.receipts: Dict[str, TaxReceipt] = {}

    def create_dossier(self, dossier: TaxDossier) -> TaxDossier:
        if dossier.taxpayer_id in {d.taxpayer_id for d in self.dossiers.values()}:
            raise ValidationError(f"Dossier already exists for taxpayer {dossier.taxpayer_id}")
        self.dossiers[dossier.dossier_id] = dossier
        return dossier

    def get_dossier_by_taxpayer(self, taxpayer_id: str) -> TaxDossier:
        for d in self.dossiers.values():
            if d.taxpayer_id == taxpayer_id:
                return d
        raise ValidationError(f"No tax dossier for taxpayer {taxpayer_id}")

    def file_return(
        self,
        taxpayer_id: str,
        authority_id: str,
        tax_type: TaxType,
        period: str,
        tax_base_id: str,
        gross_income: Any,
        deductible_expenses: Any = "0.00",
        taxable_assets: Any = "0.00",
        due_date: str = "2026-12-31",
        submitted_date: str = "2026-12-30",
        source_doc_ids: Optional[List[str]] = None,
        allow_amended_override: bool = False,
        supersedes_return_id: Optional[str] = None,
    ) -> TaxReturn:
        dossier = self.get_dossier_by_taxpayer(taxpayer_id)
        gross = quantize_money(gross_income, "gross_income")
        ded = quantize_money(deductible_expenses, "deductible_expenses")
        assets = quantize_money(taxable_assets, "taxable_assets")
        if gross < Decimal("0") or ded < Decimal("0") or assets < Decimal("0"):
            raise ValidationError("Income, deductions, and assets cannot be negative")

        if tax_type == TaxType.PROPERTY_ASSET:
            taxable_base = assets
        elif tax_type == TaxType.CORPORATE_PROFIT or tax_type == TaxType.PERSONAL_INCOME:
            taxable_base = max(Decimal("0.00"), gross - ded)
        else:
            taxable_base = gross

        if not allow_amended_override:
            self.tax_system.assert_and_mark_taxed(taxpayer_id, tax_type, tax_base_id, period)

        rule, tax_amount = self.tax_system.calculate_tax(
            authority_id=authority_id,
            tax_type=tax_type,
            gross_base=taxable_base,
            period=period,
            entity_type=dossier.entity_type,
            sector=dossier.sector,
            job_title=dossier.job_title,
        )
        ret = TaxReturn(
            return_id=generate_id("ret"),
            dossier_id=dossier.dossier_id,
            taxpayer_id=taxpayer_id,
            authority_id=authority_id,
            tax_type=tax_type,
            period=period,
            tax_base_id=tax_base_id,
            currency=rule.currency,
            gross_income=gross,
            deductible_expenses=ded,
            taxable_assets=assets,
            taxable_base=quantize_money(taxable_base),
            calculated_tax=tax_amount,
            rule_id=rule.rule_id,
            due_date=due_date,
            submitted_date=submitted_date,
            status=ReturnStatus.ASSESSED,
            is_amended=allow_amended_override,
            supersedes_return_id=supersedes_return_id,
            source_doc_ids=list(source_doc_ids or []),
        )
        self.returns[ret.return_id] = ret
        return ret

    def review_return(self, return_id: str, approve: bool = True) -> TaxReturn:
        ret = self.returns[return_id]
        ret.status = ReturnStatus.ASSESSED if approve else ReturnStatus.UNDER_REVIEW
        return ret

    def apply_late_penalty(self, return_id: str, penalty_rate: Any) -> Decimal:
        ret = self.returns[return_id]
        rate = quantize_rate(penalty_rate, "penalty_rate")
        if rate <= Decimal("0"):
            raise ValidationError("penalty_rate must be positive")
        penalty = quantize_money(ret.remaining_balance * rate)
        ret.penalties = quantize_money(ret.penalties + penalty)
        if ret.remaining_balance > Decimal("0"):
            ret.status = ReturnStatus.DELINQUENT
        return penalty

    def pay_return(self, return_id: str, amount: Any, date: str) -> TaxReceipt:
        ret = self.returns[return_id]
        dossier = self.dossiers[ret.dossier_id]
        pay_amt = quantize_money(amount, "payment_amount")
        if pay_amt <= Decimal("0"):
            raise ValidationError("Payment amount must be positive")
        if pay_amt > ret.remaining_balance:
            raise ValidationError(
                f"Payment {pay_amt} exceeds remaining balance {ret.remaining_balance}"
            )
        bank_tx_id = self.banking_hook.pay(
            from_account_id=dossier.bank_account_id,
            to_account_id=self.treasury_bank_account_id,
            amount=pay_amt,
            currency=ret.currency,
            reference_id=ret.return_id,
            memo=f"Tax payment {ret.tax_type.value} ({ret.period})",
        )
        ret.amount_paid = quantize_money(ret.amount_paid + pay_amt)
        ret.linked_bank_tx_ids.append(bank_tx_id)
        ret.status = (
            ReturnStatus.PAID if ret.remaining_balance == Decimal("0.00") else ReturnStatus.PARTIALLY_PAID
        )
        receipt = TaxReceipt(
            receipt_id=generate_id("rcpt"),
            return_id=ret.return_id,
            taxpayer_id=ret.taxpayer_id,
            amount=pay_amt,
            currency=ret.currency,
            remaining_balance=ret.remaining_balance,
            date=date,
            bank_tx_id=bank_tx_id,
            kind="payment",
        )
        self.receipts[receipt.receipt_id] = receipt
        ret.receipt_ids.append(receipt.receipt_id)
        return receipt

    def create_installment_plan(self, return_id: str, num_installments: int) -> InstallmentPlan:
        if num_installments < 2:
            raise ValidationError("Installment plan requires at least 2 installments")
        ret = self.returns[return_id]
        total = ret.remaining_balance
        if total <= Decimal("0"):
            raise ValidationError("Cannot create installment plan for settled return")
        per_inst = quantize_money(total / to_decimal(num_installments))
        plan = InstallmentPlan(
            plan_id=generate_id("inst"),
            return_id=return_id,
            total_amount=total,
            num_installments=num_installments,
            installment_amount=per_inst,
            paid_installments=0,
            remaining_balance=total,
        )
        self.installment_plans[plan.plan_id] = plan
        return plan

    def pay_installment(self, plan_id: str, date: str) -> TaxReceipt:
        plan = self.installment_plans[plan_id]
        if plan.status != "active":
            raise ValidationError(f"Installment plan {plan_id} is not active")
        is_last = (plan.paid_installments + 1) >= plan.num_installments
        pay_amt = plan.remaining_balance if is_last else min(plan.installment_amount, plan.remaining_balance)
        receipt = self.pay_return(plan.return_id, pay_amt, date)
        plan.paid_installments += 1
        plan.remaining_balance = quantize_money(plan.remaining_balance - pay_amt)
        if plan.remaining_balance <= Decimal("0"):
            plan.remaining_balance = Decimal("0.00")
            plan.status = "completed"
        return receipt

    def amend_return(
        self,
        original_return_id: str,
        new_gross_income: Any,
        new_deductible_expenses: Any,
        date: str,
        new_taxable_assets: Any = "0.00",
    ) -> Tuple[TaxReturn, Optional[TaxReceipt]]:
        orig = self.returns[original_return_id]
        orig.status = ReturnStatus.AMENDED
        amended = self.file_return(
            taxpayer_id=orig.taxpayer_id,
            authority_id=orig.authority_id,
            tax_type=orig.tax_type,
            period=orig.period,
            tax_base_id=orig.tax_base_id,
            gross_income=new_gross_income,
            deductible_expenses=new_deductible_expenses,
            taxable_assets=new_taxable_assets,
            due_date=orig.due_date,
            submitted_date=date,
            source_doc_ids=orig.source_doc_ids,
            allow_amended_override=True,
            supersedes_return_id=orig.return_id,
        )
        amended.amount_paid = orig.amount_paid
        refund_receipt: Optional[TaxReceipt] = None
        overpayment = quantize_money(orig.amount_paid - amended.total_liability)
        if overpayment > Decimal("0"):
            dossier = self.dossiers[orig.dossier_id]
            bank_tx_id = self.banking_hook.pay(
                from_account_id=self.treasury_bank_account_id,
                to_account_id=dossier.bank_account_id,
                amount=overpayment,
                currency=amended.currency,
                reference_id=amended.return_id,
                memo=f"Tax overpayment refund for {orig.return_id}",
            )
            amended.refund_amount = overpayment
            amended.amount_paid = quantize_money(amended.amount_paid - overpayment)
            amended.status = ReturnStatus.OVERPAID_REFUNDED
            refund_receipt = TaxReceipt(
                receipt_id=generate_id("rfnd"),
                return_id=amended.return_id,
                taxpayer_id=amended.taxpayer_id,
                amount=overpayment,
                currency=amended.currency,
                remaining_balance=Decimal("0.00"),
                date=date,
                bank_tx_id=bank_tx_id,
                kind="refund",
            )
            self.receipts[refund_receipt.receipt_id] = refund_receipt
            amended.receipt_ids.append(refund_receipt.receipt_id)
        elif amended.remaining_balance == Decimal("0.00"):
            amended.status = ReturnStatus.PAID
        else:
            amended.status = ReturnStatus.PARTIALLY_PAID if amended.amount_paid > Decimal("0") else ReturnStatus.ASSESSED
        return amended, refund_receipt

    def get_taxpayer_history(self, taxpayer_id: str) -> List[TaxReturn]:
        return [r for r in self.returns.values() if r.taxpayer_id == taxpayer_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "treasury_bank_account_id": self.treasury_bank_account_id,
            "dossiers": {k: v.to_dict() for k, v in self.dossiers.items()},
            "returns": {k: v.to_dict() for k, v in self.returns.items()},
            "installment_plans": {k: v.to_dict() for k, v in self.installment_plans.items()},
            "receipts": {k: v.to_dict() for k, v in self.receipts.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        tax_system: TaxSystemEngine,
        banking_hook: BankingHook,
    ) -> "TaxReturnsEngine":
        engine = cls(
            tax_system=tax_system,
            banking_hook=banking_hook,
            treasury_bank_account_id=data.get("treasury_bank_account_id", "TREASURY_MAIN"),
        )
        for k, v in data.get("dossiers", {}).items():
            engine.dossiers[k] = TaxDossier.from_dict(v)
        for k, v in data.get("returns", {}).items():
            engine.returns[k] = TaxReturn.from_dict(v)
        for k, v in data.get("installment_plans", {}).items():
            engine.installment_plans[k] = InstallmentPlan.from_dict(v)
        for k, v in data.get("receipts", {}).items():
            engine.receipts[k] = TaxReceipt.from_dict(v)
        return engine
