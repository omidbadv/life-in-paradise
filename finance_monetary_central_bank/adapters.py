"""Section 5: World Integration Adapters, Verified News Emitter & MonetarySystem Orchestrator.

Connects clock/calendar, households/businesses, international trade/FX,
tax/capital markets, and the media/news engine without duplicating any economy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Protocol, Tuple

from .central_bank import CentralBank, PolicyDecision, build_default_central_banks
from .common import (
    CharacterProfile,
    DecimalLike,
    HUNDRED,
    ONE,
    SCHEMA_VERSION,
    ZERO,
    apply_delta,
    compute_delta,
    dec_to_str,
    format_aria_announcement,
    normalize_lang,
    quantize_money,
    quantize_rate,
    to_decimal,
)
from .currency import CurrencyRegistry, FXEngine, FXQuote, build_default_currencies
from .inflation import InflationDrivers, InflationEngine, InflationSnapshot, build_default_cpi_basket
from .monetary_ledger import FX_CLEARING_PREFIX, LedgerEntry, MonetaryLedger
from .stability import CrisisScenario, CrisisType, MonetaryHealthReport, StabilityEngine


@dataclass(frozen=True)
class VerifiedNewsEvent:
    """Bilingual news event emitted STRICTLY from a real recorded system event."""

    news_id: str
    tick: int
    source_event_id: str
    category: str  # "POLICY_RATE" | "INFLATION" | "CRISIS" | "FX_TRADE" | "REFORM" | "ISSUANCE"
    urgency: str  # "polite" | "assertive"
    headline_en: str
    headline_fa: str
    verified: bool = True

    def to_aria(self, lang: str = "en") -> Dict[str, str]:
        l = normalize_lang(lang)
        text = self.headline_fa if l == "fa" else self.headline_en
        return format_aria_announcement(text, lang=l, urgency=self.urgency)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "news_id": self.news_id,
            "tick": self.tick,
            "source_event_id": self.source_event_id,
            "category": self.category,
            "urgency": self.urgency,
            "headline_en": self.headline_en,
            "headline_fa": self.headline_fa,
            "verified": self.verified,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "VerifiedNewsEvent":
        return cls(
            news_id=str(data["news_id"]),
            tick=int(data["tick"]),
            source_event_id=str(data["source_event_id"]),
            category=str(data["category"]),
            urgency=str(data["urgency"]),
            headline_en=str(data["headline_en"]),
            headline_fa=str(data["headline_fa"]),
            verified=bool(data.get("verified", True)),
        )


class VerifiedNewsEmitter:
    """Emits news strictly linked to verified source event IDs."""

    def __init__(self) -> None:
        self._events: List[VerifiedNewsEvent] = []
        self._seq: int = 0

    @property
    def events(self) -> Tuple[VerifiedNewsEvent, ...]:
        return tuple(self._events)

    def emit(
        self,
        *,
        tick: int,
        source_event_id: str,
        category: str,
        urgency: str,
        headline_en: str,
        headline_fa: str,
    ) -> VerifiedNewsEvent:
        if not source_event_id or not source_event_id.strip():
            raise ValueError("Verified news requires a non-empty source_event_id from a real recorded event.")
        self._seq += 1
        ev = VerifiedNewsEvent(
            news_id=f"NEWS-{self._seq:05d}",
            tick=tick,
            source_event_id=source_event_id,
            category=category,
            urgency=urgency,
            headline_en=headline_en,
            headline_fa=headline_fa,
            verified=True,
        )
        self._events.append(ev)
        return ev

    def to_dict(self) -> Dict[str, Any]:
        return {"seq": self._seq, "events": [e.to_dict() for e in self._events]}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "VerifiedNewsEmitter":
        em = cls()
        em._seq = int(data.get("seq", 0))
        em._events = [VerifiedNewsEvent.from_dict(e) for e in data.get("events", [])]
        return em


class WorldClockAdapter:
    """Simple typed adapter tracking game world tick/calendar date."""

    def __init__(self, current_tick: int = 0, days_per_tick: int = 30) -> None:
        self.current_tick = int(current_tick)
        self.days_per_tick = int(days_per_tick)

    def advance(self, steps: int = 1) -> int:
        if steps < 1:
            raise ValueError("steps must be >= 1")
        self.current_tick += steps
        return self.current_tick

    def calendar_label(self, lang: str = "en") -> str:
        year = 1 + (self.current_tick // 12)
        month = 1 + (self.current_tick % 12)
        if normalize_lang(lang) == "fa":
            return f"سال {year}، ماه {month:02d} (تیک {self.current_tick})"
        return f"Year {year}, Month {month:02d} (Tick {self.current_tick})"

    def to_dict(self) -> Dict[str, int]:
        return {"current_tick": self.current_tick, "days_per_tick": self.days_per_tick}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "WorldClockAdapter":
        return cls(current_tick=int(data.get("current_tick", 0)), days_per_tick=int(data.get("days_per_tick", 30)))


class HouseholdBusinessAdapter:
    """Routes household & business wages and payments through the single authoritative ledger."""

    def __init__(self, ledger: MonetaryLedger) -> None:
        self.ledger = ledger

    def pay_wage(
        self,
        *,
        tick: int,
        employer_account: str,
        household_account: str,
        currency_code: str,
        base_amount: DecimalLike,
        inflation_adjustment_pct: DecimalLike = ZERO,
        memo: str = "Periodic wage settlement",
    ) -> LedgerEntry:
        precision = self.ledger.get_precision(currency_code)
        adj = ONE + to_decimal(inflation_adjustment_pct, label="inflation_adjustment_pct") / HUNDRED
        amount = quantize_money(to_decimal(base_amount, label="base_wage") * adj, precision)
        return self.ledger.record_transfer(
            tick=tick,
            currency_code=currency_code,
            amount=amount,
            origin=employer_account,
            destination=household_account,
            reason=memo,
            entry_type="WAGE",
            metadata={"inflation_adj_pct": dec_to_str(to_decimal(inflation_adjustment_pct))},
        )

    def pay_goods_or_service(
        self,
        *,
        tick: int,
        buyer_account: str,
        seller_account: str,
        currency_code: str,
        amount: DecimalLike,
        memo: str = "Goods/service purchase",
    ) -> LedgerEntry:
        return self.ledger.record_transfer(
            tick=tick,
            currency_code=currency_code,
            amount=amount,
            origin=buyer_account,
            destination=seller_account,
            reason=memo,
            entry_type="TRANSFER",
        )


class InternationalTradeFXAdapter:
    """Routes cross-border trade settlements through FXEngine + strict clearing ledger."""

    def __init__(self, ledger: MonetaryLedger, fx_engine: FXEngine, news_emitter: VerifiedNewsEmitter) -> None:
        self.ledger = ledger
        self.fx_engine = fx_engine
        self.news_emitter = news_emitter

    def settle_trade(
        self,
        *,
        tick: int,
        importer_account: str,
        exporter_account: str,
        from_currency: str,
        to_currency: str,
        amount: DecimalLike,
        spread_bps: Optional[DecimalLike] = None,
        spread_recipient: Optional[str] = None,
        trade_ref: str = "TRADE",
    ) -> FXQuote:
        quote = self.fx_engine.convert_and_record(
            self.ledger,
            tick=tick,
            from_currency=from_currency,
            to_currency=to_currency,
            amount=amount,
            origin_account=importer_account,
            destination_account=exporter_account,
            spread_bps=spread_bps,
            spread_recipient=spread_recipient,
            reason=f"Trade settlement {trade_ref}",
        )
        self.news_emitter.emit(
            tick=tick,
            source_event_id=f"FX-{trade_ref}-{tick}",
            category="FX_TRADE",
            urgency="polite",
            headline_en=f"Cross-border settlement: {quote.input_amount} {quote.from_currency} -> {quote.output_amount} {quote.to_currency} (mid {quote.mid_rate}).",
            headline_fa=f"تسویه تجاری ارزی: {quote.input_amount} {quote.from_currency} به {quote.output_amount} {quote.to_currency} (نرخ میانی {quote.mid_rate}).",
        )
        return quote


class TaxCapitalMarketsAdapter:
    """Connects taxation, savings yields, and credit/capital market reference rates."""

    def __init__(self, ledger: MonetaryLedger) -> None:
        self.ledger = ledger

    def collect_tax(
        self,
        *,
        tick: int,
        taxpayer_account: str,
        treasury_account: str,
        currency_code: str,
        taxable_amount: DecimalLike,
        tax_rate_pct: DecimalLike,
        memo: str = "Tax remittance",
    ) -> LedgerEntry:
        precision = self.ledger.get_precision(currency_code)
        tax_due = quantize_money(
            to_decimal(taxable_amount, label="taxable_amount")
            * to_decimal(tax_rate_pct, label="tax_rate_pct")
            / HUNDRED,
            precision,
        )
        return self.ledger.record_transfer(
            tick=tick,
            currency_code=currency_code,
            amount=tax_due,
            origin=taxpayer_account,
            destination=treasury_account,
            reason=memo,
            entry_type="TAX",
            metadata={"tax_rate_pct": dec_to_str(to_decimal(tax_rate_pct))},
        )

    def reference_market_rates(
        self,
        central_bank: CentralBank,
        inflation_engine: InflationEngine,
    ) -> Dict[str, Decimal]:
        """Compute exact Decimal savings, lending, and bond yield benchmarks from policy + inflation."""
        policy = central_bank.policy_interest_rate_pct
        ann_inf = quantize_rate(inflation_engine.latest_inflation_pct * Decimal("12"), precision=4)
        savings_yield = max(Decimal("0.2500"), quantize_rate(policy - Decimal("1.0000"), precision=4))
        credit_rate = quantize_rate(policy + Decimal("2.5000") + max(ZERO, ann_inf * Decimal("0.25")), precision=4)
        treasury_bond = quantize_rate(policy + Decimal("0.7500"), precision=4)
        return {
            "policy_rate_pct": policy,
            "annualized_inflation_pct": ann_inf,
            "savings_yield_pct": savings_yield,
            "credit_lending_rate_pct": credit_rate,
            "treasury_bond_yield_pct": treasury_bond,
        }


class MonetarySystem:
    """Unified fictional monetary system orchestrating all 5 sections with delta JSON persistence."""

    def __init__(
        self,
        *,
        registry: Optional[CurrencyRegistry] = None,
        fx_engine: Optional[FXEngine] = None,
        central_banks: Optional[Dict[str, CentralBank]] = None,
        inflation_engines: Optional[Dict[str, InflationEngine]] = None,
        ledger: Optional[MonetaryLedger] = None,
        stability: Optional[StabilityEngine] = None,
        clock: Optional[WorldClockAdapter] = None,
        news_emitter: Optional[VerifiedNewsEmitter] = None,
        default_profile: Optional[CharacterProfile] = None,
    ) -> None:
        self.registry = registry or build_default_currencies()
        precisions = {c.code: c.precision for c in self.registry.all()}
        self.ledger = ledger or MonetaryLedger(precisions=precisions)
        for c in self.registry.all():
            self.ledger.register_currency(c.code, c.precision)

        self.fx_engine = fx_engine or FXEngine(
            self.registry,
            base_currency="PRD",
            rates_per_base={
                "PRD": Decimal("1.0000"),
                "SLR": Decimal("1.2500"),
                "VRD": Decimal("0.8000"),
                "KRL": Decimal("2.0000"),
            },
            default_spread_bps=Decimal("25"),
        )
        self.central_banks = central_banks or build_default_central_banks()
        if inflation_engines is not None:
            self.inflation_engines = inflation_engines
        else:
            self.inflation_engines = {
                "PAR": InflationEngine(country_code="PAR", basket=build_default_cpi_basket(), regional_bias_pct=ZERO),
                "SOL": InflationEngine(country_code="SOL", basket=build_default_cpi_basket(), regional_bias_pct=Decimal("0.08")),
                "VRD": InflationEngine(country_code="VRD", basket=build_default_cpi_basket(), regional_bias_pct=Decimal("-0.05")),
                "KRL": InflationEngine(country_code="KRL", basket=build_default_cpi_basket(), regional_bias_pct=Decimal("0.12")),
            }
        self.stability = stability or StabilityEngine()
        self.clock = clock or WorldClockAdapter(current_tick=0)
        self.news_emitter = news_emitter or VerifiedNewsEmitter()
        self.default_profile = default_profile or CharacterProfile(
            character_id="CHAR-DEFAULT",
            display_name="Citizen",
            preferred_lang="en",
            is_blind=False,
        )
        self.households = HouseholdBusinessAdapter(self.ledger)
        self.trade_fx = InternationalTradeFXAdapter(self.ledger, self.fx_engine, self.news_emitter)
        self.tax_markets = TaxCapitalMarketsAdapter(self.ledger)

    def seed_fx_clearing_reserves(self, reserves_by_currency: Mapping[str, DecimalLike], tick: int = 0) -> None:
        """Fund systemic FX clearing accounts via official central-bank minting so conservation holds."""
        for code, amount in reserves_by_currency.items():
            cc = code.upper()
            clearing_acct = f"{FX_CLEARING_PREFIX}{cc}"
            entry = self.ledger.record_mint(
                tick=tick,
                currency_code=cc,
                amount=amount,
                destination=clearing_acct,
                reason="Initial FX clearing house reserve mint",
            )
            self.news_emitter.emit(
                tick=tick,
                source_event_id=entry.entry_id,
                category="ISSUANCE",
                urgency="polite",
                headline_en=f"FX clearing reserve funded with {entry.amount} {cc}.",
                headline_fa=f"ذخیره اتاق پایاپای ارزی با {entry.amount} {cc} تأمین شد.",
            )

    def advance_tick(
        self,
        drivers_by_country: Optional[Mapping[str, InflationDrivers]] = None,
    ) -> Dict[str, MonetaryHealthReport]:
        """Advance world clock by 1 tick, process scheduled rate shifts, update inflation & health."""
        tick = self.clock.advance(1)
        reports: Dict[str, MonetaryHealthReport] = {}

        for country, cb in sorted(self.central_banks.items()):
            # 1. Process scheduled policy rate changes
            applied = cb.process_scheduled_changes(tick)
            for dec in applied:
                self.news_emitter.emit(
                    tick=tick,
                    source_event_id=dec.decision_id,
                    category="POLICY_RATE",
                    urgency="assertive",
                    headline_en=f"{cb.name_en} shifted policy rate: {dec.previous_value} -> {dec.new_value}.",
                    headline_fa=f"{cb.name_fa} نرخ سیاست‌گذاری را تغییر داد: {dec.previous_value} به {dec.new_value}.",
                )

            # 2. Step deterministic inflation engine
            inf_eng = self.inflation_engines[country]
            drv = (drivers_by_country or {}).get(
                country,
                InflationDrivers(policy_interest_rate_pct=cb.policy_interest_rate_pct),
            )
            snap = inf_eng.step(tick=tick, drivers=drv)
            if snap.damping_triggered:
                self.news_emitter.emit(
                    tick=tick,
                    source_event_id=f"INF-{country}-{tick}",
                    category="INFLATION",
                    urgency="assertive",
                    headline_en=f"Inflation circuit breaker engaged in {country}: raw {snap.raw_inflation_pct}% damped to {snap.applied_inflation_pct}%.",
                    headline_fa=f"ترمز جهش تورم در {country} فعال شد: تورم خام {snap.raw_inflation_pct}٪ به {snap.applied_inflation_pct}٪ محدود شد.",
                )

            # 3. Evaluate periodic monetary health
            reports[country] = self.stability.evaluate_health(
                tick=tick,
                central_bank=cb,
                inflation_engine=inf_eng,
                ledger=self.ledger,
            )

        return reports

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "registry": self.registry.to_dict(),
            "fx_engine": self.fx_engine.to_dict(),
            "central_banks": {k: v.to_dict() for k, v in sorted(self.central_banks.items())},
            "inflation_engines": {k: v.to_dict() for k, v in sorted(self.inflation_engines.items())},
            "ledger": self.ledger.to_dict(),
            "stability": self.stability.to_dict(),
            "clock": self.clock.to_dict(),
            "news_emitter": self.news_emitter.to_dict(),
            "default_profile": self.default_profile.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MonetarySystem":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version: {data.get('schema_version')!r} (expected {SCHEMA_VERSION}).")
        registry = CurrencyRegistry.from_dict(data["registry"])
        fx_engine = FXEngine.from_dict(data["fx_engine"], registry)
        central_banks = {k: CentralBank.from_dict(v) for k, v in data["central_banks"].items()}
        inflation_engines = {k: InflationEngine.from_dict(v) for k, v in data["inflation_engines"].items()}
        ledger = MonetaryLedger.from_dict(data["ledger"])
        stability = StabilityEngine.from_dict(data["stability"])
        clock = WorldClockAdapter.from_dict(data["clock"])
        news_emitter = VerifiedNewsEmitter.from_dict(data["news_emitter"])
        default_profile = CharacterProfile.from_dict(data["default_profile"])
        return cls(
            registry=registry,
            fx_engine=fx_engine,
            central_banks=central_banks,
            inflation_engines=inflation_engines,
            ledger=ledger,
            stability=stability,
            clock=clock,
            news_emitter=news_emitter,
            default_profile=default_profile,
        )

    def diff_from(self, baseline_snapshot: Mapping[str, Any]) -> Dict[str, Any]:
        return compute_delta(baseline_snapshot, self.to_dict())

    @classmethod
    def from_delta(cls, baseline_snapshot: Mapping[str, Any], delta_patch: Mapping[str, Any]) -> "MonetarySystem":
        merged = apply_delta(baseline_snapshot, delta_patch)
        return cls.from_dict(merged)
