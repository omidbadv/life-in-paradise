"""High-level CapitalMarketsEngine orchestrating all decoupled subsystems."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List

from .adapters import (
    InMemoryBankAccountAdapter,
    InMemoryCentralBankRateAdapter,
    InMemoryCurrencyAdapter,
    InMemoryNewsEventAdapter,
    InMemoryPaymentNetworkAdapter,
)
from .bonds_and_funds import BondsAndFundsManager
from .equities import EquitiesManager
from .investors import InvestorManager
from .market_structure import MarketStructureRegistry
from .matching_engine import MatchingEngine
from .models import SCHEMA_VERSION, ZERO
from .news_and_reports import NewsAndReportsService
from .seed_data import build_seed_components
from .serialization import apply_delta, assert_no_floats, compute_delta, validate_snapshot_schema


class CapitalMarketsEngine:
    """Unified facade for Mission 10 Package 04: Capital Markets, Stock Exchange & Investing."""

    def __init__(self, *, load_seed: bool = True) -> None:
        if load_seed:
            parts = build_seed_components()
            self.currency_adapter: InMemoryCurrencyAdapter = parts["currency_adapter"]  # type: ignore[assignment]
            self.central_bank: InMemoryCentralBankRateAdapter = parts["central_bank"]  # type: ignore[assignment]
            self.bank: InMemoryBankAccountAdapter = parts["bank"]  # type: ignore[assignment]
            self.payment_net: InMemoryPaymentNetworkAdapter = parts["payment_net"]  # type: ignore[assignment]
            self.news_adapter: InMemoryNewsEventAdapter = parts["news_adapter"]  # type: ignore[assignment]
            self.market_structure: MarketStructureRegistry = parts["market_structure"]  # type: ignore[assignment]
            self.equities: EquitiesManager = parts["equities"]  # type: ignore[assignment]
            self.bonds_and_funds: BondsAndFundsManager = parts["bonds_and_funds"]  # type: ignore[assignment]
            self.investors: InvestorManager = parts["investors"]  # type: ignore[assignment]
            self.matching_engine: MatchingEngine = parts["matching_engine"]  # type: ignore[assignment]
            self.news_and_reports: NewsAndReportsService = parts["news_and_reports"]  # type: ignore[assignment]
        else:
            self.currency_adapter = InMemoryCurrencyAdapter()
            self.central_bank = InMemoryCentralBankRateAdapter()
            self.bank = InMemoryBankAccountAdapter()
            self.payment_net = InMemoryPaymentNetworkAdapter(self.bank)
            self.news_adapter = InMemoryNewsEventAdapter()
            self.market_structure = MarketStructureRegistry()
            self.equities = EquitiesManager(self.market_structure)
            self.bonds_and_funds = BondsAndFundsManager(self.equities)
            self.investors = InvestorManager()
            self.matching_engine = MatchingEngine(
                market_structure=self.market_structure,
                equities=self.equities,
                investors=self.investors,
                bank_adapter=self.bank,
                payment_network=self.payment_net,
            )
            self.news_and_reports = NewsAndReportsService(self.news_adapter)

    def to_dict(self) -> Dict[str, Any]:
        snapshot: Dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "market_structure": self.market_structure.to_dict(),
            "equities": self.equities.to_dict(),
            "bonds_and_funds": self.bonds_and_funds.to_dict(),
            "investors": self.investors.to_dict(),
            "matching_engine": self.matching_engine.to_dict(),
            "news_and_reports": self.news_and_reports.to_dict(),
            "adapters": {
                "currency": self.currency_adapter.to_dict(),
                "central_bank": self.central_bank.to_dict(),
                "bank": self.bank.to_dict(),
            },
        }
        assert_no_floats(snapshot)
        return snapshot

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CapitalMarketsEngine":
        errors = validate_snapshot_schema(data)
        if errors:
            raise ValueError("Invalid snapshot schema: " + "; ".join(errors))
        assert_no_floats(data)

        engine = cls(load_seed=False)
        adapters_data = data["adapters"]
        engine.currency_adapter = InMemoryCurrencyAdapter.from_dict(adapters_data["currency"])
        engine.central_bank = InMemoryCentralBankRateAdapter.from_dict(adapters_data["central_bank"])
        engine.bank = InMemoryBankAccountAdapter.from_dict(adapters_data["bank"])
        engine.payment_net = InMemoryPaymentNetworkAdapter(engine.bank)

        engine.market_structure.load_dict(data["market_structure"])
        engine.equities.load_dict(data["equities"])
        engine.bonds_and_funds.load_dict(data["bonds_and_funds"])
        engine.investors.load_dict(data["investors"])

        engine.matching_engine = MatchingEngine(
            market_structure=engine.market_structure,
            equities=engine.equities,
            investors=engine.investors,
            bank_adapter=engine.bank,
            payment_network=engine.payment_net,
            exchange_clearing_accounts={"ex_pgx": "acct_ex_pgx", "ex_asx_f": "acct_ex_asx"},
            regulator_fee_accounts={"reg_pcma": "acct_reg_pcma", "reg_afsa": "acct_reg_afsa"},
        )
        engine.matching_engine.load_dict(data["matching_engine"])
        engine.news_and_reports.load_dict(data["news_and_reports"])
        return engine

    def export_delta_from(self, baseline_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return compute_delta(baseline_snapshot, self.to_dict())

    @classmethod
    def apply_delta_snapshot(
        cls,
        baseline_snapshot: Dict[str, Any],
        delta: Dict[str, Any],
    ) -> "CapitalMarketsEngine":
        merged = apply_delta(baseline_snapshot, delta)
        return cls.from_dict(merged)

    def run_integrity_checks(self) -> List[str]:
        """Verify core financial, ownership, balance, and schema invariants."""
        issues: List[str] = []

        # 1. No negative bank balances
        for acct_id, bal in self.bank.balances.items():
            if bal < ZERO:
                issues.append(f"Negative bank balance in {acct_id}: {bal}")

        # 2. No negative holdings or reserved > quantity
        for inv_id, inv in self.investors.investors.items():
            if inv.reserved_cash < ZERO:
                issues.append(f"Negative reserved cash for investor {inv_id}: {inv.reserved_cash}")
            for ticker, pos in inv.holdings.items():
                if pos.quantity < 0:
                    issues.append(f"Negative holding for {inv_id} {ticker}: {pos.quantity}")
                if pos.reserved_quantity < 0 or pos.reserved_quantity > pos.quantity:
                    issues.append(
                        f"Invalid reserved share count for {inv_id} {ticker}: "
                        f"reserved={pos.reserved_quantity}, qty={pos.quantity}"
                    )

        # 3. Shareholding ledger does not exceed total shares outstanding
        for ticker, listing in self.equities.listings.items():
            held_total = sum(
                inv.holdings[ticker].quantity
                for inv in self.investors.investors.values()
                if ticker in inv.holdings
            )
            if held_total > listing.total_shares_outstanding:
                issues.append(
                    f"Over-issued ownership for {ticker}: held={held_total} > outstanding={listing.total_shares_outstanding}"
                )

        # 4. Snapshot contains zero raw floats and passes schema v1
        snap = self.to_dict()
        issues.extend(validate_snapshot_schema(snap))
        return issues
