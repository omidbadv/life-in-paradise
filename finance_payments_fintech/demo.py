"""End-to-end runnable demo for Mission 10 Package 03: finance_payments_fintech."""

from __future__ import annotations

from decimal import Decimal

from .cli import PaymentsCLI
from .digital_services import ScheduledPayment, SubscriptionPlan, UtilityBill
from .engine import FinancePaymentsEngine
from .models import (
    BillCategory,
    CharacterRef,
    InstrumentType,
    TerminalStatus,
    WalletType,
    decimal_str,
)
from .payment_network import BankNode, MerchantNode, PSPNode
from .terminals_atm import ATMMachine, MunicipalEndpoint, POSTerminal, PaymentInstrument


def build_demo_engine() -> FinancePaymentsEngine:
    engine = FinancePaymentsEngine()

    # Register banks, PSPs, accounts (strictly fictional in-world simulation)
    engine.banking.register_account("ACCT-NET-FEE", "network", "BNK-CORE", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-BNK-SET", "bank_core", "BNK-CORE", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-PSP-FEE", "psp_pay", "BNK-CORE", "PRD", Decimal("0.00"))
    engine.banking.register_account("ACCT-OMID", "chr_omid", "BNK-CORE", "PRD", Decimal("10000.00"))
    engine.banking.register_account("ACCT-SARA", "chr_sara", "BNK-CORE", "PRD", Decimal("5000.00"))
    engine.banking.register_account("ACCT-EMP", "org_paradise", "BNK-CORE", "PRD", Decimal("25000.00"))
    engine.banking.register_account("ACCT-CAFE", "m_cafe", "BNK-CORE", "PRD", Decimal("1000.00"))
    engine.banking.register_account("ACCT-UTIL", "m_util", "BNK-CORE", "PRD", Decimal("500.00"))
    engine.banking.register_account("ACCT-METRO", "m_metro", "BNK-CORE", "PRD", Decimal("200.00"))

    engine.network.register_bank(BankNode("BNK-CORE", "Paradise National Bank", "ACCT-BNK-SET"))
    engine.network.register_psp(PSPNode("PSP-STAR", "StarPay Switch", "ACCT-PSP-FEE", Decimal("0.0050")))
    engine.network.register_merchant(MerchantNode("M-CAFE", "Paradise Roasters", "ACCT-CAFE", "BNK-CORE", "PSP-STAR", "cafe"))
    engine.network.register_merchant(MerchantNode("M-UTIL", "Paradise Power & Water", "ACCT-UTIL", "BNK-CORE", "PSP-STAR", "utility"))
    engine.network.register_merchant(MerchantNode("M-METRO", "Paradise Metro Transit", "ACCT-METRO", "BNK-CORE", "PSP-STAR", "transit"))

    # Characters (sighted by default: is_blind=False)
    omid = engine.register_character(CharacterRef("chr_omid", "Omid", preferred_language="en"))
    sara = engine.register_character(CharacterRef("chr_sara", "Sara", preferred_language="fa"))

    # Terminals, instruments, ATM, transit endpoint
    engine.terminals.register_instrument(PaymentInstrument("CARD-OMID-1", omid.character_id, "ACCT-OMID", InstrumentType.CARD, "Paradise Debit"))
    engine.terminals.register_pos(POSTerminal("POS-CAFE-01", "M-CAFE", "ACCT-CAFE", TerminalStatus.ONLINE, "Counter 1"))
    engine.terminals.register_atm(ATMMachine("ATM-001", "BNK-CORE", "Central Plaza", Decimal("2000.00"), Decimal("500.00")))
    engine.terminals.register_endpoint(MunicipalEndpoint("MTR-GATE-1", "Metro Station 1", "M-METRO", "transit", Decimal("3.50")))

    # Digital wallets
    engine.wallets.create_wallet(wallet_id="WAL-OMID", owner=omid, wallet_type=WalletType.PERSONAL, linked_bank_account_id="ACCT-OMID")
    engine.wallets.create_wallet(wallet_id="WAL-SARA", owner=sara, wallet_type=WalletType.PERSONAL, linked_bank_account_id="ACCT-SARA")

    # Bills, subscriptions, scheduled payment
    engine.services.add_bill(
        UtilityBill("BILL-PWR-01", BillCategory.POWER, "Electricity Bill", omid.character_id, "ACCT-OMID", "M-UTIL", Decimal("120.00"), "PRD", "2026-12-31", autopay=True)
    )
    engine.services.add_subscription(
        SubscriptionPlan("SUB-NET-01", "Paradise Fiber", omid.character_id, "ACCT-OMID", "M-UTIL", Decimal("45.00"), "PRD", "2026-12-31", autopay=True)
    )
    engine.services.add_scheduled_payment(
        ScheduledPayment("SCH-RENT-01", "Apartment Rent", omid.character_id, "ACCT-OMID", "M-CAFE", Decimal("800.00"), "PRD", "2026-12-31")
    )
    return engine


def run_demo() -> str:
    engine = build_demo_engine()
    base_snapshot = engine.to_dict()
    lines = []

    lines.append("=== Mission 10 / Package 03: finance_payments_fintech Demo ===")
    lines.append(f"Character default is_blind: {engine.characters['chr_omid'].is_blind}")

    # 1. POS payment + idempotent retry
    tx_pos = engine.terminals.pay_pos(terminal_id="POS-CAFE-01", instrument_id="CARD-OMID-1", amount=Decimal("25.00"), idempotency_key="DEMO-POS-1")
    tx_dup = engine.terminals.pay_pos(terminal_id="POS-CAFE-01", instrument_id="CARD-OMID-1", amount=Decimal("25.00"), idempotency_key="DEMO-POS-1")
    lines.append(f"1) POS TX: {tx_pos.tracking_id} | dup returned same ID: {tx_pos.tracking_id == tx_dup.tracking_id} | fee: {decimal_str(tx_pos.fee_split.total_fee)} PRD")

    # 2. Wallet top-up, FX conversion & P2P
    engine.wallets.top_up(wallet_id="WAL-OMID", amount=Decimal("500.00"))
    engine.wallets.transfer_p2p(from_wallet_id="WAL-OMID", to_wallet_id="WAL-SARA", amount=Decimal("100.00"), note="Coffee split")
    eur_amt = engine.wallets.convert_currency(wallet_id="WAL-OMID", amount=Decimal("100.00"), from_currency="PRD", to_currency="EUR")
    lines.append(f"2) Wallet P2P done | Omid converted 100.00 PRD -> {decimal_str(eur_amt)} EUR")

    # 3. ATM withdraw + replenishment
    wd = engine.terminals.atm_withdraw("ATM-001", "ACCT-OMID", Decimal("400.00"))
    engine.terminals.replenish_atm_cash("ATM-001", Decimal("1000.00"))
    lines.append(f"3) ATM withdrew {wd['withdrawn']} PRD | Vault replenished -> {decimal_str(engine.terminals.atms['ATM-001'].cash_vault)} PRD")

    # 4. Payroll & autopay
    pay_res = engine.services.pay_payroll(
        payroll_id="PR-2026-12",
        employer_account_id="ACCT-EMP",
        employee_id="chr_omid",
        employee_account_id="ACCT-OMID",
        amount=Decimal("2500.00"),
    )
    auto_res = engine.services.run_due_autopay("2026-12-31")
    lines.append(f"4) Payroll {pay_res['tracking_id']}: +{pay_res['amount']} PRD | Autopay bills={auto_res['paid_bills']}, subs={auto_res['charged_subscriptions']}, schedules={auto_res['executed_schedules']}")

    # 5. Simulated outage + recovery/reconciliation
    engine.fault_controller.start_outage("Planned core switch maintenance")
    queued = engine.network.process_payment(
        idempotency_key="DEMO-OUTAGE-1",
        payer_id="chr_omid",
        source_account_id="ACCT-OMID",
        merchant_id="M-CAFE",
        amount=Decimal("15.00"),
        queue_on_outage=True,
    )
    report = engine.network.recover_and_reconcile()
    lines.append(f"5) Outage queued {queued.tracking_id} -> Recovered: {report.recovered_count}, Failed: {report.failed_count}")

    # 6. Bilingual CLI pre-confirmation & receipt (fa RTL)
    cli_out = []
    cli = PaymentsCLI(
        engine,
        active_payer_id="chr_omid",
        active_account_id="ACCT-OMID",
        active_wallet_id="WAL-OMID",
        language="fa",
        input_fn=lambda _: "y",
        output_fn=cli_out.append,
    )
    cli.pay_merchant_interactive(merchant_id="M-CAFE", amount=Decimal("12.50"), idempotency_key="DEMO-CLI-FA-1")
    lines.append(f"6) Bilingual FA CLI lines emitted: {len(cli_out)} | First: {cli_out[0]}")

    delta = engine.export_delta(base_snapshot)
    restored = FinancePaymentsEngine.from_delta(base_snapshot, delta)
    lines.append(f"7) Delta JSON ops: {len(delta['ops'])} | Schema v{restored.schema_version} round-trip tx count: {len(restored.network.transactions)}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(run_demo())
