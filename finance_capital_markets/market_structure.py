"""Section 1: Market Structure — regulators, exchanges, sessions, circuit breakers, brokers, and IPO/listing workflow."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from typing import Dict, List, Optional

from .models import (
    Broker,
    Company,
    EquityListing,
    Exchange,
    ListingStatus,
    MarketTier,
    Regulator,
    SessionPhase,
    q_price,
    to_decimal,
)


class MarketStructureRegistry:
    """Manages regulators, exchanges, brokers, session phases, halts, and listing workflows."""

    def __init__(self) -> None:
        self.regulators: Dict[str, Regulator] = {}
        self.exchanges: Dict[str, Exchange] = {}
        self.brokers: Dict[str, Broker] = {}

    def register_regulator(self, regulator: Regulator) -> None:
        self.regulators[regulator.regulator_id] = regulator

    def register_exchange(self, exchange: Exchange) -> None:
        if exchange.regulator_id not in self.regulators:
            raise KeyError(f"Unknown regulator_id: {exchange.regulator_id!r}")
        self.exchanges[exchange.exchange_id] = exchange

    def register_broker(self, broker: Broker) -> None:
        if broker.regulator_id not in self.regulators:
            raise KeyError(f"Unknown regulator_id: {broker.regulator_id!r}")
        for eid in broker.exchange_ids:
            if eid not in self.exchanges:
                raise KeyError(f"Broker references unknown exchange_id: {eid!r}")
        self.brokers[broker.broker_id] = broker

    def get_session_phase(self, exchange_id: str, current_date: date, current_time: time) -> SessionPhase:
        ex = self.exchanges[exchange_id]
        if ex.halted:
            return SessionPhase.CLOSED
        return ex.schedule.phase_at(current_date, current_time)

    def halt_exchange(self, exchange_id: str, reason_en: str, reason_fa: str) -> None:
        ex = self.exchanges[exchange_id]
        ex.halted = True
        ex.halt_reason_en = reason_en
        ex.halt_reason_fa = reason_fa

    def resume_exchange(self, exchange_id: str) -> None:
        ex = self.exchanges[exchange_id]
        ex.halted = False
        ex.halt_reason_en = ""
        ex.halt_reason_fa = ""

    def check_circuit_breaker(
        self,
        exchange_id: str,
        previous_index: Decimal,
        current_index: Decimal,
    ) -> bool:
        """Halt the exchange if index drop meets or exceeds the regulator's circuit breaker."""
        ex = self.exchanges[exchange_id]
        reg = self.regulators[ex.regulator_id]
        prev = to_decimal(previous_index, field_name="previous_index")
        curr = to_decimal(current_index, field_name="current_index")
        if prev <= 0:
            return False
        drop_pct = (prev - curr) / prev
        if drop_pct >= reg.circuit_breaker_drop_pct:
            pct_display = (drop_pct * Decimal("100")).quantize(Decimal("0.01"))
            self.halt_exchange(
                exchange_id,
                f"Circuit breaker triggered ({pct_display}% drop).",
                f"توقف اضطراری بازار فعال شد (افت {pct_display}%).",
            )
            return True
        return False

    def validate_listing_eligibility(self, company: Company, exchange_id: str, free_float_ratio: Decimal) -> List[str]:
        """Return a list of regulatory validation errors (empty means eligible)."""
        errors: List[str] = []
        if exchange_id not in self.exchanges:
            return [f"Unknown exchange_id: {exchange_id!r}"]
        ex = self.exchanges[exchange_id]
        if MarketTier.EQUITIES not in ex.tiers:
            errors.append(f"Exchange {ex.code} does not support EQUITIES tier")
        reg = self.regulators[ex.regulator_id]
        if company.paid_in_capital < reg.min_paid_in_capital:
            errors.append(
                f"Paid-in capital {company.paid_in_capital} is below minimum {reg.min_paid_in_capital}"
            )
        ff = to_decimal(free_float_ratio, field_name="free_float_ratio")
        if ff < reg.min_free_float_ratio:
            errors.append(
                f"Free float ratio {ff} is below minimum {reg.min_free_float_ratio}"
            )
        return errors

    def submit_ipo_listing(
        self,
        *,
        existing_tickers: Dict[str, EquityListing],
        company: Company,
        exchange_id: str,
        ticker: str,
        par_value: Decimal,
        total_shares_outstanding: int,
        free_float_shares: int,
        ipo_price: Decimal,
    ) -> EquityListing:
        """Create and approve an IPO listing if unique ticker and regulator rules pass."""
        sym = ticker.upper().strip()
        if not sym or not sym.isalnum() or len(sym) > 8:
            raise ValueError(f"Invalid ticker symbol {ticker!r}; must be 1..8 alphanumeric chars")
        if sym in existing_tickers:
            raise ValueError(f"Ticker symbol {sym!r} is already registered")
        if total_shares_outstanding <= 0:
            raise ValueError("total_shares_outstanding must be positive")
        ff_ratio = Decimal(free_float_shares) / Decimal(total_shares_outstanding)
        errors = self.validate_listing_eligibility(company, exchange_id, ff_ratio)
        if errors:
            raise ValueError("Listing eligibility failed: " + "; ".join(errors))
        ex = self.exchanges[exchange_id]
        price = q_price(ipo_price, "ipo_price")
        listing = EquityListing(
            ticker=sym,
            company_id=company.company_id,
            exchange_id=exchange_id,
            currency_code=ex.currency_code,
            par_value=q_price(par_value, "par_value"),
            total_shares_outstanding=total_shares_outstanding,
            free_float_shares=free_float_shares,
            reference_price=price,
            last_price=price,
            status=ListingStatus.IPO_OPEN,
            ipo_price=price,
            price_history=[format(price, "f")],
        )
        return listing

    def activate_listing_after_ipo(self, listing: EquityListing) -> None:
        if listing.status not in (ListingStatus.IPO_OPEN, ListingStatus.APPROVED):
            raise ValueError(f"Cannot activate listing {listing.ticker} from status {listing.status.value}")
        listing.status = ListingStatus.LISTED

    def conduct_follow_on_offering(
        self,
        listing: EquityListing,
        additional_shares: int,
        offering_price: Decimal,
    ) -> Decimal:
        """Issue additional shares in a follow-on offering; returns gross proceeds."""
        if listing.status != ListingStatus.LISTED:
            raise ValueError(f"Follow-on offering requires LISTED status (got {listing.status.value})")
        if additional_shares <= 0:
            raise ValueError("additional_shares must be positive")
        price = q_price(offering_price, "offering_price")
        listing.total_shares_outstanding += additional_shares
        listing.free_float_shares += additional_shares
        return (price * Decimal(additional_shares)).quantize(Decimal("0.01"))

    def is_price_within_band(self, exchange_id: str, reference_price: Decimal, candidate_price: Decimal) -> bool:
        ex = self.exchanges[exchange_id]
        reg = self.regulators[ex.regulator_id]
        ref = to_decimal(reference_price, field_name="reference_price")
        cand = to_decimal(candidate_price, field_name="candidate_price")
        if ref <= 0:
            return False
        low = ref * (Decimal("1") - reg.price_band_pct)
        high = ref * (Decimal("1") + reg.price_band_pct)
        return low <= cand <= high

    def to_dict(self) -> Dict[str, object]:
        return {
            "regulators": {k: v.to_dict() for k, v in self.regulators.items()},
            "exchanges": {k: v.to_dict() for k, v in self.exchanges.items()},
            "brokers": {k: v.to_dict() for k, v in self.brokers.items()},
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.regulators = {
            k: Regulator.from_dict(v) for k, v in dict(data.get("regulators", {})).items()  # type: ignore[arg-type]
        }
        self.exchanges = {
            k: Exchange.from_dict(v) for k, v in dict(data.get("exchanges", {})).items()  # type: ignore[arg-type]
        }
        self.brokers = {
            k: Broker.from_dict(v) for k, v in dict(data.get("brokers", {})).items()  # type: ignore[arg-type]
        }
