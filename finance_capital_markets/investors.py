"""Section 4: Investor Behavior & Portfolios — player/NPC accounts, P&L, and deterministic seeded NPC strategies."""

from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional

from .adapters import BankAccountAdapter
from .equities import EquitiesManager
from .models import (
    InvestorAccount,
    InvestorStrategy,
    ListingStatus,
    OrderSide,
    OrderType,
    ZERO,
    q_money,
    q_price,
    to_decimal,
)


@dataclass
class NpcSignalDecision:
    investor_id: str
    ticker: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    limit_price: Decimal
    rationale_en: str
    rationale_fa: str


class InvestorManager:
    """Manages player and NPC investor accounts, portfolio valuation, and deterministic NPC behavior."""

    def __init__(self) -> None:
        self.investors: Dict[str, InvestorAccount] = {}

    def register_investor(self, investor: InvestorAccount) -> None:
        self.investors[investor.investor_id] = investor

    def get_investor(self, investor_id: str) -> InvestorAccount:
        return self.investors[investor_id]

    def calculate_holdings_value(self, investor_id: str, equities: EquitiesManager) -> Decimal:
        inv = self.investors[investor_id]
        total = ZERO
        for ticker, pos in inv.holdings.items():
            if pos.quantity <= 0:
                continue
            listing = equities.listings.get(ticker)
            if listing:
                total += listing.last_price * Decimal(pos.quantity)
        return q_money(total, "holdings_value")

    def calculate_unrealized_pnl(self, investor_id: str, equities: EquitiesManager) -> Decimal:
        inv = self.investors[investor_id]
        total = ZERO
        for ticker, pos in inv.holdings.items():
            if pos.quantity <= 0:
                continue
            listing = equities.listings.get(ticker)
            if listing:
                diff = listing.last_price - pos.avg_cost_basis
                total += diff * Decimal(pos.quantity)
        return q_money(total, "unrealized_pnl")

    def portfolio_snapshot(
        self,
        investor_id: str,
        equities: EquitiesManager,
        bank_adapter: BankAccountAdapter,
    ) -> Dict[str, object]:
        inv = self.investors[investor_id]
        cash = bank_adapter.get_balance(inv.bank_account_id)
        holdings_value = self.calculate_holdings_value(investor_id, equities)
        unrealized = self.calculate_unrealized_pnl(investor_id, equities)
        total_dividends = q_money(
            sum((d.total_received for d in inv.dividend_history), ZERO),
            "total_dividends",
        )
        return {
            "investor_id": inv.investor_id,
            "name_en": inv.name_en,
            "name_fa": inv.name_fa,
            "strategy": inv.strategy.value,
            "currency_code": inv.currency_code,
            "cash_balance": cash,
            "reserved_cash": inv.reserved_cash,
            "available_cash": q_money(cash - inv.reserved_cash, "available_cash"),
            "holdings_value": holdings_value,
            "realized_pnl": inv.realized_pnl,
            "unrealized_pnl": unrealized,
            "total_dividends": total_dividends,
            "net_worth": q_money(cash + holdings_value, "net_worth"),
            "positions": {
                t: {
                    "quantity": p.quantity,
                    "reserved": p.reserved_quantity,
                    "available": p.available_quantity,
                    "avg_cost_basis": p.avg_cost_basis,
                }
                for t, p in inv.holdings.items()
                if p.quantity > 0
            },
        }

    def generate_npc_decisions(
        self,
        *,
        seed: int,
        equities: EquitiesManager,
        bank_adapter: BankAccountAdapter,
        policy_rate: Decimal,
        news_sentiment_by_ticker: Optional[Dict[str, Decimal]] = None,
    ) -> List[NpcSignalDecision]:
        """Generate deterministic NPC trade decisions using a seeded PRNG."""
        rng = random.Random(seed)
        rate = to_decimal(policy_rate, field_name="policy_rate")
        sentiment_map = news_sentiment_by_ticker or {}
        decisions: List[NpcSignalDecision] = []

        listed_tickers = sorted(
            t for t, l in equities.listings.items() if l.status == ListingStatus.LISTED
        )
        if not listed_tickers:
            return decisions

        for inv_id in sorted(self.investors.keys()):
            inv = self.investors[inv_id]
            if inv.strategy == InvestorStrategy.PLAYER:
                continue

            cash = bank_adapter.get_balance(inv.bank_account_id) - inv.reserved_cash
            ticker = rng.choice(listed_tickers)
            listing = equities.listings[ticker]
            company = equities.companies[listing.company_id]
            sentiment = sentiment_map.get(ticker, ZERO)

            # Fundamental score from profit margin
            profit_margin = (
                company.profit / company.revenue if company.revenue > ZERO else ZERO
            )
            composite_score = profit_margin + sentiment - (rate * Decimal("0.5"))

            # Threshold by strategy
            if inv.strategy == InvestorStrategy.CONSERVATIVE:
                buy_thresh, sell_thresh, max_alloc = Decimal("0.08"), Decimal("-0.02"), Decimal("0.05")
            elif inv.strategy == InvestorStrategy.BALANCED:
                buy_thresh, sell_thresh, max_alloc = Decimal("0.04"), Decimal("-0.05"), Decimal("0.10")
            elif inv.strategy == InvestorStrategy.GROWTH:
                buy_thresh, sell_thresh, max_alloc = Decimal("0.01"), Decimal("-0.09"), Decimal("0.15")
            else:  # INSTITUTIONAL
                buy_thresh, sell_thresh, max_alloc = Decimal("0.03"), Decimal("-0.04"), Decimal("0.12")

            low, high = equities.price_band(ticker)
            if composite_score >= buy_thresh and cash > listing.last_price:
                budget = cash * max_alloc
                qty = int(budget // listing.last_price)
                qty = max(1, min(qty, 50)) if qty >= 1 else 0
                if qty > 0:
                    price = q_price(
                        min(high, max(low, listing.last_price * Decimal("1.01"))),
                        "npc_bid",
                    )
                    decisions.append(
                        NpcSignalDecision(
                            investor_id=inv.investor_id,
                            ticker=ticker,
                            side=OrderSide.BUY,
                            order_type=OrderType.LIMIT,
                            quantity=qty,
                            limit_price=price,
                            rationale_en=f"{inv.strategy.value} buy signal on {ticker} (score {composite_score.quantize(Decimal('0.001'))}).",
                            rationale_fa=f"سیگنال خرید ({inv.strategy.value}) روی {ticker} (امتیاز {composite_score.quantize(Decimal('0.001'))}).",
                        )
                    )
            elif composite_score <= sell_thresh:
                pos = inv.holdings.get(ticker)
                if pos and pos.available_quantity > 0:
                    qty = max(1, min(pos.available_quantity, max(1, pos.available_quantity // 4)))
                    price = q_price(
                        max(low, min(high, listing.last_price * Decimal("0.99"))),
                        "npc_ask",
                    )
                    decisions.append(
                        NpcSignalDecision(
                            investor_id=inv.investor_id,
                            ticker=ticker,
                            side=OrderSide.SELL,
                            order_type=OrderType.LIMIT,
                            quantity=qty,
                            limit_price=price,
                            rationale_en=f"{inv.strategy.value} sell signal on {ticker} (score {composite_score.quantize(Decimal('0.001'))}).",
                            rationale_fa=f"سیگنال فروش ({inv.strategy.value}) روی {ticker} (امتیاز {composite_score.quantize(Decimal('0.001'))}).",
                        )
                    )

        return decisions

    def to_dict(self) -> Dict[str, object]:
        return {
            "investors": {k: v.to_dict() for k, v in self.investors.items()},
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.investors = {
            k: InvestorAccount.from_dict(v) for k, v in dict(data.get("investors", {})).items()  # type: ignore[arg-type]
        }
