"""Section 2: Corporate Equities — companies, listings, ownership ledger, corporate actions, price discovery, and halts."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .adapters import BankAccountAdapter
from .market_structure import MarketStructureRegistry
from .models import (
    Company,
    CorporateActionRecord,
    CorporateActionType,
    DividendEntry,
    EquityListing,
    InvestorAccount,
    ListingStatus,
    ZERO,
    dec_str,
    q_money,
    q_price,
    to_decimal,
)


class EquitiesManager:
    """Manages fictional companies, equity listings, shareholding ledger, corporate actions, and price discovery."""

    def __init__(self, market_structure: MarketStructureRegistry) -> None:
        self.market_structure = market_structure
        self.companies: Dict[str, Company] = {}
        self.listings: Dict[str, EquityListing] = {}
        self.corporate_actions: List[CorporateActionRecord] = []
        self._action_seq: int = 0

    def register_company(self, company: Company) -> None:
        self.companies[company.company_id] = company

    def register_listing(self, listing: EquityListing) -> None:
        if listing.company_id not in self.companies:
            raise KeyError(f"Unknown company_id: {listing.company_id!r}")
        if listing.exchange_id not in self.market_structure.exchanges:
            raise KeyError(f"Unknown exchange_id: {listing.exchange_id!r}")
        self.listings[listing.ticker] = listing

    def get_ownership_ledger(
        self,
        ticker: str,
        investors: Dict[str, InvestorAccount],
    ) -> Dict[str, int]:
        """Return mapping of investor_id -> held share count for a ticker."""
        sym = ticker.upper().strip()
        ledger: Dict[str, int] = {}
        for inv_id, inv in investors.items():
            pos = inv.holdings.get(sym)
            if pos and pos.quantity > 0:
                ledger[inv_id] = pos.quantity
        return ledger

    def get_ownership_stake_pct(
        self,
        ticker: str,
        investor: InvestorAccount,
    ) -> Decimal:
        sym = ticker.upper().strip()
        listing = self.listings[sym]
        if listing.total_shares_outstanding <= 0:
            return ZERO
        pos = investor.holdings.get(sym)
        if not pos or pos.quantity <= 0:
            return ZERO
        return ((Decimal(pos.quantity) / Decimal(listing.total_shares_outstanding)) * Decimal("100")).quantize(
            Decimal("0.0001")
        )

    def halt_listing(self, ticker: str, reason_en: str, reason_fa: str) -> None:
        listing = self.listings[ticker.upper().strip()]
        if listing.status == ListingStatus.DELISTED:
            raise ValueError(f"Cannot halt delisted ticker {listing.ticker}")
        listing.status = ListingStatus.HALTED
        listing.halt_reason_en = reason_en
        listing.halt_reason_fa = reason_fa

    def resume_listing(self, ticker: str) -> None:
        listing = self.listings[ticker.upper().strip()]
        if listing.status != ListingStatus.HALTED:
            raise ValueError(f"Ticker {listing.ticker} is not halted")
        listing.status = ListingStatus.LISTED
        listing.halt_reason_en = ""
        listing.halt_reason_fa = ""

    def price_band(self, ticker: str) -> Tuple[Decimal, Decimal]:
        listing = self.listings[ticker.upper().strip()]
        ex = self.market_structure.exchanges[listing.exchange_id]
        reg = self.market_structure.regulators[ex.regulator_id]
        ref = listing.reference_price
        low = q_price(ref * (Decimal("1") - reg.price_band_pct), "band_low")
        high = q_price(ref * (Decimal("1") + reg.price_band_pct), "band_high")
        return low, high

    def discover_price(
        self,
        ticker: str,
        *,
        order_imbalance_ratio: Decimal = ZERO,
        fundamental_signal: Decimal = ZERO,
        macro_news_sentiment: Decimal = ZERO,
    ) -> Decimal:
        """Compute bounded in-world price discovery using Decimal arithmetic."""
        listing = self.listings[ticker.upper().strip()]
        if listing.status != ListingStatus.LISTED:
            return listing.last_price

        imb = to_decimal(order_imbalance_ratio, field_name="order_imbalance_ratio")
        fund = to_decimal(fundamental_signal, field_name="fundamental_signal")
        news = to_decimal(macro_news_sentiment, field_name="macro_news_sentiment")

        # Weighted delta clamped to regulator price band around reference_price
        raw_delta = (
            imb * Decimal("0.040000")
            + fund * Decimal("0.030000")
            + news * Decimal("0.025000")
        )
        candidate = q_price(listing.last_price * (Decimal("1") + raw_delta), "discovered_price")
        low, high = self.price_band(listing.ticker)
        bounded = max(low, min(high, candidate))
        bounded = max(Decimal("0.0100"), bounded)
        listing.last_price = q_price(bounded, "last_price")
        listing.price_history.append(dec_str(listing.last_price))
        return listing.last_price

    def distribute_dividend(
        self,
        *,
        ticker: str,
        amount_per_share: Decimal,
        ex_date: str,
        investors: Dict[str, InvestorAccount],
        bank_adapter: BankAccountAdapter,
        issuer_account_id: Optional[str] = None,
    ) -> CorporateActionRecord:
        """Pay a cash dividend per share to all current shareholders."""
        sym = ticker.upper().strip()
        listing = self.listings[sym]
        dps = q_price(amount_per_share, "amount_per_share")
        if dps <= ZERO:
            raise ValueError("Dividend amount_per_share must be positive")

        ledger = self.get_ownership_ledger(sym, investors)
        total_shares_paid = sum(ledger.values())
        total_payout = q_money(dps * Decimal(total_shares_paid), "total_payout")

        if issuer_account_id is not None and total_payout > ZERO:
            bank_adapter.debit(issuer_account_id, total_payout, f"Dividend payout {sym} {ex_date}")

        for inv_id, qty in ledger.items():
            inv = investors[inv_id]
            payout = q_money(dps * Decimal(qty), "investor_dividend")
            bank_adapter.credit(inv.bank_account_id, payout, f"Dividend {sym} ({qty} sh)")
            self._action_seq += 1
            inv.dividend_history.append(
                DividendEntry(
                    entry_id=f"DIV-{self._action_seq:05d}",
                    ticker=sym,
                    ex_date=ex_date,
                    shares=qty,
                    dividend_per_share=dps,
                    total_received=payout,
                )
            )

        self._action_seq += 1
        record = CorporateActionRecord(
            action_id=f"CA-{self._action_seq:05d}",
            ticker=sym,
            action_type=CorporateActionType.DIVIDEND,
            ex_date=ex_date,
            summary_en=f"Cash dividend of {dps} {listing.currency_code} per share for {sym}.",
            summary_fa=f"سود نقدی به میزان {dps} {listing.currency_code} به ازای هر سهم برای {sym}.",
            amount_per_share=dps,
            shares_affected=total_shares_paid,
        )
        self.corporate_actions.append(record)
        return record

    def execute_stock_split(
        self,
        *,
        ticker: str,
        numerator: int,
        denominator: int,
        ex_date: str,
        investors: Dict[str, InvestorAccount],
    ) -> CorporateActionRecord:
        """Apply a forward/reverse stock split while preserving total value and cost basis."""
        if numerator <= 0 or denominator <= 0:
            raise ValueError("Split ratio numerator and denominator must be positive integers")
        sym = ticker.upper().strip()
        listing = self.listings[sym]
        ratio = Decimal(numerator) / Decimal(denominator)

        listing.total_shares_outstanding = int((Decimal(listing.total_shares_outstanding) * ratio))
        listing.free_float_shares = int((Decimal(listing.free_float_shares) * ratio))
        listing.last_price = q_price(listing.last_price / ratio, "split_last_price")
        listing.reference_price = q_price(listing.reference_price / ratio, "split_ref_price")
        listing.par_value = q_price(listing.par_value / ratio, "split_par_value")
        listing.price_history.append(dec_str(listing.last_price))

        total_affected = 0
        for inv in investors.values():
            pos = inv.holdings.get(sym)
            if pos and pos.quantity > 0:
                new_qty = int(Decimal(pos.quantity) * ratio)
                pos.avg_cost_basis = q_price(pos.avg_cost_basis / ratio, "split_avg_cost")
                pos.reserved_quantity = int(Decimal(pos.reserved_quantity) * ratio)
                pos.quantity = new_qty
                total_affected += new_qty

        self._action_seq += 1
        record = CorporateActionRecord(
            action_id=f"CA-{self._action_seq:05d}",
            ticker=sym,
            action_type=CorporateActionType.STOCK_SPLIT,
            ex_date=ex_date,
            summary_en=f"Stock split {numerator}:{denominator} executed for {sym}.",
            summary_fa=f"تجزیه سهم {numerator}:{denominator} برای {sym} اجرا شد.",
            split_ratio_numerator=numerator,
            split_ratio_denominator=denominator,
            shares_affected=total_affected,
        )
        self.corporate_actions.append(record)
        return record

    def execute_share_buyback(
        self,
        *,
        ticker: str,
        shares_to_buy: int,
        buyback_price: Decimal,
        ex_date: str,
    ) -> CorporateActionRecord:
        sym = ticker.upper().strip()
        listing = self.listings[sym]
        company = self.companies[listing.company_id]
        if shares_to_buy <= 0 or shares_to_buy > listing.free_float_shares:
            raise ValueError("shares_to_buy must be positive and <= free_float_shares")
        price = q_price(buyback_price, "buyback_price")
        listing.total_shares_outstanding -= shares_to_buy
        listing.free_float_shares -= shares_to_buy
        company.treasury_shares += shares_to_buy
        self._action_seq += 1
        record = CorporateActionRecord(
            action_id=f"CA-{self._action_seq:05d}",
            ticker=sym,
            action_type=CorporateActionType.SHARE_BUYBACK,
            ex_date=ex_date,
            summary_en=f"Share buyback of {shares_to_buy} shares at {price} for {sym}.",
            summary_fa=f"بازخرید {shares_to_buy} سهم با قیمت {price} برای {sym}.",
            amount_per_share=price,
            shares_affected=shares_to_buy,
        )
        self.corporate_actions.append(record)
        return record

    def delist_company(
        self,
        *,
        ticker: str,
        ex_date: str,
        reason_en: str,
        reason_fa: str,
    ) -> CorporateActionRecord:
        sym = ticker.upper().strip()
        listing = self.listings[sym]
        listing.status = ListingStatus.DELISTED
        listing.halt_reason_en = reason_en
        listing.halt_reason_fa = reason_fa
        self._action_seq += 1
        record = CorporateActionRecord(
            action_id=f"CA-{self._action_seq:05d}",
            ticker=sym,
            action_type=CorporateActionType.DELISTING,
            ex_date=ex_date,
            summary_en=f"{sym} delisted: {reason_en}",
            summary_fa=f"{sym} از بورس خارج شد: {reason_fa}",
            shares_affected=listing.total_shares_outstanding,
        )
        self.corporate_actions.append(record)
        return record

    def to_dict(self) -> Dict[str, object]:
        return {
            "companies": {k: v.to_dict() for k, v in self.companies.items()},
            "listings": {k: v.to_dict() for k, v in self.listings.items()},
            "corporate_actions": [a.to_dict() for a in self.corporate_actions],
            "action_seq": self._action_seq,
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.companies = {
            k: Company.from_dict(v) for k, v in dict(data.get("companies", {})).items()  # type: ignore[arg-type]
        }
        self.listings = {
            k: EquityListing.from_dict(v) for k, v in dict(data.get("listings", {})).items()  # type: ignore[arg-type]
        }
        self.corporate_actions = [
            CorporateActionRecord.from_dict(a) for a in list(data.get("corporate_actions", []))  # type: ignore[arg-type]
        ]
        self._action_seq = int(data.get("action_seq", 0))  # type: ignore[arg-type]
