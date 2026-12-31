"""Keyboard-first, text-first NVDA screen-reader-friendly CLI for Capital Markets.

- Sighted mode by default (``is_blind=False``).
- Bilingual Persian (``fa``, ``dir="rtl"``) and English (``en``, ``dir="ltr"``).
- Structured ``aria-live`` (``polite`` / ``assertive``) labels in output.
- Zero custom TTS engines forced; uses standard stdin/stdout text.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Callable, List, Optional

from .engine import CapitalMarketsEngine
from .i18n import format_accessible_message, normalize_lang, render_cli_line, t
from .matching_engine import OrderValidationError
from .models import OrderSide, OrderType, to_decimal


class CapitalMarketsCLI:
    """Interactive keyboard-first CLI controller."""

    def __init__(
        self,
        engine: CapitalMarketsEngine,
        *,
        investor_id: str = "inv_player",
        lang: str = "en",
        is_blind: bool = False,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.engine = engine
        self.investor_id = investor_id
        self.lang = normalize_lang(lang)
        self.is_blind = bool(is_blind)
        self.input_fn = input_fn
        self.output_fn = output_fn
        self._order_counter = 0

    def _emit(self, text: str, *, aria_live: str = "polite") -> None:
        payload = format_accessible_message(
            text,
            lang=self.lang,
            aria_live=aria_live,
            is_blind=self.is_blind,
        )
        self.output_fn(render_cli_line(payload))

    def show_menu(self) -> None:
        self._emit(t("app_title", self.lang), aria_live="polite")
        for key in (
            "menu_summary",
            "menu_portfolio",
            "menu_order",
            "menu_bonds_funds",
            "menu_news",
            "menu_lang",
            "menu_quit",
        ):
            self._emit(t(key, self.lang), aria_live="polite")

    def show_market_summary(self) -> None:
        items = self.engine.news_and_reports.market_summary(
            market_structure=self.engine.market_structure,
            equities=self.engine.equities,
            bonds_funds=self.engine.bonds_and_funds,
            lang=self.lang,
            is_blind=self.is_blind,
        )
        for msg in items:
            self.output_fn(render_cli_line(msg))

    def show_portfolio(self) -> None:
        items = self.engine.news_and_reports.portfolio_report(
            investor_id=self.investor_id,
            investors=self.engine.investors,
            equities=self.engine.equities,
            bank_adapter=self.engine.bank,
            lang=self.lang,
            is_blind=self.is_blind,
        )
        for msg in items:
            self.output_fn(render_cli_line(msg))

    def show_bonds_and_funds(self) -> None:
        for bond in self.engine.bonds_and_funds.bonds.values():
            ytm_pct = (self.engine.bonds_and_funds.bond_approx_ytm(bond.bond_id) * Decimal("100")).quantize(
                Decimal("0.01")
            )
            coupon_pct = (bond.coupon_rate * Decimal("100")).quantize(Decimal("0.01"))
            self._emit(
                t(
                    "bond_line",
                    self.lang,
                    symbol=bond.symbol,
                    rating=bond.credit_rating,
                    price=bond.market_price,
                    face=bond.face_value,
                    coupon_pct=coupon_pct,
                    ytm_pct=ytm_pct,
                    available=bond.units_available,
                ),
                aria_live="polite",
            )
        for fund in self.engine.bonds_and_funds.funds.values():
            nav = self.engine.bonds_and_funds.calculate_fund_nav(fund.fund_id)
            fee_pct = (fund.annual_management_fee_rate * Decimal("100")).quantize(Decimal("0.01"))
            self._emit(
                t(
                    "fund_line",
                    self.lang,
                    symbol=fund.symbol,
                    fund_type=fund.fund_type.value,
                    nav=nav,
                    fee_pct=fee_pct,
                    units=fund.total_units,
                ),
                aria_live="polite",
            )

    def show_news(self) -> None:
        items = self.engine.news_and_reports.format_news_feed(
            lang=self.lang,
            limit=10,
            is_blind=self.is_blind,
        )
        for msg in items:
            self.output_fn(render_cli_line(msg))

    def handle_order_prompt(self) -> None:
        ticker = self.input_fn("Ticker: ").strip().upper()
        side_raw = self.input_fn("Side (buy/sell): ").strip().lower()
        if side_raw not in ("buy", "sell"):
            alert = self.engine.news_and_reports.format_rejection_alert(
                "Side must be buy or sell", lang=self.lang, is_blind=self.is_blind
            )
            self.output_fn(render_cli_line(alert))
            return
        qty_raw = self.input_fn("Quantity: ").strip()
        price_raw = self.input_fn("Limit price (blank for market): ").strip()
        try:
            qty = int(qty_raw)
            order_type = OrderType.LIMIT if price_raw else OrderType.MARKET
            limit_price: Optional[Decimal] = to_decimal(price_raw, field_name="limit_price") if price_raw else None
            self._order_counter += 1
            res = self.engine.matching_engine.place_order(
                idempotency_key=f"cli-{self.investor_id}-{self._order_counter}",
                investor_id=self.investor_id,
                ticker=ticker,
                side=OrderSide(side_raw),
                order_type=order_type,
                quantity=qty,
                limit_price=limit_price,
            )
            conf = self.engine.news_and_reports.format_order_confirmation(
                res.order, lang=self.lang, is_blind=self.is_blind
            )
            self.output_fn(render_cli_line(conf))
            for trade in res.trades:
                listing = self.engine.equities.listings[trade.ticker]
                tmsg = self.engine.news_and_reports.format_trade_confirmation(
                    trade,
                    listing.currency_code,
                    side=side_raw,
                    lang=self.lang,
                    is_blind=self.is_blind,
                )
                self.output_fn(render_cli_line(tmsg))
        except (ValueError, InvalidOperation, OrderValidationError) as exc:
            alert = self.engine.news_and_reports.format_rejection_alert(
                str(exc), lang=self.lang, is_blind=self.is_blind
            )
            self.output_fn(render_cli_line(alert))

    def run(self, max_steps: Optional[int] = None) -> None:
        steps = 0
        while max_steps is None or steps < max_steps:
            steps += 1
            self.show_menu()
            choice = self.input_fn(t("menu_prompt", self.lang)).strip().lower()
            if choice == "1":
                self.show_market_summary()
            elif choice == "2":
                self.show_portfolio()
            elif choice == "3":
                self.handle_order_prompt()
            elif choice == "4":
                self.show_bonds_and_funds()
            elif choice == "5":
                self.show_news()
            elif choice == "l":
                self.lang = "fa" if self.lang == "en" else "en"
            elif choice == "q":
                self._emit(t("goodbye", self.lang), aria_live="polite")
                break
            else:
                self._emit(t("invalid_choice", self.lang), aria_live="assertive")


def main(argv: Optional[List[str]] = None) -> None:
    _ = argv
    engine = CapitalMarketsEngine(load_seed=True)
    cli = CapitalMarketsCLI(engine, lang="en", is_blind=False)
    cli.run()


if __name__ == "__main__":
    main()
