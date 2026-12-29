"""Comprehensive unittest/pytest suite for economy_banking."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import random
import tempfile
import unittest

from economy_banking import (
    CashWallet,
    EconomyManager,
    ExchangeRateTable,
    InflationIndex,
    Loan,
    Money,
    SCHEMA_VERSION,
)


class TestCurrencyAndMoney(unittest.TestCase):
    def test_exact_decimal_math_no_float_bug(self) -> None:
        a = Money("0.10", "PRD")
        b = Money("0.20", "PRD")
        self.assertEqual(a + b, Money("0.30", "PRD"))
        self.assertEqual((a + b).to_minor(), 30)
        with self.assertRaises(TypeError):
            Money(0.1, "PRD")  # type: ignore[arg-type]

    def test_currency_mismatch_raises(self) -> None:
        with self.assertRaises(ValueError):
            _ = Money("10.00", "PRD") + Money("10.00", "USD")

    def test_allocate_preserves_every_cent(self) -> None:
        total = Money("100.00", "PRD")
        parts = total.allocate([1, 1, 1])
        self.assertEqual(parts, [Money("33.34", "PRD"), Money("33.33", "PRD"), Money("33.33", "PRD")])
        self.assertEqual(sum(parts, Money.zero("PRD")), total)

    def test_wallet_coin_bill_breakdown_and_narration(self) -> None:
        wallet = CashWallet("player_1")
        wallet.deposit(Money("123.75", "PRD"))
        breakdown = wallet.coin_bill_breakdown("PRD")
        reconstructed = sum((m * cnt for m, cnt in breakdown), Money.zero("PRD"))
        self.assertEqual(reconstructed, Money("123.75", "PRD"))
        fa_text = wallet.narrate_breakdown("PRD", lang="fa")
        en_text = wallet.narrate_breakdown("PRD", lang="en")
        self.assertIn("موجودی نقدی", fa_text)
        self.assertIn("Cash balance", en_text)

    def test_fx_and_inflation_drift(self) -> None:
        fx = ExchangeRateTable()
        converted = fx.convert(Money("100", "USD"), "PRD")
        self.assertEqual(converted, Money("125.00", "PRD"))
        inf = InflationIndex()
        rate = inf.apply_monthly_drift(random.Random(123))
        self.assertIsInstance(rate, Decimal)
        self.assertGreater(inf.cpi, Decimal("99"))


class TestIncomeAndTax(unittest.TestCase):
    def test_progressive_tax_filing_refund_and_penalty(self) -> None:
        econ = EconomyManager(seed=7)
        acc = econ.banking.open_account("p1", account_type="checking", initial_deposit=Money("500", "PRD"))
        # Salary with high withholding to test refund
        econ.pay_income("p1", Money("20000", "PRD"), source_type="salary", deposit_iban=acc.iban, withhold_rate=Decimal("0.15"))
        # Scholarship is tax-exempt by default
        econ.pay_income("p1", Money("5000", "PRD"), source_type="scholarship", source_module="education_system", deposit_iban=acc.iban)
        econ.tax.add_deduction("p1", "Education expenses", Money("2000", "PRD"), year=2026)
        econ.tax.add_credit("p1", "Green home credit", Money("200", "PRD"), year=2026)

        receipt = econ.file_tax_return("p1", year=2026)
        # Taxable personal = 20000 - 2000 = 18000 -> 12000*0 + 6000*0.10 = 600; minus 200 credit = 400
        self.assertEqual(receipt.income_tax, Money("600.00", "PRD"))
        self.assertEqual(receipt.net_tax_due, Money("400.00", "PRD"))
        self.assertEqual(receipt.withheld_tax, Money("3000.00", "PRD"))
        self.assertEqual(receipt.refund_amount, Money("2600.00", "PRD"))
        self.assertIn("رسید مالیاتی", receipt.describe("fa"))

        # Late filing penalty when balance owed > 0
        econ.tax.record_income("p2", "business_profit", Money("10000", "PRD"), source_module="creative_arts", year=2026, withhold_rate=Decimal("0"))
        late_receipt = econ.file_tax_return("p2", year=2026, is_late=True)
        self.assertEqual(late_receipt.business_tax, Money("2000.00", "PRD"))
        self.assertEqual(late_receipt.penalty, Money("160.00", "PRD"))
        self.assertEqual(late_receipt.balance_owed, Money("2160.00", "PRD"))


class TestBankingCardsAndLoans(unittest.TestCase):
    def test_accounts_transfer_and_interest(self) -> None:
        econ = EconomyManager(seed=1)
        chk = econ.banking.open_account("p1", account_type="checking", initial_deposit=Money("2000", "PRD"))
        sav = econ.banking.open_account("p1", account_type="savings", initial_deposit=Money("10000", "PRD"))
        econ.banking.transfer(chk.iban, sav.iban, Money("500", "PRD"))
        self.assertEqual(chk.balance, Money("1500.00", "PRD"))
        self.assertEqual(sav.balance, Money("10500.00", "PRD"))
        accrued = econ.banking.accrue_monthly_interest()
        self.assertGreater(sum(accrued, Money.zero("PRD")), Money.zero("PRD"))
        self.assertGreater(sav.balance, Money("10500.00", "PRD"))

    def test_credit_card_lifecycle_and_credit_score(self) -> None:
        econ = EconomyManager(seed=2)
        cc = econ.banking.issue_credit_card("p1", pin="4321", credit_limit=Money("1000", "PRD"))
        self.assertTrue(econ.banking.credit_purchase(cc.card_id, Money("400", "PRD"), "4321", "Tech Shop"))
        # Exceed limit -> declined with assertive aria-live
        self.assertFalse(econ.banking.credit_purchase(cc.card_id, Money("700", "PRD"), "4321", "Auto Shop"))
        self.assertTrue(any(a.event_key == "card_declined" and a.aria_live == "assertive" for a in econ.announcements.items))
        # Freeze blocks purchase
        econ.banking.set_card_frozen(cc.card_id, True)
        self.assertFalse(econ.banking.credit_purchase(cc.card_id, Money("10", "PRD"), "4321", "Cafe"))
        econ.banking.set_card_frozen(cc.card_id, False)

        # Cycle 1: statement generated
        stmts = econ.banking.run_credit_card_cycle("2026-01")
        self.assertEqual(len(stmts), 1)
        self.assertGreater(cc.minimum_payment_due.amount, Decimal("0"))
        # Cycle 2 without payment: late fee + APR interest applied
        prev_bal = cc.current_balance
        stmts2 = econ.banking.run_credit_card_cycle("2026-02")
        self.assertGreater(stmts2[0].late_fee_charged.amount, Decimal("0"))
        self.assertGreater(stmts2[0].interest_charged.amount, Decimal("0"))
        self.assertGreater(cc.current_balance, prev_bal)
        score = econ.banking.calculate_credit_score("p1")
        self.assertGreaterEqual(score, 300)
        self.assertLessEqual(score, 850)

    def test_loan_amortization_and_repayment(self) -> None:
        econ = EconomyManager(seed=3)
        chk = econ.banking.open_account("p1", account_type="checking", initial_deposit=Money("5000", "PRD"))
        loan = econ.banking.apply_for_loan(
            "p1", Money("12000", "PRD"), term_months=12, annual_income=Money("60000", "PRD"), deposit_iban=chk.iban
        )
        self.assertIsNotNone(loan)
        assert loan is not None
        schedule = loan.amortization_schedule()
        self.assertEqual(len(schedule), 12)
        self.assertEqual(Decimal(schedule[-1]["remaining_balance"]), Decimal("0.00"))
        paid = econ.banking.pay_loan_installment(loan.loan_id, from_iban=chk.iban)
        self.assertGreater(paid.amount, Decimal("0"))
        self.assertLess(loan.remaining_principal, Money("12000", "PRD"))


class TestMarketplaceAndMacroEngine(unittest.TestCase):
    def test_regional_pricing_vat_bulk_discount_and_barter(self) -> None:
        econ = EconomyManager(seed=10)
        mp = econ.marketplace
        # Test scaling across 500 provinces + 500 states lazily
        mp.set_region_conditions("PROV-499", supply_index="0.50", demand_index="1.20", shortage=True, weather="storm")
        mp.set_region_conditions("STATE-499", supply_index="1.40", demand_index="0.90", weather="sunny")
        p_high = mp.quote_unit_price("ELEC-PHONE", region_id="PROV-499")
        p_low = mp.quote_unit_price("ELEC-PHONE", region_id="STATE-499")
        self.assertGreater(p_high, p_low)

        mp.add_inventory("shop_1", "ELEC-PHONE", 10)
        receipt = mp.buy("buyer_1", "shop_1", "ELEC-PHONE", 5, region_id="STATE-499")
        self.assertGreater(receipt.discount.amount, Decimal("0"))
        self.assertGreater(receipt.vat.amount, Decimal("0"))
        self.assertEqual(mp.get_inventory("buyer_1", "ELEC-PHONE"), 5)
        self.assertEqual(mp.get_inventory("shop_1", "ELEC-PHONE"), 5)

        # Barter trade
        mp.add_inventory("p1", "INST-GUITAR", 1)
        mp.add_inventory("npc1", "INST-TAR", 1)
        offer = mp.propose_barter("p1", "npc1", {"INST-GUITAR": 1}, {"INST-TAR": 1}, cash_sweetener=Money("160", "PRD"))
        self.assertTrue(mp.execute_barter(offer.trade_id))
        self.assertEqual(mp.get_inventory("p1", "INST-TAR"), 1)

        # Escrow refund
        esc = mp.create_escrow("buyer_1", "shop_1", "TOOL-WRENCH", 1, Money("55", "PRD"))
        mp.refund_escrow(esc.escrow_id)
        self.assertEqual(esc.status, "refunded")

    def test_tick_and_json_roundtrip(self) -> None:
        econ = EconomyManager(seed=99, year=2026, month=1, day=1)
        chk = econ.banking.open_account("p1", account_type="checking", initial_deposit=Money("8000", "PRD"))
        econ.banking.open_account("p1", account_type="savings", initial_deposit=Money("10000", "PRD"))
        econ.charge_utility_bill("p1", chk.iban, "Electricity", Money("100", "PRD"))
        econ.marketplace.set_region_conditions("PROV-010", supply_index="1.0", demand_index="1.0")
        econ.tick(days=120)  # Advance 4 months -> hits tax deadline reminder & macro news
        self.assertGreaterEqual(len(econ.market_news), 4)
        self.assertTrue(any(a.event_key == "tax_deadline" for a in econ.announcements.items))
        self.assertTrue(any(a.sound_event == "notification_chime" for a in econ.announcements.items))

        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "economy_save.json"
            econ.save_json(save_path)
            loaded = EconomyManager.load_json(save_path)
            self.assertEqual(loaded.schema_version, SCHEMA_VERSION)
            self.assertEqual(loaded.year, econ.year)
            self.assertEqual(loaded.month, econ.month)
            self.assertEqual(loaded.banking.accounts[chk.iban].balance, chk.balance)
            self.assertEqual(loaded.inflation.cpi, econ.inflation.cpi)
            self.assertEqual(len(loaded.market_news), len(econ.market_news))


if __name__ == "__main__":
    unittest.main()
