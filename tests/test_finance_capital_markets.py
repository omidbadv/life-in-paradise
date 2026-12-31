"""Comprehensive unit and integration tests for finance_capital_markets."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from finance_capital_markets import (
    CapitalMarketsCLI,
    CapitalMarketsEngine,
    Company,
    GeoRef,
    ListingStatus,
    NewsCategory,
    OrderSide,
    OrderStatus,
    OrderType,
    OrderValidationError,
    PARADISE_PROVINCE_ID,
    SCHEMA_VERSION,
    SessionPhase,
    apply_delta,
    assert_no_floats,
    compute_delta,
    load_json,
    save_json,
    text_dir,
    to_decimal,
)


class TestDecimalAndGeo(unittest.TestCase):
    def test_to_decimal_rejects_float(self) -> None:
        with self.assertRaises(TypeError):
            to_decimal(12.34)
        with self.assertRaises(TypeError):
            to_decimal(True)
        self.assertEqual(to_decimal("42.5000"), Decimal("42.5000"))
        self.assertEqual(to_decimal(100), Decimal("100"))

    def test_geo_hierarchy_validation(self) -> None:
        g_paradise = GeoRef("PRD_FED", province_id=PARADISE_PROVINCE_ID, is_paradise_province=True)
        self.assertTrue(g_paradise.is_paradise_province)
        g_bounds_low = GeoRef("PRD_FED", province_id="province_001", state_id="state_001")
        g_bounds_high = GeoRef("PRD_FED", province_id="province_500", state_id="state_500")
        self.assertEqual(g_bounds_low.province_id, "province_001")
        self.assertEqual(g_bounds_high.state_id, "state_500")

        with self.assertRaises(ValueError):
            GeoRef("PRD_FED", province_id="province_501")
        with self.assertRaises(ValueError):
            GeoRef("PRD_FED", state_id="state_501")
        with self.assertRaises(ValueError):
            GeoRef("PRD_FED", province_id="province_000")
        with self.assertRaises(ValueError):
            GeoRef("PRD_FED", province_id="province_005", is_paradise_province=True)


class TestSerializationAndDelta(unittest.TestCase):
    def test_schema_v1_and_delta_json_roundtrip(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        baseline = engine.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)
        assert_no_floats(baseline)

        # Mutate state via a real trade
        engine.matching_engine.place_order(
            idempotency_key="ser-sell-1",
            investor_id="inv_npc_inst",
            ticker="SHEN",
            side=OrderSide.SELL,
            order_type=OrderType.LIMIT,
            quantity=10,
            limit_price=Decimal("42.0000"),
        )
        engine.matching_engine.place_order(
            idempotency_key="ser-buy-1",
            investor_id="inv_player",
            ticker="SHEN",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=10,
            limit_price=Decimal("42.0000"),
        )

        updated = engine.to_dict()
        delta = compute_delta(baseline, updated)
        self.assertTrue(len(delta) > 0)

        with tempfile.TemporaryDirectory() as tmp:
            base_path = Path(tmp) / "base.json"
            delta_path = Path(tmp) / "delta.json"
            save_json(baseline, base_path)
            save_json(delta, delta_path)

            loaded_base = load_json(base_path)
            loaded_delta = load_json(delta_path)
            reconstructed = apply_delta(loaded_base, loaded_delta)
            self.assertEqual(reconstructed, updated)

            restored_engine = CapitalMarketsEngine.from_dict(reconstructed)
            self.assertEqual(restored_engine.run_integrity_checks(), [])
            self.assertEqual(len(restored_engine.matching_engine.trades), 1)
            self.assertEqual(
                restored_engine.investors.investors["inv_player"].holdings["SHEN"].quantity,
                210,
            )


class TestMarketStructureAndEquities(unittest.TestCase):
    def test_sessions_holidays_and_circuit_breaker(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        ms = engine.market_structure
        # Monday 2027-01-04
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 4), time(8, 45)),
            SessionPhase.PRE_OPEN,
        )
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 4), time(10, 0)),
            SessionPhase.CONTINUOUS,
        )
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 4), time(15, 40)),
            SessionPhase.AUCTION_CLOSING,
        )
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 4), time(17, 0)),
            SessionPhase.CLOSED,
        )
        # Holiday 2027-01-01
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 1), time(10, 0)),
            SessionPhase.CLOSED,
        )
        # Circuit breaker at 7% drop on PGX
        self.assertFalse(ms.check_circuit_breaker("ex_pgx", Decimal("1000"), Decimal("950")))
        self.assertTrue(ms.check_circuit_breaker("ex_pgx", Decimal("1000"), Decimal("920")))
        self.assertTrue(ms.exchanges["ex_pgx"].halted)
        self.assertEqual(
            ms.get_session_phase("ex_pgx", date(2027, 1, 4), time(10, 0)),
            SessionPhase.CLOSED,
        )
        ms.resume_exchange("ex_pgx")
        self.assertFalse(ms.exchanges["ex_pgx"].halted)

    def test_ipo_listing_and_follow_on(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        new_co = Company(
            company_id="co_zrlg",
            name_en="Zephyr Rail Logistics",
            name_fa="لجستیک ریلی زفیر",
            sector_en="Transport",
            sector_fa="حمل‌ونقل",
            geo=GeoRef("PRD_FED", province_id="province_042", state_id="state_019"),
            enterprise_value=Decimal("20000000.00"),
            assets=Decimal("24000000.00"),
            revenue=Decimal("8000000.00"),
            expenses=Decimal("6500000.00"),
            debt=Decimal("4000000.00"),
            paid_in_capital=Decimal("5000000.00"),
        )
        engine.equities.register_company(new_co)
        listing = engine.market_structure.submit_ipo_listing(
            existing_tickers=engine.equities.listings,
            company=new_co,
            exchange_id="ex_pgx",
            ticker="ZRLG",
            par_value=Decimal("1.0000"),
            total_shares_outstanding=500_000,
            free_float_shares=150_000,
            ipo_price=Decimal("25.0000"),
        )
        engine.equities.register_listing(listing)
        self.assertEqual(listing.status, ListingStatus.IPO_OPEN)
        engine.market_structure.activate_listing_after_ipo(listing)
        self.assertEqual(listing.status, ListingStatus.LISTED)

        proceeds = engine.market_structure.conduct_follow_on_offering(
            listing, 10_000, Decimal("26.0000")
        )
        self.assertEqual(proceeds, Decimal("260000.00"))
        self.assertEqual(listing.total_shares_outstanding, 510_000)

        # Duplicate ticker rejected
        with self.assertRaises(ValueError):
            engine.market_structure.submit_ipo_listing(
                existing_tickers=engine.equities.listings,
                company=new_co,
                exchange_id="ex_pgx",
                ticker="SHEN",
                par_value=Decimal("1.0000"),
                total_shares_outstanding=500_000,
                free_float_shares=150_000,
                ipo_price=Decimal("25.0000"),
            )

    def test_dividends_split_buyback_delist_and_price_discovery(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        before_bal = engine.bank.get_balance("acct_player")
        engine.equities.distribute_dividend(
            ticker="SHEN",
            amount_per_share=Decimal("1.5000"),
            ex_date="2026-12-31",
            investors=engine.investors.investors,
            bank_adapter=engine.bank,
            issuer_account_id="acct_corp_shen",
        )
        # Player owns 200 SHEN -> +300.00
        self.assertEqual(engine.bank.get_balance("acct_player"), before_bal + Decimal("300.00"))

        # 2:1 stock split
        engine.equities.execute_stock_split(
            ticker="SHEN",
            numerator=2,
            denominator=1,
            ex_date="2027-01-05",
            investors=engine.investors.investors,
        )
        self.assertEqual(engine.investors.investors["inv_player"].holdings["SHEN"].quantity, 400)
        self.assertEqual(engine.equities.listings["SHEN"].last_price, Decimal("21.0000"))

        # Price discovery bounded by price band
        new_price = engine.equities.discover_price(
            "SHEN",
            order_imbalance_ratio=Decimal("10"),
            fundamental_signal=Decimal("5"),
            macro_news_sentiment=Decimal("1"),
        )
        low, high = engine.equities.price_band("SHEN")
        self.assertTrue(low <= new_price <= high)

        # Share buyback
        prev_out = engine.equities.listings["CAMA"].total_shares_outstanding
        engine.equities.execute_share_buyback(
            ticker="CAMA",
            shares_to_buy=5_000,
            buyback_price=Decimal("28.0000"),
            ex_date="2027-01-06",
        )
        self.assertEqual(engine.equities.listings["CAMA"].total_shares_outstanding, prev_out - 5_000)

        # Delisting blocks trading
        engine.equities.delist_company(
            ticker="CAMA",
            ex_date="2027-01-10",
            reason_en="Voluntary privatization",
            reason_fa="خروج داوطلبانه",
        )
        self.assertEqual(engine.equities.listings["CAMA"].status, ListingStatus.DELISTED)
        self.assertEqual(engine.run_integrity_checks(), [])


class TestBondsAndFunds(unittest.TestCase):
    def test_bond_yield_subscribe_coupon_and_redemption(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        bf = engine.bonds_and_funds
        cy = bf.bond_current_yield("bond_prd_2031")
        ytm = bf.bond_approx_ytm("bond_prd_2031")
        self.assertGreater(ytm, cy)  # Trading at discount (980 < 1000)

        player = engine.investors.investors["inv_player"]
        bal_start = engine.bank.get_balance("acct_player")
        cost = bf.subscribe_bond(
            bond_id="bond_prd_2031",
            investor=player,
            units=10,
            bank_adapter=engine.bank,
            issuer_account_id="acct_treasury_paradise",
        )
        self.assertEqual(cost, Decimal("9800.00"))
        self.assertEqual(engine.bank.get_balance("acct_player"), bal_start - cost)

        bf.pay_coupon(
            bond_id="bond_prd_2031",
            investors=engine.investors.investors,
            bank_adapter=engine.bank,
            issuer_account_id="acct_treasury_paradise",
        )
        # 10 units * (1000 * 0.065 / 2) = 325.00
        self.assertEqual(engine.bank.get_balance("acct_player"), bal_start - cost + Decimal("325.00"))

        bf.redeem_bond(
            bond_id="bond_prd_2031",
            investors=engine.investors.investors,
            bank_adapter=engine.bank,
            issuer_account_id="acct_treasury_paradise",
        )
        self.assertTrue(bf.bonds["bond_prd_2031"].redeemed)
        self.assertEqual(
            engine.bank.get_balance("acct_player"),
            bal_start - cost + Decimal("325.00") + Decimal("10000.00"),
        )

    def test_fund_nav_subscribe_redeem_and_fee(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        bf = engine.bonds_and_funds
        nav_before = bf.calculate_fund_nav("fund_prd_eq")
        self.assertGreater(nav_before, Decimal("0"))

        player = engine.investors.investors["inv_player"]
        units = bf.subscribe_fund(
            fund_id="fund_prd_eq",
            investor=player,
            amount=Decimal("5000.00"),
            bank_adapter=engine.bank,
        )
        self.assertGreater(units, Decimal("0"))
        payout = bf.redeem_fund(
            fund_id="fund_prd_eq",
            investor=player,
            units=units,
            bank_adapter=engine.bank,
        )
        self.assertGreater(payout, Decimal("4999.00"))

        fee = bf.accrue_management_fee("fund_prd_eq", days=30)
        self.assertGreater(fee, Decimal("0"))


class TestMatchingEngineInvariants(unittest.TestCase):
    def test_price_time_priority_partial_fill_idempotency_and_fees(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        me = engine.matching_engine

        # Resting sell 100 @ 42.00
        s1 = me.place_order(
            idempotency_key="sell-100",
            investor_id="inv_npc_inst",
            ticker="SHEN",
            side=OrderSide.SELL,
            order_type=OrderType.LIMIT,
            quantity=100,
            limit_price=Decimal("42.0000"),
        )
        self.assertEqual(s1.order.status, OrderStatus.NEW)

        # Duplicate idempotency key does NOT duplicate order
        s1_dup = me.place_order(
            idempotency_key="sell-100",
            investor_id="inv_npc_inst",
            ticker="SHEN",
            side=OrderSide.SELL,
            order_type=OrderType.LIMIT,
            quantity=100,
            limit_price=Decimal("42.0000"),
        )
        self.assertTrue(s1_dup.duplicate)
        self.assertEqual(s1_dup.order.order_id, s1.order.order_id)

        # Incoming market buy 40 -> partial fill on sell order
        b1 = me.place_order(
            idempotency_key="buy-40",
            investor_id="inv_player",
            ticker="SHEN",
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=40,
        )
        self.assertEqual(len(b1.trades), 1)
        self.assertEqual(b1.order.status, OrderStatus.FILLED)
        self.assertEqual(s1.order.status, OrderStatus.PARTIALLY_FILLED)
        self.assertEqual(s1.order.remaining_quantity, 60)

        # Fees credited to broker, exchange, regulator, and tax treasury
        self.assertGreater(engine.bank.get_balance("acct_ex_pgx"), Decimal("0"))
        self.assertGreater(engine.bank.get_balance("acct_reg_pcma"), Decimal("0"))
        self.assertGreater(engine.bank.get_balance("acct_tax_treasury"), Decimal("0"))

        # Cancel remaining 60 shares releases reservation
        cancelled = me.cancel_order(s1.order.order_id)
        self.assertEqual(cancelled.status, OrderStatus.CANCELLED)
        self.assertEqual(
            engine.investors.investors["inv_npc_inst"].holdings["SHEN"].reserved_quantity, 0
        )
        self.assertEqual(engine.run_integrity_checks(), [])

    def test_no_short_over_ownership_and_insufficient_balance(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        me = engine.matching_engine

        # Player only holds 200 SHEN -> selling 201 must fail
        with self.assertRaises(OrderValidationError):
            me.place_order(
                idempotency_key="short-fail",
                investor_id="inv_player",
                ticker="SHEN",
                side=OrderSide.SELL,
                order_type=OrderType.LIMIT,
                quantity=201,
                limit_price=Decimal("42.0000"),
            )

        # Player has 250,000 PRD -> buying 10,000 SHEN @ 42.00 (420,000) must fail
        with self.assertRaises(OrderValidationError):
            me.place_order(
                idempotency_key="cash-fail",
                investor_id="inv_player",
                ticker="SHEN",
                side=OrderSide.BUY,
                order_type=OrderType.LIMIT,
                quantity=10_000,
                limit_price=Decimal("42.0000"),
            )

    def test_npc_deterministic_strategies(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        d1 = engine.investors.generate_npc_decisions(
            seed=12345,
            equities=engine.equities,
            bank_adapter=engine.bank,
            policy_rate=engine.central_bank.get_policy_rate("PRD"),
            news_sentiment_by_ticker={"SHEN": Decimal("0.30")},
        )
        d2 = engine.investors.generate_npc_decisions(
            seed=12345,
            equities=engine.equities,
            bank_adapter=engine.bank,
            policy_rate=engine.central_bank.get_policy_rate("PRD"),
            news_sentiment_by_ticker={"SHEN": Decimal("0.30")},
        )
        self.assertEqual(d1, d2)
        self.assertGreater(len(d1), 0)


class TestBilingualAndCLI(unittest.TestCase):
    def test_bilingual_fa_en_and_aria_live_cli(self) -> None:
        engine = CapitalMarketsEngine(load_seed=True)
        self.assertEqual(text_dir("en"), "ltr")
        self.assertEqual(text_dir("fa"), "rtl")

        outputs = []
        inputs = iter(["1", "l", "1", "2", "4", "5", "q"])
        cli = CapitalMarketsCLI(
            engine,
            lang="en",
            is_blind=False,
            input_fn=lambda _p: next(inputs),
            output_fn=outputs.append,
        )
        cli.run()

        self.assertFalse(cli.is_blind)
        joined = "\n".join(outputs)
        self.assertIn("dir=ltr", joined)
        self.assertIn("dir=rtl", joined)
        self.assertIn("aria-live=polite", joined)
        self.assertIn("SHEN", joined)
        self.assertIn("PRDT31", joined)
        self.assertIn("خلاصه بازار", joined)

        alert = engine.news_and_reports.format_rejection_alert("Test error", lang="fa", is_blind=False)
        self.assertEqual(alert["dir"], "rtl")
        self.assertEqual(alert["aria_live"], "assertive")
        self.assertIn("هشدار", alert["text"])

        # Publish assertive news
        engine.news_and_reports.publish_news(
            category=NewsCategory.HALT,
            date_iso="2026-12-31",
            title_en="PGX volatility halt",
            title_fa="توقف نوسانی PGX",
            body_en="Temporary pause.",
            body_fa="توقف موقت.",
            exchange_id="ex_pgx",
            priority="assertive",
        )
        feed = engine.news_and_reports.format_news_feed(lang="fa")
        self.assertEqual(feed[0]["aria_live"], "assertive")


if __name__ == "__main__":
    unittest.main()
