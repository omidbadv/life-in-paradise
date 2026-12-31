"""Comprehensive unit tests for Package 05: global_multinationals_finance."""

from decimal import Decimal
import json
import unittest

from global_multinationals_finance import (
    SCHEMA_VERSION,
    Bond,
    CharacterAccessibilityProfile,
    CompetitionEngine,
    CompetitorProfile,
    EmployeeRecord,
    FDIManager,
    FXRestriction,
    FictionalStockExchange,
    ForeignInvestor,
    ForeignWarehouse,
    GlobalFinanceWorld,
    InterCompanyManager,
    InternationalResume,
    IntlFinanceMarket,
    IntlHiringManager,
    InvestmentFund,
    JobPosting,
    LocalPartner,
    MultinationalCorp,
    Shareholder,
    format_accessible_message,
    get_aria_live_attrs,
    get_lang_dir,
    list_sectors,
    money,
    pct,
)
from global_multinationals_finance.cli import render_menu, run_cli
from global_multinationals_finance.demo import build_demo_world, run_demo


class TestGlobalFinancePackage(unittest.TestCase):
    def test_all_18_sectors_present(self):
        sectors = list_sectors()
        self.assertEqual(len(sectors), 18)
        expected_ids = {
            "technology",
            "automotive",
            "industrial_manufacturing",
            "food_industry",
            "agriculture",
            "transport",
            "aviation",
            "tourism",
            "hospitality",
            "construction_real_estate",
            "banking_insurance",
            "media",
            "publishing",
            "education",
            "healthcare_services",
            "e_commerce",
            "energy",
            "professional_services",
        }
        self.assertEqual({s.sector_id for s in sectors}, expected_ids)
        for s in sectors:
            self.assertIsInstance(s.min_capital_usd, Decimal)
            self.assertTrue(s.localized_name("en"))
            self.assertTrue(s.localized_name("fa"))

    def test_mnc_3_country_lifecycle_merger_and_closure(self):
        corp = MultinationalCorp(
            corp_id="mnc_1",
            name="Nova Global",
            registration_country="US",
            reporting_currency="USD",
            sector_id="technology",
            initial_capital="5000000.00",
        )
        corp.add_branch("hq", "US", "NYC", "USD", is_hq=True, initial_assets_local="1000000.00")
        corp.expand_to_market("de_1", "DE", "Berlin", "500000.00")
        corp.expand_to_market("jp_1", "JP", "Tokyo", "400000.00")
        corp.assign_shareholder(Shareholder("s1", "Founder", pct("0.70"), "US"))
        corp.assign_shareholder(Shareholder("s2", "Partner", pct("0.30"), "DE"))
        corp.hire_employee(EmployeeRecord("e1", "Bob", "US", "CFO", "finance", "hq", "USD", money("180000"), is_manager=True))
        corp.record_branch_revenue("hq", "2000000.00")
        corp.record_branch_expense("hq", "1200000.00")
        corp.record_branch_revenue("de_1", "900000.00")
        corp.record_branch_expense("de_1", "600000.00")
        corp.record_branch_revenue("jp_1", "100000000.00")
        corp.record_branch_expense("jp_1", "75000000.00")

        rep = corp.consolidated_financial_report()
        self.assertEqual(rep["active_branches"], 3)
        self.assertEqual(set(rep["per_country"].keys()), {"US", "DE", "JP"})
        self.assertGreater(Decimal(rep["total_revenue"]), Decimal("0"))
        self.assertGreater(Decimal(rep["net_income"]), Decimal("0"))

        # Merger
        target = MultinationalCorp("mnc_2", "MiniCorp", "GB", "GBP", "e_commerce", "1000000.00")
        target.add_branch("gb_1", "GB", "London", "GBP", is_hq=True, initial_assets_local="200000.00")
        merge_info = corp.merge_with(target)
        self.assertEqual(merge_info["branches_absorbed"], 1)
        self.assertFalse(target.active)

        # Branch closure
        cash_before = corp.cash_balance
        salvage = corp.close_branch("jp_1", reason="exit")
        self.assertGreater(salvage, Decimal("0"))
        self.assertEqual(corp.cash_balance, money(cash_before + salvage))
        self.assertFalse(corp.branches["jp_1"].active)

    def test_fdi_joint_venture_and_roi(self):
        mgr = FDIManager()
        proj = mgr.request_investment("fdi_1", "mnc_1", "SG", "e_commerce", "commercial_hub", "1000000.00")
        mgr.form_joint_venture(proj.project_id, LocalPartner("lp1", "SG Partner", "SG", pct("0.30"), money("300000")))
        mgr.attract_foreign_investor(proj.project_id, ForeignInvestor("fi1", "Fund A", "AE", money("300000"), pct("0.20")))
        mgr.commit_capital(proj.project_id, "400000.00")
        mgr.setup_facility(proj.project_id, "factory")
        roi = mgr.record_cashflows(proj.project_id, income="500000.00", expenses="250000.00")
        self.assertEqual(roi["status"], "active")
        self.assertEqual(roi["net_profit"], "250000.00")
        self.assertEqual(roi["roi_percent"], "25.00")
        self.assertTrue(roi["has_joint_venture"])

    def test_intl_hiring_and_intra_company_transfer(self):
        mgr = IntlHiringManager()
        mgr.add_posting(
            JobPosting("p1", "mnc_1", "de_1", "DE", "Staff Engineer", "senior", ["en"], ["python", "fx"], "EUR", money("120000"), "hybrid")
        )
        mgr.add_resume(
            InternationalResume("c1", "Darius", "IR", {"fa": "native", "en": "C1"}, ["python", "fx"], pct("6"), is_blind=False)
        )
        self.assertEqual(len(mgr.search_specialists("python", "en")), 1)
        contract = mgr.issue_contract("ct1", "p1", "c1")
        self.assertEqual(contract.currency, "EUR")
        self.assertEqual(contract.salary, Decimal("120000.00"))
        transfer = mgr.intra_company_transfer("ct1", "jp_1", "JP", "JPY", "15000000.00", "day")
        self.assertEqual(transfer["to_country"], "JP")
        self.assertEqual(mgr.contracts["ct1"].status, "transferred")
        self.assertEqual(len(mgr.resumes["c1"].career_history), 2)

    def test_intl_finance_multicurrency_restrictions_and_fx_gain_loss(self):
        mkt = IntlFinanceMarket()
        mkt.set_restriction(FXRestriction("US", money("100000.00"), pct("0.0050"), blocked_currencies=["XYZ"]))
        a1 = mkt.create_account("a1", "owner1")
        mkt.create_account("a2", "owner2")
        a1.deposit("EUR", "100000.00", fx_to_usd=mkt.get_fx_rate("EUR", "USD"))

        # Blocked by capital restriction cap
        with self.assertRaises(PermissionError):
            mkt.cross_border_transfer("t_bad", "a1", "a2", "EUR", "95000.00", "US", "DE")

        # Valid transfer with fee
        tx = mkt.cross_border_transfer("t_ok", "a1", "a2", "EUR", "20000.00", "US", "DE")
        self.assertGreater(Decimal(tx["fee"]), Decimal("0"))
        self.assertTrue(tx["banking_confirmed"])

        # FX rate move -> gain/loss
        mkt.update_rate("EUR", "0.850000")
        rep = mkt.foreign_asset_report("a1")
        self.assertNotEqual(rep["total_fx_gain_loss_usd"], "0.00")

        # Hedge
        h = mkt.create_fx_hedge("h1", "a1", "EUR", "USD", "10000.00")
        settled = mkt.settle_fx_hedge(h.hedge_id)
        self.assertIn("net_hedge_result", settled)

    def test_stock_exchange_ipo_fund_bond_volatility_and_anti_exploit(self):
        ex = FictionalStockExchange(cooldown_ticks=1)
        ex.launch_ipo("AAA", "c1", "Alpha Tech", "technology", "100.00", 10000)
        ex.register_fund(InvestmentFund("F1", "Alpha Fund", {"AAA": pct("1.0")}, money("50.00")))
        ex.issue_bond(Bond("B1", "Alpha Tech", "corporate", money("1000.00"), money("1000.00"), pct("0.05"), "A", 10))
        ex.open_portfolio("p1", "100000.00")

        # Anti-exploit oversized order blocked (>10% float = 1000 shares)
        with self.assertRaises(ValueError):
            ex.buy_stock("p1", "AAA", 2000)

        ex.buy_stock("p1", "AAA", 100)
        # Cooldown wash-trade guard
        with self.assertRaises(ValueError):
            ex.sell_stock("p1", "AAA", 10)

        ex.buy_fund("p1", "F1", 50)
        ex.buy_bond("p1", "B1", 5)
        ex.submit_earnings_report("AAA", "2.00", "2.50")  # miss -> drawdown
        price_after_miss = ex.companies["AAA"].share_price
        self.assertLess(price_after_miss, Decimal("100.00"))

        tick = ex.advance_market_tick(seed=7)
        self.assertTrue(tick["no_guaranteed_profit_guard"])
        ex.sell_stock("p1", "AAA", 10)

        val = ex.portfolio_valuation("p1")
        self.assertGreater(Decimal(val["total_portfolio_usd"]), Decimal("0"))
        self.assertGreater(len(ex.companies["AAA"].price_history), 2)

    def test_intercompany_trade_and_logistics(self):
        mgr = InterCompanyManager()
        mgr.register_warehouse(ForeignWarehouse("w_us", "b_us", "US", 2000))
        mgr.register_warehouse(ForeignWarehouse("w_de", "b_de", "DE", 2000))
        po = mgr.purchase_raw_materials("po1", "w_us", "JP", "MOD_1", 500, "100.00", "USD")
        self.assertGreater(Decimal(po["logistics_usd"]), Decimal("0"))
        ic = mgr.transfer_between_branches("ic1", "w_us", "w_de", "MOD_1", 200, "150.00", "USD")
        self.assertEqual(mgr.warehouses["w_us"].inventory["MOD_1"], 300)
        self.assertEqual(mgr.warehouses["w_de"].inventory["MOD_1"], 200)
        self.assertGreater(ic.logistics_cost, Decimal("0"))
        rep = mgr.profitability_report()
        self.assertEqual(rep["contract_count"], 1)

    def test_competition_bankruptcy_restructuring_and_ma(self):
        eng = CompetitionEngine()
        eng.add_competitor(CompetitorProfile("a", "Corp A", "US", "technology", pct("1.0"), pct("1.2"), pct("0.7"), debt_usd=money("500000"), equity_usd=money("1000000")))
        eng.add_competitor(CompetitorProfile("b", "Corp B", "DE", "technology", pct("1.2"), pct("0.9"), pct("0.5"), debt_usd=money("4000000"), equity_usd=money("500000")))
        eng.add_competitor(CompetitorProfile("c", "Corp C", "JP", "technology", pct("1.1"), pct("0.8"), pct("0.4"), debt_usd=money("1000000"), equity_usd=money("-1000")))

        eng.run_ad_campaign("ad1", "a", ["DE", "JP"], "200000.00")
        shares = eng.recalculate_market_shares()
        self.assertGreater(Decimal(shares["a"]), Decimal(shares["b"]))

        solv_b = eng.assess_solvency("b")
        self.assertEqual(solv_b["status"], "restructuring")
        rest = eng.restructure_debt("b", "0.50", "1000000.00")
        self.assertEqual(rest["new_status"], "active")

        solv_c = eng.assess_solvency("c")
        self.assertEqual(solv_c["status"], "bankrupt")

        acq = eng.acquire_competitor("a", "b")
        self.assertEqual(acq["type"], "acquisition")
        self.assertEqual(eng.competitors["b"].status, "acquired")

    def test_delta_json_save_load_roundtrip(self):
        world = build_demo_world()
        base_snapshot = world.to_dict()
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)

        # Mutate state
        world.stock_exchange.advance_market_tick(seed=99)
        world.fx_market.update_rate("JPY", "147.500000")
        delta = world.delta_from(base_snapshot)
        self.assertTrue(delta)

        # Ensure JSON serializability
        delta_json = json.dumps(delta)
        base_json = json.dumps(base_snapshot)
        restored = GlobalFinanceWorld.load_with_delta(json.loads(base_json), json.loads(delta_json))
        self.assertEqual(restored.schema_version, SCHEMA_VERSION)
        self.assertEqual(
            restored.fx_market.get_fx_rate("USD", "JPY"),
            world.fx_market.get_fx_rate("USD", "JPY"),
        )
        self.assertEqual(
            restored.stock_exchange.current_tick,
            world.stock_exchange.current_tick,
        )

    def test_bilingual_rtl_ltr_aria_live_and_sighted_default(self):
        self.assertEqual(get_lang_dir("en"), "ltr")
        self.assertEqual(get_lang_dir("fa"), "rtl")
        attrs_fa = get_aria_live_attrs("assertive", "fa")
        self.assertEqual(attrs_fa["dir"], "rtl")
        self.assertEqual(attrs_fa["aria-live"], "assertive")
        msg = format_accessible_message("سلام", lang="fa", politeness="polite")
        self.assertIn('dir="rtl"', msg["html"])
        self.assertIn('aria-live="polite"', msg["html"])

        profile = CharacterAccessibilityProfile("u1", "Omid")
        self.assertFalse(profile.is_blind)

        # CLI bilingual menu toggle
        self.assertIn("dir=rtl", render_menu("fa"))
        self.assertIn("dir=ltr", render_menu("en"))
        inputs = iter(["1", "8", "5", "0"])
        outputs = []
        run_cli(lang="en", input_fn=lambda _: next(inputs), output_fn=outputs.append)
        joined = "\n".join(outputs)
        self.assertIn("dir=rtl", joined)
        self.assertIn("aria-live=assertive", joined)

    def test_demo_runs_cleanly(self):
        summary = run_demo()
        self.assertEqual(summary["schema_version"], SCHEMA_VERSION)
        self.assertEqual(summary["consolidated_report"]["active_branches"], 3)
        self.assertIn("total_portfolio_usd", summary["player_portfolio"])


if __name__ == "__main__":
    unittest.main()
