"""Mandatory unit tests for Mission 10 - Package 02: finance_banking_credit."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal

from finance_banking_credit import (
    SCHEMA_VERSION,
    AccountStatus,
    AccountType,
    BankStatus,
    BankType,
    BusinessFinancials,
    ClosureBlockedError,
    Collateral,
    DepositPlan,
    DepositStatus,
    ExternalLoanHooks,
    FinanceBankingSystem,
    IdempotencyError,
    LoanStatus,
    LoanType,
    MonetaryPolicyAdapter,
    NPCProfile,
    StaffRole,
    WorldClockAdapter,
)
from finance_banking_credit.cli import run_cli


def _create_system() -> FinanceBankingSystem:
    policy = MonetaryPolicyAdapter(
        policy_rate="0.0600",
        reserve_ratio="0.1000",
        base_currency="PRD",
        fx_rates_to_base={"PRD": "1.0000", "USD": "1.2000", "EUR": "1.3000"},
    )
    clock = WorldClockAdapter(current_tick=10, ticks_per_day=24)
    sys = FinanceBankingSystem(policy=policy, clock=clock)

    b1 = sys.registry.open_bank(
        bank_id="BK-1",
        name="Paradise Commercial",
        country="Paradisia",
        bank_type=BankType.COMMERCIAL,
        initial_reserves="500000.00",
        base_currency="PRD",
        transfer_fee="2.00",
        reputation="0.9000",
    )
    b1.add_branch("BR-1", "Downtown", "Main Branch", open_hour=8, close_hour=17, capacity=2)
    b1.hire_staff("BR-1", "ST-1", "Sara", StaffRole.BRANCH_MANAGER)
    b1.hire_staff("BR-1", "ST-2", "Reza", StaffRole.TELLER)

    b2 = sys.registry.open_bank(
        bank_id="BK-2",
        name="Nova Digital",
        country="Paradisia",
        bank_type=BankType.DIGITAL,
        initial_reserves="300000.00",
        base_currency="PRD",
        transfer_fee="0.50",
        reputation="0.8000",
    )
    b2.add_branch("BR-ONLINE", "Online", "Web Branch", open_hour=0, close_hour=24, capacity=100)
    return sys


class TestFinanceBankingCredit(unittest.TestCase):
    # 1. Open & close accounts (including blocking closure with non-zero balance or active debt)
    def test_01_open_close_accounts_and_guards(self) -> None:
        sys = _create_system()
        acc = sys.accounts.open_account(
            "A-1", "BK-1", ["u1", "u2"], AccountType.CHECKING, "PRD", "250.00"
        )
        self.assertTrue(acc.is_joint)
        self.assertEqual(acc.balance, Decimal("250.00"))

        # Block closure with non-zero balance
        with self.assertRaises(ClosureBlockedError):
            sys.accounts.close_account("A-1")

        # Withdraw to zero and take an active loan -> block closure with active debt
        sys.accounts.withdraw("A-1", "250.00")
        self.assertEqual(acc.balance, Decimal("0.00"))
        loan = sys.loans.apply_and_disburse_loan(
            "BK-1", "u1", "A-1", LoanType.PERSONAL, "1000.00", term_installments=4, annual_income="40000.00"
        )
        self.assertEqual(loan.status, LoanStatus.ACTIVE)
        sys.accounts.withdraw("A-1", "1000.00")  # bring balance back to zero while debt remains
        with self.assertRaises(ClosureBlockedError):
            sys.accounts.close_account("A-1")

        # Pay off loan and then closure succeeds
        sys.accounts.deposit("A-1", "1000.00")
        sys.loans.early_payoff(loan.loan_id, idempotency_key="payoff-a1")
        closed = sys.accounts.close_account("A-1")
        self.assertEqual(closed.status, AccountStatus.CLOSED)

        # Freeze & unfreeze logged reason
        acc2 = sys.accounts.open_account("A-2", "BK-1", ["u1"], AccountType.BUSINESS, "PRD", "500.00")
        self.assertTrue(acc2.is_corporate)
        sys.accounts.freeze_account("A-2", "Suspicious activity")
        self.assertEqual(acc2.status, AccountStatus.FROZEN)
        with self.assertRaises(Exception):
            sys.accounts.withdraw("A-2", "10.00")
        sys.accounts.unfreeze_account("A-2", "Verified")
        self.assertEqual(acc2.status, AccountStatus.ACTIVE)
        self.assertGreaterEqual(len(acc2.status_history), 2)

    # 2. Intra-bank & inter-bank transfers with idempotency guard blocking duplicate withdrawals
    def test_02_transfers_and_idempotency_guard(self) -> None:
        sys = _create_system()
        sys.accounts.open_account("S-1", "BK-1", ["u1"], AccountType.CHECKING, "PRD", "1000.00")
        sys.accounts.open_account("S-2", "BK-1", ["u2"], AccountType.CHECKING, "PRD", "100.00")
        sys.accounts.open_account("D-1", "BK-2", ["u3"], AccountType.CHECKING, "PRD", "50.00")

        # Intra-bank transfer (zero fee)
        intra = sys.accounts.transfer("S-1", "S-2", "200.00", idempotency_key="k-intra-1")
        self.assertEqual(intra.transfer_kind, "intra_bank")
        self.assertEqual(intra.fee, Decimal("0.00"))
        self.assertEqual(sys.accounts.get_account("S-1").balance, Decimal("800.00"))
        self.assertEqual(sys.accounts.get_account("S-2").balance, Decimal("300.00"))

        # Duplicate intra-bank key blocked
        with self.assertRaises(IdempotencyError):
            sys.accounts.transfer("S-1", "S-2", "200.00", idempotency_key="k-intra-1")
        self.assertEqual(sys.accounts.get_account("S-1").balance, Decimal("800.00"))

        # Inter-bank transfer (charges 2.00 fee from BK-1)
        inter = sys.accounts.transfer("S-1", "D-1", "100.00", idempotency_key="k-inter-1")
        self.assertEqual(inter.transfer_kind, "inter_bank")
        self.assertEqual(inter.fee, Decimal("2.00"))
        self.assertEqual(sys.accounts.get_account("S-1").balance, Decimal("698.00"))
        self.assertEqual(sys.accounts.get_account("D-1").balance, Decimal("150.00"))
        self.assertEqual(sys.registry.get_bank("BK-1").fee_income, Decimal("2.00"))

        # Duplicate withdrawal with same idempotency key blocked
        sys.accounts.withdraw("S-2", "50.00", idempotency_key="k-wd-1")
        with self.assertRaises(IdempotencyError):
            sys.accounts.withdraw("S-2", "50.00", idempotency_key="k-wd-1")
        self.assertEqual(sys.accounts.get_account("S-2").balance, Decimal("250.00"))

    # 3. Deposit interest calculation, periodic payout, early withdrawal, and maturity notification
    def test_03_savings_interest_early_withdrawal_and_maturity(self) -> None:
        sys = _create_system()
        sys.accounts.open_account("SAV-1", "BK-1", ["u1"], AccountType.CHECKING, "PRD", "5000.00")
        plan = DepositPlan(
            plan_id="P-SHORT",
            name="Short Term Plan",
            term_ticks=240,
            payout_interval_ticks=120,
            annual_rate=Decimal("0.1200"),
            early_withdrawal_penalty_rate=Decimal("0.0500"),
            min_principal=Decimal("100.00"),
            ticks_per_year=8640,
        )
        sys.savings.register_plan(plan)

        dep1 = sys.savings.open_deposit("P-SHORT", "SAV-1", "u1", "1000.00")
        self.assertEqual(dep1.status, DepositStatus.ACTIVE)
        sys.tick(120)
        self.assertGreater(dep1.accrued_interest_paid, Decimal("0.00"))

        sys.tick(120)
        self.assertEqual(dep1.status, DepositStatus.MATURED)
        notes = sys.drain_notifications("en")
        self.assertTrue(any(n["aria_live"] == "polite" and dep1.deposit_id in n["text"] for n in notes))

        # Early withdrawal penalty
        dep2 = sys.savings.open_deposit("P-SHORT", "SAV-1", "u1", "1000.00")
        result = sys.savings.early_withdraw(dep2.deposit_id)
        self.assertEqual(dep2.status, DepositStatus.WITHDRAWN_EARLY)
        self.assertEqual(result["penalty"], Decimal("50.00"))
        self.assertEqual(result["returned"], Decimal("950.00"))

    # 4. Loan application, underwriting, approval, amortization consistency, repayment, and duplicate guard
    def test_04_loan_underwriting_amortization_and_duplicate_payment_guard(self) -> None:
        hook_calls = []
        hooks = ExternalLoanHooks(
            on_business_loan_disbursed=lambda lid, oid, amt: hook_calls.append((lid, oid, amt))
        )
        sys = _create_system()
        sys.loans.hooks = hooks
        sys.accounts.open_account("BIZ-1", "BK-1", ["u1"], AccountType.BUSINESS, "PRD", "2000.00", is_corporate=True)

        # Reject weak business financials
        bad_fin = BusinessFinancials("B-BAD", annual_revenue="1000.00", annual_expenses="2000.00")
        rej = sys.loans.apply_and_disburse_loan(
            "BK-1", "u1", "BIZ-1", LoanType.BUSINESS, "10000.00", term_installments=6, business_financials=bad_fin
        )
        self.assertEqual(rej.status, LoanStatus.REJECTED)

        # Approve healthy business loan
        good_fin = BusinessFinancials(
            "B-GOOD", annual_revenue="150000.00", annual_expenses="90000.00", existing_debt_service="5000.00"
        )
        loan = sys.loans.apply_and_disburse_loan(
            "BK-1",
            "u1",
            "BIZ-1",
            LoanType.BUSINESS,
            "10000.00",
            term_installments=7,
            interval_ticks=24,
            collateral=Collateral("COL-1", "equipment", "15000.00"),
            business_financials=good_fin,
        )
        self.assertEqual(loan.status, LoanStatus.ACTIVE)
        self.assertEqual(len(hook_calls), 1)

        # Strict Decimal amortization consistency
        principal_sum = sum((i.principal_due for i in loan.installments), Decimal("0.00"))
        self.assertEqual(principal_sum, loan.principal)
        for inst in loan.installments:
            self.assertEqual(inst.total_due, inst.principal_due + inst.interest_due)

        # Pay installment #1 and guard against duplicate payment
        inst1 = sys.loans.pay_installment(loan.loan_id, 1, idempotency_key="lp-1")
        self.assertTrue(inst1.paid)
        with self.assertRaises(IdempotencyError):
            sys.loans.pay_installment(loan.loan_id, 1, idempotency_key="lp-1")
        with self.assertRaises(IdempotencyError):
            sys.loans.pay_installment(loan.loan_id, 1, idempotency_key="lp-1-other")

    # 5. Late payment, credit score shift, and loan restructuring
    def test_05_late_payment_credit_score_and_restructuring(self) -> None:
        sys = _create_system()
        sys.accounts.open_account("L-1", "BK-1", ["u1"], AccountType.CHECKING, "PRD", "5000.00")
        initial_score = sys.loans.get_credit_profile("u1").score
        loan = sys.loans.apply_and_disburse_loan(
            "BK-1", "u1", "L-1", LoanType.AUTO, "6000.00", term_installments=4, interval_ticks=10, annual_income="50000.00"
        )

        # Advance past first installment due tick
        sys.tick(12)
        self.assertEqual(loan.status, LoanStatus.LATE)
        self.assertTrue(loan.installments[0].late_marked)
        self.assertGreater(loan.installments[0].late_fee, Decimal("0.00"))
        score_after_late = sys.loans.get_credit_profile("u1").score
        self.assertLess(score_after_late, initial_score)

        # Restructure remaining balance into 6 installments
        restructured = sys.loans.restructure_loan(loan.loan_id, new_term_installments=6, new_annual_rate="0.0700")
        self.assertEqual(restructured.status, LoanStatus.RESTRUCTURED)
        self.assertEqual(len(restructured.installments), 6)
        self.assertEqual(
            sum((i.principal_due for i in restructured.installments), Decimal("0.00")),
            restructured.remaining_principal,
        )

        # Trigger default after 3 overdue installments
        sys.tick(35)
        self.assertEqual(loan.status, LoanStatus.DEFAULTED)
        self.assertEqual(sys.accounts.get_account("L-1").status, AccountStatus.RESTRICTED)

    # 6. Multi-currency and multi-bank operations (plus bank merge/closure)
    def test_06_multi_currency_multi_bank_merge_and_close(self) -> None:
        sys = _create_system()
        sys.accounts.open_account("FX-PRD", "BK-1", ["u1"], AccountType.CHECKING, "PRD", "1200.00")
        sys.accounts.open_account("FX-USD", "BK-2", ["u2"], AccountType.CHECKING, "USD", "0.00")

        # 120 PRD -> 100.00 USD at rate 1.2000 PRD per USD
        rec = sys.accounts.transfer("FX-PRD", "FX-USD", "120.00", idempotency_key="fx-1")
        self.assertEqual(rec.amount_received, Decimal("100.00"))
        self.assertEqual(sys.accounts.get_account("FX-USD").balance, Decimal("100.00"))

        # Merge BK-2 into BK-1
        merge_info = sys.merge_banks("BK-2", "BK-1")
        self.assertEqual(sys.registry.get_bank("BK-2").status, BankStatus.MERGED)
        self.assertEqual(merge_info["migrated_accounts"], 1)
        self.assertEqual(sys.accounts.get_account("FX-USD").bank_id, "BK-1")

        # Cannot close BK-1 with active deposits
        with self.assertRaises(ClosureBlockedError):
            sys.registry.close_bank("BK-1")

        # Open and close an empty bank cleanly
        sys.registry.open_bank("BK-EMPTY", "Empty Bank", "Paradisia", BankType.DEVELOPMENT, "10000.00")
        closed = sys.registry.close_bank("BK-EMPTY")
        self.assertEqual(closed.status, BankStatus.CLOSED)

    # 7. NPC banking behavior, schema_version=1 delta JSON round-trip, bilingual CLI, is_blind=False
    def test_07_npc_delta_json_bilingual_cli_and_sighted_default(self) -> None:
        sys = _create_system()
        npc = NPCProfile(
            npc_id="npc_1",
            name="Dara",
            district="Downtown",
            preferred_services=["checking", "savings"],
            annual_income="55000.00",
        )
        self.assertFalse(npc.is_blind)  # sighted by default
        sys.simulation.register_npc(npc)

        best = sys.simulation.choose_best_bank("npc_1")
        self.assertEqual(best.bank_id, "BK-1")

        # Branch visit within operating hours (hour=10)
        visit = sys.simulation.visit_branch("npc_1", "BK-1", "BR-1")
        self.assertTrue(visit.accepted)

        # Delta JSON round-trip with schema_version=1
        baseline = sys.to_dict()
        self.assertEqual(baseline["schema_version"], SCHEMA_VERSION)
        sys.accounts.open_account("ACC-N1", "BK-1", ["npc_1"], AccountType.CHECKING, "PRD", "300.00")
        npc.primary_bank_id = "BK-1"
        npc.primary_account_id = "ACC-N1"
        sys.simulation.switch_primary_bank("npc_1", "BK-2", "ACC-N1-NEW", idempotency_key="sw-1", close_old=True)

        delta_payload = sys.export_delta(baseline)
        # Ensure pure JSON serializability
        delta_json = json.dumps(delta_payload)
        restored = FinanceBankingSystem.from_delta(baseline, json.loads(delta_json))
        self.assertEqual(restored.schema_version, 1)
        self.assertEqual(restored.accounts.get_account("ACC-N1").status, AccountStatus.CLOSED)
        self.assertEqual(restored.accounts.get_account("ACC-N1-NEW").balance, Decimal("298.00"))
        self.assertFalse(restored.simulation.npcs["npc_1"].is_blind)

        # Bilingual fa/en CLI with dir & aria-live markers
        inputs = iter(["l", "1", "q"])
        outputs = []
        end_lang = run_cli(
            restored,
            lang="en",
            input_fn=lambda _p: next(inputs),
            output_fn=outputs.append,
        )
        self.assertEqual(end_lang, "fa")
        joined = "\n".join(outputs)
        self.assertIn('dir="ltr"', joined)
        self.assertIn('dir="rtl"', joined)
        self.assertIn('aria-live="polite"', joined)


if __name__ == "__main__":
    unittest.main()
