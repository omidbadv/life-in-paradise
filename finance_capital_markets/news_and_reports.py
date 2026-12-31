"""Section 6: News, Reports & Accessibility — in-world news feed and bilingual screen-reader-ready reports."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional

from .adapters import BankAccountAdapter, NewsEventAdapter
from .bonds_and_funds import BondsAndFundsManager
from .equities import EquitiesManager
from .i18n import format_accessible_message, normalize_lang, t
from .investors import InvestorManager
from .market_structure import MarketStructureRegistry
from .models import NewsCategory, NewsItem, Order, TradeExecution


class NewsAndReportsService:
    """Publishes in-world market news and renders bilingual NVDA-friendly reports & alerts."""

    def __init__(self, news_adapter: Optional[NewsEventAdapter] = None) -> None:
        self.news_adapter = news_adapter
        self.news_items: List[NewsItem] = []
        self._news_seq: int = 0

    def publish_news(
        self,
        *,
        category: NewsCategory,
        date_iso: str,
        title_en: str,
        title_fa: str,
        body_en: str,
        body_fa: str,
        ticker: Optional[str] = None,
        exchange_id: Optional[str] = None,
        sentiment: Decimal = Decimal("0"),
        priority: str = "polite",
    ) -> NewsItem:
        self._news_seq += 1
        item = NewsItem(
            news_id=f"NEWS-{self._news_seq:05d}",
            category=category,
            date_iso=date_iso,
            title_en=title_en,
            title_fa=title_fa,
            body_en=body_en,
            body_fa=body_fa,
            ticker=ticker.upper().strip() if ticker else None,
            exchange_id=exchange_id,
            sentiment=sentiment,
            priority=priority if priority in ("polite", "assertive") else "polite",
        )
        self.news_items.append(item)
        if self.news_adapter is not None:
            self.news_adapter.publish(item)
        return item

    def market_summary(
        self,
        *,
        market_structure: MarketStructureRegistry,
        equities: EquitiesManager,
        bonds_funds: BondsAndFundsManager,
        lang: str = "en",
        is_blind: bool = False,
    ) -> List[Dict[str, object]]:
        lcode = normalize_lang(lang)
        messages: List[Dict[str, object]] = []
        header = t(
            "market_summary_header",
            lcode,
            exchanges=len(market_structure.exchanges),
            listings=len(equities.listings),
            bonds=len(bonds_funds.bonds),
            funds=len(bonds_funds.funds),
        )
        messages.append(format_accessible_message(header, lang=lcode, aria_live="polite", is_blind=is_blind))

        for ex in market_structure.exchanges.values():
            name = ex.name_fa if lcode == "fa" else ex.name_en
            if ex.halted:
                reason = ex.halt_reason_fa if lcode == "fa" else ex.halt_reason_en
                messages.append(
                    format_accessible_message(
                        t("halted_alert", lcode, target=name, reason=reason),
                        lang=lcode,
                        aria_live="assertive",
                        is_blind=is_blind,
                    )
                )

        for listing in equities.listings.values():
            company = equities.companies[listing.company_id]
            cname = company.name_fa if lcode == "fa" else company.name_en
            line = f"{listing.ticker} ({cname}): {listing.last_price} {listing.currency_code} [{listing.status.value}]"
            messages.append(
                format_accessible_message(
                    line,
                    lang=lcode,
                    aria_live="assertive" if listing.status.value == "halted" else "polite",
                    is_blind=is_blind,
                )
            )
        return messages

    def portfolio_report(
        self,
        *,
        investor_id: str,
        investors: InvestorManager,
        equities: EquitiesManager,
        bank_adapter: BankAccountAdapter,
        lang: str = "en",
        is_blind: bool = False,
    ) -> List[Dict[str, object]]:
        lcode = normalize_lang(lang)
        snap = investors.portfolio_snapshot(investor_id, equities, bank_adapter)
        name = snap["name_fa"] if lcode == "fa" else snap["name_en"]
        header = t(
            "portfolio_header",
            lcode,
            name=name,
            cash=snap["cash_balance"],
            currency=snap["currency_code"],
            holdings_value=snap["holdings_value"],
            realized=snap["realized_pnl"],
            unrealized=snap["unrealized_pnl"],
        )
        messages = [format_accessible_message(header, lang=lcode, aria_live="polite", is_blind=is_blind)]
        positions = snap["positions"]
        assert isinstance(positions, dict)
        for ticker, info in positions.items():
            line = f"{ticker}: {info['quantity']} sh (avail {info['available']}), avg cost {info['avg_cost_basis']}"
            messages.append(format_accessible_message(line, lang=lcode, aria_live="polite", is_blind=is_blind))
        return messages

    def format_order_confirmation(
        self,
        order: Order,
        *,
        lang: str = "en",
        is_blind: bool = False,
    ) -> Dict[str, object]:
        lcode = normalize_lang(lang)
        side_label = t("buy_label" if order.side.value == "buy" else "sell_label", lcode)
        text = t(
            "order_confirmed",
            lcode,
            order_id=order.order_id,
            side=side_label,
            quantity=order.quantity,
            ticker=order.ticker,
            status=order.status.value,
        )
        return format_accessible_message(text, lang=lcode, aria_live="polite", is_blind=is_blind)

    def format_trade_confirmation(
        self,
        trade: TradeExecution,
        currency_code: str,
        *,
        side: str = "buy",
        lang: str = "en",
        is_blind: bool = False,
    ) -> Dict[str, object]:
        lcode = normalize_lang(lang)
        fees = trade.buyer_fees.total if side == "buy" else trade.seller_fees.total
        text = t(
            "trade_filled",
            lcode,
            trade_id=trade.trade_id,
            quantity=trade.quantity,
            ticker=trade.ticker,
            price=trade.execution_price,
            currency=currency_code,
            gross=trade.gross_amount,
            fees=fees,
        )
        return format_accessible_message(text, lang=lcode, aria_live="polite", is_blind=is_blind)

    def format_rejection_alert(
        self,
        reason: str,
        *,
        lang: str = "en",
        is_blind: bool = False,
    ) -> Dict[str, object]:
        lcode = normalize_lang(lang)
        text = t("order_rejected", lcode, reason=reason)
        return format_accessible_message(text, lang=lcode, aria_live="assertive", is_blind=is_blind)

    def format_news_feed(
        self,
        *,
        lang: str = "en",
        limit: int = 10,
        is_blind: bool = False,
    ) -> List[Dict[str, object]]:
        lcode = normalize_lang(lang)
        if not self.news_items:
            return [
                format_accessible_message(
                    t("no_news", lcode), lang=lcode, aria_live="polite", is_blind=is_blind
                )
            ]
        items = self.news_items[-limit:]
        out: List[Dict[str, object]] = []
        for item in reversed(items):
            title = item.title_fa if lcode == "fa" else item.title_en
            body = item.body_fa if lcode == "fa" else item.body_en
            out.append(
                format_accessible_message(
                    f"[{item.date_iso} | {item.category.value}] {title} — {body}",
                    lang=lcode,
                    aria_live=item.priority,
                    is_blind=is_blind,
                )
            )
        return out

    def to_dict(self) -> Dict[str, object]:
        return {
            "news_items": [n.to_dict() for n in self.news_items],
            "news_seq": self._news_seq,
        }

    def load_dict(self, data: Dict[str, object]) -> None:
        self.news_items = [
            NewsItem.from_dict(n) for n in list(data.get("news_items", []))  # type: ignore[arg-type]
        ]
        self._news_seq = int(data.get("news_seq", 0))  # type: ignore[arg-type]
