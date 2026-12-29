"""Income streams, payroll, progressive income tax, VAT, and tax filing.

Provides hooks for ``jobs_sim/``, ``creative_arts/``, ``education_system/``,
``mission_gen/``, and ``infrastructure_system/`` (property & utility taxes).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .currency import Money, MoneyInput, to_decimal

SCHEMA_VERSION = 1

INCOME_TYPES: Tuple[str, ...] = (
    "salary",
    "freelance",
    "business_profit",
    "rent",
    "dividend",
    "scholarship",
    "mission_reward",
    "royalty",
    "other",
)


@dataclass
class TaxBracket:
    """Single progressive income tax bracket."""

    upper_bound: Optional[Decimal]  # None means infinity (top bracket)
    rate: Decimal  # e.g. Decimal("0.10") for 10%

    def to_dict(self) -> Dict[str, Optional[str]]:
        return {
            "upper_bound": str(self.upper_bound) if self.upper_bound is not None else None,
            "rate": str(self.rate),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TaxBracket":
        ub = data.get("upper_bound")
        return cls(
            upper_bound=to_decimal(str(ub)) if ub is not None else None,
            rate=to_decimal(str(data["rate"])),
        )


DEFAULT_PROGRESSIVE_BRACKETS: Tuple[TaxBracket, ...] = (
    TaxBracket(Decimal("12000"), Decimal("0.00")),
    TaxBracket(Decimal("36000"), Decimal("0.10")),
    TaxBracket(Decimal("75000"), Decimal("0.18")),
    TaxBracket(Decimal("150000"), Decimal("0.25")),
    TaxBracket(Decimal("300000"), Decimal("0.32")),
    TaxBracket(None, Decimal("0.38")),
)


@dataclass
class IncomeRecord:
    """Individual income entry tied to a source module."""

    record_id: str
    taxpayer_id: str
    source_type: str  # see INCOME_TYPES
    source_module: str  # e.g. "jobs_sim", "creative_arts", "education_system", "mission_gen"
    gross_amount: Money
    description: str
    year: int
    month: int
    day: int
    province_id: str = "PROV-001"
    taxable: bool = True
    withheld_tax: Money = field(default_factory=lambda: Money.zero("PRD"))

    def to_dict(self) -> Dict[str, object]:
        return {
            "record_id": self.record_id,
            "taxpayer_id": self.taxpayer_id,
            "source_type": self.source_type,
            "source_module": self.source_module,
            "gross_amount": self.gross_amount.to_dict(),
            "description": self.description,
            "year": self.year,
            "month": self.month,
            "day": self.day,
            "province_id": self.province_id,
            "taxable": self.taxable,
            "withheld_tax": self.withheld_tax.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "IncomeRecord":
        return cls(
            record_id=str(data["record_id"]),
            taxpayer_id=str(data["taxpayer_id"]),
            source_type=str(data["source_type"]),
            source_module=str(data.get("source_module", "general")),
            gross_amount=Money.from_dict(data["gross_amount"]),  # type: ignore[arg-type]
            description=str(data.get("description", "")),
            year=int(data["year"]),
            month=int(data["month"]),
            day=int(data["day"]),
            province_id=str(data.get("province_id", "PROV-001")),
            taxable=bool(data.get("taxable", True)),
            withheld_tax=Money.from_dict(data["withheld_tax"])  # type: ignore[arg-type]
            if "withheld_tax" in data
            else Money.zero("PRD"),
        )


@dataclass
class TaxDeduction:
    """Taxable income deduction (reduces taxable base)."""

    deduction_id: str
    taxpayer_id: str
    label: str
    amount: Money
    year: int
    month: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
        return {
            "deduction_id": self.deduction_id,
            "taxpayer_id": self.taxpayer_id,
            "label": self.label,
            "amount": self.amount.to_dict(),
            "year": self.year,
            "month": self.month,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TaxDeduction":
        return cls(
            deduction_id=str(data["deduction_id"]),
            taxpayer_id=str(data["taxpayer_id"]),
            label=str(data["label"]),
            amount=Money.from_dict(data["amount"]),  # type: ignore[arg-type]
            year=int(data["year"]),
            month=int(data["month"]) if data.get("month") is not None else None,
        )


@dataclass
class TaxCredit:
    """Direct tax credit (reduces final tax owed dollar-for-dollar)."""

    credit_id: str
    taxpayer_id: str
    label: str
    amount: Money
    year: int
    month: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
        return {
            "credit_id": self.credit_id,
            "taxpayer_id": self.taxpayer_id,
            "label": self.label,
            "amount": self.amount.to_dict(),
            "year": self.year,
            "month": self.month,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TaxCredit":
        return cls(
            credit_id=str(data["credit_id"]),
            taxpayer_id=str(data["taxpayer_id"]),
            label=str(data["label"]),
            amount=Money.from_dict(data["amount"]),  # type: ignore[arg-type]
            year=int(data["year"]),
            month=int(data["month"]) if data.get("month") is not None else None,
        )


@dataclass
class TaxReceipt:
    """Generated tax filing receipt with full bracket and balance breakdown."""

    receipt_id: str
    taxpayer_id: str
    period: str  # e.g. "2026" or "2026-03"
    filing_type: str  # "annual" | "monthly"
    gross_income: Money
    taxable_income: Money
    total_deductions: Money
    total_credits: Money
    bracket_breakdown: List[Dict[str, str]]
    income_tax: Money
    business_tax: Money
    property_utility_tax: Money
    vat_paid: Money
    withheld_tax: Money
    penalty: Money
    net_tax_due: Money
    refund_amount: Money
    balance_owed: Money
    is_late: bool = False

    def describe(self, lang: str = "fa") -> str:
        if lang == "fa":
            if self.refund_amount.amount > 0:
                settlement = f"بازپرداخت: {self.refund_amount.format('fa')}"
            else:
                settlement = f"مانده قابل پرداخت: {self.balance_owed.format('fa')}"
            return (
                f"رسید مالیاتی {self.receipt_id} برای دوره {self.period}: "
                f"درآمد ناخالص {self.gross_income.format('fa')}، "
                f"درآمد مشمول مالیات {self.taxable_income.format('fa')}، "
                f"مالیات خالص {self.net_tax_due.format('fa')}، {settlement}."
            )
        if self.refund_amount.amount > 0:
            settlement = f"Refund: {self.refund_amount.format('en')}"
        else:
            settlement = f"Balance owed: {self.balance_owed.format('en')}"
        return (
            f"Tax receipt {self.receipt_id} for {self.period}: "
            f"gross income {self.gross_income.format('en')}, "
            f"taxable income {self.taxable_income.format('en')}, "
            f"net tax {self.net_tax_due.format('en')}, {settlement}."
        )

    def to_dict(self) -> Dict[str, object]:
        return {
            "receipt_id": self.receipt_id,
            "taxpayer_id": self.taxpayer_id,
            "period": self.period,
            "filing_type": self.filing_type,
            "gross_income": self.gross_income.to_dict(),
            "taxable_income": self.taxable_income.to_dict(),
            "total_deductions": self.total_deductions.to_dict(),
            "total_credits": self.total_credits.to_dict(),
            "bracket_breakdown": list(self.bracket_breakdown),
            "income_tax": self.income_tax.to_dict(),
            "business_tax": self.business_tax.to_dict(),
            "property_utility_tax": self.property_utility_tax.to_dict(),
            "vat_paid": self.vat_paid.to_dict(),
            "withheld_tax": self.withheld_tax.to_dict(),
            "penalty": self.penalty.to_dict(),
            "net_tax_due": self.net_tax_due.to_dict(),
            "refund_amount": self.refund_amount.to_dict(),
            "balance_owed": self.balance_owed.to_dict(),
            "is_late": self.is_late,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TaxReceipt":
        return cls(
            receipt_id=str(data["receipt_id"]),
            taxpayer_id=str(data["taxpayer_id"]),
            period=str(data["period"]),
            filing_type=str(data["filing_type"]),
            gross_income=Money.from_dict(data["gross_income"]),  # type: ignore[arg-type]
            taxable_income=Money.from_dict(data["taxable_income"]),  # type: ignore[arg-type]
            total_deductions=Money.from_dict(data["total_deductions"]),  # type: ignore[arg-type]
            total_credits=Money.from_dict(data["total_credits"]),  # type: ignore[arg-type]
            bracket_breakdown=list(data.get("bracket_breakdown", [])),  # type: ignore[arg-type]
            income_tax=Money.from_dict(data["income_tax"]),  # type: ignore[arg-type]
            business_tax=Money.from_dict(data["business_tax"]),  # type: ignore[arg-type]
            property_utility_tax=Money.from_dict(data["property_utility_tax"]),  # type: ignore[arg-type]
            vat_paid=Money.from_dict(data["vat_paid"]),  # type: ignore[arg-type]
            withheld_tax=Money.from_dict(data["withheld_tax"]),  # type: ignore[arg-type]
            penalty=Money.from_dict(data["penalty"]),  # type: ignore[arg-type]
            net_tax_due=Money.from_dict(data["net_tax_due"]),  # type: ignore[arg-type]
            refund_amount=Money.from_dict(data["refund_amount"]),  # type: ignore[arg-type]
            balance_owed=Money.from_dict(data["balance_owed"]),  # type: ignore[arg-type]
            is_late=bool(data.get("is_late", False)),
        )


class TaxSystem:
    """Progressive income tax, corporate tax, VAT, and property/utility tax engine."""

    def __init__(
        self,
        *,
        primary_currency: str = "PRD",
        brackets: Optional[Sequence[TaxBracket]] = None,
        corporate_tax_rate: MoneyInput = Decimal("0.20"),
        default_vat_rate: MoneyInput = Decimal("0.09"),
        property_tax_rate: MoneyInput = Decimal("0.012"),
        utility_tax_rate: MoneyInput = Decimal("0.05"),
        late_penalty_rate: MoneyInput = Decimal("0.08"),
    ) -> None:
        self.primary_currency = primary_currency.upper()
        self.brackets: List[TaxBracket] = list(brackets or DEFAULT_PROGRESSIVE_BRACKETS)
        self.corporate_tax_rate: Decimal = to_decimal(corporate_tax_rate)
        self.default_vat_rate: Decimal = to_decimal(default_vat_rate)
        self.property_tax_rate: Decimal = to_decimal(property_tax_rate)
        self.utility_tax_rate: Decimal = to_decimal(utility_tax_rate)
        self.late_penalty_rate: Decimal = to_decimal(late_penalty_rate)
        self.regional_vat_rates: Dict[str, Decimal] = {}
        self.income_records: List[IncomeRecord] = []
        self.deductions: List[TaxDeduction] = []
        self.credits: List[TaxCredit] = []
        self.vat_ledger: Dict[str, Dict[str, Money]] = {}  # taxpayer_id -> period -> Money
        self.property_utility_taxes: Dict[str, Dict[str, Money]] = {}
        self.receipts: List[TaxReceipt] = []
        self._seq: int = 1

    def _next_id(self, prefix: str) -> str:
        ident = f"{prefix}-{self._seq:06d}"
        self._seq += 1
        return ident

    def set_regional_vat_rate(self, region_id: str, rate: MoneyInput) -> None:
        dec = to_decimal(rate)
        if dec < 0 or dec > Decimal("0.50"):
            raise ValueError("VAT rate must be between 0 and 0.50.")
        self.regional_vat_rates[region_id] = dec

    def get_vat_rate(self, region_id: Optional[str] = None) -> Decimal:
        if region_id and region_id in self.regional_vat_rates:
            return self.regional_vat_rates[region_id]
        return self.default_vat_rate

    def calculate_vat(
        self, subtotal: Money, *, region_id: Optional[str] = None, exempt: bool = False
    ) -> Money:
        if exempt:
            return Money.zero(subtotal.currency)
        rate = self.get_vat_rate(region_id)
        return Money(subtotal.amount * rate, subtotal.currency, subtotal.decimals)

    def record_vat_paid(self, taxpayer_id: str, period: str, amount: Money) -> None:
        bucket = self.vat_ledger.setdefault(taxpayer_id, {})
        current = bucket.get(period, Money.zero(self.primary_currency))
        bucket[period] = current + amount

    def calculate_property_tax(self, assessed_property_value: Money) -> Money:
        """Hook for ``infrastructure_system/`` annual property valuation tax."""
        return Money(
            assessed_property_value.amount * self.property_tax_rate,
            assessed_property_value.currency,
            assessed_property_value.decimals,
        )

    def calculate_utility_tax(self, utility_bill: Money) -> Money:
        """Hook for ``infrastructure_system/`` utility consumption tax."""
        return Money(
            utility_bill.amount * self.utility_tax_rate,
            utility_bill.currency,
            utility_bill.decimals,
        )

    def record_property_utility_tax(self, taxpayer_id: str, period: str, amount: Money) -> None:
        bucket = self.property_utility_taxes.setdefault(taxpayer_id, {})
        current = bucket.get(period, Money.zero(self.primary_currency))
        bucket[period] = current + amount

    def record_income(
        self,
        taxpayer_id: str,
        source_type: str,
        gross_amount: Money,
        *,
        source_module: str = "general",
        description: str = "",
        year: int = 2026,
        month: int = 1,
        day: int = 1,
        province_id: str = "PROV-001",
        taxable: Optional[bool] = None,
        withhold_rate: Optional[MoneyInput] = None,
    ) -> IncomeRecord:
        if source_type not in INCOME_TYPES:
            raise ValueError(f"Unknown income source_type: {source_type!r}")
        if taxable is None:
            # Scholarships from education_system are tax-exempt by default
            taxable = source_type != "scholarship"
        withheld = Money.zero(gross_amount.currency)
        if taxable and withhold_rate is not None:
            withheld = gross_amount * to_decimal(withhold_rate)
        rec = IncomeRecord(
            record_id=self._next_id("INC"),
            taxpayer_id=taxpayer_id,
            source_type=source_type,
            source_module=source_module,
            gross_amount=gross_amount,
            description=description,
            year=year,
            month=month,
            day=day,
            province_id=province_id,
            taxable=taxable,
            withheld_tax=withheld,
        )
        self.income_records.append(rec)
        return rec

    def add_deduction(
        self,
        taxpayer_id: str,
        label: str,
        amount: Money,
        year: int,
        month: Optional[int] = None,
    ) -> TaxDeduction:
        ded = TaxDeduction(
            deduction_id=self._next_id("DED"),
            taxpayer_id=taxpayer_id,
            label=label,
            amount=amount,
            year=year,
            month=month,
        )
        self.deductions.append(ded)
        return ded

    def add_credit(
        self,
        taxpayer_id: str,
        label: str,
        amount: Money,
        year: int,
        month: Optional[int] = None,
    ) -> TaxCredit:
        cred = TaxCredit(
            credit_id=self._next_id("CRD"),
            taxpayer_id=taxpayer_id,
            label=label,
            amount=amount,
            year=year,
            month=month,
        )
        self.credits.append(cred)
        return cred

    def compute_progressive_tax(
        self, taxable_income: Money, *, annualize_factor: Decimal = Decimal("1")
    ) -> Tuple[Money, List[Dict[str, str]]]:
        """Compute progressive income tax across configured brackets."""
        if taxable_income.amount <= 0:
            return Money.zero(taxable_income.currency), []
        scaled = taxable_income.amount * annualize_factor
        prev_upper = Decimal("0")
        total_tax = Decimal("0")
        breakdown: List[Dict[str, str]] = []
        for bracket in self.brackets:
            if scaled <= prev_upper:
                break
            upper = bracket.upper_bound if bracket.upper_bound is not None else scaled
            slice_amount = min(scaled, upper) - prev_upper
            if slice_amount > 0:
                slice_tax = (slice_amount * bracket.rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                total_tax += slice_tax
                breakdown.append(
                    {
                        "lower": str(prev_upper),
                        "upper": str(bracket.upper_bound) if bracket.upper_bound is not None else "inf",
                        "rate": str(bracket.rate),
                        "taxable_slice": str(slice_amount),
                        "tax": str((slice_tax / annualize_factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
                    }
                )
            prev_upper = upper
        final_tax = (total_tax / annualize_factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return Money(final_tax, taxable_income.currency, taxable_income.decimals), breakdown

    def file_return(
        self,
        taxpayer_id: str,
        year: int,
        *,
        month: Optional[int] = None,
        is_late: bool = False,
    ) -> TaxReceipt:
        """File an annual or monthly tax return and generate an official receipt."""
        cur = self.primary_currency
        filing_type = "monthly" if month is not None else "annual"
        period = f"{year}-{month:02d}" if month is not None else str(year)

        records = [
            r
            for r in self.income_records
            if r.taxpayer_id == taxpayer_id
            and r.year == year
            and (month is None or r.month == month)
        ]

        gross_income = Money.zero(cur)
        taxable_personal = Money.zero(cur)
        taxable_business = Money.zero(cur)
        withheld_tax = Money.zero(cur)

        for r in records:
            gross_income = gross_income + r.gross_amount
            withheld_tax = withheld_tax + r.withheld_tax
            if not r.taxable:
                continue
            if r.source_type == "business_profit":
                taxable_business = taxable_business + r.gross_amount
            else:
                taxable_personal = taxable_personal + r.gross_amount

        deds = [
            d
            for d in self.deductions
            if d.taxpayer_id == taxpayer_id
            and d.year == year
            and (month is None or d.month is None or d.month == month)
        ]
        total_deductions = sum((d.amount for d in deds), Money.zero(cur))

        creds = [
            c
            for c in self.credits
            if c.taxpayer_id == taxpayer_id
            and c.year == year
            and (month is None or c.month is None or c.month == month)
        ]
        total_credits = sum((c.amount for c in creds), Money.zero(cur))

        adjusted_personal = Money(
            max(Decimal("0"), taxable_personal.amount - total_deductions.amount), cur
        )
        factor = Decimal("12") if filing_type == "monthly" else Decimal("1")
        income_tax, breakdown = self.compute_progressive_tax(adjusted_personal, annualize_factor=factor)
        business_tax = taxable_business * self.corporate_tax_rate

        vat_paid = Money.zero(cur)
        prop_util = Money.zero(cur)
        if month is not None:
            vat_paid = self.vat_ledger.get(taxpayer_id, {}).get(period, Money.zero(cur))
            prop_util = self.property_utility_taxes.get(taxpayer_id, {}).get(period, Money.zero(cur))
        else:
            for p_key, val in self.vat_ledger.get(taxpayer_id, {}).items():
                if p_key == str(year) or p_key.startswith(f"{year}-"):
                    vat_paid = vat_paid + val
            for p_key, val in self.property_utility_taxes.get(taxpayer_id, {}).items():
                if p_key == str(year) or p_key.startswith(f"{year}-"):
                    prop_util = prop_util + val

        gross_tax = income_tax + business_tax + prop_util
        net_before_penalty = Money(max(Decimal("0"), gross_tax.amount - total_credits.amount), cur)

        diff = net_before_penalty - withheld_tax
        penalty = Money.zero(cur)
        if is_late and diff.amount > 0:
            penalty = diff * self.late_penalty_rate

        net_tax_due = net_before_penalty + penalty
        final_diff = net_tax_due - withheld_tax
        if final_diff.amount < 0:
            refund_amount = abs(final_diff)
            balance_owed = Money.zero(cur)
        else:
            refund_amount = Money.zero(cur)
            balance_owed = final_diff

        receipt = TaxReceipt(
            receipt_id=self._next_id("TAX"),
            taxpayer_id=taxpayer_id,
            period=period,
            filing_type=filing_type,
            gross_income=gross_income,
            taxable_income=adjusted_personal + taxable_business,
            total_deductions=total_deductions,
            total_credits=total_credits,
            bracket_breakdown=breakdown,
            income_tax=income_tax,
            business_tax=business_tax,
            property_utility_tax=prop_util,
            vat_paid=vat_paid,
            withheld_tax=withheld_tax,
            penalty=penalty,
            net_tax_due=net_tax_due,
            refund_amount=refund_amount,
            balance_owed=balance_owed,
            is_late=is_late,
        )
        self.receipts.append(receipt)
        return receipt

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "primary_currency": self.primary_currency,
            "brackets": [b.to_dict() for b in self.brackets],
            "corporate_tax_rate": str(self.corporate_tax_rate),
            "default_vat_rate": str(self.default_vat_rate),
            "property_tax_rate": str(self.property_tax_rate),
            "utility_tax_rate": str(self.utility_tax_rate),
            "late_penalty_rate": str(self.late_penalty_rate),
            "regional_vat_rates": {k: str(v) for k, v in self.regional_vat_rates.items()},
            "income_records": [r.to_dict() for r in self.income_records],
            "deductions": [d.to_dict() for d in self.deductions],
            "credits": [c.to_dict() for c in self.credits],
            "vat_ledger": {
                tp: {p: m.to_dict() for p, m in periods.items()}
                for tp, periods in self.vat_ledger.items()
            },
            "property_utility_taxes": {
                tp: {p: m.to_dict() for p, m in periods.items()}
                for tp, periods in self.property_utility_taxes.items()
            },
            "receipts": [rc.to_dict() for rc in self.receipts],
            "seq": self._seq,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "TaxSystem":
        sys = cls(
            primary_currency=str(data.get("primary_currency", "PRD")),
            brackets=[TaxBracket.from_dict(b) for b in data.get("brackets", [])],  # type: ignore[union-attr]
            corporate_tax_rate=str(data.get("corporate_tax_rate", "0.20")),
            default_vat_rate=str(data.get("default_vat_rate", "0.09")),
            property_tax_rate=str(data.get("property_tax_rate", "0.012")),
            utility_tax_rate=str(data.get("utility_tax_rate", "0.05")),
            late_penalty_rate=str(data.get("late_penalty_rate", "0.08")),
        )
        raw_reg = data.get("regional_vat_rates", {})
        if isinstance(raw_reg, Mapping):
            sys.regional_vat_rates = {k: to_decimal(str(v)) for k, v in raw_reg.items()}
        sys.income_records = [IncomeRecord.from_dict(r) for r in data.get("income_records", [])]  # type: ignore[union-attr]
        sys.deductions = [TaxDeduction.from_dict(d) for d in data.get("deductions", [])]  # type: ignore[union-attr]
        sys.credits = [TaxCredit.from_dict(c) for c in data.get("credits", [])]  # type: ignore[union-attr]
        raw_vat = data.get("vat_ledger", {})
        if isinstance(raw_vat, Mapping):
            for tp, periods in raw_vat.items():
                sys.vat_ledger[tp] = {p: Money.from_dict(m) for p, m in periods.items()}
        raw_pu = data.get("property_utility_taxes", {})
        if isinstance(raw_pu, Mapping):
            for tp, periods in raw_pu.items():
                sys.property_utility_taxes[tp] = {p: Money.from_dict(m) for p, m in periods.items()}
        sys.receipts = [TaxReceipt.from_dict(rc) for rc in data.get("receipts", [])]  # type: ignore[union-attr]
        sys._seq = int(data.get("seq", 1))
        return sys
