"""Comprehensive unit & integration tests for Mission 10 Package 06."""

from __future__ import annotations

import io
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from finance_tax_accounting_audit import (
    SCHEMA_VERSION,
    AccessDeniedError,
    AccountType,
    AccountingEngine,
    AuditEngine,
    BudgetLineItem,
    DoubleCountingError,
    DoubleTaxationError,
    EntryType,
    FinanceCLI,
    FinanceTaxAccountingSystem,
    GeographyRef,
    IntegrityError,
    JournalLine,
    LocaleConfig,
    NPCBusinessAdvisor,
    PeriodClosedError,
    RecordSearchEngine,
    ReturnStatus,
    Role,
    TaxAuthority,
    TaxBracket,
    TaxDossier,
    TaxRule,
    TaxType,
    TreasuryTransactionType,
    UnbalancedJournalError,
    ValidationError,
    VoiceNotification,
    apply_delta,
    compute_delta,
    load_delta,
    load_snapshot,
    save_delta,
    save_snapshot,
    to_decimal,
)
from finance_tax_accounting_audit.interaction_cli import (
    build_taxpayer_panel,
    export_text_statement,
)


def _setup_system(lang: str = "en") -> FinanceTaxAccountingSystem:
    sys_obj = FinanceTaxAccountingSystem(
        base_currency="PRD", locale=LocaleConfig(lang=lang, is_blind=False)
    )
    paradise_geo = GeographyRef(
        country_id="paradise_republic",
        province_id="paradise_province",
        state_id="state_001",
        city_id="city_001",
    )
    sys_obj.tax_system.register_authority(
        TaxAuthority(
            authority_id="auth_paradise",
            name_en="Paradise Revenue Authority",
            name_fa="سازمان درآمدهای بهشت",
            geography=paradise_geo,
            default_currency="PRD",
        )
    )
    # Progressive personal income tax rule
    sys_obj.tax_system.add_rule(
        TaxRule(
            rule_id="rule_pit_2026",
            authority_id="auth_paradise",
            tax_type=TaxType.PERSONAL_INCOME,
            currency="PRD",
            effective_from_period="2026-01",
            exemption_threshold=Decimal("1000.00"),
            brackets=[
                TaxBracket(Decimal("0.00"), Decimal("2000.00"), Decimal("0.1000")),
                TaxBracket(Decimal("2000.00"), None, Decimal("0.2000")),
            ],
            target_entity_types=["individual"],
            description_en="Fictional progressive personal income tax",
            description_fa="مالیات بر درآمد اشخاص حقیقی پلکانی خیالی",
        )
    )
    # Flat corporate profit tax rule
    sys_obj.tax_system.add_rule(
        TaxRule(
            rule_id="rule_cit_2026",
            authority_id="auth_paradise",
            tax_type=TaxType.CORPORATE_PROFIT,
            currency="PRD",
            effective_from_period="2026-01",
            exemption_threshold=Decimal("500.00"),
            flat_rate=Decimal("0.1500"),
            target_entity_types=["company"],
            description_en="Fictional corporate profit tax",
            description_fa="مالیات بر سود شرکت‌های خیالی",
        )
    )
    return sys_obj


class TestCoreAndGeography(unittest.TestCase):
    def test_decimal_rejects_float(self) -> None:
        with self.assertRaises(ValidationError):
            to_decimal(12.34, "amount")
        self.assertEqual(to_decimal("12.34"), Decimal("12.34"))

    def test_geography_hierarchy_500_limits_and_paradise(self) -> None:
        g_ok = GeographyRef("republic_x", province_id="prov_500", state_id="state_500")
        self.assertEqual(g_ok.region_key(), "republic_x/prov_500/state_500")
        g_p = GeographyRef("paradise_republic", province_id="paradise_province")
        self.assertTrue(g_p.is_paradise_province)
        with self.assertRaises(ValidationError):
            GeographyRef("republic_x", province_id="prov_501")
        with self.assertRaises(ValidationError):
            GeographyRef("republic_x", state_id="state_501")


class TestTaxSystemAndReturns(unittest.TestCase):
    def test_individual_progressive_and_double_tax_prevention(self) -> None:
        sys_obj = _setup_system()
        geo = GeographyRef("paradise_republic", province_id="prov_001", state_id="state_001")
        sys_obj.banking_hook.ensure_account("acct_c1", Decimal("10000.00"))
        sys_obj.tax_returns.create_dossier(
            TaxDossier("dos_c1", "c1", "individual", "Citizen One", geo, "acct_c1", job_title="engineer")
        )
        # Gross 4500 - exp 500 = 4000 base. Threshold 1000 -> taxable 3000.
        # Bracket 1: 2000 * 10% = 200. Bracket 2: 1000 * 20% = 200. Total = 400.00.
        ret = sys_obj.tax_returns.file_return(
            taxpayer_id="c1",
            authority_id="auth_paradise",
            tax_type=TaxType.PERSONAL_INCOME,
            period="2026-01",
            tax_base_id="salary_c1_2026_01",
            gross_income="4500.00",
            deductible_expenses="500.00",
        )
        self.assertEqual(ret.calculated_tax, Decimal("400.00"))
        # Prevent double taxation on same base & period
        with self.assertRaises(DoubleTaxationError):
            sys_obj.tax_returns.file_return(
                taxpayer_id="c1",
                authority_id="auth_paradise",
                tax_type=TaxType.PERSONAL_INCOME,
                period="2026-01",
                tax_base_id="salary_c1_2026_01",
                gross_income="4500.00",
            )

    def test_exemptions_penalties_installments_and_amendment_refund(self) -> None:
        sys_obj = _setup_system()
        geo = GeographyRef("paradise_republic", province_id="prov_002")
        sys_obj.banking_hook.ensure_account("acct_co1", Decimal("5000.00"))
        sys_obj.banking_hook.ensure_account("TREASURY_MAIN", Decimal("0.00"))
        sys_obj.tax_returns.create_dossier(
            TaxDossier("dos_co1", "co1", "company", "Alpha Co", geo, "acct_co1", sector="tech")
        )
        # Below exemption threshold -> 0 tax
        exempt_ret = sys_obj.tax_returns.file_return(
            "co1", "auth_paradise", TaxType.CORPORATE_PROFIT, "2026-01", "base_exempt", "400.00"
        )
        self.assertEqual(exempt_ret.calculated_tax, Decimal("0.00"))

        # Taxable return: gross 2500 -> taxable above 500 = 2000 * 15% = 300.00
        ret = sys_obj.tax_returns.file_return(
            "co1", "auth_paradise", TaxType.CORPORATE_PROFIT, "2026-02", "base_2", "2500.00"
        )
        self.assertEqual(ret.calculated_tax, Decimal("300.00"))
        pen = sys_obj.tax_returns.apply_late_penalty(ret.return_id, "0.10")
        self.assertEqual(pen, Decimal("30.00"))
        self.assertEqual(ret.total_liability, Decimal("330.00"))

        # Installment plan of 3 payments (110.00 each)
        plan = sys_obj.tax_returns.create_installment_plan(ret.return_id, 3)
        r1 = sys_obj.tax_returns.pay_installment(plan.plan_id, "2026-03-01")
        r2 = sys_obj.tax_returns.pay_installment(plan.plan_id, "2026-04-01")
        r3 = sys_obj.tax_returns.pay_installment(plan.plan_id, "2026-05-01")
        self.assertEqual(r1.amount + r2.amount + r3.amount, Decimal("330.00"))
        self.assertEqual(ret.status, ReturnStatus.PAID)
        self.assertEqual(plan.status, "completed")

        # Amend return downward -> gross 1500 -> tax = (1500-500)*15% = 150.00 -> refund 180.00
        amended, refund_rcpt = sys_obj.tax_returns.amend_return(
            ret.return_id, "1500.00", "0.00", "2026-05-10"
        )
        self.assertEqual(ret.status, ReturnStatus.AMENDED)
        self.assertEqual(amended.status, ReturnStatus.OVERPAID_REFUNDED)
        self.assertIsNotNone(refund_rcpt)
        self.assertEqual(refund_rcpt.amount, Decimal("180.00"))
        self.assertEqual(amended.refund_amount, Decimal("180.00"))


class TestDoubleEntryAccounting(unittest.TestCase):
    def test_unbalanced_rejected_and_reversal_and_period_close(self) -> None:
        acct = AccountingEngine("PRD")
        with self.assertRaises(UnbalancedJournalError):
            acct.post_entry(
                "2026-01",
                "2026-01-10",
                "Bad entry",
                [JournalLine("1000", debit="100.00"), JournalLine("4000", credit="90.00")],
            )
        # Multi-currency entry with explicit FX rate 2.0
        je = acct.post_entry(
            "2026-01",
            "2026-01-12",
            "FX Sale",
            [
                JournalLine("1000", debit="50.00", currency="GLD", fx_rate="2.0"),
                JournalLine("4000", credit="50.00", currency="GLD", fx_rate="2.0"),
            ],
            bank_tx_id="btx_fx_1",
        )
        self.assertEqual(je.total_base_debit, Decimal("100.00"))
        # Reversing entry instead of deletion
        rev = acct.reverse_entry(je.entry_id, "2026-01-13", reason="Duplicate invoice")
        self.assertEqual(rev.entry_type, EntryType.REVERSING)
        self.assertTrue(je.is_reversed)
        self.assertEqual(acct.account_balance("1000"), Decimal("0.00"))

        # Post real sale, check statements, close period
        acct.post_entry(
            "2026-01",
            "2026-01-20",
            "Retail sale",
            [JournalLine("1000", debit="500.00"), JournalLine("4000", credit="500.00")],
            bank_tx_id="btx_sale_1",
        )
        pnl = acct.income_statement("2026-01")
        bs = acct.balance_sheet()
        cf = acct.cash_flow_statement(period="2026-01")
        self.assertEqual(pnl["net_income"], "500.00")
        self.assertTrue(bs["is_balanced"])
        self.assertEqual(cf["net_cash_flow"], "500.00")

        recon_ok = acct.reconcile_bank_to_book("1000", "500.00", ["btx_sale_1"])
        self.assertTrue(recon_ok["is_reconciled"])
        recon_bad = acct.reconcile_bank_to_book("1000", "480.00", ["btx_sale_1", "btx_missing"])
        self.assertFalse(recon_bad["is_reconciled"])
        self.assertEqual(recon_bad["difference"], "-20.00")

        fp = acct.close_period("2026-01", "2026-01-31")
        self.assertTrue(fp.is_closed)
        with self.assertRaises(PeriodClosedError):
            acct.post_entry(
                "2026-01",
                "2026-01-31",
                "Late posting",
                [JournalLine("1000", debit="10.00"), JournalLine("4000", credit="10.00")],
            )


class TestTreasuryAuditAndDelta(unittest.TestCase):
    def test_treasury_anti_double_counting_and_disbursements(self) -> None:
        sys_obj = _setup_system()
        geo = GeographyRef("paradise_republic", province_id="prov_010", city_id="city_010")
        sys_obj.treasury.register_budget_line(
            BudgetLineItem("bl_rev", "2026-01", geo, "tax_rev", Decimal("1000.00"), is_revenue=True)
        )
        sys_obj.treasury.register_budget_line(
            BudgetLineItem("bl_sal", "2026-01", geo, "salaries", Decimal("400.00"), is_revenue=False)
        )
        sys_obj.treasury.record_receipt(
            TreasuryTransactionType.TAX_RECEIPT, "income_tax", "600.00", "PRD", "2026-01", "2026-01-15", geo, "src_1", "bl_rev"
        )
        with self.assertRaises(DoubleCountingError):
            sys_obj.treasury.record_receipt(
                TreasuryTransactionType.TAX_RECEIPT, "income_tax", "600.00", "PRD", "2026-01", "2026-01-15", geo, "src_1", "bl_rev"
            )
        sys_obj.treasury.record_disbursement(
            TreasuryTransactionType.SALARY_DISBURSEMENT, "civic_salaries", "250.00", "PRD", "2026-01", "2026-01-25", geo, "pay_1", "bl_sal"
        )
        sys_obj.treasury.register_public_debt("bond_01", "1000.00", "PRD", "2026-01", "2026-01-28", "2030-01-28")
        var = sys_obj.treasury.budget_variance_report("2026-01")
        self.assertEqual(var["total_actual_revenue"], "600.00")
        self.assertEqual(var["total_actual_expense"], "250.00")
        reg = sys_obj.treasury.regional_report("paradise_republic/prov_010")
        self.assertEqual(reg["net_balance"], "350.00")

    def test_audit_rbac_hash_chain_tamper_and_anomalies(self) -> None:
        sys_obj = _setup_system()
        with self.assertRaises(AccessDeniedError):
            sys_obj.audit.open_case(Role.CITIZEN, "c1", "co1", "2026-01-10")
        case = sys_obj.audit.open_case(Role.AUDITOR, "aud1", "co1", "2026-01-10", "Routine review")
        self.assertEqual(case.status, "open")
        sys_obj.audit.log.append("2026-01-11", "aud1", Role.AUDITOR, "verify", "case", case.case_id, "ok")
        ok, idx = sys_obj.audit.log.verify_chain()
        self.assertTrue(ok)
        self.assertIsNone(idx)
        # Tamper detection
        sys_obj.audit.log.entries[0].payload_summary = "TAMPERED"
        ok2, idx2 = sys_obj.audit.log.verify_chain()
        self.assertFalse(ok2)
        self.assertEqual(idx2, 0)

        # Duplicate transaction + cash discrepancy scan
        sys_obj.accounting.post_entry(
            "2026-01", "2026-01-10", "Dup 1",
            [JournalLine("1100", debit="100.00"), JournalLine("4100", credit="100.00")],
            source_doc_type="inv", source_doc_id="inv_dup",
        )
        sys_obj.accounting.post_entry(
            "2026-01", "2026-01-10", "Dup 2",
            [JournalLine("1100", debit="100.00"), JournalLine("4100", credit="100.00")],
            source_doc_type="inv", source_doc_id="inv_dup",
        )
        anomalies = sys_obj.audit.run_anomaly_scan(
            Role.AUDITOR, sys_obj.accounting, sys_obj.treasury, actual_cash_balance="150.00"
        )
        types = {a.anomaly_type for a in anomalies}
        self.assertIn("duplicate_transaction", types)
        self.assertIn("cash_recon_mismatch", types)

    def test_delta_json_save_load_roundtrip(self) -> None:
        sys_obj = _setup_system()
        base = sys_obj.to_dict()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)
        geo = GeographyRef("paradise_republic", province_id="paradise_province")
        sys_obj.execute_e2e_cycle("c99", "s99", "auth_paradise", geo, "2026-01", "2026-01-20", "5000.00", "2500.00")
        curr = sys_obj.to_dict()
        delta = compute_delta(base, curr)
        reconstructed = apply_delta(base, delta)
        self.assertEqual(reconstructed, curr)
        with tempfile.TemporaryDirectory() as tmp:
            snap_path = Path(tmp) / "base.json"
            delta_path = Path(tmp) / "delta.json"
            save_snapshot(base, snap_path)
            save_delta(base, curr, delta_path)
            loaded_base = load_snapshot(snap_path)
            loaded_delta = load_delta(delta_path)
            restored = FinanceTaxAccountingSystem.from_dict(apply_delta(loaded_base, loaded_delta))
            self.assertEqual(restored.accounting.balance_sheet(), sys_obj.accounting.balance_sheet())


class TestE2EBilingualAndCLI(unittest.TestCase):
    def test_full_e2e_traceable_cycle(self) -> None:
        sys_obj = _setup_system()
        geo = GeographyRef("paradise_republic", province_id="paradise_province", state_id="state_001")
        result = sys_obj.execute_e2e_cycle(
            citizen_id="cit_01",
            seller_id="biz_01",
            authority_id="auth_paradise",
            geography=geo,
            period="2026-01",
            date="2026-01-22",
            income_amount="5000.00",
            purchase_amount="2500.00",
        )
        # Seller tax: (2500 - 500) * 0.15 = 300.00
        self.assertTrue(result["balance_sheet"]["is_balanced"])
        self.assertEqual(result["income_statement"]["total_revenue"], "2800.00")
        self.assertEqual(result["treasury_variance"]["total_actual_revenue"], "300.00")
        self.assertTrue(sys_obj.audit.log.verify_chain()[0])
        self.assertTrue(result["deposit_tx_id"].startswith("btx_"))
        self.assertTrue(result["treasury_entry_id"].startswith("trs_"))
        self.assertTrue(result["tax_return_id"].startswith("ret_"))

    def test_bilingual_rtl_ltr_voice_notifications_and_keyboard_cli(self) -> None:
        sys_fa = _setup_system(lang="fa")
        geo = GeographyRef("paradise_republic", province_id="paradise_province")
        sys_fa.execute_e2e_cycle("c1", "biz_fa", "auth_paradise", geo, "2026-01", "2026-01-22", "4000.00", "1500.00")

        # Citizen panel & export statement in Persian (RTL)
        panel_fa = build_taxpayer_panel(sys_fa.tax_returns, "biz_fa", sys_fa.locale)
        self.assertIn('dir="rtl"', panel_fa)
        self.assertIn('aria-live="polite"', panel_fa)
        exported = export_text_statement(sys_fa.tax_returns, sys_fa.accounting, "biz_fa", sys_fa.locale)
        self.assertIn("رسید پرداخت مالیات", exported)

        # Voice notification
        notif = VoiceNotification("due_date", "Return due soon", "سررسید اظهارنامه نزدیک است", "assertive")
        self.assertIn('dir="rtl" aria-live="assertive"', notif.render("fa"))
        self.assertIn('dir="ltr" aria-live="assertive"', notif.render("en"))

        # NPC business advisor
        adv = NPCBusinessAdvisor.recommend_payment_strategy("1000.00", "900.00")
        self.assertEqual(adv["action"], "request_installment_plan")

        # Record search
        hits = RecordSearchEngine.search(
            sys_fa.tax_returns, sys_fa.accounting, sys_fa.treasury, doc_type="receipt", min_amount="100.00"
        )
        self.assertEqual(len(hits), 1)

        # Keyboard-first NVDA CLI session (view panel -> transparency -> search -> quit)
        inputs = iter(["1", "biz_fa", "5", "4", "tax_return", "0"])
        out_buf = io.StringIO()
        cli = FinanceCLI(
            sys_fa.tax_returns,
            sys_fa.accounting,
            sys_fa.treasury,
            sys_fa.audit,
            locale=sys_fa.locale,
            input_fn=lambda _prompt: next(inputs),
            output_stream=out_buf,
        )
        transcript = cli.run()
        self.assertIn('dir="rtl"', transcript)
        self.assertIn("گزارش شفافیت مالی عمومی", transcript)
        self.assertIn("در حال خروج", transcript)


if __name__ == "__main__":
    unittest.main()
