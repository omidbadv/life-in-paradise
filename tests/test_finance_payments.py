"""Mandatory unit tests for Mission 10 Package 03: finance_payments_fintech."""

from __future__ import annotations

import threading
import unittest
from decimal import Decimal

from finance_payments_fintech import (
    ATMMachine,
    BankNode,
    BillCategory,
    CharacterRef,
    FinancePaymentsEngine,
    FraudFlag,
    InstrumentType,
    MerchantNode,
    MunicipalEndpoint,
    POSTerminal,
    PSPNode,
    PaymentChannel,
    PaymentInstrument,
    PaymentsCLI,
    SCHEMA_VERSION,
    ScheduledPayment,
    SubscriptionPlan,
    TerminalStatus,
    TransactionStatus,
    UtilityBill,
    WalletType,
)
from finance_payments_fintech.models import (
    IdempotencyConflictError,
    InsufficientFundsError,
    LimitExceededError,
    SecurityViolationError,
    TerminalUnavailableError,
    ValidationError,
    quantize_money,
)


def make_test_engine() -> FinancePaymentsEngine:
    engine = FinancePaymentsEngine()
    engine.banking.register_account("ACCT-NET-FEE", "network", "BNK-1", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-BNK-SET", "bank", "BNK-1", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-PSP-FEE", "psp", "BNK-1", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-ALICE", "chr_alice", "BNK-1", "PRD", Decimal("2000.00"))
    engine.banking.register_account("ACCT-BOB", "chr_bob", "BNK-1", "PRD", Decimal("500.00"))
    engine.banking.register_account("ACCT-POOR", "chr_poor", "BNK-1", "PRD", Decimal("5.00"))
    engine.banking.register_account("ACCT-EMP", "org_emp", "BNK-1", "PRD", Decimal("10000.00"))
    engine.banking.register_account("ACCT-SHOP", "m_shop", "BNK-1", "PRD", Decimal("1000.00"))
    engine.banking.register_account("ACCT-UTIL", "m_util", "BNK-1", "PRD", Decimal("200.00"))
    engine.banking.register_account("ACCT-TRANSIT", "m_transit", "BNK-1", "PRD", Decimal("100.00"))
    engine.banking.register_account("ACCT-LANDLORD", "m_landlord", "BNK-1", "PRD", Decimal("300.00"))
    engine.banking.register_account("ACCT-LENDER", "m_lender", "BNK-1", "PRD", Decimal("500.00"))
    engine.banking.register_account("ACCT-HOTEL", "m_hotel", "BNK-1", "PRD", Decimal("400.00"))

    engine.banking.register_loan("LOAN-1", "chr_alice", "ACCT-LENDER", Decimal("1000.00"), Decimal("250.00"), "PRD")

    engine.network.register_bank(BankNode("BNK-1", "Paradise Central Commercial", "ACCT-BNK-SET"))
    engine.network.register_psp(PSPNode("PSP-1", "ParadisePay", "ACCT-PSP-FEE", Decimal("0.0050")))
    engine.network.register_merchant(MerchantNode("M-SHOP", "Paradise Market", "ACCT-SHOP", "BNK-1", "PSP-1", "retail"))
    engine.network.register_merchant(MerchantNode("M-UTIL", "Paradise Utilities", "ACCT-UTIL", "BNK-1", "PSP-1", "utility"))
    engine.network.register_merchant(MerchantNode("M-TRANSIT", "Paradise Transit", "ACCT-TRANSIT", "BNK-1", "PSP-1", "transit"))
    engine.network.register_merchant(MerchantNode("M-LANDLORD", "Sunrise Rentals", "ACCT-LANDLORD", "BNK-1", "PSP-1", "housing"))
    engine.network.register_merchant(MerchantNode("M-LENDER", "Paradise Credit Bank", "ACCT-LENDER", "BNK-1", "PSP-1", "lending"))
    engine.network.register_merchant(MerchantNode("M-HOTEL", "Grand Paradise Hotel", "ACCT-HOTEL", "BNK-1", "PSP-1", "tourism"))

    alice = engine.register_character(CharacterRef("chr_alice", "Alice"))
    bob = engine.register_character(CharacterRef("chr_bob", "Bob", preferred_language="fa"))

    engine.terminals.register_instrument(PaymentInstrument("INST-CARD-1", alice.character_id, "ACCT-ALICE", InstrumentType.CARD, "Main Card"))
    engine.terminals.register_instrument(PaymentInstrument("INST-MOB-1", alice.character_id, "ACCT-ALICE", InstrumentType.MOBILE, "Phone Tap"))
    engine.terminals.register_instrument(PaymentInstrument("INST-DEV-1", alice.character_id, "ACCT-ALICE", InstrumentType.DIGITAL_DEVICE, "Watch Pay"))
    engine.terminals.register_pos(POSTerminal("POS-1", "M-SHOP", "ACCT-SHOP", TerminalStatus.ONLINE))
    engine.terminals.register_atm(ATMMachine("ATM-1", "BNK-1", "Main Square", Decimal("1000.00"), Decimal("300.00")))
    engine.terminals.register_endpoint(MunicipalEndpoint("EP-BUS-1", "Bus Gate 1", "M-TRANSIT", "transit", Decimal("2.50")))

    engine.wallets.create_wallet(wallet_id="W-ALICE", owner=alice, wallet_type=WalletType.PERSONAL, linked_bank_account_id="ACCT-ALICE")
    engine.wallets.create_wallet(wallet_id="W-BOB", owner=bob, wallet_type=WalletType.PERSONAL, linked_bank_account_id="ACCT-BOB")
    engine.wallets.create_wallet(wallet_id="W-BIZ", owner=alice, wallet_type=WalletType.BUSINESS, linked_bank_account_id="ACCT-SHOP")
    return engine


class TestFinancePaymentsFintech(unittest.TestCase):
    def test_01_pos_wallet_and_atm_operations(self) -> None:
        engine = make_test_engine()
        before_supply = engine.banking.total_money_supply("PRD")

        # POS payment with fee split conservation
        tx = engine.terminals.pay_pos(
            terminal_id="POS-1",
            instrument_id="INST-CARD-1",
            amount=Decimal("100.00"),
            idempotency_key="POS-KEY-1",
        )
        self.assertEqual(tx.status, TransactionStatus.SUCCEEDED)
        self.assertEqual(tx.fee_split.total_fee, Decimal("1.00"))  # 0.20 + 0.50 + 0.30
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), Decimal("1899.00"))
        self.assertEqual(engine.banking.get_balance("ACCT-SHOP"), Decimal("1100.00"))
        self.assertEqual(engine.banking.get_balance("ACCT-NET-FEE"), Decimal("0.20"))
        self.assertEqual(engine.banking.get_balance("ACCT-PSP-FEE"), Decimal("0.50"))
        self.assertEqual(engine.banking.get_balance("ACCT-BNK-SET"), Decimal("0.30"))
        self.assertEqual(engine.banking.total_money_supply("PRD"), before_supply)

        # Public transit endpoint tap
        transit_res = engine.terminals.tap_municipal_endpoint(endpoint_id="EP-BUS-1", instrument_id="INST-MOB-1")
        self.assertEqual(transit_res["transaction"].status, TransactionStatus.SUCCEEDED)
        self.assertIsNotNone(transit_res["ticket"])

        # Terminal outage/fault blocks payment
        engine.terminals.set_pos_status("POS-1", TerminalStatus.FAULT)
        with self.assertRaises(TerminalUnavailableError):
            engine.terminals.pay_pos(terminal_id="POS-1", instrument_id="INST-CARD-1", amount=Decimal("10.00"))
        engine.terminals.set_pos_status("POS-1", TerminalStatus.ONLINE)

        # Wallet top-up, P2P, FX, merchant payment
        engine.wallets.top_up(wallet_id="W-ALICE", amount=Decimal("400.00"))
        self.assertEqual(engine.wallets.wallets["W-ALICE"].get_balance("PRD"), Decimal("400.00"))
        engine.wallets.transfer_p2p(from_wallet_id="W-ALICE", to_wallet_id="W-BOB", amount=Decimal("150.00"))
        self.assertEqual(engine.wallets.wallets["W-BOB"].get_balance("PRD"), Decimal("150.00"))
        eur = engine.wallets.convert_currency(wallet_id="W-ALICE", amount=Decimal("100.00"), from_currency="PRD", to_currency="EUR")
        self.assertEqual(eur, Decimal("92.00"))
        wtx = engine.wallets.pay_merchant(wallet_id="W-ALICE", merchant_id="M-SHOP", amount=Decimal("50.00"), idempotency_key="WPAY-1")
        self.assertEqual(wtx.status, TransactionStatus.SUCCEEDED)

        # ATM withdraw, balance inquiry, deposit, and replenishment cycle
        bal = engine.terminals.atm_balance_inquiry("ATM-1", "ACCT-ALICE")
        self.assertEqual(bal, engine.banking.get_balance("ACCT-ALICE"))
        wd = engine.terminals.atm_withdraw("ATM-1", "ACCT-ALICE", Decimal("800.00"))
        self.assertTrue(wd["low_cash"])
        self.assertEqual(engine.terminals.atms["ATM-1"].cash_vault, Decimal("200.00"))
        dep = engine.terminals.atm_deposit("ATM-1", "ACCT-ALICE", Decimal("150.00"))
        self.assertEqual(dep["vault_remaining"], "350.00")
        engine.terminals.replenish_atm_cash("ATM-1", Decimal("1000.00"))
        self.assertEqual(engine.terminals.atms["ATM-1"].cash_vault, Decimal("1350.00"))
        self.assertEqual(engine.terminals.atms["ATM-1"].replenishment_count, 1)

    def test_02_utility_payroll_rent_loan_subscription_autopay(self) -> None:
        engine = make_test_engine()

        # Utility bills
        water = UtilityBill("BILL-W", BillCategory.WATER, "Water Bill", "chr_alice", "ACCT-ALICE", "M-UTIL", Decimal("40.00"), "PRD", "2026-12-30", autopay=True)
        internet = UtilityBill("BILL-I", BillCategory.INTERNET, "Fiber Bill", "chr_alice", "ACCT-ALICE", "M-UTIL", Decimal("60.00"), "PRD", "2026-12-31", autopay=False)
        engine.services.add_bill(water)
        engine.services.add_bill(internet)
        alerts = engine.services.emit_due_date_alerts("2026-12-31", lang="en")
        self.assertEqual(len(alerts), 2)
        self.assertEqual(alerts[0].aria_live, "assertive")

        tx_int = engine.services.pay_bill("BILL-I", lang="en")
        self.assertEqual(tx_int.status, TransactionStatus.SUCCEEDED)
        self.assertIn("BILL-I", engine.utilities.settled_bills)

        # Payroll payout
        pay = engine.services.pay_payroll(
            payroll_id="PR-1",
            employer_account_id="ACCT-EMP",
            employee_id="chr_alice",
            employee_account_id="ACCT-ALICE",
            amount=Decimal("1200.00"),
        )
        self.assertEqual(pay["amount"], "1200.00")
        self.assertIn("PR-1", engine.payroll.payout_log)

        # Rent & loan installment
        rent_tx = engine.services.pay_rent(tenant_id="chr_alice", tenant_account_id="ACCT-ALICE", landlord_merchant_id="M-LANDLORD", amount=Decimal("500.00"))
        self.assertEqual(rent_tx.status, TransactionStatus.SUCCEEDED)

        loan_res = engine.services.pay_loan_installment(loan_id="LOAN-1", borrower_id="chr_alice", borrower_account_id="ACCT-ALICE", lender_merchant_id="M-LENDER")
        self.assertEqual(loan_res["transaction"].status, TransactionStatus.SUCCEEDED)
        self.assertEqual(loan_res["principal_remaining"], "750.00")

        # Tourism booking
        tour_tx = engine.services.pay_tourism_booking(booking_ref="BK-99", traveler_id="chr_alice", source_account_id="ACCT-ALICE", merchant_id="M-HOTEL", amount=Decimal("200.00"))
        self.assertEqual(tour_tx.status, TransactionStatus.SUCCEEDED)
        self.assertIn("BK-99", engine.tourism.confirmed_bookings)

        # Subscription & scheduled payment via autopay
        engine.services.add_subscription(SubscriptionPlan("SUB-1", "Music Stream", "chr_alice", "ACCT-ALICE", "M-SHOP", Decimal("15.00"), "PRD", "2026-12-31", autopay=True))
        engine.services.add_scheduled_payment(ScheduledPayment("SCH-1", "Gym Fee", "chr_alice", "ACCT-ALICE", "M-SHOP", Decimal("30.00"), "PRD", "2026-12-31"))
        auto = engine.services.run_due_autopay("2026-12-31", lang="fa")
        self.assertEqual(auto["paid_bills"], ["BILL-W"])
        self.assertEqual(auto["charged_subscriptions"], ["SUB-1"])
        self.assertEqual(auto["executed_schedules"], ["SCH-1"])
        self.assertEqual(auto["failed"], [])

    def test_03_reversal_refund_and_failed_payment_zero_loss(self) -> None:
        engine = make_test_engine()
        initial_supply = engine.banking.total_money_supply("PRD")
        initial_alice = engine.banking.get_balance("ACCT-ALICE")

        # Succeeded then reversed payment restores exact total debit including fees
        tx = engine.network.process_payment(
            idempotency_key="REV-KEY-1",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("200.00"),
        )
        self.assertEqual(tx.status, TransactionStatus.SUCCEEDED)
        rev = engine.network.reverse_transaction(tx.tracking_id, reason="Damaged item")
        self.assertEqual(rev.status, TransactionStatus.REVERSED)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice)
        self.assertEqual(engine.banking.total_money_supply("PRD"), initial_supply)

        # Dispute resolution triggers reversal
        tx2 = engine.network.process_payment(
            idempotency_key="DSP-KEY-1",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("50.00"),
        )
        case = engine.network.open_dispute(tx2.tracking_id, "chr_alice", "Unauthorized charge")
        resolved = engine.network.resolve_dispute(case.dispute_id, approve_refund=True)
        self.assertEqual(resolved.status, "resolved_refunded")
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice)

        # Failed payment (insufficient funds) leaves zero unrecorded balance loss
        poor_before = engine.banking.get_balance("ACCT-POOR")
        failed = engine.network.process_payment(
            idempotency_key="FAIL-KEY-1",
            payer_id="chr_poor",
            source_account_id="ACCT-POOR",
            merchant_id="M-SHOP",
            amount=Decimal("50.00"),
        )
        self.assertEqual(failed.status, TransactionStatus.FAILED)
        self.assertEqual(engine.banking.get_balance("ACCT-POOR"), poor_before)
        self.assertEqual(engine.banking.total_money_supply("PRD"), initial_supply)

        # Direct balance edits blocked by security guard
        with self.assertRaises(SecurityViolationError):
            engine.banking.unsafe_direct_set_balance("ACCT-ALICE", Decimal("999999.00"))
        with self.assertRaises(SecurityViolationError):
            engine.wallets.wallets["W-ALICE"].unsafe_direct_set_balance("PRD", Decimal("999999.00"))

        # Strict Decimal rejects floats
        with self.assertRaises(ValidationError):
            quantize_money(12.34)  # type: ignore[arg-type]

    def test_04_idempotency_and_concurrent_double_spend(self) -> None:
        engine = make_test_engine()
        initial_alice = engine.banking.get_balance("ACCT-ALICE")

        # Duplicate idempotency key with same payload applies AT MOST ONCE
        tx1 = engine.network.process_payment(
            idempotency_key="IDEM-SAME",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("100.00"),
        )
        tx2 = engine.network.process_payment(
            idempotency_key="IDEM-SAME",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("100.00"),
        )
        self.assertEqual(tx1.tracking_id, tx2.tracking_id)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice - Decimal("101.00"))
        self.assertTrue(any(a.flag == FraudFlag.RAPID_RETRY for a in engine.risk_engine.anomalies))

        # Reusing same idempotency key with DIFFERENT payload raises conflict
        with self.assertRaises(IdempotencyConflictError):
            engine.network.process_payment(
                idempotency_key="IDEM-SAME",
                payer_id="chr_alice",
                source_account_id="ACCT-ALICE",
                merchant_id="M-SHOP",
                amount=Decimal("200.00"),
            )

        # Parallel threads racing with the SAME idempotency key -> applied exactly once
        results = []
        barrier = threading.Barrier(12)

        def worker_same_key() -> None:
            barrier.wait()
            res = engine.network.process_payment(
                idempotency_key="RACE-KEY-99",
                payer_id="chr_alice",
                source_account_id="ACCT-ALICE",
                merchant_id="M-SHOP",
                amount=Decimal("100.00"),
            )
            results.append(res.tracking_id)

        threads = [threading.Thread(target=worker_same_key) for _ in range(12)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual(len(set(results)), 1)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice - Decimal("202.00"))

        # Parallel double-spend race with DISTINCT keys exceeding balance -> only affordable ones succeed
        engine.banking.register_account("ACCT-RACE", "chr_race", "BNK-1", "PRD", Decimal("101.00"))
        race_statuses = []
        barrier2 = threading.Barrier(10)

        def worker_double_spend(idx: int) -> None:
            barrier2.wait()
            tx = engine.network.process_payment(
                idempotency_key=f"DSPEND-{idx}",
                payer_id="chr_race",
                source_account_id="ACCT-RACE",
                merchant_id="M-SHOP",
                amount=Decimal("100.00"),
            )
            race_statuses.append(tx.status)

        threads2 = [threading.Thread(target=worker_double_spend, args=(i,)) for i in range(10)]
        for th in threads2:
            th.start()
        for th in threads2:
            th.join()
        self.assertEqual(race_statuses.count(TransactionStatus.SUCCEEDED), 1)
        self.assertEqual(race_statuses.count(TransactionStatus.FAILED), 9)
        self.assertEqual(engine.banking.get_balance("ACCT-RACE"), Decimal("0.00"))

    def test_05_network_outage_and_recovery_reconciliation(self) -> None:
        engine = make_test_engine()
        initial_supply = engine.banking.total_money_supply("PRD")
        initial_alice = engine.banking.get_balance("ACCT-ALICE")

        engine.fault_controller.start_outage("Switch link down")
        # Non-queued fails immediately without balance movement
        tx_fail = engine.network.process_payment(
            idempotency_key="OUT-FAIL-1",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("25.00"),
            queue_on_outage=False,
        )
        self.assertEqual(tx_fail.status, TransactionStatus.FAILED)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice)

        # Queued enters pending state and reconciles cleanly upon recovery
        tx_q = engine.network.process_payment(
            idempotency_key="OUT-Q-1",
            payer_id="chr_alice",
            source_account_id="ACCT-ALICE",
            merchant_id="M-SHOP",
            amount=Decimal("50.00"),
            queue_on_outage=True,
        )
        self.assertEqual(tx_q.status, TransactionStatus.PENDING)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice)

        report = engine.network.recover_and_reconcile()
        self.assertFalse(engine.fault_controller.outage_active)
        self.assertEqual(report.recovered_count, 1)
        self.assertEqual(report.failed_count, 0)
        self.assertEqual(engine.network.transactions[tx_q.tracking_id].status, TransactionStatus.SUCCEEDED)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice - Decimal("50.50"))
        self.assertEqual(engine.banking.total_money_supply("PRD"), initial_supply)

        # Re-running reconciliation skips already applied (zero double-charge)
        report2 = engine.network.recover_and_reconcile()
        self.assertEqual(report2.recovered_count, 0)
        self.assertEqual(engine.banking.get_balance("ACCT-ALICE"), initial_alice - Decimal("50.50"))

    def test_06_bilingual_cli_delta_json_and_sighted_default(self) -> None:
        engine = make_test_engine()
        base_snapshot = engine.to_dict()

        # Sighted by default
        self.assertFalse(engine.characters["chr_alice"].is_blind)
        self.assertFalse(engine.characters["chr_bob"].is_blind)

        # Auth token verification
        tok = engine.auth.issue_token("chr_alice")
        self.assertEqual(engine.auth.verify(tok.token_id, "chr_alice").subject_id, "chr_alice")
        engine.auth.revoke_token(tok.token_id)

        # Bilingual CLI pre-confirmation & receipt (EN -> LTR, FA -> RTL)
        outputs_en = []
        cli_en = PaymentsCLI(
            engine,
            active_payer_id="chr_alice",
            active_account_id="ACCT-ALICE",
            active_wallet_id="W-ALICE",
            language="en",
            input_fn=lambda _: "y",
            output_fn=outputs_en.append,
        )
        tid = cli_en.pay_merchant_interactive(merchant_id="M-SHOP", amount=Decimal("20.00"), idempotency_key="CLI-EN-1")
        self.assertIsNotNone(tid)
        self.assertIn('dir="ltr"', outputs_en[0])
        self.assertIn('aria-live assertive'.lower(), outputs_en[0].lower())
        self.assertIn("PAYMENT RECEIPT", outputs_en[-1])

        cli_en.switch_language("fa")
        outputs_fa = []
        cli_fa = PaymentsCLI(
            engine,
            active_payer_id="chr_alice",
            active_account_id="ACCT-ALICE",
            active_wallet_id="W-ALICE",
            language="fa",
            input_fn=lambda _: "n",
            output_fn=outputs_fa.append,
        )
        cancelled_tid = cli_fa.pay_merchant_interactive(merchant_id="M-SHOP", amount=Decimal("30.00"), idempotency_key="CLI-FA-1")
        self.assertIsNone(cancelled_tid)
        self.assertIn('dir="rtl"', outputs_fa[0])
        self.assertIn("لغو", outputs_fa[1])

        # Search history by type & amount
        found = cli_en.search_history_text(min_amount=Decimal("10.00"), payment_type=PaymentChannel.ONLINE.value)
        self.assertEqual(len(found), 1)

        # schema_version = 1 delta JSON round-trip
        self.assertEqual(base_snapshot["schema_version"], SCHEMA_VERSION)
        delta = engine.export_delta(base_snapshot)
        self.assertEqual(delta["schema_version"], 1)
        restored = FinancePaymentsEngine.from_delta(base_snapshot, delta)
        self.assertEqual(restored.schema_version, 1)
        self.assertEqual(restored.banking.get_balance("ACCT-ALICE"), engine.banking.get_balance("ACCT-ALICE"))
        self.assertFalse(restored.characters["chr_alice"].is_blind)
        self.assertIn(tid, restored.network.transactions)

        # Limits enforced
        with self.assertRaises(LimitExceededError):
            engine.network.process_payment(
                idempotency_key="OVER-LIMIT",
                payer_id="chr_alice",
                source_account_id="ACCT-ALICE",
                merchant_id="M-SHOP",
                amount=Decimal("999999.00"),
            )


if __name__ == "__main__":
    unittest.main()
