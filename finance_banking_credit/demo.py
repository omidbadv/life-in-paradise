"""Executable demo showcasing all 5 sections of finance_banking_credit.

Strictly fictional in-world game mechanics — NOT real financial advice.
"""

from __future__ import annotations

from decimal import Decimal

from .loans_credit import BusinessFinancials, Collateral
from .npc_banking import NPCProfile
from .savings import DepositPlan
from .system import FinanceBankingSystem
from .types import (
    AccountType,
    BankType,
    IdempotencyError,
    LoanType,
    MonetaryPolicyAdapter,
    StaffRole,
    WorldClockAdapter,
)


def build_sample_system() -> FinanceBankingSystem:
    policy = MonetaryPolicyAdapter(
        policy_rate="0.0600",
        reserve_ratio="0.1000",
        base_currency="PRD",
        fx_rates_to_base={"PRD": "1.0000", "USD": "1.2000", "EUR": "1.3000"},
    )
    clock = WorldClockAdapter(current_tick=9, ticks_per_day=24)  # Day 0, 09:00
    sys = FinanceBankingSystem(policy=policy, clock=clock)

    # Section 1: Banks, branches, staff
    b1 = sys.registry.open_bank(
        bank_id="BK-PARADISE",
        name="Paradise Commercial Bank",
        country="Paradisia",
        bank_type=BankType.COMMERCIAL,
        initial_reserves="500000.00",
        transfer_fee="2.00",
        reputation="0.8800",
    )
    b1.add_branch("BR-DT-1", "Downtown", "Downtown Main Branch", open_hour=8, close_hour=17)
    b1.hire_staff("BR-DT-1", "ST-01", "Sara N.", StaffRole.BRANCH_MANAGER)
    b1.hire_staff("BR-DT-1", "ST-02", "Ali R.", StaffRole.TELLER)

    b2 = sys.registry.open_bank(
        bank_id="BK-DIGI",
        name="Nova Digital Credit Union",
        country="Paradisia",
        bank_type=BankType.DIGITAL,
        initial_reserves="250000.00",
        transfer_fee="0.50",
        reputation="0.8200",
    )
    b2.add_branch("BR-ONLINE", "Online", "Cloud Portal", open_hour=0, close_hour=24)

    # Section 2: Accounts
    sys.accounts.open_account(
        "ACC-OMID-CHK", "BK-PARADISE", ["npc_omid"], AccountType.CHECKING, "PRD", "5000.00"
    )
    sys.accounts.open_account(
        "ACC-MINA-USD", "BK-DIGI", ["npc_mina"], AccountType.SAVINGS, "USD", "1000.00"
    )
    sys.accounts.open_account(
        "ACC-SHOP-BIZ", "BK-PARADISE", ["npc_omid"], AccountType.BUSINESS, "PRD", "15000.00",
        is_corporate=True,
    )

    # Section 3: Savings plan
    sys.savings.register_plan(
        DepositPlan(
            plan_id="PLAN-30D",
            name="Paradise 30-Day Term",
            term_ticks=720,
            payout_interval_ticks=240,
            annual_rate=Decimal("0.1200"),
            early_withdrawal_penalty_rate=Decimal("0.0200"),
            min_principal=Decimal("500.00"),
            audience="household",
        )
    )

    # Section 5: NPCs (sighted by default: is_blind=False)
    sys.simulation.register_npc(
        NPCProfile(
            npc_id="npc_omid",
            name="Omid",
            district="Downtown",
            preferred_services=["checking", "savings", "business"],
            annual_income="80000.00",
        )
    )
    sys.simulation.register_npc(
        NPCProfile(
            npc_id="npc_mina",
            name="Mina",
            district="Harbor",
            preferred_services=["savings", "transfers"],
            fee_sensitivity="0.9000",
            annual_income="52000.00",
        )
    )
    return sys


def run_demo() -> None:
    sys = build_sample_system()
    print("=== Life in Paradise: finance_banking_credit Demo ===")

    # Inter-bank FX transfer + idempotency check
    rec = sys.accounts.transfer(
        "ACC-OMID-CHK", "ACC-MINA-USD", "120.00", idempotency_key="demo-trf-1"
    )
    print(
        f"[Transfer] {rec.transfer_id} ({rec.transfer_kind}): "
        f"sent={rec.amount_sent} {rec.currency_sent} -> received={rec.amount_received} {rec.currency_received}, fee={rec.fee}"
    )
    try:
        sys.accounts.transfer(
            "ACC-OMID-CHK", "ACC-MINA-USD", "120.00", idempotency_key="demo-trf-1"
        )
    except IdempotencyError as exc:
        print(f"[Idempotency Guard] Blocked duplicate transfer: {exc}")

    # Term deposit + maturity tick
    dep = sys.savings.open_deposit("PLAN-30D", "ACC-OMID-CHK", "npc_omid", "1000.00")
    sys.tick(720)
    print(
        f"[Term Deposit] {dep.deposit_id} status={dep.status.value} "
        f"interest_paid={dep.accrued_interest_paid} {dep.currency}"
    )
    for note in sys.drain_notifications("fa"):
        print(f"[ARIA FA dir={note['dir']} live={note['aria_live']}] {note['text']}")

    # Business loan with underwriting & amortization check
    biz_fin = BusinessFinancials(
        business_id="BIZ-01",
        annual_revenue="120000.00",
        annual_expenses="70000.00",
        existing_debt_service="5000.00",
    )
    loan = sys.loans.apply_and_disburse_loan(
        bank_id="BK-PARADISE",
        owner_id="npc_omid",
        account_id="ACC-SHOP-BIZ",
        loan_type=LoanType.BUSINESS,
        principal="20000.00",
        term_installments=6,
        interval_ticks=24,
        collateral=Collateral("EQ-1", "equipment", "25000.00"),
        business_financials=biz_fin,
    )
    prin_sum = sum((i.principal_due for i in loan.installments), Decimal("0.00"))
    print(
        f"[Loan] {loan.loan_id} status={loan.status.value} principal={loan.principal} "
        f"amortization_principal_sum={prin_sum}"
    )
    inst1 = sys.loans.pay_installment(loan.loan_id, 1, idempotency_key="demo-pay-1")
    print(f"[Repayment] Paid #{inst1.number}: {inst1.total_due} {loan.currency}")

    # NPC bank selection & sighted default
    best_for_mina = sys.simulation.choose_best_bank("npc_mina")
    print(
        f"[NPC] Best bank for Mina: {best_for_mina.name} | "
        f"is_blind={sys.simulation.npcs['npc_mina'].is_blind}"
    )

    # Delta JSON round-trip
    baseline = sys.to_dict()
    sys.accounts.deposit("ACC-OMID-CHK", "250.00", description="Delta test")
    delta_payload = sys.export_delta(baseline)
    restored = FinanceBankingSystem.from_delta(baseline, delta_payload)
    print(
        f"[Save/Delta] schema_version={restored.schema_version} "
        f"restored_balance={restored.accounts.get_account('ACC-OMID-CHK').balance}"
    )


if __name__ == "__main__":
    run_demo()
