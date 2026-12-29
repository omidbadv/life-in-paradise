"""Unified macro-economy engine coordinating currency, tax, banking, and commerce."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import random
from typing import Dict, List, Mapping, Optional, Union

from .accessibility import Announcement, AnnouncementQueue
from .banking import BankingSystem
from .currency import CashWallet, ExchangeRateTable, InflationIndex, Money
from .income_tax import IncomeRecord, TaxReceipt, TaxSystem
from .marketplace import Marketplace

SCHEMA_VERSION = 1


class EconomyManager:
    """Central manager for Paradise's nationwide economy across 500 provinces + 500 states."""

    def __init__(
        self,
        *,
        seed: int = 42,
        primary_currency: str = "PRD",
        year: int = 2026,
        month: int = 1,
        day: int = 1,
    ) -> None:
        self.schema_version = SCHEMA_VERSION
        self.seed = seed
        self._rng = random.Random(seed)
        self.primary_currency = primary_currency.upper()
        self.year = year
        self.month = month
        self.day = day

        self.announcements = AnnouncementQueue()
        self.fx = ExchangeRateTable()
        self.inflation = InflationIndex()
        self.wallets: Dict[str, CashWallet] = {}
        self.tax = TaxSystem(primary_currency=self.primary_currency)
        self.banking = BankingSystem(announcements=self.announcements)
        self.marketplace = Marketplace(tax_system=self.tax, announcements=self.announcements)
        self.market_news: List[Dict[str, str]] = []

    def get_wallet(self, owner_id: str) -> CashWallet:
        if owner_id not in self.wallets:
            self.wallets[owner_id] = CashWallet(owner_id=owner_id)
        return self.wallets[owner_id]

    def current_period(self) -> str:
        return f"{self.year}-{self.month:02d}"

    def inflation_multiplier(self) -> Decimal:
        return self.inflation.cpi / self.inflation.base_cpi

    def pay_income(
        self,
        owner_id: str,
        gross_amount: Money,
        *,
        source_type: str = "salary",
        source_module: str = "jobs_sim",
        description: str = "",
        province_id: str = "PROV-001",
        deposit_iban: Optional[str] = None,
        withhold_rate: Decimal = Decimal("0.10"),
    ) -> IncomeRecord:
        """Integration hook for ``jobs_sim/``, ``creative_arts/``, ``education_system/``, ``mission_gen/``."""
        rec = self.tax.record_income(
            taxpayer_id=owner_id,
            source_type=source_type,
            gross_amount=gross_amount,
            source_module=source_module,
            description=description,
            year=self.year,
            month=self.month,
            day=self.day,
            province_id=province_id,
            withhold_rate=withhold_rate if source_type != "scholarship" else Decimal("0"),
        )
        net_amount = gross_amount - rec.withheld_tax
        if deposit_iban is not None:
            self.banking.deposit(deposit_iban, net_amount, f"{source_module}: {description or source_type}")
        else:
            wallet = self.get_wallet(owner_id)
            wallet.deposit(net_amount)
            self.announcements.emit("cash_received", amount=net_amount.format("en"))
        return rec

    def charge_utility_bill(
        self,
        owner_id: str,
        iban: str,
        utility_label: str,
        base_bill: Money,
        *,
        recipient_iban: Optional[str] = None,
    ) -> Money:
        """Integration hook for ``infrastructure_system/`` utility bills + utility tax."""
        util_tax = self.tax.calculate_utility_tax(base_bill)
        total = base_bill + util_tax
        self.tax.record_property_utility_tax(owner_id, self.current_period(), util_tax)
        if recipient_iban is not None and recipient_iban in self.banking.accounts:
            self.banking.transfer(iban, recipient_iban, total, f"Utility: {utility_label}")
        else:
            self.banking.withdraw(iban, total, f"Utility: {utility_label}")
        self.announcements.emit(
            "utility_autopay",
            label=utility_label,
            amount=total.format("en"),
            account=iban,
        )
        return total

    def file_tax_return(
        self, owner_id: str, *, year: Optional[int] = None, month: Optional[int] = None, is_late: bool = False
    ) -> TaxReceipt:
        target_year = year if year is not None else self.year
        receipt = self.tax.file_return(owner_id, target_year, month=month, is_late=is_late)
        self.announcements.emit(
            "tax_filed",
            period=receipt.period,
            net_tax=receipt.net_tax_due.format("en"),
        )
        if receipt.refund_amount.amount > 0:
            self.announcements.emit(
                "tax_refund",
                period=receipt.period,
                amount=receipt.refund_amount.format("en"),
            )
        if receipt.penalty.amount > 0:
            self.announcements.emit(
                "tax_penalty",
                period=receipt.period,
                amount=receipt.penalty.format("en"),
            )
        return receipt

    def tick_day(self) -> List[Announcement]:
        """Advance simulation by one day."""
        before = len(self.announcements)
        self.banking.reset_daily_card_limits()
        self.banking.process_autopay_day(self.day)
        self.marketplace.tick_regions(self._rng)

        self.day += 1
        if self.day > 30:
            self.day = 1
            self.tick_month()
        return self.announcements.items[before:]

    def tick_month(self) -> None:
        """Process monthly macro drift, interest, billing cycles, loans, and reminders."""
        monthly_inf = self.inflation.apply_monthly_drift(self._rng)
        self.fx.apply_drift(self._rng)
        self.banking.accrue_monthly_interest()
        self.banking.run_credit_card_cycle(self.current_period())

        for loan in list(self.banking.loans.values()):
            if not loan.is_paid_off:
                # Auto-deduct from borrower's first checking account if available
                checking = next(
                    (
                        acc
                        for acc in self.banking.accounts.values()
                        if acc.owner_id == loan.borrower_id and acc.account_type == "checking"
                    ),
                    None,
                )
                if checking is not None:
                    self.banking.pay_loan_installment(loan.loan_id, from_iban=checking.iban)

        headline_en = (
            f"Monthly inflation at {monthly_inf * 100:.2f}%, CPI {self.inflation.cpi}, "
            f"Central Bank rate {self.banking.central_bank.base_interest_rate * 100:.2f}%."
        )
        headline_fa = (
            f"تورم ماهانه {monthly_inf * 100:.2f} درصد، شاخص قیمت {self.inflation.cpi} "
            f"و نرخ بهره بانک مرکزی {self.banking.central_bank.base_interest_rate * 100:.2f} درصد."
        )
        self.market_news.append({"period": self.current_period(), "en": headline_en, "fa": headline_fa})
        self.announcements.emit("macro_news", headline_en=headline_en, headline_fa=headline_fa)

        self.month += 1
        if self.month == 4:
            self.announcements.emit("tax_deadline", days=30, period=str(self.year - 1))
        if self.month > 12:
            self.month = 1
            self.tick_year()

    def tick_year(self) -> None:
        """Advance year and update Central Bank policy rate."""
        self.year += 1
        annual_inf = max(Decimal("0"), (self.inflation.cpi - self.inflation.base_cpi) / self.inflation.base_cpi)
        self.banking.central_bank.update_policy_rate(min(Decimal("0.20"), annual_inf))

    def tick(self, days: int = 1) -> List[Announcement]:
        if days < 1:
            raise ValueError("days must be >= 1.")
        collected: List[Announcement] = []
        for _ in range(days):
            collected.extend(self.tick_day())
        return collected

    def to_dict(self) -> Dict[str, object]:
        return {
            "schema_version": SCHEMA_VERSION,
            "seed": self.seed,
            "rng_state": repr(self._rng.getstate()),
            "primary_currency": self.primary_currency,
            "year": self.year,
            "month": self.month,
            "day": self.day,
            "announcements": self.announcements.to_dict(),
            "fx": self.fx.to_dict(),
            "inflation": self.inflation.to_dict(),
            "wallets": {k: v.to_dict() for k, v in self.wallets.items()},
            "tax": self.tax.to_dict(),
            "banking": self.banking.to_dict(),
            "marketplace": self.marketplace.to_dict(),
            "market_news": list(self.market_news),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "EconomyManager":
        version = int(data.get("schema_version", 0))
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {version} (expected {SCHEMA_VERSION})")
        mgr = cls(
            seed=int(data.get("seed", 42)),
            primary_currency=str(data.get("primary_currency", "PRD")),
            year=int(data.get("year", 2026)),
            month=int(data.get("month", 1)),
            day=int(data.get("day", 1)),
        )
        if "announcements" in data:
            mgr.announcements = AnnouncementQueue.from_dict(data["announcements"])  # type: ignore[arg-type]
        if "fx" in data:
            mgr.fx = ExchangeRateTable.from_dict(data["fx"])  # type: ignore[arg-type]
        if "inflation" in data:
            mgr.inflation = InflationIndex.from_dict(data["inflation"])  # type: ignore[arg-type]
        raw_wallets = data.get("wallets", {})
        if isinstance(raw_wallets, Mapping):
            mgr.wallets = {k: CashWallet.from_dict(v) for k, v in raw_wallets.items()}
        if "tax" in data:
            mgr.tax = TaxSystem.from_dict(data["tax"])  # type: ignore[arg-type]
        if "banking" in data:
            mgr.banking = BankingSystem.from_dict(data["banking"], announcements=mgr.announcements)  # type: ignore[arg-type]
        if "marketplace" in data:
            mgr.marketplace = Marketplace.from_dict(
                data["marketplace"], tax_system=mgr.tax, announcements=mgr.announcements  # type: ignore[arg-type]
            )
        mgr.market_news = list(data.get("market_news", []))  # type: ignore[arg-type]
        return mgr

    def save_json(self, path: Union[str, Path]) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load_json(cls, path: Union[str, Path]) -> "EconomyManager":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
